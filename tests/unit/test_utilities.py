import json
import zipfile
from pathlib import Path

import pytest

from src.utils import env_check, inspect_input, logging_utils, packaging
from src.validators import output_validator as ov

FIX = Path(__file__).resolve().parents[1] / "fixtures"


def test_sample():
    assert 1 + 1 == 2


def test_env_check_core_ok():
    names = {n: ok for n, ok, _ in env_check.check()}
    assert names["python>=3.10"] and names["import pydantic"] and names["writable logs"]


def test_inspect_formats():
    assert inspect_input.inspect_file(FIX / "sample.json")["records"] == 2
    assert inspect_input.inspect_file(FIX / "sample.txt")["type"] == "text"
    c = inspect_input.inspect_file(FIX / "sample.csv")
    assert c["records"] == 3 and len(c["malformed"]) == 1
    j = inspect_input.inspect_file(FIX / "bad_output.jsonl")
    assert j["type"] == "jsonl" and j["records"] == 3 and len(j["malformed"]) == 1


def test_inspect_does_not_modify():
    before = (FIX / "sample.csv").read_bytes()
    inspect_input.inspect_file(FIX / "sample.csv")
    assert (FIX / "sample.csv").read_bytes() == before


def test_validator_good_and_bad():
    assert ov.validate(FIX / "good_output.jsonl", key="id", expected_ids=["a", "b"])["ok"]
    r = ov.validate(FIX / "bad_output.jsonl", key="id", expected_ids=["a", "b", "c"])
    assert not r["ok"] and r["duplicates"] == ["b"] and r["missing"] == ["c"] and r["errors"]


def test_packaging_excludes_secrets_and_refuses_overwrite(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.py").write_text("x=1")
    (tmp_path / "src" / "__pycache__").mkdir()
    (tmp_path / "src" / "__pycache__" / "a.pyc").write_text("c")
    (tmp_path / "outputs").mkdir()
    (tmp_path / "outputs" / "out.jsonl").write_text("{}")
    (tmp_path / ".env").write_text("LLM_API_KEY=real")
    (tmp_path / ".env.example").write_text("LLM_API_KEY=")
    (tmp_path / "README.md").write_text("r")
    out = tmp_path / "submission" / "s.zip"
    packaging.package(tmp_path, out)
    names = set(zipfile.ZipFile(out).namelist())
    assert names == {"src/a.py", "outputs/out.jsonl", ".env.example", "README.md"}
    with pytest.raises(FileExistsError):
        packaging.package(tmp_path, out)
    packaging.package(tmp_path, out, force=True)


def test_logging_redacts(tmp_path, monkeypatch):
    monkeypatch.setenv("MY_API_KEY", "supersecretvalue123")
    p = logging_utils.log_event("t", log_dir=tmp_path, msg="key=supersecretvalue123 sk-abcdefghijklmnopqrstuv")
    text = p.read_text()
    assert "supersecretvalue123" not in text and "sk-abcdef" not in text
    assert json.loads(text.splitlines()[0])["event"] == "t"


def test_inspect_json_with_bom(tmp_path):
    p = tmp_path / "bom.json"
    p.write_bytes(b'\xef\xbb\xbf[{"id": 1}]')
    info = inspect_input.inspect_file(p)
    assert info["records"] == 1 and not info["malformed"]
