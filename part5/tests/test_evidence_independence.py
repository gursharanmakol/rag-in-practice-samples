"""Guardrail B: evidence rules do not change retrieval."""
import json
import subprocess
import sys
from pathlib import Path

PART5 = Path(__file__).resolve().parents[1]
ROOT = PART5.parent
sys.path.insert(0, str(PART5))

import evidence
from corpus import chunk_records, chunk_text, iter_builds, load_source_texts
from questions import load_questions
from retrieval import build_index, search

EMPTY_RULES = Path(__file__).resolve().parent / "fixtures" / "evidence_rules_empty.json"
CHECKED = ("chunkers.py", "corpus.py", "retrieval.py", "questions.py")
RETRIEVAL_BUILDS = (
    "fixed-500-100-raw",
    "recursive-500-0-raw",
    "recursive-500-0-parsed",
)


def _snapshot():
    texts = load_source_texts()
    questions = load_questions()
    specs = {spec["build_id"]: spec for spec in iter_builds()}
    snapshot = {}
    for build_id in RETRIEVAL_BUILDS:
        spec = specs[build_id]
        records = chunk_records(
            texts, spec["html"], spec["chunker"], spec["size"], spec["overlap"]
        )
        index = build_index(records, texts, chunk_text)
        for question in questions:
            top = search(index, question["text"])
            snapshot[(build_id, question["id"])] = [
                (hit["id"], hit["score"]) for hit in top
            ]
    return snapshot


def test_retrieval_ignores_evidence_rules(monkeypatch):
    with_rules = _snapshot()
    monkeypatch.setattr(evidence, "_RULES_PATH", EMPTY_RULES)
    loaded = evidence.load_rules()
    assert all(question["accepted_sets"] == [] for question in loaded["questions"])
    without_rules = _snapshot()
    assert with_rules == without_rules


def test_modules_do_not_read_evidence_rules():
    for name in CHECKED:
        text = (PART5 / name).read_text(encoding="utf-8")
        assert "import evidence" not in text
        assert "from evidence" not in text
        assert "accepted_sets" not in text


def _without_evidence_fields(doc):
    """Drop the fields the spec allows to change when the rules file changes."""
    cleaned = json.loads(json.dumps(doc))
    cleaned["meta"].pop("evidence_rules_version", None)
    for question in cleaned["questions"]:
        question.pop("accepted_sets", None)
        question.pop("evidence_spans", None)
    for build in cleaned["builds"]:
        for result in build["results"].values():
            result.pop("evidence", None)
            for row in result["top"]:
                row.pop("label", None)
    return cleaned


def test_export_changes_only_evidence_fields(tmp_path):
    script = PART5 / "export_experiment.py"
    real_out = tmp_path / "real.json"
    empty_out = tmp_path / "empty.json"
    subprocess.run(
        [sys.executable, str(script), "--out", str(real_out)],
        check=True,
        cwd=ROOT,
    )
    subprocess.run(
        [
            sys.executable,
            str(script),
            "--out",
            str(empty_out),
            "--evidence-rules",
            str(EMPTY_RULES),
        ],
        check=True,
        cwd=ROOT,
    )
    real = json.loads(real_out.read_text(encoding="utf-8"))
    empty = json.loads(empty_out.read_text(encoding="utf-8"))
    assert _without_evidence_fields(real) == _without_evidence_fields(empty)
    assert real["questions"][0]["accepted_sets"] != empty["questions"][0]["accepted_sets"]
