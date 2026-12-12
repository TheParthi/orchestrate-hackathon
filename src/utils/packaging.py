"""Submission packaging: zip sources/docs/outputs; exclude venvs, caches, secrets; never overwrite silently."""

from __future__ import annotations

import fnmatch
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXCLUDE_DIRS = {
    ".venv",
    "venv",
    "__pycache__",
    ".git",
    ".pytest_cache",
    ".ruff_cache",
    "htmlcov",
    "node_modules",
    "submission",
    "logs",
}
EXCLUDE_FILES = [".env", ".env.*", "*.pyc", ".coverage", "*.zip", "*.key", "*.pem", "*secret*", "*credential*"]
KEEP = [".env.example"]
INCLUDE_TOP = [
    "src",
    "tests",
    "outputs",
    "scripts",
    "transcripts",
    "challenge/problem_statement",
    "README.md",
    "CLAUDE.md",
    "requirements.txt",
    "pyproject.toml",
    ".env.example",
]


def _excluded(rel: Path) -> bool:
    if any(part in EXCLUDE_DIRS for part in rel.parts[:-1]):
        return True
    if rel.name in KEEP:
        return False
    return any(fnmatch.fnmatch(rel.name.lower(), pat) for pat in EXCLUDE_FILES)


def collect(root: Path, include: list[str] | None = None) -> list[Path]:
    root = Path(root)
    files: list[Path] = []
    for item in include or INCLUDE_TOP:
        p = root / item
        cands = [p] if p.is_file() else (sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [])
        for f in cands:
            rel = f.relative_to(root)
            if not _excluded(rel) and f.name != ".gitkeep":
                files.append(rel)
    return sorted(set(files))


def package(root: Path = ROOT, out: Path | None = None, force: bool = False, include: list[str] | None = None) -> Path:
    root = Path(root)
    out = Path(out) if out else root / "submission" / "submission.zip"
    if out.exists() and not force:
        raise FileExistsError(f"{out} exists; pass force=True / --force to overwrite")
    out.parent.mkdir(parents=True, exist_ok=True)
    files = collect(root, include)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in files:
            z.write(root / rel, rel.as_posix())
    return out


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    try:
        out = package(out=Path(a.out) if a.out else None, force=a.force)
    except FileExistsError as e:
        print(f"REFUSED: {e}")
        return 1
    with zipfile.ZipFile(out) as z:
        print(f"wrote {out} ({len(z.namelist())} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
