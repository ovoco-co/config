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

## Step 2: see the request

```bash
cm transfer list
cm transfer show local-1
```

```powershell
cm transfer list
cm transfer show local-1
```

**Check:** the transfer is listed as requested, with who asked and who reviewed it, and `show`
lists each file with its hash.

## Step 3: approve it, as the data transfer agent

The kit keeps the duties apart by the account each person signs in to their computer with:
the account that requested a transfer can't approve it. The data transfer agent approves the
batch by its reference, signed in as themselves:

```text
Bash and PowerShell:
cm transfer approve local-1 --agent "Sam Ortiz"
```

The command says `Transfer local-1 approved by Sam Ortiz`. Where the requester tries it, the
kit refuses, naming the account that requested it. Then copy the files and the manifest to the
media, and carry it to the other network.

## Step 4: receive it on the other network

On the receiving network, whoever checks the files that arrived runs, in that network's
workspace:

```text
Bash and PowerShell:
cm transfer receive transfer-local-1.json <folder-the-files-arrived-in> --received-by "Jordan Park"
```

Each file's hash is checked against the manifest's. The result is `intact` where every file
arrived as it left; a file that changed, went missing or came extra is named, and the command
exits 1, so a script that carries files on can stop.

Software received from another organization is recorded the same way, with
`cm transfer receipt`.
