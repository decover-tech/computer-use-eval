"""Held-out custody: a synthetic canary task can be sealed and opened only by the custodian."""
import json
import os
import stat

import pytest
import yaml

from harness import cli
from harness.custodian import store as cust
from harness.home import home
from harness.models import load_task
from harness.runner import load_tasks

CANARY = "CANARY-7f3a held-out text that must never be readable outside the custodian"
PHRASE = "correct horse battery staple"


def _write_canary(src, n=2):
    src.mkdir()
    base = load_task(cust.Path(__file__).resolve().parents[1] / "tasks/catalog/L1.yaml").model_dump(mode="json")
    for i in range(n):
        tid = f"draft-{i}"
        task = {**base, "id": tid, "prompt": f"{CANARY} #{i}", "schema_version": 3, "data_class": "synthetic",
                "use_case": "legal" if i == 0 else "sales"}
        (src / f"{tid}.yaml").write_text(yaml.safe_dump(task))
        (src / f"{tid}.rubric.yaml").write_text(yaml.safe_dump({"task_id": tid, "kind": "research", "answer_key_notes": CANARY}))


@pytest.fixture
def custodian(monkeypatch):
    monkeypatch.setenv(cust.ROLE_ENV, "custodian")


@pytest.fixture
def sealed(tmp_path, custodian):
    """A store holding two sealed canary tasks; returns the identity file."""
    ident = tmp_path / "custodian.key.age"
    recipient = cust.keygen(ident, PHRASE)
    cust.init(home(), recipient)
    _write_canary(tmp_path / "authoring")
    assert cust.seal(home(), tmp_path / "authoring") == {"legal": 1, "sales": 1}
    return ident


def _all_store_bytes() -> bytes:
    return b"".join(p.read_bytes() for p in home().custodian.rglob("*") if p.is_file())


def test_the_custodian_seals_and_opens_canaries_in_memory(sealed):
    opened = cust.open_all(home(), cust.load_identity(sealed, PHRASE))
    assert sorted(t.use_case for t, _ in opened) == ["legal", "sales"]
    assert all(t.id.startswith("H-") and t.split == "held_out" and r.task_id == t.id for t, r in opened)
    assert CANARY.encode() not in _all_store_bytes()  # ciphertext only at rest
    assert stat.S_IMODE(home().custodian.stat().st_mode) == 0o700
    assert stat.S_IMODE(sealed.stat().st_mode) == 0o600 and b"AGE-SECRET-KEY" not in sealed.read_bytes()


def test_the_normal_role_can_neither_list_print_nor_run_a_held_out_task(sealed, monkeypatch, capsys, tmp_path):
    monkeypatch.delenv(cust.ROLE_ENV)
    for fn, args in ((cust.counts, (home(),)), (cust.open_all, (home(), None)), (cust.seal, (home(), tmp_path)),
                     (cust.load_identity, (sealed, PHRASE)), (cust.keygen, (tmp_path / "k2", PHRASE))):
        with pytest.raises(cust.CustodianRefused, match="CUEVAL_ROLE=custodian"):
            fn(*args)
    for action in (["counts"], ["seal", "--src", str(tmp_path)], ["verify", "--identity", str(sealed)]):
        assert cli.main(["custodian", *action]) == 2
    assert "refused" in capsys.readouterr().out
    # Ordinary loaders never see held-out tasks: the store holds only ciphertext, under opaque names.
    ids = [e["id"] for e in json.loads((home().custodian / "seal.json").read_text())["sealed"]]
    assert not set(ids) & set(load_tasks([home().custodian, home().custodian / "tasks", home().custodian / "holdout"]))
    assert not list(home().custodian.rglob("*.yaml"))  # legacy loaders glob *.yaml: nothing to find
    with pytest.raises(KeyError):  # even pointed at the store, the legacy runner cannot resolve a held-out id
        cli.main(["--custodian-dir", str(home().custodian), "run", "--task", ids[0], "--system", "mock", "--tier", "long"])


def test_a_wrong_passphrase_or_identity_is_refused(sealed, tmp_path):
    with pytest.raises(cust.CustodianRefused, match="could not be unlocked"):
        cust.load_identity(sealed, "not the passphrase")
    other = tmp_path / "other.key.age"
    cust.keygen(other, PHRASE)
    with pytest.raises(cust.CustodianRefused, match="cannot be decrypted"):
        cust.open_all(home(), cust.load_identity(other, PHRASE))


def test_a_tampered_task_fails_its_seal(sealed):
    entry = json.loads((home().custodian / "seal.json").read_text())["sealed"][0]
    hid = entry["id"]
    ident = cust.load_identity(sealed, PHRASE)
    recipient = cust._recipient(home().custodian)
    task = yaml.safe_load(cust.pyrage.decrypt((home().custodian / "tasks" / f"{hid}.yaml.age").read_bytes(), [ident]))
    task["prompt"] = "edited after sealing"
    (home().custodian / "tasks" / f"{hid}.yaml.age").write_bytes(cust.pyrage.encrypt(yaml.safe_dump(task).encode(), [recipient]))
    with pytest.raises(cust.CustodianRefused, match="does not match its seal"):
        cust.open_all(home(), ident)


def test_the_access_log_detects_a_removed_line(sealed):
    store = home().custodian
    cust.open_all(home(), cust.load_identity(sealed, PHRASE))
    intact, n, head = cust.verify_log(store)
    assert intact and n == 3  # init, seal, open
    lines = (store / "access.log").read_text().splitlines()
    (store / "access.log").write_text("\n".join(lines[:1] + lines[2:]) + "\n")
    assert cust.verify_log(store)[:2] == (False, 1)
    # A cut tail still chains: only the head hash noted earlier shows it.
    (store / "access.log").write_text("\n".join(lines[:2]) + "\n")
    intact, n, cut_head = cust.verify_log(store)
    assert intact and n == 2 and cut_head != head


def test_an_unsafe_store_mode_is_refused(sealed):
    os.chmod(home().custodian, 0o755)
    with pytest.raises(cust.CustodianRefused, match="mode 700"):
        cust.counts(home())


def test_only_public_or_synthetic_tasks_can_be_sealed(tmp_path, custodian):
    cust.init(home(), cust.keygen(tmp_path / "k.age", PHRASE))
    _write_canary(tmp_path / "authoring", n=1)
    t = yaml.safe_load((tmp_path / "authoring" / "draft-0.yaml").read_text())
    (tmp_path / "authoring" / "draft-0.yaml").write_text(yaml.safe_dump({**t, "data_class": "decover_only"}))
    with pytest.raises(cust.CustodianRefused, match="public or synthetic"):
        cust.seal(home(), tmp_path / "authoring")


def test_missing_arguments_are_refused_plainly(custodian, capsys):
    assert cli.main(["custodian", "seal"]) == 2
    assert "needs --src" in capsys.readouterr().out
