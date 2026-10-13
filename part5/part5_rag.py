"""Part 5 baseline: chunk, embed, retrieve, print evidence, optionally generate."""
import argparse
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent))

from corpus import (
    FILES,
    OverlapError,
    chunk_counts,
    chunk_records,
    chunk_text,
    load_source_texts,
    preview_text,
    resolve_overlap,
    round_score,
)
from evidence import evidence_report, label_text, load_rules
from generation import GenerationError, generate_answer, generation_enabled, model_name, provider_name
from questions import load_questions
from retrieval import MODEL_ID, build_index, search


def header_line(label, value):
    return f"{label + ':':<12}{value}"


def chunker_phrase(chunker, size, overlap):
    if chunker == "fixed":
        return f"fixed (size {size} characters, overlap {overlap} characters)"
    return f"recursive (size {size} characters, no overlap)"


def generator_phrase():
    if not generation_enabled():
        return "disabled (set GENERATION_PROVIDER to turn it on)"
    name = provider_name()
    if name not in ("openai", "gemini", "xai", "ollama"):
        return f"{name} (unknown provider)"
    return f"{name}, model {model_name()}"


def format_evidence_lines(evidence, home_file):
    status = evidence["home_status"]
    ids = ", ".join(evidence["home_chunk_ids"])
    if status == "complete":
        lines = [f"  Evidence in {home_file}: complete in {ids}"]
    elif status == "split":
        lines = [f"  Evidence in {home_file}: split, parts in {ids}"]
    else:
        lines = [f"  Evidence in {home_file}: missing"]
    for piece in evidence["cut_strings"]:
        lines.append(f'  Cut by a boundary: "{piece}"')
    stem = Path(home_file).stem
    outside = [
        chunk_id for chunk_id in evidence["all_chunk_ids"]
        if not chunk_id.startswith(stem + "#")
    ]
    if outside:
        lines.append("  Full answer also in: " + ", ".join(outside))
    return lines


def settings_error(chunker, size, overlap):
    if size < 1:
        return "--size must be at least 1 character"
    if chunker == "fixed":
        if overlap < 0:
            return "--overlap must be 0 or more"
        if overlap >= size:
            return "--overlap must be smaller than --size"
    return None


def format_answer(text):
    lines = text.splitlines() or [""]
    out = [f"  Answer: {lines[0]}"]
    for extra in lines[1:]:
        out.append(f"    {extra}")
    return out


def print_question(qid, question, rows, evidence_lines):
    print(f"{qid}  {question}")
    for line in evidence_lines:
        print(line)
    print(f"  #  {'chunk':<26}{'score':>6}  {'evidence':<8}  preview")
    for row in rows:
        print(
            f"  {row['rank']}  {row['id']:<26}{row['score']:>6.3f}  "
            f"{row['label']:<8}  {row['preview']}"
        )


def run(chunker, size, overlap, html_mode, custom_question):
    texts = load_source_texts()
    records = chunk_records(texts, html_mode, chunker, size, overlap)
    # Chunks are embedded once at index time, and each question is embedded at query time.
    index = build_index(records, texts, chunk_text)
    counts = chunk_counts(records)
    rules = load_rules()
    report = evidence_report(records, texts, rules, chunk_text)
    questions = load_questions()
    if custom_question is not None:
        questions = [{"id": "Custom", "text": custom_question, "custom": True}]
    else:
        for item in questions:
            item["custom"] = False

    print("TechNova RAG baseline (Part 5)")
    print(header_line("Chunker", chunker_phrase(chunker, size, overlap)))
    print(header_line("HTML", html_mode))
    print(header_line("Embeddings", f"Model2Vec {MODEL_ID} (local)"))
    print(header_line("Retriever", "cosine similarity over all five files, top 3"))
    print(header_line("Generator", generator_phrase()))
    print(header_line("Evidence", "labels are for evaluation only and never affect retrieval"))
    print()
    print("Chunks per file")
    for name in FILES:
        print(f"  {name:<26}{counts[name]:>5}")
    print(f"  {'total':<26}{counts['total']:>5}")
    print()

    rules_by_id = {item["id"]: item for item in rules["questions"]}
    for item in questions:
        top = search(index, item["text"], top_k=3)
        rows = []
        context = []
        for hit in top:
            record = next(record for record in records if record["id"] == hit["id"] and record["file"] == hit["file"])
            text = chunk_text(texts, record)
            if item.get("custom"):
                label = "-"
            else:
                label = label_text(text, rules_by_id[item["id"]]["accepted_sets"])
            rows.append({
                "rank": hit["rank"],
                "id": hit["id"],
                "score": round_score(hit["score"]),
                "label": label,
                "preview": preview_text(text),
            })
            context.append({"id": hit["id"], "text": text})
        if item.get("custom"):
            evidence_lines = ["  Evidence: no rules for a custom question"]
        else:
            evidence_lines = format_evidence_lines(report[item["id"]], rules_by_id[item["id"]]["home_file"])
        print_question(item["id"], item["text"], rows, evidence_lines)
        if not generation_enabled():
            print("  Answer: (generation disabled)")
        else:
            try:
                answer = generate_answer(item["text"], context)
            except GenerationError as exc:
                print(f"  Answer: (generation failed: {exc})")
            else:
                for line in format_answer(answer):
                    print(line)
        print()


def parse_args(argv):
    parser = argparse.ArgumentParser(description="TechNova Part 5 RAG baseline")
    parser.add_argument("--chunker", choices=("recursive", "fixed"), default="recursive")
    parser.add_argument("--size", type=int, default=500)
    parser.add_argument("--overlap", type=int, default=None)
    parser.add_argument("--html", choices=("raw", "parsed"), default="raw")
    parser.add_argument("--question", default=None)
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        overlap = resolve_overlap(args.chunker, args.overlap)
    except OverlapError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    message = settings_error(args.chunker, args.size, overlap)
    if message:
        print(message, file=sys.stderr)
        return 2
    run(args.chunker, args.size, overlap, args.html, args.question)
    return 0


if __name__ == "__main__":
    sys.exit(main())
