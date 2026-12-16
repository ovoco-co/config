# Add a team's repository

When a team joins the program, the kit reads their repository too: its commits, pull requests
and tags. This guide adds the repository to your workspace's settings.

You need:

- a workspace (see [Your first workspace](../tutorials/first-workspace.md));
- the repository's name on the server, the branch its pull requests complete into, and the
  project it's in, if that isn't the project of the workspace's first repository;
- a personal access token in `CM_TOKEN` that can read the repository (Code, Read).

If you're trying this in a new, empty folder, start a workspace first:

```bash
cm record start --name tutorial --collection "$ADO_COLLECTION" --project "$ADO_PROJECT" --repository "$ADO_REPOSITORY=main"
```

```powershell
cm record start --name tutorial --collection "$env:ADO_COLLECTION" --project "$env:ADO_PROJECT" --repository "$env:ADO_REPOSITORY=main"
```

## Step 1: add the repository

Give its name and integration branch. Add `--project <project>` where it's in another project.

```bash
cm settings repository billing --integration-branch develop
```

```powershell
cm settings repository billing --integration-branch develop
```

**Check:** the command prints the section it added to `settings.toml`:

```text
[repositories."billing"]
integration_branch = "develop"
```

The kit adds nothing where `settings.toml` lists the repository already, whatever its capital
letters, and puts the file back as it was where the new section would leave it unreadable.

## Step 2: see the repository's settings

```bash
cm settings show --repository billing
```

```powershell
cm settings show --repository billing
```

**Check:** the settings name the repository and its branch, each with the file it's in:

```text
Repository: billing
...
repositories.billing.integration_branch  develop                            settings.toml
```

The kit reads each repository's own settings from `cm-repository.toml` at the top of its
integration branch, on the server. A repository without one says so, and takes the
workspace's.

## Step 3: share the change

`settings.toml` is the app's settings file, kept in the program's settings repository. Bring
the change there by a pull request, so every workspace of the program reads the new repository.

## Next

Load the new repository's history with `cm record load code` and `cm record load tags`. Its
commits are then judged by the audit and the gate, from its own control day: record one with
`cm governance control <day> --repository billing`, as in
[Your first decision](../tutorials/first-decision.md).
