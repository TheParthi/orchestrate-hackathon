"""Input inspection: detect json/jsonl/csv/text, count records, report malformed ones. Read-only."""

from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path


def detect(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".jsonl" or ext == ".ndjson":
        return "jsonl"
    if ext == ".json":
        return "json"
    if ext in (".csv", ".tsv"):
        return "csv"
    head = path.read_text(encoding="utf-8-sig", errors="replace")[:2000].lstrip()
    if head.startswith(("{", "[")):
        return "json"
    return "text"


def inspect_file(path: Path) -> dict:
    path = Path(path)
    kind = detect(path)
    info: dict = {"file": str(path), "type": kind, "bytes": path.stat().st_size, "malformed": []}
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if kind == "json":
        try:
            data = json.loads(text)
            info["records"] = len(data) if isinstance(data, (list, dict)) else 1
            info["top_level"] = type(data).__name__
            if isinstance(data, list) and data and isinstance(data[0], dict):
                info["fields"] = sorted(data[0].keys())
            elif isinstance(data, dict):
                info["fields"] = sorted(data.keys())[:50]
        except json.JSONDecodeError as e:
            info["records"] = 0
            info["malformed"].append({"line": e.lineno, "error": e.msg})
    elif kind == "jsonl":
        n, fields = 0, set()
        for i, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
                n += 1
                if isinstance(obj, dict):
                    fields |= set(obj)
            except json.JSONDecodeError as e:
                info["malformed"].append({"line": i, "error": e.msg})
        info["records"], info["fields"] = n, sorted(fields)
    elif kind == "csv":
        delim = "\t" if path.suffix.lower() == ".tsv" else ","
        rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=delim))
        if rows:
            header = rows[0]
            info["fields"] = header
            info["records"] = len(rows) - 1
            for i, r in enumerate(rows[1:], 2):
                if len(r) != len(header):
                    info["malformed"].append({"line": i, "error": f"{len(r)} cols, expected {len(header)}"})
        else:
            info["records"] = 0
    else:
        info["records"] = len(text.splitlines())
    return info


def inspect_path(target: Path) -> list[dict]:
    target = Path(target)
    files = (
        [p for p in sorted(target.rglob("*")) if p.is_file() and p.name != ".gitkeep"] if target.is_dir() else [target]
    )
    return [inspect_file(f) for f in files]


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("usage: inspect_input.py <file-or-dir>")
        return 2
    bad = 0
    for info in inspect_path(Path(args[0])):
        print(f"{info['file']}: {info['type']}, {info['records']} records, {info['bytes']} bytes")
        if info.get("fields"):
            print(f"  fields: {info['fields']}")
        for m in info["malformed"]:
            bad += 1
            print(f"  MALFORMED line {m['line']}: {m['error']}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
