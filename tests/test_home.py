"""CUEVAL_HOME: where eval data lives, and what `cueval paths` reports."""
import json

from harness import cli
from harness.home import ENV, describe, ensure_dir, home


def test_default_home_is_dot_cueval(monkeypatch):
    monkeypatch.delenv(ENV, raising=False)
    assert home().root.name == ".cueval"


def test_env_overrides_home_and_every_subdir_follows(monkeypatch, tmp_path):
    monkeypatch.setenv(ENV, str(tmp_path))
    h = home()
    assert h.root == tmp_path
    assert h.ledger == tmp_path / "ledger" and h.auth == tmp_path / "auth"
    assert h.custodian == tmp_path / "custodian" / "frontier-v1"
    assert h.legacy == tmp_path / "data" / "legacy"


def test_ensure_dir_forces_private_mode(tmp_path):
    d = ensure_dir(tmp_path / "auth", private=True)
    assert d.stat().st_mode & 0o777 == 0o700


def test_describe_flags_a_private_dir_others_can_read(monkeypatch, tmp_path):
    monkeypatch.setenv(ENV, str(tmp_path))
    (tmp_path / "auth").mkdir(mode=0o755)
    (tmp_path / "auth").chmod(0o755)
    states = {name: state for name, _, state in describe(home())}
    assert states["auth"].startswith("WARNING")
    assert states["ledger"].startswith("missing")
    assert states["custodian"] == "missing (the custodian creates it)"


def test_describe_reads_the_legacy_manifest(monkeypatch, tmp_path):
    monkeypatch.setenv(ENV, str(tmp_path))
    (tmp_path / "data" / "legacy").mkdir(parents=True)
    (tmp_path / "data" / "legacy" / "MANIFEST.json").write_text(json.dumps({"files": {"a": "1", "b": "2"}, "sha256": "ab" * 32}))
    states = {name: state for name, _, state in describe(home())}
    assert states["legacy"] == f"ok, 2 files, manifest sha256 {'ab' * 8}"


def test_paths_command_prints_without_creating_anything(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv(ENV, str(tmp_path / "home"))
    assert cli.main(["paths"]) == 0
    out = capsys.readouterr().out
    assert str(tmp_path / "home") in out and "ledger" in out
    assert not (tmp_path / "home").exists()
