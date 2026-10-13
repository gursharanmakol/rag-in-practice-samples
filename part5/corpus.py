"""Load the five TechNova sources and build chunk records.

Chunk text is never stored. Callers read it as source_text[start:end].
"""
import hashlib
import json
from pathlib import Path

from chunkers import fixed_chunks, recursive_chunks
from html_table_to_text import html_to_text

FILES = [
    "firmware-changelog.md",
    "product-specs.html",
    "return-policy.md",
    "troubleshooting-guide.md",
    "warranty-terms.md",
]

PARSED_KEY = "product-specs.html#parsed"


class OverlapError(Exception):
    """--overlap was passed with the recursive chunker."""


def repo_root():
    return Path(__file__).resolve().parent.parent


def data_dir():
    return repo_root() / "data"


def part5_dir():
    return Path(__file__).resolve().parent


def read_text(path):
    """Read text the way every hash and offset in this repo is defined."""
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def resolve_overlap(chunker, overlap):
    """overlap is None when the CLI flag was omitted."""
    if chunker == "recursive":
        if overlap is not None:
            raise OverlapError("--overlap applies to --chunker fixed only")
        return 0
    if overlap is None:
        return 100
    return overlap


def load_source_texts():
    """Return every source the chunkers can run on, including parsed specs."""
    texts = {}
    for name in FILES:
        texts[name] = read_text(data_dir() / name)
    texts[PARSED_KEY] = html_to_text(texts["product-specs.html"])
    return texts


def source_key_for(filename, html_mode):
    if filename == "product-specs.html" and html_mode == "parsed":
        return PARSED_KEY
    return filename


def iter_builds():
    """18 builds: html, chunker, size, overlap. Same order as the expected file."""
    for html in ("raw", "parsed"):
        for chunker in ("fixed", "recursive"):
            overlaps = (0, 100) if chunker == "fixed" else (0,)
            for size in (250, 500, 1000):
                for overlap in overlaps:
                    yield {
                        "build_id": f"{chunker}-{size}-{overlap}-{html}",
                        "chunker": chunker,
                        "size": size,
                        "overlap": overlap,
                        "html": html,
                    }


def chunk_records(texts, html_mode, chunker, size, overlap):
    """Build {id, file, n, source_key, start, end} records. No chunk text."""
    records = []
    for name in FILES:
        key = source_key_for(name, html_mode)
        source = texts[key]
        if chunker == "fixed":
            parts = fixed_chunks(source, size=size, overlap=overlap)
        elif chunker == "recursive":
            parts = recursive_chunks(source, size=size)
        else:
            raise ValueError(f"unknown chunker: {chunker}")
        stem = Path(name).stem
        for n, part in enumerate(parts, start=1):
            if part.text != source[part.start:part.end]:
                raise AssertionError(
                    f"{name} chunk {n} text is not source[{part.start}:{part.end}]"
                )
            if not (0 <= part.start < part.end <= len(source)):
                raise AssertionError(
                    f"{name} chunk {n} offsets {part.start}:{part.end} "
                    f"are outside a source of length {len(source)}"
                )
            records.append({
                "id": f"{stem}#{n}",
                "file": name,
                "n": n,
                "source_key": key,
                "start": part.start,
                "end": part.end,
            })
    return records


def chunk_text(texts, record):
    source = texts[record["source_key"]]
    return source[record["start"]:record["end"]]


def chunk_counts(records):
    counts = {name: 0 for name in FILES}
    for record in records:
        counts[record["file"]] += 1
    counts["total"] = len(records)
    return counts


def spans_sha256(records):
    """Hash of [file, start, end] in file order, then chunk order."""
    spans = [[record["file"], record["start"], record["end"]] for record in records]
    payload = json.dumps(spans, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def data_sha256():
    texts = load_source_texts()
    return {name: sha256_text(texts[name]) for name in FILES}


def preview_text(text):
    """First 70 characters. Each run of newlines renders as one ' / '."""
    snippet = text[:70]
    parts = []
    index = 0
    while index < len(snippet):
        if snippet[index] == "\n":
            parts.append(" / ")
            while index < len(snippet) and snippet[index] == "\n":
                index += 1
        else:
            parts.append(snippet[index])
            index += 1
    preview = "".join(parts)
    if len(text) > 70:
        preview += "..."
    return preview


def round_score(score):
    return float(f"{float(score):.3f}")
