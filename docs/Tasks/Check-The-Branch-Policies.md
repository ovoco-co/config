# Check The Branch Policies

Check that the server enforces the branch policies the settings file states, on the integration branch of each repository it names, and keep the result as evidence. The configuration management lead does this after a project administrator sets the policies, and again before an audit. This check reads the policies and changes none. [Set Up The Project On The Server](Set-Up-The-Project-On-The-Server.md) adds a missing one. [Server Requirements](../Reference/Server-Requirements.md) lists the policies and what each is for.

## Prerequisites

- The workspace folder with its settings file, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The settings file has the `work_tracking` section and the `code` section.
- A personal access token in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names, with the scopes Code (Read) and Build (Read). The command reads the policies, the pipeline's name, and the reviewer groups' names. [Load The Work Items](Load-The-Work-Items.md) shows how to set the variable.
- The name of the pipeline that validates pull requests into the integration branch, as the server's Pipelines page gives it. Where the pipeline engineer has not made the pipeline yet, write the name it will have. Its row reads `absent` until the pipeline exists. Where the settings file names a further repository, the `policies.builds` section names that repository's own pipeline, and the check looks for this one on a repository the section does not name, as [Settings File](../Reference/Settings-File.md) says under Policies Section.

## Steps

### Add The Policies Section

Add the `policies` section to `settings.toml`, with the pipeline's name. [Settings File](../Reference/Settings-File.md) gives each line under Policies Section. Leave out a line where the policy is to have the value in its `Default` column.

```toml
[policies]
build = "<pipeline>"
```

Where your team requires a merge type or a reviewer group, add its lines too. This example allows a squash merge alone and requires the team lead group.

```toml
[policies]
build = "<pipeline>"
allow_squash = true
allow_no_fast_forward = false
allow_rebase = false
allow_rebase_merge = false

[[policies.required_reviewers]]
group = "<group>"
```

Where a group reviews some folders alone, such as the DBA group for the database folders, add the folders on a `filename_patterns` line, as the server's policy gives them.

```toml
[[policies.required_reviewers]]
group = "<group>"
filename_patterns = ["/<scripts-folder>/*"]
```

### Check The Policies

PowerShell:

```powershell
cm pipeline policies
```

Bash:

```bash
cm pipeline policies
```

The first line reads `As of`, then the time the kit read the server. The table has a row for each stated policy of each repository. The kit always checks the minimum number of reviewers, the work item linking, and the build, with the defaults [Settings File](../Reference/Settings-File.md) gives, so those rows appear where no line states them. Then comes a row `Gate step` for each repository, then a row for each other policy on the branch, which reads `not stated`. The last line gives the path of the evidence file.

The `Gate step` row reads the pipeline file of the pipeline the repository's Build policy names, on the integration branch. It reads `present` where a step runs `cm pipeline gate`, `continues on error` where that step has `continueOnError: true`, and `absent` where no step runs it. A change to the pipeline file that removes the gate, or lets the build go on when the gate fails, shows here. The kit keeps the reading, and `cm release status` gives it as its `Gate` row.

## Check

Each stated policy and each gate step reads `present`, and the command exits 0. A row that reads `absent`, `different`, or `continues on error` makes it exit 1. [Reports](../Reference/Reports.md) explains the columns under Policy Check.

| Result | Cause | Fix |
| --- | --- | --- |
| `absent` | No policy of the type is on the branch, by the name [Server Requirements](../Reference/Server-Requirements.md) gives it under Branch Policies. For a build, no Build policy runs the pipeline the `build` line names, and a Build policy for another pipeline reads `absent` too. For a required reviewer, no Required reviewers policy names the group | Have a project administrator add the policy, as [Server Requirements](../Reference/Server-Requirements.md) gives it. Where the policy is there, check the line's spelling against the server's Pipelines page or the group's name |
| `different` | The policy is there, but the `Detail` column names a setting whose value on the server differs from the settings file's, or `isEnabled false` or `isBlocking false` | Have a project administrator set the policy as the settings file states it, turn it on, and make it required. Where the server's value is the one your team wants, change the line in the settings file |
| `continues on error` | The pipeline's gate step has `continueOnError: true`, so a flagged commit does not stop the build | Have the pipeline engineer remove the line, by a pull request into the integration branch |
| `not stated` | A policy on the branch that no line states | The row does not change the exit code. Add a line where the kit is to check the policy |

The folder `output/evidence` has a file named `policies-`, then the time. It names the workspace, the network, and the project, and has the rows, the time the server was read, and the exit code. Keep it with the audit it was run for.

## Untested

- The narrowest token. The runs that proved the command used a token with full access. To prove it, make a token with the scopes Code (Read) and Build (Read) alone and run the command. Where the server refuses it, the scope it lacks is the one that reads the names of the reviewer groups.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no policies section; state the policies the branch has to have, as the Settings File page gives them` | The settings file has no `policies` section | Add it, as the steps show |
| `Settings file names no policies.build; name the pipeline that validates pull requests` | The `policies` section has no `build` line | Add the line with the pipeline's name |
| `Settings file has no line policies.`, then a line's name | A line in the section is misspelled | Compare it with the lines [Settings File](../Reference/Settings-File.md) gives |
| `Settings file policies.required_reviewers has no line`, then a line's name | A line under `[[policies.required_reviewers]]` is misspelled | Write `group`, and `filename_patterns` where the group reviews some paths alone |
| `Settings file policies.`, then a line's name and `has to be true or false`, or `has to be a whole number, 1 or more` | The line's value is of the wrong kind, such as `1` for `true` or text in quotation marks | Write the value without quotation marks, as the table under Policies Section gives |
| `Repository <repository> has no branch <integration-branch>; check code.integration_branch` | The `integration_branch` line is misspelled, or the branch is gone from the server | Correct the line to the branch's name on the server's Branches page |
| `<collection> answered 404 for`, then the address and `TF200016` | The server has no project of the `project` line's name | Correct the `project` line |
| `<collection> answered 404 for`, then the address and `TF401019` | The project has no repository of a name the settings file gives | Correct the `repository` line, or the line under `code.repositories` |
| `Environment variable <token-variable> is not set` | The token is not in the environment | Set it, as [Load The Work Items](Load-The-Work-Items.md) shows |
| `<collection> refused the credential (401)` | The token has expired, or lacks a scope the command needs | Make a new token, as [Make A Personal Access Token](Make-A-Personal-Access-Token.md) shows |
| `Could not reach <collection>`, then the reason | The server is not reachable from this computer | Check the `collection` line and the network |
