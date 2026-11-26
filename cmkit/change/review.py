"""A pull request's review result, from the votes of the people who reviewed it."""

REVIEWED = "reviewed"
SELF_APPROVED = "self-approved"
NO_APPROVAL = "no approval"


def result(raised_by: str, votes: list[tuple[str, int]]) -> tuple[int, int, str]:
    """Return the approvals by others, the rejections, and the review result.

    Outcomes: reviewed when another person approved; self-approved when only the one who raised
    it approved; no approval otherwise.
    """
    approvals = sum(1 for reviewer, vote in votes if vote >= 5 and reviewer != raised_by)
    own = any(vote >= 5 and reviewer == raised_by for reviewer, vote in votes)
    rejections = sum(1 for _, vote in votes if vote < 0)
    if approvals:
        return approvals, rejections, REVIEWED
    return approvals, rejections, SELF_APPROVED if own else NO_APPROVAL
