from cmkit import settings

LISTED = {("mission-planning", "mission-planning"): "Mission-Planning", ("proj", "app"): "App"}


def test_listed_origin_matches() -> None:
    origin = "http://server/DefaultCollection/Mission-Planning/_git/Mission-Planning"
    assert settings.clone_match(origin, LISTED) == "Mission-Planning"


def test_no_origin_is_no_match() -> None:
    assert settings.clone_match("", LISTED) is None


def test_match_folds_case_and_host() -> None:
    origin = "http://host.example/DefaultCollection/PROJ/_git/App"
    assert settings.clone_match(origin, LISTED) == "App"


def test_settings_clone_is_no_match() -> None:
    origin = "http://server/DefaultCollection/CM-System/_git/CM-Settings"
    assert settings.clone_match(origin, LISTED) is None


def test_an_address_with_spaces_encoded_matches() -> None:
    origin = "http://server/DefaultCollection/My%20Project/_git/My%20App"
    assert settings.clone_match(origin, {("my project", "my app"): "My App"}) == "My App"
