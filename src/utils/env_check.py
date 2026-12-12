"""Environment checker: Python, dependencies, env vars, writable directories."""

from __future__ import annotations

import importlib
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEPS = ["pytest", "pytest_cov", "pydantic", "dotenv", "httpx", "ruff"]
DIRS = ["outputs", "logs", "transcripts", "submission", "challenge/input"]


def check(
    required_env: list[str] | None = None, root: Path = ROOT, dirs: list[str] | None = None
) -> list[tuple[str, bool, str]]:
    res: list[tuple[str, bool, str]] = []
    res.append(("python>=3.10", sys.version_info >= (3, 10), sys.version.split()[0]))
    res.append(("virtualenv active", sys.prefix != sys.base_prefix, sys.prefix))
    for m in DEPS:
        try:
            mod = importlib.import_module(m)
            res.append((f"import {m}", True, getattr(mod, "__version__", "ok")))
        except Exception as e:  # noqa: BLE001
            res.append((f"import {m}", False, str(e)))
    for v in required_env or []:
        res.append((f"env {v}", bool(os.environ.get(v)), "set" if os.environ.get(v) else "missing"))
    for d in DIRS if dirs is None else dirs:
        p = Path(root) / d
        try:
            with tempfile.NamedTemporaryFile(dir=p, delete=True):
                pass
            res.append((f"writable {d}", True, ""))
        except Exception as e:  # noqa: BLE001
            res.append((f"writable {d}", False, str(e)))
    return res


def main(argv: list[str] | None = None) -> int:
    required = [a for a in (argv if argv is not None else sys.argv[1:])]
    results = check(required)
    for name, ok, info in results:
        print(f"[{'OK' if ok else 'FAIL'}] {name} {info}")
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
