# Accept a commit the audit flags

Sometimes a commit reaches the integration branch without an approved change: a fix pushed
straight to the branch in an emergency, say. The audit flags it, and the release fails until a
person accepts it. An **acceptance** records who proposed it, why, and who approved it, and the
audit then reads the commit as accepted.

```mermaid
flowchart LR
    audit["Audit fails:<br/>a commit is flagged"] --> propose["Propose an acceptance<br/>cm governance settle &lt;commit&gt;"]
    propose --> approve["The chief engineer approves it<br/>cm governance settle A-1 --approve"]
    approve --> pass["Audit again: the commit is accepted"]
```

You need a workspace with its history loaded, as in
[Your first release audit](../tutorials/first-release-audit.md), and a release that adds a
commit the audit flags. Here the release is `v1.1`, which adds one commit pushed to `main`
with no pull request.

If you're trying this in a new, empty folder, set the workspace up first:

```bash
cm record start --name tutorial --collection "$ADO_COLLECTION" --project "$ADO_PROJECT" --repository "$ADO_REPOSITORY=main"
cm database settings --server "$SQL_SERVER" --port "$SQL_PORT" --cm-database "$SQL_DATABASE" --user "$SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
cm database upgrade
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline"
cm record load work-items
cm record load code
cm record load tags
```

```powershell
cm record start --name tutorial --collection "$env:ADO_COLLECTION" --project "$env:ADO_PROJECT" --repository "$env:ADO_REPOSITORY=main"
cm database settings --server "$env:SQL_SERVER" --port "$env:SQL_PORT" --cm-database "$env:SQL_DATABASE" --user "$env:SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
cm database upgrade
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline"
cm record load work-items
cm record load code
cm record load tags
```

## Step 1: find the flagged commit

Audit the release against the one before it. The audit fails, so the command exits 1:

```bash
# exits 1: the audit fails
cm release audit v1.1 --since v1.0
```

```powershell
# exits 1: the audit fails
cm release audit v1.1 --since v1.0
```

**Check:** the flagged commit's status is `unauthorized`, as no pull request brought it, and
the result is a fail:

```text
...
Result: fail; commits 1, flagged 1, off branch 0
```

Note the commit's id as the audit prints it, its first eight characters. Here it's `dddddddd`.

## Step 2: propose the acceptance

Say who proposes it and why, and give what every acceptance records: its classification
(`minor` or `major`), the cause of the departure, the corrective action that keeps it from
happening again, who owns that action, and the day it's due. `--description` and
`--limitations` add to it where your CM plan asks.

```bash
cm governance settle dddddddd --by "Morgan Lee" --reason "An emergency fix to the invoice total" --classification minor --cause "The invoice total was wrong in production" --action "Review emergency fixes by pull request after" --owner "Morgan Lee" --due 2026-02-01
```

```powershell
cm governance settle dddddddd --by "Morgan Lee" --reason "An emergency fix to the invoice total" --classification minor --cause "The invoice total was wrong in production" --action "Review emergency fixes by pull request after" --owner "Morgan Lee" --due 2026-02-01
```

**Check:** the command names the acceptance it proposed, and who decides it:

```text
Acceptance A-1 proposed for 1 commits on main by Morgan Lee
```

## Step 3: approve it

The person your CM plan names, often the chief engineer, approves it by its identifier:

```bash
cm governance settle A-1 --approve --by "Alex Kim" --reason "The fix was reviewed on 2026-01-09"
```

```powershell
cm governance settle A-1 --approve --by "Alex Kim" --reason "The fix was reviewed on 2026-01-09"
```

**Check:**

```text
Acceptance A-1 on main is approved by Alex Kim
```

`--defer` and `--disapprove` record the other decisions; `--withdraw` takes an acceptance back,
keeping its record.

## Step 4: audit again

```bash
cm release audit v1.1 --since v1.0
```

```powershell
cm release audit v1.1 --since v1.0
```

**Check:** the commit is now accepted, and the release passes:

```text
...
Result: pass; commits 1, flagged 0, off branch 0
```

## Next

A build reads the decisions from a file in the repository, not from the CM database. Write it
with `cm governance decisions`, and bring it to the integration branch by a pull request, as the
approval's message says.
