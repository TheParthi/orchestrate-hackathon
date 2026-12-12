"""Output validator: JSON/JSONL syntax, missing and duplicate records by key."""

from __future__ import annotations

import json
from pathlib import Path


def load_records(path: Path) -> tuple[list, list[str]]:
    errors: list[str] = []
    text = Path(path).read_text(encoding="utf-8")
    if Path(path).suffix.lower() in (".jsonl", ".ndjson"):
        recs = []
        for i, line in enumerate(text.splitlines(), 1):
            if line.strip():
                try:
                    recs.append(json.loads(line))
                except json.JSONDecodeError as e:
                    errors.append(f"line {i}: invalid JSON ({e.msg})")
        return recs, errors
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        return [], [f"line {e.lineno}: invalid JSON ({e.msg})"]
    return (data if isinstance(data, list) else [data]), errors


def validate(
    path: Path, key: str | None = None, expected_ids: list | None = None, required_fields: list[str] | None = None
) -> dict:
    recs, errors = load_records(path)
    report = {
        "file": str(path),
        "records": len(recs),
        "errors": errors,
        "duplicates": [],
        "missing": [],
        "missing_fields": [],
    }
    if key:
        seen, dups = set(), []
        for r in recs:
            k = r.get(key) if isinstance(r, dict) else None
            if k is None:
                errors.append(f"record without key '{key}'")
            elif k in seen:
                dups.append(k)
            seen.add(k)
        report["duplicates"] = dups
        if expected_ids is not None:
            report["missing"] = [i for i in expected_ids if i not in seen]
    for f in required_fields or []:
        n = sum(1 for r in recs if not isinstance(r, dict) or f not in r)
        if n:
            report["missing_fields"].append({"field": f, "records_missing": n})
    report["ok"] = not (errors or report["duplicates"] or report["missing"] or report["missing_fields"])
    return report


def format_report(r: dict) -> str:
    lines = [f"{'PASS' if r['ok'] else 'FAIL'}: {r['file']} ({r['records']} records)"]
    for label in ("errors", "duplicates", "missing", "missing_fields"):
        if r[label]:
            lines.append(f"  {label}: {r[label][:10]}{' ...' if len(r[label]) > 10 else ''}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Validate JSON/JSONL output")
    ap.add_argument("file")
    ap.add_argument("--key")
    ap.add_argument("--expected", help="file (json/jsonl/txt, one id per line) listing expected ids")
    ap.add_argument("--require", nargs="*", default=[])
    a = ap.parse_args(argv)
    expected = None
    if a.expected:
        expected = [ln.strip() for ln in Path(a.expected).read_text(encoding="utf-8").splitlines() if ln.strip()]
    r = validate(Path(a.file), a.key, expected, a.require)
    print(format_report(r))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
