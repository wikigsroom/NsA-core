from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'devtools'))
from hall_distribution import validate_inputs


def test_production_android_never_accepts_local_catalogue_or_debug_staging(tmp_path):
    with pytest.raises(RuntimeError): validate_inputs(tmp_path, 'https://localhost:8443', 2)
    (tmp_path / 'distribution.json').write_text('{"scope":"internal","channel":"internal"}')
    with pytest.raises(ValueError, match='public scope'): validate_inputs(tmp_path, 'https://catalogue.operator.test', 2)


def test_missing_production_inputs_do_not_fall_back_to_generated_debug_assets(tmp_path):
    with pytest.raises(FileNotFoundError): validate_inputs(tmp_path, 'https://catalogue.operator.test', 2)
