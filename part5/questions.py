"""The four question ids and texts.

This module reads the id and text fields in evidence_rules.json and exposes nothing else.
"""
import json
from pathlib import Path

_RULES_PATH = Path(__file__).resolve().parent / "evidence_rules.json"


def load_questions(path=None):
    rules_path = Path(path) if path is not None else _RULES_PATH
    with open(rules_path, encoding="utf-8") as handle:
        data = json.load(handle)
    return [{"id": item["id"], "text": item["text"]} for item in data["questions"]]
