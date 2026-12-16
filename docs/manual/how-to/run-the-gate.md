# Run the gate in a pipeline

The **gate** is the check a build runs on each commit of the integration branch: it stops the
build where the commit isn't tied to an approved change, so nothing unapproved ships unseen.
This guide runs the gate by hand on two commits, then puts it in each repository's pipeline.

```mermaid
flowchart LR
    commit["A commit reaches main"] --> build["The repository's pipeline<br/>extends the compliance stage"]
    build --> gate["cm pipeline gate"]
    gate -- "tied to an approved change" --> pass["The build goes on"]
    gate -- "not tied" --> stop["The build stops"]
```

You need a workspace with a control day and its history loaded, as in
[Your first release audit](../tutorials/first-release-audit.md), and a settings repository the
other repositories can read.

If you're trying this in a new, empty folder, set the workspace up first:

```bash
cm record start --name tutorial --collection "$ADO_COLLECTION" --project "$ADO_PROJECT" --repository "$ADO_REPOSITORY=main"
cm database settings --server "$SQL_SERVER" --port "$SQL_PORT" --cm-database "$SQL_DATABASE" --user "$SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
cm database upgrade
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline"
```

```powershell
cm record start --name tutorial --collection "$env:ADO_COLLECTION" --project "$env:ADO_PROJECT" --repository "$env:ADO_REPOSITORY=main"
cm database settings --server "$env:SQL_SERVER" --port "$env:SQL_PORT" --cm-database "$env:SQL_DATABASE" --user "$env:SQL_USER" --password-variable CM_DATABASE_PASSWORD --certificate none
cm database upgrade
cm governance control 2026-01-05 --by "Morgan Lee" --reason "The first release baseline"
```

## Step 1: gate a commit by hand

The gate loads the work items and the code first, so it judges the facts as they are now, then
judges the commit. Give a commit that came through an approved change; in a build, the gate
reads the commit from `BUILD_SOURCEVERSION` instead.

```bash
cm pipeline gate --commit cccccccccccccccccccccccccccccccccccccccc
```

```powershell
cm pipeline gate --commit cccccccccccccccccccccccccccccccccccccccc
```

**Check:** the gate exits 0, and the build would go on.

Now a commit pushed with no pull request. The gate stops it, so the command exits 1:

```bash
# exits 1: the gate stops the commit
cm pipeline gate --commit dddddddddddddddddddddddddddddddddddddddd
```

```powershell
# exits 1: the gate stops the commit
cm pipeline gate --commit dddddddddddddddddddddddddddddddddddddddd
```

**Check:** the gate names the commit and why it stopped it. A person can accept it, as in
[Accept a commit the audit flags](accept-a-commit.md), and the gate then lets it pass.

## Step 2: print the repository's pipeline

```bash
cm pipeline template
```

```powershell
cm pipeline template
```

**Check:** the pipeline extends the compliance stage kept in the settings repository:

```text
extends:
template: compliance/pipeline.yml@settings
```

Save it as `azure-pipelines.yml` at the top of the repository, fill in the places in angle
brackets (`<integration-branch>`, `<agent-pool>`, `<wheel-folder>`), and bring it in by a pull
request. Put the team's own build and test steps under `steps`; they run before the checks.

## Step 3: print the compliance stage

```bash
cm pipeline template --compliance
```

```powershell
cm pipeline template --compliance
```

**Check:** the stage runs the gate on each build of the integration branch:

```text
...
- script: $(CM_ENV)\Scripts\cm pipeline gate --commit $(Build.SourceVersion)
```

Save it as `compliance/pipeline.yml` in the settings repository. Each repository's pipeline
extends it, so the checks are kept in one place and a team can't leave them out.

## Step 4: give the pipelines what they read

- A secret variable `cm-token`, a personal access token that may read the work items and the
  code, as the stage names it.
- The CM database's password, as the variable your settings name.

Then run `cm pipeline policies` to compare each repository's branch policies with what the
kit expects.
