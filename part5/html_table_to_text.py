"""Reference parser for Part 5 (v1). Converts an HTML page to plain text:
headings and paragraphs become text lines, and every table becomes labeled
rows using THAT table's own header row. Fixes the old parser, which used the
first table's headers for every table (so soundbar rows were labeled as
WH-1000 values) and dropped all non-table text."""
from html.parser import HTMLParser


class _PageParser(HTMLParser):
    BLOCKS = {"h1", "h2", "h3", "h4", "p", "title"}

    def __init__(self):
        super().__init__()
        self.out = []          # list of ("text", str) or ("table", rows)
        self._block = None
        self._buf = ""
        self._rows = None
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._rows = []
        elif tag == "tr" and self._rows is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = ""
        elif tag in self.BLOCKS and self._rows is None:
            self._block, self._buf = tag, ""

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._row.append(" ".join(self._cell.split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self._rows.append(self._row)
            self._row = None
        elif tag == "table" and self._rows is not None:
            self.out.append(("table", self._rows))
            self._rows = None
        elif tag == self._block:
            text = " ".join(self._buf.split())
            if text and tag != "title":
                prefix = "#" * int(tag[1]) + " " if tag[0] == "h" else ""
                self.out.append(("text", prefix + text))
            self._block = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell += data
        elif self._block is not None:
            self._buf += data


def html_to_text(html_content):
    """Return the page as plain text with tables as labeled rows."""
    p = _PageParser()
    p.feed(html_content)
    parts = []
    for kind, value in p.out:
        if kind == "text":
            parts.append(value)
        else:
            headers, body = value[0], value[1:]
            rows = [" | ".join(f"{headers[i]}: {row[i]}"
                               for i in range(min(len(headers), len(row))))
                    for row in body]
            parts.append("\n".join(rows))
    return "\n\n".join(parts) + "\n"
