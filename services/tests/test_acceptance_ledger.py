import copy
import hashlib
import json
from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'devtools'))
from hall_acceptance import check_release


def test_user_deferred_device_gate_cannot_be_relabelled_as_host_success(tmp_path):
    ledger = json.loads((ROOT / 'docs/hall/data/delivery-ledger.json').read_text(encoding='utf-8'))
    apk = tmp_path / 'fixture.apk'; apk.write_bytes(b'protocol fixture')
    ledger['apk_sha256'] = hashlib.sha256(apk.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match='deferred'): check_release(ledger, apk, tmp_path)


def test_release_gate_requires_exact_artifact_and_physical_evidence_kind(tmp_path):
    apk = tmp_path / 'fixture.apk'; apk.write_bytes(b'synthetic protocol artifact')
    digest = hashlib.sha256(apk.read_bytes()).hexdigest()
    evidence = tmp_path / 'case.json'; evidence.write_text('{"observation":"fixture"}')
    proof = {'path': 'case.json', 'sha256': hashlib.sha256(evidence.read_bytes()).hexdigest(), 'kind': 'physical_device', 'apk_sha256': digest}
    ledger = {'items': [{'id': f'U-{n:03}', 'status': 'accepted', 'acceptance_kind': 'device', 'evidence': [copy.deepcopy(proof)]} for n in range(1, 76)],
              'apk_sha256': digest, 'constraints': {'physical_acceptance': 'accepted', 'actual_deployment': 'accepted'}}
    requirements = json.loads((ROOT / 'docs/hall/data/requirement-acceptance.json').read_text(encoding='utf-8'))
    for group in requirements['requirements']:
        for rule in group['rules']: rule.update(status='accepted', acceptance_kind='device', evidence=[copy.deepcopy(proof)])
    assert check_release(ledger, apk, tmp_path, requirements) == digest
    ledger['items'][30]['evidence'][0]['kind'] = 'host_test'
    with pytest.raises(ValueError, match='phone evidence'): check_release(ledger, apk, tmp_path, requirements)
    ledger['items'][30]['evidence'][0]['kind'] = 'physical_device'
    apk.write_bytes(b'different artifact')
    with pytest.raises(ValueError, match='different APK'): check_release(ledger, apk, tmp_path, requirements)
