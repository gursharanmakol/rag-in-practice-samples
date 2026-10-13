"""Evidence labels and status. Evaluation only, after retrieval."""
import json
from pathlib import Path

_RULES_PATH = Path(__file__).resolve().parent / "evidence_rules.json"


def load_rules(path=None):
    rules_path = Path(path) if path is not None else _RULES_PATH
    with open(rules_path, encoding="utf-8") as handle:
        return json.load(handle)


def default_rules_path():
    return _RULES_PATH


def label_text(text, accepted_sets):
    """all if one whole set is present, some if any string is, else none."""
    for group in accepted_sets:
        if group and all(piece in text for piece in group):
            return "all"
    if any(piece in text for group in accepted_sets for piece in group):
        return "some"
    return "none"


def _home_records(records, home_file):
    return [record for record in records if record["file"] == home_file]


def evidence_for_question(records, texts, question, text_of):
    accepted_sets = question["accepted_sets"]
    home_file = question["home_file"]
    labeled = []
    for record in records:
        label = label_text(text_of(texts, record), accepted_sets)
        labeled.append((record, label))

    home = [(record, label) for record, label in labeled if record["file"] == home_file]
    home_all = [record["id"] for record, label in home if label == "all"]
    home_some = [record["id"] for record, label in home if label == "some"]
    if home_all:
        home_status = "complete"
        home_chunk_ids = home_all
    elif home_some:
        home_status = "split"
        home_chunk_ids = home_some
    else:
        home_status = "missing"
        home_chunk_ids = []

    first_set = accepted_sets[0] if accepted_sets else []
    home_texts = [text_of(texts, record) for record in _home_records(records, home_file)]
    cut_strings = [
        piece for piece in first_set
        if not any(piece in home_text for home_text in home_texts)
    ]
    all_chunk_ids = [record["id"] for record, label in labeled if label == "all"]
    return {
        "home_status": home_status,
        "home_chunk_ids": home_chunk_ids,
        "cut_strings": cut_strings,
        "all_chunk_ids": all_chunk_ids,
    }


def evidence_report(records, texts, rules, text_of):
    report = {}
    for question in rules["questions"]:
        report[question["id"]] = evidence_for_question(records, texts, question, text_of)
    return report


def evidence_spans(rules, texts, source_keys):
    """Where each accepted string occurs. set and string are indexes."""
    by_question = []
    for question in rules["questions"]:
        found = {}
        for set_index, group in enumerate(question["accepted_sets"]):
            for string_index, needle in enumerate(group):
                for key in source_keys:
                    source = texts[key]
                    start = 0
                    while True:
                        at = source.find(needle, start)
                        if at < 0:
                            break
                        found.setdefault(key, []).append({
                            "start": at,
                            "end": at + len(needle),
                            "set": set_index,
                            "string": string_index,
                        })
                        start = at + 1
        for key in found:
            found[key].sort(key=lambda item: (item["start"], item["set"], item["string"]))
        by_question.append(found)
    return by_question
