"""Load fixture copies so each test can change its own input."""

import json
from pathlib import Path


VECTORS = Path(__file__).parent / "vectors"


def load_json(name):
    return json.loads((VECTORS / name).read_text(encoding="utf-8"))


def source_lines():
    return (VECTORS / "run-pair.jsonl").read_text(encoding="utf-8").splitlines()


def change_fields(lines, line_number, **fields):
    record = json.loads(lines[line_number - 1])
    record.update(fields)
    lines[line_number - 1] = json.dumps(record, ensure_ascii=False)
