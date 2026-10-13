"""Write part5/experiment/part5_chunking.json. No generator and no timestamps."""
import argparse
import json
import platform
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from corpus import (
    FILES,
    PARSED_KEY,
    chunk_counts,
    chunk_records,
    chunk_text,
    data_sha256,
    iter_builds,
    load_source_texts,
    part5_dir,
    repo_root,
    round_score,
    sha256_text,
    source_key_for,
    spans_sha256,
)
from evidence import (
    default_rules_path,
    evidence_report,
    evidence_spans,
    label_text,
    load_rules,
)
from retrieval import LIBRARY, MODEL_ID, MODEL_REVISION, build_index, library_version, search

EXPORT_SCRIPT = "part5/export_experiment.py"
INPUT_PATHS = [
    "data",
    ":(glob)part5/*.py",
    "part5/evidence_rules.json",
    "part5/requirements.txt",
    "part5/experiment/schema.json",
    "part5/tests/fixtures/expected_chunking.json",
]
SOURCE_KEYS = [
    "firmware-changelog.md",
    "product-specs.html",
    PARSED_KEY,
    "return-policy.md",
    "troubleshooting-guide.md",
    "warranty-terms.md",
]


def _fail(message):
    print(message, file=sys.stderr)
    raise SystemExit(1)


def source_commit(allow_dirty):
    root = repo_root()
    try:
        inside = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=root,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return "unknown"
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return "unknown"
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", *INPUT_PATHS],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if status.returncode != 0:
        return "unknown"
    log = subprocess.run(
        ["git", "log", "-1", "--format=%H", "--", *INPUT_PATHS],
        cwd=root,
        capture_output=True,
        text=True,
    )
    commit = log.stdout.strip() or "unknown"
    if status.stdout.strip():
        if not allow_dirty:
            _fail(
                "Refusing to export: inputs have uncommitted changes.\n"
                + status.stdout
            )
        if commit != "unknown":
            return commit + "-dirty"
    return commit


def _expected():
    path = part5_dir() / "tests" / "fixtures" / "expected_chunking.json"
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _assert_offsets(records, texts):
    for record in records:
        source = texts[record["source_key"]]
        start, end = record["start"], record["end"]
        if not (0 <= start < end <= len(source)):
            _fail(
                f"{record['id']} offsets {start}:{end} are outside "
                f"{record['source_key']} (length {len(source)})"
            )
        if "text" in record:
            _fail(f"{record['id']} stores chunk text instead of a slice")


def _assert_expected(spec, records, texts, rules, compare_evidence):
    expected = _expected()
    got = next(item for item in expected["builds"] if item["build_id"] == spec["build_id"])
    counts = chunk_counts(records)
    digest = spans_sha256(records)
    if counts != got["chunk_counts"] or digest != got["spans_sha256"]:
        _fail(
            f"{spec['build_id']} does not match expected chunking.\n"
            f"counts got {counts} expected {got['chunk_counts']}\n"
            f"spans_sha256 got {digest} expected {got['spans_sha256']}"
        )
    if not compare_evidence:
        return
    report = evidence_report(records, texts, rules, chunk_text)
    if report != got["evidence"]:
        _fail(
            f"{spec['build_id']} evidence does not match expected chunking.\n"
            f"got {json.dumps(report, indent=1)}\n"
            f"expected {json.dumps(got['evidence'], indent=1)}"
        )


def _questions_block(rules, texts):
    spans = evidence_spans(rules, texts, SOURCE_KEYS)
    questions = []
    for question, found in zip(rules["questions"], spans):
        questions.append({
            "id": question["id"],
            "shape": question["shape"],
            "text": question["text"],
            "home_file": question["home_file"],
            "accepted_sets": question["accepted_sets"],
            "evidence_spans": found,
        })
    return questions


