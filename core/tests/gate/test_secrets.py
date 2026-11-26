from kitcore.gate.secrets import gather

STORED = {"kits-gate/ADO_PAT": "from-the-credential-manager"}


def credential(target: str) -> str | None:
    return STORED.get(target)


def test_credential_read() -> None:
    values, problem = gather(("ADO_PAT",), {}, credential)
    assert (values, problem) == ({"ADO_PAT": "from-the-credential-manager"}, "")


def test_environment_fallback() -> None:
    values, problem = gather(("CMDB_TEST_PASSWORD",), {"CMDB_TEST_PASSWORD": "env"}, credential)
    assert (values, problem) == ({"CMDB_TEST_PASSWORD": "env"}, "")


def test_missing_names_only() -> None:
    values, problem = gather(("ADO_PAT", "CM_WAREHOUSE_PASSWORD"), {"OTHER": "x"}, credential)
    assert problem == "secret CM_WAREHOUSE_PASSWORD is not set"
    assert "from-the-credential-manager" not in problem
    assert values == {}


def test_job_environment_only() -> None:
    environ = {"ADO_PAT": "from-the-pipeline"}
    assert gather(("ADO_PAT",), environ, credential, job=True) == (
        {"ADO_PAT": "from-the-pipeline"},
        "",
    )
