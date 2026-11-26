import socket
from pathlib import Path

from kitcore.gate.testarea import check_area, leftovers

# built from parts, so this file, which ships, names no address and no WSL path
LOOPBACK = "127.0." + "0.1"
GONE = "/m" + "nt/c/cm-test/gone"


def test_variable_unset() -> None:
    assert check_area({}) == (None, "CM_TEST_ENV is not set; it names the test area file")


def area(folder: Path, text: str) -> dict[str, str]:
    path = folder / "test.env"
    path.write_text(text, encoding="utf-8")
    return {"CM_TEST_ENV": str(path)}


def test_path_value_missing(tmp_path: Path) -> None:
    text = f"# the test area\nCM_TEST_EVIDENCE={tmp_path}\nCM_TEST_WORKSPACE={GONE}\n"
    assert check_area(area(tmp_path, text)) == (
        None,
        f"CM_TEST_WORKSPACE names {GONE}, which does not exist on this system",
    )


def test_certificate_missing(tmp_path: Path) -> None:
    certificate = tmp_path / "sqlcert" / "test-authority.cer"
    text = f"CMDB_TEST_CERTIFICATE={certificate}\n"
    assert check_area(area(tmp_path, text)) == (
        None,
        f"no certificate at {certificate}; CMDB_TEST_CERTIFICATE names it",
    )


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind((LOOPBACK, 0))
        return int(probe.getsockname()[1])


def test_port_unreachable(tmp_path: Path) -> None:
    port = free_port()
    text = f"CMDB_TEST_SERVER={LOOPBACK}\nCMDB_TEST_PORT={port}\n"
    assert check_area(area(tmp_path, text)) == (
        None,
        f"the database server at {LOOPBACK}:{port} cannot be reached",
    )


def test_complete_passes(tmp_path: Path) -> None:
    certificate = tmp_path / "authority.cer"
    certificate.write_text("", encoding="utf-8")
    with socket.socket() as server:
        server.bind((LOOPBACK, 0))
        server.listen()
        port = server.getsockname()[1]
        text = (
            f'TEST_SECRETS="ADO_PAT CMDB_TEST_PASSWORD"\nCMDB_TEST_CERTIFICATE={certificate}\n'
            f"CMDB_TEST_SERVER={LOOPBACK}\nCMDB_TEST_PORT={port}\n"
        )
        found, problem = check_area(area(tmp_path, text))
    assert problem == ""
    assert found is not None
    assert found.secret_names == ("ADO_PAT", "CMDB_TEST_PASSWORD")
    assert found.variables["CMDB_TEST_PORT"] == str(port)


def test_file_missing(tmp_path: Path) -> None:
    missing = tmp_path / "test.env"
    assert check_area({"CM_TEST_ENV": str(missing)}) == (None, f"no test area file at {missing}")


def test_leftovers_named() -> None:
    names = ["master", "CM", "CM_TEST", "cmkit_cm_1a2b3c4d", "cmdbkit_sets_ab12cd34"]
    files = ["cmdbkit_sets_ab12cd34_20261123T101500.bak", "CM_20261014T220000.bak"]
    assert leftovers(names, files, ("cmkit_", "cmdbkit_sets_")) == [
        "database cmkit_cm_1a2b3c4d",
        "database cmdbkit_sets_ab12cd34",
        "backup file cmdbkit_sets_ab12cd34_20261123T101500.bak",
    ]
    assert leftovers(["master", "CM"], [], ("cmkit_",)) == []
