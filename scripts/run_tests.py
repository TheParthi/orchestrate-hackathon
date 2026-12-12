"""Run pytest (optionally with coverage), write a report to logs/, and log the result."""

import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.utils.logging_utils import log_event, redact  # noqa: E402


def main() -> int:
    cov = "--no-cov" not in sys.argv
    extra = [a for a in sys.argv[1:] if a != "--no-cov"]
    cmd = [sys.executable, "-m", "pytest", "-ra", *(["--cov=src", "--cov-report=term-missing"] if cov else []), *extra]
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = redact(p.stdout + p.stderr)
    print(out)
    (ROOT / "logs").mkdir(exist_ok=True)
    report = ROOT / "logs" / f"test_report_{datetime.now():%Y%m%d_%H%M%S}.txt"
    report.write_text(out, encoding="utf-8")
    log_event("tests", returncode=p.returncode, report=report.name)
    return p.returncode


if __name__ == "__main__":
    raise SystemExit(main())
