"""Synthetic gate inputs test policy, never produce device acceptance evidence."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import zipfile
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'devtools'))
from hall_acceptance import check_release


def accepted_fixture(root, slots=None):
    ledger = json.loads((ROOT / 'docs/hall/data/delivery-ledger.json').read_text('utf-8'))
    target = ledger['targets']['public-originals']; apk = root / 'fixture.apk'
    with zipfile.ZipFile(apk, 'w') as archive:
        archive.writestr('assets/runtime-registry.json', json.dumps({'slots': [{'runtime_slot_id': slot} for slot in (slots or target['game_results'])]}))
    actual = hashlib.sha256(apk.read_bytes()).hexdigest()
    evidence = root / 'proof.json'; evidence.write_text('{"fixture":true}')
    def proof(kind): return {'path': 'proof.json', 'sha256': hashlib.sha256(evidence.read_bytes()).hexdigest(),
        'kind': {'device': 'physical_device', 'deployment': 'actual_deployment'}.get(kind, 'host_test'), 'apk_sha256': actual}
    target.update(apk_sha256=actual, source_revision='a' * 40, constraints={'physical_acceptance': 'accepted', 'actual_deployment': 'accepted'}, requirements_path='rules.json')
    for item in target['items']: item.update(status='accepted', evidence=[proof(item['acceptance_kind'])])
    for game in target['game_results'].values():
        game.update(status='accepted', cases={case: 'accepted' for case in game['cases']}, evidence=[proof('device')])
    rules = json.loads((ROOT / 'docs/hall/data/requirement-acceptance.public-originals.json').read_text('utf-8'))
    rules.update(apk_sha256=actual, source_revision=target['source_revision'])
    for group in rules['requirements']:
        for rule in group['rules']:
            if rule['acceptance_kind'] == 'unclassified': rule['acceptance_kind'] = 'host'
            rule.update(status='accepted', evidence=[proof(rule['acceptance_kind'])])
    (root / 'rules.json').write_text(json.dumps(rules), encoding='utf-8')
    return ledger, target, apk, rules


def test_public_profile_excludes_only_botw_audio_and_keeps_all_generic_gates(tmp_path):
    ledger, target, apk, _ = accepted_fixture(tmp_path)
    next(item for item in target['items'] if item['id'] == 'U-044')['status'] = 'user_deferred'
    assert check_release(ledger, apk, tmp_path, profile='public-originals') == target['apk_sha256']
    next(item for item in target['items'] if item['id'] == 'U-032')['status'] = 'pending'
    with pytest.raises(ValueError, match='U-032'): check_release(ledger, apk, tmp_path, profile='public-originals')


@pytest.mark.parametrize('mutation', ['audio', 'old-apk-proof', 'source', 'kind', 'rule-kind', 'deployment', 'experimental'])
def test_profile_cannot_bypass_same_artifact_per_game_or_typed_evidence(tmp_path, mutation):
    ledger, target, apk, rules = accepted_fixture(tmp_path)
    game = next(iter(target['game_results'].values()))
    if mutation == 'audio': game['cases']['audio'] = 'unverified'
    if mutation == 'old-apk-proof': game['evidence'][0]['apk_sha256'] = 'b' * 64
    if mutation == 'source': rules['source_revision'] = 'b' * 40
    if mutation == 'kind': next(i for i in target['items'] if i['acceptance_kind'] == 'device')['acceptance_kind'] = 'host'
    if mutation == 'rule-kind':
        next(rule for group in rules['requirements'] for rule in group['rules'] if rule['acceptance_kind'] == 'device')['acceptance_kind'] = 'host'
    if mutation == 'deployment': target['constraints']['actual_deployment'] = 'user_deferred'
    if mutation == 'experimental': target['scope'] = 'internal'
    (tmp_path / 'rules.json').write_text(json.dumps(rules), encoding='utf-8')
    with pytest.raises(ValueError): check_release(ledger, apk, tmp_path, profile='public-originals')


def test_one_game_and_internal_targets_cannot_enter_publication(tmp_path):
    ledger, _, apk, _ = accepted_fixture(tmp_path, ['nsa-2048-v1'])
    with pytest.raises(ValueError, match='two-game'): check_release(ledger, apk, tmp_path, profile='public-originals')
    with pytest.raises(ValueError, match='Experimental'): check_release(ledger, apk, tmp_path, profile='internal-botw')
