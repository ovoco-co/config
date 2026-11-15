from cmkit.pipeline import comments

LINK = comments.Finding(
    "link",
    "",
    "no work item named",
    0,
    "Branch x names no work item",
    "Name the branch by its Feature's id",
)


def _finding(n: int, path: str = "src/a.py", line: int = 3) -> comments.Finding:
    return comments.Finding("gate", path, f"key-{n}", line, f"Finding {n}", "Fix it")


def test_a_findings_identity_leaves_out_its_line() -> None:
    moved = comments.Finding("gate", "src/a.py", "key-1", 40, "Finding 1", "Fix it")
    assert comments.identity(_finding(1)) == comments.identity(moved)
    assert comments.identity(_finding(1)) != comments.identity(_finding(2))
    assert len(comments.identity(_finding(1))) == 16


def test_a_comment_ends_with_its_findings_identity_as_a_hidden_marker() -> None:
    text = comments.body(LINK)
    assert text.startswith("Branch x names no work item")
    assert "Name the branch by its Feature's id" in text
    assert text.endswith(f"<!-- cm-finding:{comments.identity(LINK)} -->")


def test_the_markers_of_a_threads_comments_are_read_back() -> None:
    thread = {"comments": [{"content": comments.body(LINK)}, {"content": "thanks"}]}
    assert comments.markers(thread) == {comments.identity(LINK)}


def test_a_finding_in_a_changed_file_is_anchored_to_its_line() -> None:
    [post] = comments.plan([_finding(1)], [], {"src/a.py"}, 20)
    assert (post.path, post.line) == ("/src/a.py", 3)


def test_a_finding_in_a_file_the_pull_request_does_not_change_names_the_file() -> None:
    [post] = comments.plan([_finding(1, "src/b.py")], [], {"src/a.py"}, 20)
    assert post.path is None
    assert "src/b.py" in post.content


def test_a_finding_with_an_active_thread_is_not_posted_again() -> None:
    thread = {"status": "active", "comments": [{"content": comments.body(LINK)}]}
    assert comments.plan([LINK], [thread], set(), 20) == []


def test_a_finding_whose_thread_was_closed_is_not_reopened() -> None:
    for status in ("closed", "fixed", "wontFix", "byDesign"):
        thread = {"status": status, "comments": [{"content": comments.body(LINK)}]}
        assert comments.plan([LINK], [thread], set(), 20) == []


def test_findings_over_the_limit_get_one_more_comment_with_the_count() -> None:
    posts = comments.plan([_finding(n) for n in range(5)], [], {"src/a.py"}, 3)
    assert len(posts) == 4
    assert posts[-1].path is None
    assert posts[-1].content.startswith("2 more findings")


def test_no_finding_posts_nothing() -> None:
    assert comments.plan([], [], set(), 20) == []


class FakeThreads:
    def __init__(self, threads: list[dict[str, object]]) -> None:
        self.threads = threads
        self.posted: list[comments.Post] = []

    def finding_threads(self, project: str, repository_id: str, pr: int) -> list[dict[str, object]]:
        return self.threads

    def post_thread(
        self,
        project: str,
        repository_id: str,
        pr: int,
        content: str,
        path: str | None,
        line: int | None,
    ) -> None:
        self.posted.append(comments.Post(content, path, line))


def test_post_sends_each_planned_comment_and_says_how_many() -> None:
    server = FakeThreads([])
    assert comments.post(server, "P", "r", 7, [LINK], set(), 20) == 1
    assert server.posted[0].content == comments.body(LINK)


def test_post_sends_nothing_for_a_finding_already_on_the_pull_request() -> None:
    server = FakeThreads([{"status": "active", "comments": [{"content": comments.body(LINK)}]}])
    assert comments.post(server, "P", "r", 7, [LINK], set(), 20) == 0
    assert server.posted == []
