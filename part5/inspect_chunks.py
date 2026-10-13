"""Show chunk boundaries. No model and no API key."""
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
    chunk_records,
    chunk_text,
    load_source_texts,
    preview_text,
    resolve_overlap,
)

PAIRING_HEADING = "## Pairing the WH-1000 with a phone or laptop"
PAIRING_STEPS = [
    "1. Charge the headphones for at least 10 minutes.",
    "2. With the headphones off, hold the power button for 5 seconds, until the light flashes blue.",
    "3. Open Bluetooth settings on your device and select WH-1000.",
    "4. Not listed? Reset the headphones. Hold the power and noise-cancellation buttons together for 10 seconds, then repeat step 2.",
    "5. When you hear \"Connected\", the light turns solid blue.",
]
TROUBLESHOOTING = "troubleshooting-guide.md"


def settings_error(chunker, size, overlap):
    if size < 1:
        return "--size must be at least 1 character"
    if chunker == "fixed":
        if overlap < 0:
            return "--overlap must be 0 or more"
        if overlap >= size:
            return "--overlap must be smaller than --size"
    return None


def header_line(label, value):
    return f"{label + ':':<12}{value}"


def chunker_phrase(chunker, size, overlap):
    if chunker == "fixed":
        return f"fixed (size {size} characters, overlap {overlap} characters)"
    return f"recursive (size {size} characters, no overlap)"


def pairing_bounds(text):
    start = text.find(PAIRING_HEADING)
    if start < 0:
        return None
    last = text.find(PAIRING_STEPS[-1], start)
    if last < 0:
        return None
    return start, last + len(PAIRING_STEPS[-1])


def touches(record, bounds):
    start, end = bounds
    return record["start"] < end and record["end"] > start


def print_summary(records, texts):
    guide = [record for record in records if record["file"] == TROUBLESHOOTING]
    print("Summary")
    holders = []
    for step in PAIRING_STEPS:
        found = []
        for record in guide:
            if step in chunk_text(texts, record):
                found.append(record["id"])
        print(f"  {step}")
        if found:
            print("    " + ", ".join(found))
            holders.append(set(found))
        else:
            print("    cut by a boundary")
            holders.append(set())
    common = set.intersection(*holders) if holders and all(holders) else set()
    if not common:
        print("No single chunk holds all five steps")
        return
    ordered = sorted(common, key=lambda chunk_id: int(chunk_id.rsplit("#", 1)[1]))
    for chunk_id in ordered:
        print(f"One chunk holds all five steps: {chunk_id}")


def run(chunker, size, overlap, html_mode, only_file):
    texts = load_source_texts()
    records = chunk_records(texts, html_mode, chunker, size, overlap)
    selected = FILES if only_file is None else [only_file]
    print("TechNova chunk inspector (Part 5)")
    print(header_line("Chunker", chunker_phrase(chunker, size, overlap)))
    print(header_line("HTML", html_mode))
    print()
    print("Chunks")
    for record in records:
        if record["file"] not in selected:
            continue
        text = chunk_text(texts, record)
        print(
            f"{record['id']}  start {record['start']}  end {record['end']}  "
            f"length {len(text)}"
        )
        print(f"  {preview_text(text)}")
    if TROUBLESHOOTING in selected:
        source_key = next(
            record["source_key"] for record in records if record["file"] == TROUBLESHOOTING
        )
        bounds = pairing_bounds(texts[source_key])
        print()
        print("Pairing section")
        if bounds is None:
            print("  Pairing section not found.")
        else:
            for record in records:
                if record["file"] != TROUBLESHOOTING or not touches(record, bounds):
                    continue
                text = chunk_text(texts, record)
                print(
                    f"{record['id']}  start {record['start']}  end {record['end']}  "
                    f"length {len(text)}"
                )
                print(text)
                print()
        print_summary(records, texts)


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Inspect Part 5 chunk boundaries")
    parser.add_argument("--chunker", choices=("recursive", "fixed"), default="recursive")
    parser.add_argument("--size", type=int, default=500)
    parser.add_argument("--overlap", type=int, default=None)
    parser.add_argument("--html", choices=("raw", "parsed"), default="raw")
    parser.add_argument("--file", choices=FILES, default=None)
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    try:
        overlap = resolve_overlap(args.chunker, args.overlap)
    except OverlapError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(2)
    message = settings_error(args.chunker, args.size, overlap)
    if message:
        print(message, file=sys.stderr)
        raise SystemExit(2)
    run(args.chunker, args.size, overlap, args.html, args.file)


if __name__ == "__main__":
    main()
