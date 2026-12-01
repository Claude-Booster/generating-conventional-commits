#!/usr/bin/env python3
"""Deterministic helper for generating-conventional-commits.

Usage (fixed arguments, read-only, stdlib only, no network):
    python cc_check.py message <path|->   validate a drafted commit message
    python cc_check.py diff <path|->      summarize a staged diff (never echoes secrets)

Exit codes: 0 = clean, 1 = findings, 2 = guard failure (fail closed).
All rules live in ../data/patterns.json.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(HERE, "..", "data", "patterns.json")


def guard(msg):
    print(json.dumps({"ok": False, "guard_error": msg}))
    sys.exit(2)


def load_data():
    try:
        with open(DATA_PATH, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        guard("rules file data/patterns.json missing or invalid")


def read_input(arg, limit):
    try:
        if arg == "-":
            raw = sys.stdin.buffer.read(limit + 1)
        else:
            with open(arg, "rb") as fh:
                raw = fh.read(limit + 1)
    except OSError:
        guard("input path unreadable or missing")
    if len(raw) > limit:
        guard("input exceeds size limit; split the change by path and retry")
    if b"\x00" in raw:
        guard("binary input rejected")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        guard("input is not valid UTF-8")


def scan_secrets(text, data):
    hits = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for pat in data["secret_patterns"]:
            if re.search(pat["regex"], line):
                hits.append({"id": pat["id"], "line": lineno})
    return hits


def check_message(text, data):
    errors, warnings = [], []
    lim = data["limits"]
    text = text.replace("\r\n", "\n").rstrip("\n")
    parsed = {}
    if not text.strip():
        return {"ok": False, "errors": [{"id": "empty", "msg": "message is empty"}],
                "warnings": [], "parsed": parsed}
    lines = text.split("\n")
    header = lines[0]
    m = re.match(data["header_regex"], header)
    if not m:
        errors.append({"id": "header-format",
                       "msg": "header must be type(scope)!: subject"})
    else:
        ctype, scope = m.group("type"), m.group("scope")
        bang, subject = m.group("bang"), m.group("subject")
        parsed.update({"type": ctype, "scope": scope,
                       "breaking_bang": bool(bang), "subject": subject})
        if ctype not in data["types"]:
            errors.append({"id": "type-unknown",
                           "msg": "type '%s' is not allowed" % ctype})
        if subject.endswith("."):
            errors.append({"id": "subject-period",
                           "msg": "subject must not end with a period"})
        if subject[0].isupper():
            errors.append({"id": "subject-case",
                           "msg": "subject must start lowercase"})
        first = subject.split(" ")[0].lower()
        for suf in data["past_tense_suffixes"] + data["gerund_suffixes"]:
            if first.endswith(suf) and len(first) > len(suf) + 2:
                warnings.append({"id": "subject-mood",
                                 "msg": "subject should be imperative ('%s' looks non-imperative)" % first})
                break
    if len(header) > lim["max_header_length"]:
        errors.append({"id": "header-length",
                       "msg": "header is %d chars, max %d" % (len(header), lim["max_header_length"])})
    if len(lines) > 1 and lines[1].strip() != "":
        errors.append({"id": "blank-line",
                       "msg": "blank line required after header"})
    for i, line in enumerate(lines[1:], 2):
        if len(line) > lim["max_body_line_length"] and "://" not in line:
            warnings.append({"id": "body-length",
                             "msg": "line %d exceeds %d chars" % (i, lim["max_body_line_length"])})
    footers, breaking_footer = [], False
    paragraphs = text.split("\n\n")
    if len(paragraphs) > 1:
        for line in paragraphs[-1].split("\n"):
            fm = re.match(data["footer_regex"], line)
            if fm:
                footers.append({"token": fm.group("token"), "value": fm.group("value")})
                if fm.group("token").startswith("BREAKING"):
                    breaking_footer = True
    for line in lines[1:]:
        if re.match(r"^BREAKING[ -]CHANGE:?\s*$", line):
            errors.append({"id": "breaking-empty",
                           "msg": "BREAKING CHANGE footer needs a description"})
    parsed["footers"] = footers
    parsed["breaking"] = bool(parsed.get("breaking_bang")) or breaking_footer
    for hit in scan_secrets(text, data):
        errors.append({"id": "secret-in-message",
                       "msg": "possible secret (%s) on line %d" % (hit["id"], hit["line"])})
        if "subject" in parsed:
            parsed["subject"] = "[redacted]"
    return {"ok": not errors, "errors": errors, "warnings": warnings, "parsed": parsed}


def classify(path, data):
    for hint in data["path_type_hints"]:
        if re.search(hint["regex"], path):
            return hint["type"]
    return "source"


def summarize_diff(text, data):
    files, cur = [], None
    secrets, breaking = [], []
    new_line = 0
    for raw in text.replace("\r\n", "\n").split("\n"):
        if raw.startswith("diff --git "):
            mm = re.match(r"^diff --git a/(.+) b/(.+)$", raw)
            path = mm.group(2) if mm else raw[11:]
            cur = {"path": path, "added": 0, "removed": 0,
                   "binary": False, "class": classify(path, data)}
            files.append(cur)
            continue
        if cur is None:
            continue
        if raw.startswith("Binary files") or raw.startswith("GIT binary patch"):
            cur["binary"] = True
        elif raw.startswith("@@"):
            hm = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)", raw)
            new_line = int(hm.group(1)) if hm else 0
        elif raw.startswith("+++") or raw.startswith("---"):
            continue
        elif raw.startswith("+"):
            cur["added"] += 1
            for pat in data["secret_patterns"]:
                if re.search(pat["regex"], raw[1:]):
                    secrets.append({"id": pat["id"], "file": cur["path"], "line": new_line})
            new_line += 1
        elif raw.startswith("-"):
            cur["removed"] += 1
            if cur["class"] == "source":
                for hint in data["breaking_hints"]:
                    if re.search(hint["regex"], raw[1:]):
                        breaking.append({"id": hint["id"], "file": cur["path"]})
        elif raw.startswith(" "):
            new_line += 1
    classes = sorted({f["class"] for f in files})
    suggested = None
    if files and len(classes) == 1 and classes[0] != "source":
        suggested = classes[0]
    strip = set(data.get("scope_strip_dirs", []))
    source_files = [f for f in files if f["class"] == "source"] or files
    tops = set()
    for f in source_files:
        parts = f["path"].split("/")[:-1]
        while parts and parts[0] in strip:
            parts = parts[1:]
        tops.add(parts[0] if parts else None)
    scope = next(iter(tops)) if len(tops) == 1 and None not in tops else None
    return {
        "ok": not secrets and bool(files),
        "file_count": len(files),
        "files": files,
        "classes": classes,
        "suggested_type": suggested,
        "scope_candidate": scope,
        "mixed_concerns": len(set(classes) - {"test", "docs"}) > 1,
        "secret_findings": secrets,
        "breaking_candidates": breaking,
    }


def main(argv):
    if len(argv) != 3 or argv[1] not in ("message", "diff"):
        guard("usage: cc_check.py message|diff <path|->")
    data = load_data()
    text = read_input(argv[2], data["limits"]["max_input_bytes"])
    if argv[1] == "message":
        result = check_message(text, data)
    else:
        if not text.strip():
            guard("empty diff: nothing is staged")
        result = summarize_diff(text, data)
        if not result["files"]:
            guard("input is not a git diff")
    print(json.dumps(result, indent=2, sort_keys=True))
    sys.exit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main(sys.argv)
