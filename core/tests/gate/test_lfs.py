from kitcore.gate.lfs import lfs_hits


def test_rule() -> None:
    files = {
        ".gitattributes": b"* text=auto\n*.bin filter=lfs diff=lfs merge=lfs -text\n",
        "lab/.gitattributes": b"*.png binary\n",
    }
    assert lfs_hits(files) == [".gitattributes:2: *.bin filter=lfs diff=lfs merge=lfs -text"]


POINTER = b"version https://git-lfs.github.com/spec/v1\noid sha256:4d7a\nsize 12345\n"


def test_pointer() -> None:
    assert lfs_hits({"lab/evidence/run.zip": POINTER, "README.md": b"# readme\n"}) == [
        "lab/evidence/run.zip: an LFS pointer file"
    ]


def test_neither() -> None:
    assert lfs_hits({".gitattributes": b"* text=auto\n", "lab/run.py": b"print()\n"}) == []
