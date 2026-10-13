"""Model-free expectations: counts, span hashes, data hashes, evidence."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from corpus import (
    PARSED_KEY,
    chunk_counts,
    chunk_records,
    chunk_text,
    data_sha256,
    iter_builds,
    load_source_texts,
    sha256_text,
    spans_sha256,
)
from evidence import evidence_report, load_rules

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "expected_chunking.json"


def _expected():
    with open(FIXTURE, encoding="utf-8") as handle:
        return json.load(handle)


def test_data_and_parsed_hashes():
    expected = _expected()
    texts = load_source_texts()
    assert data_sha256() == expected["data_sha256"]
    parsed = texts[PARSED_KEY]
    assert len(parsed) == expected["parsed_specs_text"]["length"]
    assert sha256_text(parsed) == expected["parsed_specs_text"]["sha256"]


def test_counts_spans_and_evidence():
    expected = _expected()
    texts = load_source_texts()
    rules = load_rules()
    by_id = {build["build_id"]: build for build in expected["builds"]}
    assert list(by_id) == [spec["build_id"] for spec in iter_builds()]
    for spec in iter_builds():
        records = chunk_records(
            texts, spec["html"], spec["chunker"], spec["size"], spec["overlap"]
        )
        got = by_id[spec["build_id"]]
        assert chunk_counts(records) == got["chunk_counts"], spec["build_id"]
        assert spans_sha256(records) == got["spans_sha256"], spec["build_id"]
        report = evidence_report(records, texts, rules, chunk_text)
        assert report == got["evidence"], spec["build_id"]