def _build(spec, texts, rules, questions):
    records = chunk_records(
        texts, spec["html"], spec["chunker"], spec["size"], spec["overlap"]
    )
    _assert_offsets(records, texts)
    compare_evidence = rules.get("_compare_evidence", True)
    _assert_expected(spec, records, texts, rules, compare_evidence)
    report = evidence_report(records, texts, rules, chunk_text)
    chunks = {name: [] for name in FILES}
    for record in records:
        chunks[record["file"]].append({
            "id": record["id"],
            "start": record["start"],
            "end": record["end"],
        })
    index = build_index(records, texts, chunk_text)
    results = {}
    by_id = {question["id"]: question for question in questions}
    for question in rules["questions"]:
        top = search(index, question["text"], top_k=3)
        rows = []
        for hit in top:
            record = next(
                item for item in records
                if item["id"] == hit["id"] and item["file"] == hit["file"]
            )
            rows.append({
                "rank": hit["rank"],
                "id": hit["id"],
                "file": hit["file"],
                "score": round_score(hit["score"]),
                "label": label_text(
                    chunk_text(texts, record),
                    question["accepted_sets"],
                ),
            })
        results[question["id"]] = {
            "evidence": report[question["id"]],
            "top": rows,
        }
        assert question["id"] in by_id
    source_keys = {name: source_key_for(name, spec["html"]) for name in FILES}
    return {
        "build_id": spec["build_id"],
        "chunker": spec["chunker"],
        "size": spec["size"],
        "overlap": spec["overlap"],
        "html": spec["html"],
        "embedding_model": MODEL_ID,
        "top_k": 3,
        "source_keys": source_keys,
        "chunk_counts": chunk_counts(records),
        "spans_sha256": spans_sha256(records),
        "chunks": chunks,
        "results": results,
    }


def build_document(rules, commit, compare_evidence):
    import numpy as np

    texts = load_source_texts()
    rules = dict(rules)
    rules["_compare_evidence"] = compare_evidence
    questions = _questions_block(rules, texts)
    hashes = data_sha256()
    parsed = texts[PARSED_KEY]
    document = {
        "experiment_schema_version": 1,
        "meta": {
            "source_repo": "rag-in-practice-samples",
            "source_commit": commit,
            "export_script": EXPORT_SCRIPT,
            "evidence_rules_version": rules["evidence_rules_version"],
            "embedding_model": {
                "id": MODEL_ID,
                "library": LIBRARY,
                "library_version": library_version(),
                "revision": MODEL_REVISION,
            },
            "retrieval": {
                "method": "cosine similarity (numpy, L2-normalized float32 embeddings)",
                "scope": "all chunks of all five files",
                "top_k": 3,
                "tie_break": "file name, then chunk number, ascending",
                "score_decimals": 3,
            },
            "runtime": {
                "python": platform.python_version(),
                "numpy": np.__version__,
            },
            "data_sha256": {name: hashes[name] for name in FILES},
            "parsed_sources": {
                PARSED_KEY: {
                    "parser": "part5/html_table_to_text.py",
                    "from": "product-specs.html",
                    "sha256": sha256_text(parsed),
                }
            },
        },
        "sources": {key: texts[key] for key in SOURCE_KEYS},
        "questions": questions,
        "builds": [
            _build(spec, texts, rules, questions)
            for spec in iter_builds()
        ],
    }
    _validate_document(document)
    return document


def _jsonschema_module():
    schema_path = part5_dir() / "experiment" / "schema.json"
    if not schema_path.exists():
        return None
    try:
        import jsonschema
    except ImportError:
        _fail(
            "export_experiment.py needs jsonschema. "
            "Run: pip install -r requirements-dev.txt"
        )
    return jsonschema


def _validate_document(document):
    jsonschema = _jsonschema_module()
    if jsonschema is None:
        return
    schema_path = part5_dir() / "experiment" / "schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    try:
        jsonschema.validate(document, schema)
    except jsonschema.ValidationError as exc:
        _fail(f"export does not match schema: {exc.message}")


def write_document(document, out_path):
    payload = json.dumps(document, indent=1, ensure_ascii=False) + "\n"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(payload)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Export the Part 5 chunking experiment")
    parser.add_argument(
        "--out",
        type=Path,
        default=part5_dir() / "experiment" / "part5_chunking.json",
    )
    parser.add_argument("--evidence-rules", type=Path, default=None)
    parser.add_argument("--allow-dirty", action="store_true")
    args = parser.parse_args(argv)

    rules_path = (args.evidence_rules or default_rules_path()).resolve()
    default_path = default_rules_path().resolve()
    compare_evidence = rules_path == default_path
    experiment_dir = (part5_dir() / "experiment").resolve()
    out_path = args.out if args.out.is_absolute() else Path.cwd() / args.out
    out_path = out_path.resolve()
    _jsonschema_module()
    if not compare_evidence and (out_path == experiment_dir or experiment_dir in out_path.parents):
        _fail("Refusing to write inside part5/experiment/ with a rules file other than evidence_rules.json")

    rules = load_rules(rules_path)
    commit = source_commit(args.allow_dirty)
    document = build_document(rules, commit, compare_evidence)
    write_document(document, out_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
