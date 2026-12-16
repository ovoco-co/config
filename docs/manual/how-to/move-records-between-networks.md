# Move records between networks

A program that works on more than one network moves files between them on approved media: a
release's evidence to the network where it ships, say. The kit records each move: what was
asked for and by whom, who reviewed and approved it, and whether every file arrived as it left.
Each file is listed with its SHA-256 hash, so a file changed on the way is caught.

```mermaid
flowchart LR
    request["On the sending network:<br/>cm transfer request"] --> approve["The data transfer agent<br/>cm transfer approve"]
    approve --> media["The files and the manifest<br/>go on the approved media"]
    media --> receive["On the receiving network:<br/>cm transfer receive"]
```

You need a workspace on each network, each naming its network in `settings.toml`
(`[workspace] network`), and the folder of files to move. Here the files are a release audit's
evidence, so the workspace is set up and the audit run first, as in
[Your first release audit](../tutorials/first-release-audit.md):

```bash
cm record start --name tutorial --collection "$ADO_COLLECTION" --project "$ADO_PROJECT" --repository "$ADO_REPOSITORY=main"
cm database settings --server "$SQL_SERVER" --port "$SQL_PORT" --cm-database "$SQL_DATABASE" --user "$SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
cm database upgrade
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline"
cm record load work-items
cm record load code
cm record load tags
cm release audit v1.0
```

```powershell
cm record start --name tutorial --collection "$env:ADO_COLLECTION" --project "$env:ADO_PROJECT" --repository "$env:ADO_REPOSITORY=main"
cm database settings --server "$env:SQL_SERVER" --port "$env:SQL_PORT" --cm-database "$env:SQL_DATABASE" --user "$env:SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
cm database upgrade
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline"
cm record load work-items
cm record load code
cm record load tags
cm release audit v1.0
```

## Step 1: request the transfer

Name the folder, the direction in your own words, who asks, who reviewed the files (never the
one who asks), the media, and the batch's classification. Try it first with `--dry-run`, which
lists the files and writes nothing.

```bash
cm transfer request output/evidence --direction "development to production" --requester "Morgan Lee" --reviewer "Alex Kim" --media "Encrypted USB drive 07" --classification Unclassified
```

```powershell
cm transfer request output/evidence --direction "development to production" --requester "Morgan Lee" --reviewer "Alex Kim" --media "Encrypted USB drive 07" --classification Unclassified
```

**Check:** the transfer's reference is the workspace's network and its count, and the
manifest is written beside the workspace's output:

```text
Transfer local-1 requested
...
```

The manifest is `output/transfers/transfer-local-1.json`: each file, its size and its hash.

## Step 2: approve it

The data transfer agent approves the batch by its reference:

```bash
cm transfer approve local-1 --agent "Sam Ortiz"
```

```powershell
cm transfer approve local-1 --agent "Sam Ortiz"
```

**Check:**

```text
Transfer local-1 approved by Sam Ortiz
```

Copy the files and the manifest to the media, and carry it to the other network.

## Step 3: receive it

On the receiving network, check the files that arrived against the manifest that came with
them. Here they're checked where they are:

```bash
cm transfer receive output/transfers/transfer-local-1.json output/evidence --received-by "Jordan Park"
```

```powershell
cm transfer receive output/transfers/transfer-local-1.json output/evidence --received-by "Jordan Park"
```

**Check:** each file's hash matches the manifest's, and the result is intact. A file that
changed, went missing or came extra is named, and the command exits 1.

```text
...
Result: intact
```

## Step 4: list the transfers

```bash
cm transfer list
cm transfer show local-1
```

```powershell
cm transfer list
cm transfer show local-1
```

**Check:** the transfer is listed with who asked, reviewed, approved and received it.

Software received from another organization is recorded the same way, with
`cm transfer receipt`.
