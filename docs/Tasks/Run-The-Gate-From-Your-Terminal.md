# Run The Gate From Your Terminal

Judge one commit of the integration branch, and the commits beneath it, the way a build does, from your own terminal. The configuration management lead does this to see what a build of that commit would do, before a release or when a build has stopped. [Pipeline](../Overviews/Pipeline.md) describes the gate.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The settings file has the `code` section.
- A personal access token with the scopes Work Items (Read) and Code (Read), in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names. [Load The Work Items](Load-The-Work-Items.md) shows how to set the variable.
- No `cm-decisions.json` in the workspace folder. The gate copies that file's decisions into the folder's store in place of the ones there, and they stay after the file is gone, so an old copy removes a control day or an acceptance you recorded since. Where a run read such a file, record the day and the acceptances again, as [Record The Control Change](Record-The-Control-Change.md) and [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) show.

## Steps

1. List the branch, and take the id of the commit from the `Commit` column. The newest commit is the first row. The eight characters the list prints are enough for the next step.

   PowerShell:

   ```powershell
   cm change list
   ```

   Bash:

   ```bash
   cm change list
   ```

2. Run the gate on that commit. `<sha>` is the commit's id from the list.

   PowerShell:

   ```powershell
   cm pipeline gate --commit <sha>
   ```

   Bash:

   ```bash
   cm pipeline gate --commit <sha>
   ```

   The gate loads the work items and the branch, then prints the commit's row. Where a commit of the branch beneath it is flagged, it prints `Flagged commits beneath it:` and those rows. Where the folder has a `cm-decisions.json`, it prints `Decisions:` with what it read from the file. The last line starts with `Evidence:` and gives the path of the file the gate wrote.

## Check

The command exits 0 when the commit and each commit beneath it read `authorized`, `before control`, `accepted`, or `converted`. A build of that commit would go on. It exits 1 when one of them has another status, and a build would stop. [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) says what each status means and who acts on it.

In PowerShell, `$LASTEXITCODE` has the exit code after the command. In Bash, `echo $?` prints it.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No commit: pass --commit or set BUILD_SOURCEVERSION` | The command has no `--commit` | Add `--commit <sha>` |
| `Commit <sha> is not on <integration-branch> in the store` | The id is mistyped, or names a commit on another branch | Copy the id from `cm change list` |
| `Give eight characters or more of the commit` | The id given is shorter than eight characters | Copy the id from `cm change list` |
| `Commit <sha> matches <count> commits on <integration-branch>` | The eight or more characters given begin more than one commit's id | Give more of the id |
| `Environment variable CM_TOKEN is not set`, or the same for the variable the `token_variable` line names | The terminal has no token in that variable | Set the variable, as the prerequisites say |
| `refused the credential (401)` | The token has expired or is mistyped | Make a new token on the server and set the variable again |
