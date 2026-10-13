"""Reference chunkers for Part 5 (v2). Both return Chunk spans with character
offsets into the source text, so the experiment page can draw boundaries and
overlap. Size and overlap are in characters."""
import re
from dataclasses import dataclass

@dataclass
class Chunk:
    start: int   # inclusive offset into source text
    end: int     # exclusive offset
    text: str

def fixed_chunks(text, size=500, overlap=100):
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    out, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        out.append(Chunk(start, end, text[start:end]))
        if end == len(text):
            break
        start = end - overlap
    return out

_SEPS = ["\n\n", "\n"]

def _pieces(text, start, end, size, level):
    """Split text[start:end] into (start, end) spans no longer than size,
    preferring separators in order: headings already handled, then blank
    lines, then single lines, then a hard cut."""
    if end - start <= size:
        return [(start, end)]
    if level >= len(_SEPS):
        return [(s, min(s + size, end)) for s in range(start, end, size)]
    sep = _SEPS[level]
    spans, s = [], start
    while True:
        i = text.find(sep, s, end)
        if i == -1:
            spans.append((s, end)); break
        spans.append((s, i)); s = i + len(sep)
    out = []
    for a, b in spans:
        a, b = _strip(text, a, b)
        if a < b:
            out.extend(_pieces(text, a, b, size, level + 1))
    return out

def _strip(text, a, b):
    while a < b and text[a].isspace(): a += 1
    while b > a and text[b - 1].isspace(): b -= 1
    return a, b

def recursive_chunks(text, size=500):
    # sections start at markdown headings; each section keeps its heading
    starts = [m.start() for m in re.finditer(r"(?m)^#{1,6} ", text)]
    if not starts or starts[0] != 0:
        starts = [0] + starts
    bounds = starts + [len(text)]
    out = []
    for a, b in zip(bounds, bounds[1:]):
        a, b = _strip(text, a, b)
        if a >= b:
            continue
        pieces = _pieces(text, a, b, size, 0)
        # pack neighbouring pieces back together up to size (span-based)
        cur = None
        for p in pieces:
            if cur is None:
                cur = list(p)
            elif p[1] - cur[0] <= size:
                cur[1] = p[1]
            else:
                out.append(Chunk(cur[0], cur[1], text[cur[0]:cur[1]])); cur = list(p)
        if cur:
            out.append(Chunk(cur[0], cur[1], text[cur[0]:cur[1]]))
    return out
