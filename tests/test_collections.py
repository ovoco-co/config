"""Repositories in more than one collection: a client for each server, the facts of each."""

import pytest

from cmkit.ado import Client, MissingToken, clients_of
from cmkit.database.code import CollectionsCode, Commit, ManagedRepository, MemoryCode

SERVERS = {
    "app": ("https://ado.example/Main", "CM_TOKEN"),
    "web": ("https://ado.example/Main", "CM_TOKEN"),
    "billing": ("https://ado.example/Partner", "CM_PARTNER_TOKEN"),
}
TOKENS = {"CM_TOKEN": "a", "CM_PARTNER_TOKEN": "b"}


def test_one_client_for_each_server() -> None:
    client = clients_of(SERVERS.__getitem__, TOKENS.get)
    assert isinstance(client("app"), Client)
    assert client("app") is client("web")
    assert client("billing") is not client("app")
    assert client("billing").collection == "https://ado.example/Partner"


def test_a_server_with_no_token_is_named() -> None:
    client = clients_of(SERVERS.__getitem__, {"CM_TOKEN": "a"}.get)
    client("app")
    with pytest.raises(MissingToken, match="CM_PARTNER_TOKEN"):
        client("billing")


def test_the_collections_facts_are_read_together_and_written_apart() -> None:
    main, partner = MemoryCode(), MemoryCode()
    main.put_repositories([ManagedRepository("app", "Payments", "develop", "t")])
    partner.put_repositories([ManagedRepository("billing", "Partner", "main", "t")])
    both = CollectionsCode([main, partner])
    assert [r.name for r in both.repositories()] == ["app", "billing"]
    with pytest.raises(TypeError, match="code_in"):
        both.put_commits([Commit("a" * 40, "app")], keep_known=False)
