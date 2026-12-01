from pathlib import Path
import hashlib
import io
import sys
import zipfile
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'devtools'))
from hall_distribution import validate_inputs
from hall_verify_apk import verify_native_inventory, verify_asset_inventory


def test_production_android_never_accepts_local_catalogue_or_debug_staging(tmp_path):
    with pytest.raises(RuntimeError): validate_inputs(tmp_path, 'https://localhost:8443', 2)
    (tmp_path / 'distribution.json').write_text('{"scope":"internal","channel":"internal"}')
    with pytest.raises(ValueError, match='public scope'): validate_inputs(tmp_path, 'https://catalogue.operator.test', 2)


def test_missing_production_inputs_do_not_fall_back_to_generated_debug_assets(tmp_path):
    with pytest.raises(FileNotFoundError): validate_inputs(tmp_path, 'https://catalogue.operator.test', 2)


@pytest.mark.parametrize('mutation', [None, 'tamper-framework', 'tamper-selected', 'shadow-framework', 'extra-game', 'extra-abi', 'missing-slot', 'missing-framework'])
def test_apk_native_scope_allows_only_selected_slots_and_exact_reviewed_framework_bytes(mutation):
    entries = {'lib/arm64-v8a/libnsa_demo.so': b'synthetic selected runtime', 'lib/arm64-v8a/libframework.so': b'synthetic reviewed framework'}
    selected = {'libnsa_demo.so': hashlib.sha256(entries['lib/arm64-v8a/libnsa_demo.so']).hexdigest()}
    approved = [{'name': 'libframework.so', 'library_sha256': hashlib.sha256(entries['lib/arm64-v8a/libframework.so']).hexdigest()}]
    if mutation == 'tamper-framework': entries['lib/arm64-v8a/libframework.so'] += b'changed'
    if mutation == 'tamper-selected': entries['lib/arm64-v8a/libnsa_demo.so'] += b'changed'
    if mutation == 'shadow-framework': selected['libframework.so'] = approved[0]['library_sha256']
    if mutation == 'extra-game': entries['lib/arm64-v8a/libforeign_game.so'] = b'unselected game'
    if mutation == 'extra-abi': entries['lib/armeabi-v7a/libforeign_game.so'] = b'unapproved ABI'
    if mutation == 'missing-slot': entries.pop('lib/arm64-v8a/libnsa_demo.so')
    if mutation == 'missing-framework': entries.pop('lib/arm64-v8a/libframework.so')
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, 'w') as archive:
        for name, value in entries.items(): archive.writestr(name, value)
    with zipfile.ZipFile(io.BytesIO(raw.getvalue())) as archive:
        if mutation is None: assert verify_native_inventory(archive, selected, approved) == approved
        else:
            with pytest.raises(ValueError): verify_native_inventory(archive, selected, approved)


@pytest.mark.parametrize('mutation', [None, 'extra-private', 'changed', 'missing'])
def test_apk_assets_match_the_complete_reviewed_input_set(tmp_path, mutation):
    assets = tmp_path / 'assets'; assets.mkdir(); (assets / 'public.json').write_bytes(b'public metadata')
    raw = io.BytesIO()
    with zipfile.ZipFile(raw, 'w') as archive:
        if mutation != 'missing': archive.writestr('assets/public.json', b'changed' if mutation == 'changed' else b'public metadata')
        if mutation == 'extra-private': archive.writestr('assets/private.nca', b'synthetic private bytes')
    with zipfile.ZipFile(io.BytesIO(raw.getvalue())) as archive:
        if mutation is None: verify_asset_inventory(archive, tmp_path)
        else:
            with pytest.raises(ValueError): verify_asset_inventory(archive, tmp_path)
