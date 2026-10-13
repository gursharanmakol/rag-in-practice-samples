"""Guardrail C: every chunk is source_text[start:end], for all 18 builds."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chunkers import fixed_chunks, recursive_chunks
from corpus import (
    chunk_records,
    chunk_text,
    iter_builds,
    load_source_texts,
    source_key_for,
)


def test_offsets_for_every_build():
    texts = load_source_texts()
    for spec in iter_builds():
        records = chunk_records(
            texts, spec["html"], spec["chunker"], spec["size"], spec["overlap"]
        )
        assert records, spec["build_id"]
        for record in records:
            assert "text" not in record
            source = texts[record["source_key"]]
            assert 0 <= record["start"] < record["end"] <= len(source)
            assert chunk_text(texts, record) == source[record["start"]:record["end"]]
            assert record["source_key"] == source_key_for(record["file"], spec["html"])


def test_chunker_text_is_the_slice():
    texts = load_source_texts()
    for key, text in texts.items():
        for part in fixed_chunks(text, size=500, overlap=100):
            assert part.text == text[part.start:part.end]
            assert 0 <= part.start < part.end <= len(text)
        for part in recursive_chunks(text, size=500):
            assert part.text == text[part.start:part.end]
            assert 0 <= part.start < part.end <= len(text)
        assert key
