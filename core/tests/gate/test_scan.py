import subprocess

import pytest
from kitcore.gate import scan
from kitcore.gate.scan import scan_files, words_from

NONE: list[tuple[str, str]] = []

# Each sample below is built from parts, so this file, which ships, holds none of what it tests.


def test_spec_reference() -> None:
    text = "Intro.\nThe gate (" + "FR-" + "012) fails a skip.\nSee " + "specs/" + "200 for more.\n"
    assert scan_files({"docs/page.md": text}, NONE) == [
        "docs/page.md:2: specification reference",
        "docs/page.md:3: specification reference",
    ]


def test_program_name() -> None:
    text = (
        "See internal/" + "rules.py.\nThe " + "REFER" + "ENCE build.\nA " + "PRO" + "GRAM note.\n"
        "A reference.\n"
    )
    assert scan_files({"README.md": text}, NONE) == [
        "README.md:1: program name",
        "README.md:2: program name",
        "README.md:3: program name",
    ]


MADE_UP_TOKEN = "abcdefghijklmnopqrstuvwxyz234567" + "abcdefghijklmnopqrst"


def test_token_shape() -> None:
    assert len(MADE_UP_TOKEN) == 52
    hits = scan_files({"docs/setup.md": f"token = {MADE_UP_TOKEN}\n"}, NONE)
    assert hits == ["docs/setup.md:1: token"]
    assert MADE_UP_TOKEN not in "".join(hits)


def test_password_value_only() -> None:
    text = (
        "pass" + "word=made-up-value\n"
        "Pass" + 'word = "another-made-up"\n'
        "Server=db;Pass" + "word=made-up;\n"
        "pass" + "word=\n"
        'password_variable = "CMDB_TEST_PASSWORD"\n'
        "pass" + 'word=os.environ["CMDB_TEST_PASSWORD"],\n'
        "pass" + 'word = environ.get(place.password_variable, "")\n'
        "Put the login's pass" + "word in the variable.\n"
    )
    assert scan_files({"docs/db.md": text}, NONE) == [
        "docs/db.md:1: password",
        "docs/db.md:2: password",
        "docs/db.md:3: password",
    ]


def test_private_key() -> None:
    text = "-----BEGIN RSA PRIV" + "ATE KEY-----\n-----BEGIN CERTIFICATE-----\n"
    assert scan_files({"lab/key.pem": text}, NONE) == ["lab/key.pem:1: private key"]


def test_own_address_only() -> None:
    own = "10.20." + "30.40"
    words = words_from({}, [own])
    text = f"Server {own} here.\nA subnet 10.20.4.0/24 in the data.\nVersion 1.1.4.\nNot {own}0.\n"
    assert scan_files({"docs/net.md": text}, words) == ["docs/net.md:1: IP address"]


def test_home_paths() -> None:
    text = (
        "C:\\Us" + "ers\\someone\\projects\n"
        "/ho" + "me/someone/ovoco\n"
        "/m" + "nt/c/cm-test\n"
        "\\\\w" + "sl.localhost\\Ubuntu\\home\n"
        "C:\\Program Files\\Python\n"
    )
    assert scan_files({"docs/paths.md": text}, NONE) == [
        "docs/paths.md:1: home or WSL path",
        "docs/paths.md:2: home or WSL path",
        "docs/paths.md:3: home or WSL path",
        "docs/paths.md:4: home or WSL path",
    ]


def test_computer_name() -> None:
    words = words_from({"COMPUTERNAME": "BUILDHOST7"})
    files = {"docs/server.md": "Open http://buildhost7/ in a browser.\nA build host.\n"}
    assert scan_files(files, words) == ["docs/server.md:1: computer name"]


def test_account_name() -> None:
    words = words_from({"USERNAME": "dana.lead"})
    files = {"docs/who.md": "Signed in as dana.lead today.\nDana leads.\n"}
    assert scan_files(files, words) == ["docs/who.md:1: account name"]


def test_workspace_variables_not_read() -> None:
    words = words_from(
        {"CM_WORKSPACE": "D:\\work\\cm-space", "CMDB_WORKSPACE": "D:\\work\\cmdb-space"}
    )
    assert words == []
    files = {"docs/ws.md": "Open D:\\work\\cm-space here.\nThen D:\\work\\cmdb-space.\n"}
    assert scan_files(files, words) == []


def test_clean_line() -> None:
    words = words_from({"COMPUTERNAME": "BUILDHOST7", "USERNAME": "dana.lead"})
    files = {"docs/clean.md": "cm record start makes a workspace.\nRelease 1.2.3 ships.\n"}
    assert scan_files(files, words) == []


def test_placeholder_home_path() -> None:
    text = "Run C:\\Us" + "ers\\<account>\\AppData here.\nNot C:\\Us" + "ers\\someone\\AppData.\n"
    assert scan_files({"docs/home.md": text}, NONE) == ["docs/home.md:2: home or WSL path"]


def test_own_addresses_leave_out_loopback_and_link_local(monkeypatch: pytest.MonkeyPatch) -> None:
    listed = "10.20." + "30.40 127.0.0.1 169.254." + "9.9 fe80::1\n"
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=listed, stderr=""),
    )
    assert scan.own_addresses() == ["10.20." + "30.40"]


def test_own_addresses_none_when_the_command_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*a: object, **k: object) -> None:
        raise OSError("not found")

    monkeypatch.setattr(subprocess, "run", fail)
    assert scan.own_addresses() == []
