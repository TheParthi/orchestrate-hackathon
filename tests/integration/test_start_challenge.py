import hashlib
import shutil
from pathlib import Path

from src.core import challenge_start as cs

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "sample_challenge"


def make_workspace(root: Path, sample: bool) -> Path:
    if sample:
        shutil.copytree(FIXTURE, root, dirs_exist_ok=True)
    for d in ["challenge/problem_statement", "challenge/input", "outputs", "logs", "submission"]:
        (root / d).mkdir(parents=True, exist_ok=True)
    return root


def hashes(folder: Path) -> dict:
    return {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob("*") if p.is_file()}


def test_empty_challenge_is_ready_and_writes_nothing(tmp_path, capsys):
    root = make_workspace(tmp_path, sample=False)
    assert cs.main(root) == 0
    out = capsys.readouterr().out
    assert "Waiting for the problem statement" in out and "Missing: problem statement" in out
    assert not list((root / "logs").iterdir()) and not hashes(root / "challenge")


def test_sample_challenge_writes_context_without_touching_originals(tmp_path, capsys):
    root = make_workspace(tmp_path, sample=True)
    (root / "outputs" / "old.jsonl").write_text("{}")
    before = hashes(root / "challenge"), hashes(root / "outputs")
    assert cs.main(root) == 0
    assert cs.main(root) == 0  # second run must not replace the first context
    assert (hashes(root / "challenge"), hashes(root / "outputs")) == before
    contexts = list((root / "logs").glob("challenge_context_*.md"))
    assert len(contexts) == 2
    text = contexts[0].read_text(encoding="utf-8")
    assert "items.csv: csv, 2 records" in text and "MALFORMED" not in text
    assert "task.md" in text and "outputs/old.jsonl" in text
    assert "Missing:" not in capsys.readouterr().out


def test_failed_environment_exits_nonzero(tmp_path):
    assert cs.main(tmp_path) == 1  # no outputs/logs/submission directories
