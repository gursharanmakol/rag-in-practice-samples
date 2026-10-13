"""The committed export matches the schema and a fresh export."""
import json
import subprocess
import sys
from pathlib import Path

import jsonschema

PART5 = Path(__file__).resolve().parents[1]
ROOT = PART5.parent
COMMITTED = PART5 / "experiment" / "part5_chunking.json"
SCHEMA = PART5 / "experiment" / "schema.json"


def test_committed_export_matches_schema_and_fresh_run(tmp_path):
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    document = json.loads(COMMITTED.read_text(encoding="utf-8"))
    jsonschema.validate(document, schema)
    fresh = tmp_path / "fresh.json"
    subprocess.run(
        [sys.executable, str(PART5 / "export_experiment.py"), "--out", str(fresh)],
        check=True,
        cwd=ROOT,
    )
    assert fresh.read_bytes() == COMMITTED.read_bytes()
