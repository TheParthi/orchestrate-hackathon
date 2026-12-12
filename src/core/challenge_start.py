"""Challenge-start workflow: check environment, inventory challenge files, write an execution context.

Read-only towards challenge/. The only file written is a new logs/challenge_context_*.md.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from src.utils.env_check import ROOT, check
from src.utils.inspect_input import inspect_file
from src.utils.logging_utils import log_event

SECTIONS = ["problem_statement", "input", "reference"]
WRITABLE = ["outputs", "logs", "submission"]
DATA_EXT = {".json", ".jsonl", ".ndjson", ".csv", ".tsv"}
TEXT_EXT = {".txt", ".md", ".rst", ".yaml", ".yml", ".toml", ".py", ".html", ".xml"}
MAX_PARSE_BYTES = 50 * 1024 * 1024


def _files(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.name != ".gitkeep")


def describe(path: Path, root: Path) -> str:
    rel = path.relative_to(root).as_posix()
    size = path.stat().st_size
    ext = path.suffix.lower()
    if size == 0:
        return f"{rel}: EMPTY file"
    if ext not in DATA_EXT | TEXT_EXT:
        return f"{rel}: {ext.lstrip('.') or 'no extension'} ({size} bytes, not parsed)"
    if size > MAX_PARSE_BYTES:
        return f"{rel}: {ext.lstrip('.')} ({size} bytes, too large to parse here)"
    try:
        info = inspect_file(path)
    except Exception as e:  # noqa: BLE001 - one bad file must not stop the inventory
        return f"{rel}: could not inspect ({type(e).__name__}: {e})"
    unit = "records" if ext in DATA_EXT else "lines"
    line = f"{rel}: {info['type']}, {info['records']} {unit}, {size} bytes"
    if ext in DATA_EXT and info.get("fields"):
        line += f", fields: {', '.join(map(str, info['fields'][:20]))}"
    if info["malformed"]:
        line += f", MALFORMED x{len(info['malformed'])} (first at line {info['malformed'][0]['line']})"
    return line


def inventory(root: Path) -> dict[str, list[str]]:
    return {s: [describe(p, root) for p in _files(root / "challenge" / s)] for s in SECTIONS}


def build_context(root: Path, inv: dict[str, list[str]]) -> str:
    lines = [
        "# Challenge execution context",
        "",
        "Generated inventory only. The problem statement is the source of truth for requirements.",
        "",
    ]
    for section in SECTIONS:
        lines += [f"## challenge/{section}", *([f"- {x}" for x in inv[section]] or ["- (none)"]), ""]
    existing = [p.relative_to(root).as_posix() for d in ("outputs", "submission") for p in _files(root / d)]
    lines += ["## Existing outputs and submissions (do not overwrite)", *([f"- {x}" for x in existing] or ["- (none)"])]
    lines += [
        "",
        "## Next steps",
        "1. Read CLAUDE.md, then every file in challenge/problem_statement/ in full.",
        "2. Extract requirements, output format and submission rules; list anything unclear.",
        "3. Treat challenge/ as read-only. Write results to new files under outputs/.",
        "",
    ]
    return "\n".join(lines)


def write_new(folder: Path, stem: str, text: str) -> Path:
    """Write to a file that does not exist yet; never replaces one."""
    n = 1
    while True:
        path = folder / (f"{stem}.md" if n == 1 else f"{stem}_{n}.md")
        try:
            with path.open("x", encoding="utf-8") as f:
                f.write(text)
            return path
        except FileExistsError:
            n += 1


def main(root: Path = ROOT) -> int:
    root = Path(root)
    results = check(root=root, dirs=WRITABLE)
    failed = [f"{name}: {info}" for name, ok, info in results if not ok]
    print(f"Environment: {len(results) - len(failed)}/{len(results)} checks passed")
    for f in failed:
        print(f"  FAIL {f}")

    inv = inventory(root)
    print("Challenge inventory:")
    for section in SECTIONS:
        print(f"  {section}: {len(inv[section])} file(s)")
        for item in inv[section]:
            print(f"    {item}")

    has_statement = any(p.stat().st_size for p in _files(root / "challenge" / "problem_statement"))
    missing = []
    if not has_statement:
        missing.append("problem statement (challenge/problem_statement/)")
    if not inv["input"]:
        missing.append("input data (challenge/input/) - may not be needed; check the statement")
    for m in missing:
        print(f"Missing: {m}")

    if failed:
        print("Environment NOT ready: fix the FAIL lines above.")
        return 1
    if not has_statement:
        print("Environment ready. Waiting for the problem statement.")
        return 0

    context = write_new(root / "logs", f"challenge_context_{datetime.now():%Y%m%d_%H%M%S}", build_context(root, inv))
    log_event("challenge_start", log_dir=root / "logs", context=context.name)
    rel = context.relative_to(root).as_posix()
    print(f"Execution context: {rel}")
    print(f'Next: claude "Read {rel} and follow it."')
    return 0
