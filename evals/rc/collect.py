#!/usr/bin/env python3
"""Collect local Codex exec JSONL evidence and produce anonymous grading files."""

import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path
from urllib.parse import quote


FILES = ("meta.json", "events.jsonl", "stderr.log")
ERROR_PATTERNS = (
    ("region_blocked", r"unsupported_country|unsupported.region|country.*not supported"),
    ("auth", r"\b401\b|unauthori[sz]ed|invalid.api.key|authentication failed"),
    ("rate_or_quota", r"\b429\b|rate.limit|quota|usage limit"),
    ("forbidden", r"\b403\b|forbidden|access denied"),
    ("upstream_http", r"\b(?:500|502|503|504)\b|bad gateway|internal server error"),
    ("timeout", r"timed? ?out|deadline exceeded"),
    ("network", r"network|connect(?:ion|ivity)|dns|tls|broken pipe|stream disconnected"),
)


def redactor(cwd, inventory=None):
    stage_aliases = set()
    if isinstance(cwd, str) and cwd.startswith("/") and len(cwd) > 1:
        stage = cwd.rstrip("/")
        spellings = [stage]
        if stage.startswith(("/private/tmp/", "/private/var/")):
            spellings.append(stage[len("/private"):])
        elif stage.startswith(("/tmp/", "/var/")):
            spellings.append("/private" + stage)
        for path in spellings:
            stage_aliases.update((path, path.replace(" ", "%20"), quote(path), quote(path, safe="")))
    # Replace the longer /private spelling before its /tmp or /var suffix.
    ordered = sorted(stage_aliases, key=len, reverse=True)
    sources = sorted(inventory or (), key=len, reverse=True)

    def redact_temp(match):
        path = match.group()
        for source in sources:
            for spelling in (source, quote(source)):
                marker = "/" + spelling
                start = path.rfind(marker)
                if start >= 0:
                    end = start + len(marker)
                    if end == len(path) or path[end] in ":#":
                        return "[TEMP]" + path[start:]
        return "[TEMP]"

    def clean(value):
        for path in ordered:
            value = value.replace("file://" + path, "[STAGE]").replace(path, "[STAGE]")
        value = re.sub(r"\[STAGE\]%2[fF]", "[STAGE]/", value)
        value = value.replace(str(Path.home()), "[HOME]")
        value = re.sub(r"/(?:Users|home)/[^/\s'\"<>]+", "[HOME]", value)
        value = re.sub(r"/(?:private/)?(?:var/(?:folders|tmp)|tmp)/[^\s'\"<>\x60)\]]+", redact_temp, value)
        value = re.sub(r"-----BEGIN [^-]*PRIVATE KEY-----.*?(?:-----END [^-]*PRIVATE KEY-----|\Z)",
                       "[PRIVATE KEY]", value, flags=re.S)
        value = re.sub(r"(?is)(?:<!doctype\s+html\b|<html\b).*?(?:</html\s*>|\Z)", "[HTML]", value)
        value = re.sub(r"(?i)(https?://)[^/\s@]+:[^/\s@]+@", r"\1[REDACTED]@", value)
        value = re.sub(r"(?i)\b(?:bearer|basic)\s+[A-Za-z0-9+./=_-]+", "[AUTH]", value)
        value = re.sub(r"(?i)(?:\b[\w.-]*(?:api[_-]?key|access[_-]?key|password|credential|secret|(?:access|refresh|auth)[_-]?token)"
                       r"|\b(?:account|session|thread|user)[_-]?(?:id|name)|--token)\b['\"]?\s*(?:[:=]|\s)\s*"
                       r"(?:\"[^\"\n]*\"|'[^'\n]*'|[^,;\s&}\]]+)", "[REDACTED]", value)
        value = re.sub(r"(?i)\b(?:session|account|token)['\"]?\s*[:=]\s*(?:\"[^\"\n]*\"|'[^'\n]*'|[^,;\s&}\]]+)",
                       "[REDACTED]", value)
        value = re.sub(r"\b(?:sk-[\w-]{8,}|gh[pousr]_[\w-]{12,}|github_pat_[\w-]+|"
                       r"xox[abprs]-[\w-]+|AKIA[A-Z0-9]{16})\b", "[SECRET]", value)
        value = re.sub(r"(?i)\b[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\b", "[ID]", value)
        value = re.sub(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", "[EMAIL]", value)
        return value

    return clean


def safe_tree(value, clean):
    if isinstance(value, str):
        return clean(value)
    if isinstance(value, list):
        return [safe_tree(item, clean) for item in value]
    if isinstance(value, dict):
        return {clean(key): "[REDACTED]" if re.fullmatch(
            r"(?i)(?:.*(?:api[_-]?key|password|secret|access[_-]?token)|session[_-]?id|account[_-]?id)", key
        ) else safe_tree(item, clean) for key, item in value.items()}
    return value


def raw_file(folder, name):
    path = folder / name
    if path.is_symlink() or not path.is_file():
        return b"", {"state": "unavailable", "bytes": None, "sha256": None}
    try:
        data = path.read_bytes()
    except OSError:
        return b"", {"state": "unreadable", "bytes": None, "sha256": None}
    return data, {"state": "present", "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def collect_one(folder):
    raw, files = {}, {}
    for name in FILES:
        raw[name], files[name] = raw_file(folder, name)
    issues = [name + ":unavailable" for name, info in files.items() if info["state"] != "present"]
    try:
        meta = json.loads(raw["meta.json"])
        if not isinstance(meta, dict):
            raise ValueError()
    except (ValueError, UnicodeError):
        meta = {}
        issues.append("invalid_meta")
    required = ("id", "arm", "rep", "prompt", "inventory", "cwd", "model", "effort",
                "started_utc", "seconds", "exit_code")
    missing = [key for key in required if key not in meta]
    if missing:
        issues.append("missing_meta:" + ",".join(missing))
    inventory = meta.get("inventory")
    if not isinstance(inventory, dict) or any(
        not path or Path(path).is_absolute() or ".." in Path(path).parts
        or not isinstance(digest, str) or not re.fullmatch("[0-9a-fA-F]{64}", digest)
        for path, digest in inventory.items()
    ):
        issues.append("invalid_inventory")
        inventory = None
    clean = redactor(meta.get("cwd"), inventory)
    commands = {}
    completed_item_types = set()
    messages, usage, parse_errors, errors = [], [], [], []
    final_seen = False
    terminal = None
    turn = 0
    for line_no, line in enumerate(raw["events.jsonl"].splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
            if not isinstance(event, dict) or not isinstance(event.get("type"), str):
                raise ValueError()
        except (ValueError, UnicodeError):
            parse_errors.append(line_no)
            continue
        kind = event["type"]
        if kind == "turn.started":
            turn += 1
            terminal, final_seen, messages = None, False, []
        if kind in ("turn.completed", "turn.failed"):
            terminal = kind
        if "usage" in event:
            usage.append({"event": kind, "line": line_no, "usage": safe_tree(event["usage"], clean)})
        if kind in ("error", "turn.failed"):
            errors.append(str(event.get("error", event.get("message", ""))))
        item = event.get("item")
        if not isinstance(item, dict):
            continue
        item_type = item.get("type")
        if kind == "item.completed" and isinstance(item_type, str):
            completed_item_types.add(clean(item_type))
            if item_type == "error":
                errors.append(str(item.get("message", "")))
        if kind == "item.completed" and item_type == "agent_message":
            phase = item.get("phase")
            if phase != "commentary" and isinstance(item.get("text"), str) and item["text"].strip():
                messages.append((phase, item["text"]))
                final_seen = True
            continue
        if item_type not in ("command_execution", "mcp_tool_call"):
            continue
        final_seen = False
        key = (turn, str(item.get("id", line_no)))
        args = item.get("arguments")
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                args = None
        command = item.get("command")
        if command is None and isinstance(args, dict):
            command = args.get("cmd", args.get("command", args.get("code")))
        previous = commands.get(key, {})
        commands[key] = {
            "type": item_type, "command": safe_tree(command, clean) if command is not None else previous.get("command"),
            "server": safe_tree(item.get("server", previous.get("server")), clean),
            "tool": safe_tree(item.get("tool", previous.get("tool")), clean),
            "exit_code": item.get("exit_code", previous.get("exit_code")),
            "status": safe_tree(item.get("status"), clean), "last_event": kind, "line": line_no,
        }
    if parse_errors:
        issues.append("invalid_event_lines")
    if terminal is None:
        issues.append("no_terminal_event")
    if any(cmd["last_event"] != "item.completed" for cmd in commands.values()):
        issues.append("unfinished_tool_event")
    explicit = [message for phase, message in messages if phase == "final_answer"]
    final = explicit[-1] if explicit else messages[-1][1] if messages and final_seen and terminal == "turn.completed" else None
    exit_code = meta.get("exit_code")
    if isinstance(exit_code, bool) or not isinstance(exit_code, int):
        exit_code = None
    if terminal == "turn.failed" or (exit_code is not None and exit_code != 0):
        status = "failed"
    elif exit_code == 0 and terminal == "turn.completed" and final:
        status = "completed"
    else:
        status = "incomplete"
    if terminal == "turn.completed" and not final:
        issues.append("no_final_reply")
    error_codes = []
    if status != "completed":
        error_text = "\n".join(errors) + "\n" + raw["stderr.log"].decode("utf-8", errors="replace")
        error_codes = [code for code, pattern in ERROR_PATTERNS if re.search(pattern, error_text, re.I)]
        if exit_code == 124 and "timeout" not in error_codes:
            error_codes.append("timeout")
        if not error_codes:
            error_codes = ["unclassified_failure" if status == "failed" else "incomplete_capture"]
    data = {key: safe_tree(meta.get(key), clean) for key in required if key not in ("cwd", "inventory", "exit_code")}
    data.update({
        "attempt": clean(folder.name), "status": status, "error_categories": error_codes,
        "exit_code": exit_code, "inventory": safe_tree(inventory, clean),
        "files": files, "integrity": {"state": "incomplete" if issues else "captured", "issues": issues,
                                     "invalid_event_lines": parse_errors},
        "terminal_event": terminal, "commands": list(commands.values()), "usage_events": usage,
        "completed_item_types": sorted(completed_item_types),
        "transient_error_count": len(errors) if status == "completed" else None,
        "final_reply": clean(final) if final is not None else None, "blind_id": None,
    })
    return data


def write_atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as temp:
        temp.write(content)
        temp_path = Path(temp.name)
    temp_path.replace(path)


def inside(path, parent):
    return path == parent or parent in path.parents


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        "Example: python3 evals/rc/collect.py work/rc/runs --output work/rc/evidence.json "
        "--blind work/rc/blind. Share ONLY blind/*.md with graders. Output includes the arm-to-ID mapping. "
        "No grading or model calls. Raw hashes fingerprint captured bytes, not their authenticity. "
        "An inventory is recorded as reported by the runner."))
    parser.add_argument("runs", type=Path, help="Directory of per-attempt meta.json, events.jsonl and stderr.log")
    parser.add_argument("--output", type=Path, required=True, help="Private JSON evidence destination, outside runs and blind")
    parser.add_argument("--blind", type=Path, required=True, help="Separate directory for anonymous completed numeric-case replies")
    args = parser.parse_args()
    runs, output, blind = (path.resolve() for path in (args.runs, args.output, args.blind))
    if not runs.is_dir() or inside(output, runs) or inside(blind, runs) or inside(output, blind) or inside(blind, output):
        parser.error("Supply an existing runs directory and separate evidence and blind destinations outside it.")
    attempts = [collect_one(folder) for folder in sorted(runs.iterdir()) if folder.is_dir() and not folder.is_symlink()]
    answers = {}
    for data in attempts:
        if data["status"] != "completed" or not str(data["id"]).isdigit():
            continue
        seed = data["attempt"] + "\0" + data["files"]["events.jsonl"]["sha256"]
        blind_id = hashlib.sha256(seed.encode()).hexdigest()[:16]
        if blind_id in answers:
            parser.error("Anonymous ID collision.")
        data["blind_id"] = blind_id
        answers[blind_id + ".md"] = "# " + blind_id + "\n\n" + data["final_reply"].rstrip() + "\n"
    blind.mkdir(parents=True, exist_ok=True)
    if any(path.name not in answers or path.is_symlink() or not path.is_file() for path in blind.iterdir()):
        parser.error("Blind directory contains other files. Supply a fresh directory.")
    for filename in sorted(answers):
        write_atomic(blind / filename, answers[filename])
    write_atomic(output, json.dumps({"schema_version": "1", "attempts": attempts}, ensure_ascii=False, indent=2) + "\n")
    print(f"Captured {len(attempts)} attempts and {len(answers)} anonymous replies.")


if __name__ == "__main__":
    main()
