# How a commit is tied to an approved change

The gate and the audit apply one rule to each commit of an integration branch: **it must have
come through a completed pull request linked to an approved change.** This page explains each
part of that rule, and the status a commit gets.

```mermaid
flowchart TB
    commit["A commit on main"] --> pr{"A completed pull request<br/>brought it?"}
    pr -- "no" --> unauthorized["unauthorized"]
    pr -- "yes" --> link{"It links a change?"}
    link -- "no" --> unlinked["unlinked"]
    link -- "yes" --> approved{"The change is approved?"}
    approved -- "no" --> unapproved["unapproved"]
    approved -- "yes" --> authorized["authorized"]
```

## The pull request

A pull request ties the commits it brought: the commits on its source branch, and the merge
commit it made. Only a **completed** pull request counts; an abandoned or active one ties
nothing. A commit pushed straight to the branch has no pull request, and is **unauthorized**.
A pull request completed by overriding the branch's policies is noted as **bypassed**.

## The change

A pull request links work items. The rule walks up from each linked work item, through its
parents, to a **change**: a work item of a change type (a Feature, unless the settings'
`work_tracking.change_types` name others) or a Bug with no parent. A pull request whose links
reach no change is **unlinked**.

## The approval

A change is **approved** once a person moved it to the approved state (`Approved`, unless
`work_tracking.approved_state` names another), and no later state withdrew it
(`work_tracking.withdrawn_states`). Where `work_tracking.approvers` names people, only they may
approve; where it names none, anyone may. The approval is read from the work item's history,
loaded by `cm record load work-items`, so the person and the time are the server's, not
anyone's say-so. A change not approved is **unapproved**. One that is makes the commit
**authorized**.

## The other statuses

- **before control**: the commit was made before the branch's control day, which a person
  records with `cm governance control`. The rule doesn't judge history from before it governed.
- **accepted**: a person accepted the flagged commit, and the acceptance is approved; see
  [Accept a commit the audit flags](../how-to/accept-a-commit.md).
- **closed**: the commit is in a release a person closed after its audit.
- **promotion**: the merge of the integration branch into a release branch, which is no
  change of its own.
- **off branch**: in an audit, a commit the tag adds that isn't on the integration branch, such
  as one made on a release branch; it's listed last, apart from the others, and passes.

Every status but unauthorized, unlinked, unapproved and bypassed passes. The audit fails a
release with any commit that doesn't pass, and the gate stops the build.

## The gate and the audit

They apply the same rule at different times. The **gate** runs in the pipeline on each build of
the integration branch, on one commit, as it arrives. The **audit** runs on a release, on every
commit its tag adds since the release before it, and writes the evidence an auditor reads. See
[Run the gate in a pipeline](../how-to/run-the-gate.md) and
[Your first release audit](../tutorials/first-release-audit.md).
