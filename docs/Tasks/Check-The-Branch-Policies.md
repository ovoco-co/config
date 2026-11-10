# Check The Branch Policies

Check that the server enforces the branch policies the settings file states, on the integration branch of each repository it names, and keep the result as evidence. The configuration management lead does this after a project administrator sets the policies, and again before an audit. This check reads the policies and changes none. [Server Project](../Administration/Server-Project.md) adds a missing one. [Server Requirements](../Reference/Server-Requirements.md) lists the policies and what each is for.

## Prerequisites

- The workspace folder with its settings file, and the terminal in that folder. [Workspaces](../Administration/Workspaces.md) says what a terminal you open later needs. The settings file has the `work_tracking` section and the `code` section.
- A personal access token in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names, with the scopes Code (Read) and Build (Read). The command reads the policies, the pipeline's name, and the reviewer groups' names. [Load The Work Items](Load-The-Work-Items.md) shows how to set the variable.
- The settings file's `policies` section. See Add The Policies Section on [Server Project](../Administration/Server-Project.md).
- Each repository's `build` line, which names the pipeline that validates its pull requests. See Name Each Repository's Pipeline on [Server Project](../Administration/Server-Project.md). Where the pipeline engineer has not made a pipeline yet, the line has the name it will have, and its row reads `absent` until the pipeline exists.

## Steps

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
| `absent` | No policy of the type is on the branch, by the name [Server Requirements](../Reference/Server-Requirements.md) gives it under Branch Policies. For a build, no Build policy runs the pipeline the `build` line names, and a Build policy for another pipeline reads `absent` too. For a required reviewer, no Required reviewers policy names the group | Have a project administrator add the policy. See [Server Requirements](../Reference/Server-Requirements.md). Where the policy is there, check the line's spelling against the server's Pipelines page or the group's name |
| `different` | The policy is there, but the `Detail` column names a setting whose value on the server differs from the settings file's, or `isEnabled false` or `isBlocking false` | Have a project administrator set the policy as the settings file states it, turn it on, and make it required. Where the server's value is the one your team wants, change the line in the settings file |
| `continues on error` | The pipeline's gate step has `continueOnError: true`, so a flagged commit does not stop the build | Have the pipeline engineer remove the line, by a pull request into the integration branch |
| `not stated` | A policy on the branch that no line states | The row does not change the exit code. Add a line where the kit is to check the policy |

The folder `output/evidence` has a file named `policies-`, then the time. It names the workspace, the network, and the project, and has the rows, the time the server was read, and the exit code. Keep it with the audit it was run for.

## Untested

- The narrowest token. The runs that proved the command used a token with full access. To prove it, make a token with the scopes Code (Read) and Build (Read) alone and run the command. Where the server refuses it, the scope it lacks is the one that reads the names of the reviewer groups.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file names no policies section; state the policies the branch has to have. See Policies Section on Settings File` | The settings file has no `policies` section | Add it, as the steps show |
| `Settings file names no code.repositories.<repository>.build; name the pipeline that validates the repository's pull requests` | The default repository's table has no `build` line | Add the line. See Name Each Repository's Pipeline on [Server Project](../Administration/Server-Project.md). |
| `Settings file has no line policies.`, then a line's name | A line in the section is misspelled | Compare it with the lines [Settings File](../Reference/Settings-File.md) gives |
| `Settings file policies.required_reviewers has no line`, then a line's name | A line under `[[policies.required_reviewers]]` is misspelled | Write `group`, and `filename_patterns` where the group reviews some paths alone |
| `Settings file policies.`, then a line's name and `has to be true or false`, or `has to be a whole number, 1 or more` | The line's value is of the wrong kind, such as `1` for `true` or text in quotation marks | Write the value without quotation marks, as the table under Policies Section gives |
| `Repository <repository> has no branch <integration-branch>; check its integration_branch line` | The `integration_branch` line is misspelled, or the branch is gone from the server | Correct the line to the branch's name on the server's Branches page |
| `<collection> answered 404 for`, then the address and `TF200016` | The server has no project of the `project` line's name | Correct the `project` line |
| `<collection> answered 404 for`, then the address and `TF401019` | The project has no repository of a name the settings file gives | Correct the `repository` line, or the line under `code.repositories` |
| `Environment variable <token-variable> is not set` | The token is not in the environment | Set it. See [Load The Work Items](Load-The-Work-Items.md). |
| `<collection> refused the credential (401)` | The token expired, or lacks a scope the command needs | Make a new token. See [Tokens](../Administration/Tokens.md). |
| `Could not reach <collection>`, then the reason | The server is not reachable from this computer | Check the `collection` line and the network |
