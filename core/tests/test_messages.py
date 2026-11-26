from kitcore.messages import message_of


def test_a_file_error_shows_its_reason_and_the_path_as_written() -> None:
    error = FileNotFoundError(2, "No such file or directory", r"C:\cm\x.json")
    assert message_of(error) == r"No such file or directory: C:\cm\x.json"


def test_a_file_error_with_no_path_shows_its_own_text() -> None:
    error = OSError(28, "No space left on device")
    assert message_of(error) == str(error)


def test_another_error_shows_its_own_text() -> None:
    assert message_of(KeyError("name")) == "'name'"
    assert message_of(ValueError("bad value")) == "bad value"
