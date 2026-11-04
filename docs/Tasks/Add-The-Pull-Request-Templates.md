# Add The Pull Request Templates

Put the definition of done in each new pull request's description, from two template files in the repository. The pipeline engineer does this once for a repository. The developer checks each item before asking for review, and the team lead and a project lead read the items before they approve. `cm pipeline audit` reads the checked and open items when it audits a merge, as [Run The Unit Test Audit](Run-The-Unit-Test-Audit.md) shows.

The server fills a new pull request's description from a template file in the repository's default branch. A template under `pull_request_template/branches/` and named for a branch applies to pull requests into that branch. The template named `pull_request_template.md` applies to the rest. Here the branch template is for pull requests into the integration branch, and the other is for pull requests into a feature branch. The server fills the description only for a pull request made in its web portal. A pull request made another way, such as by a script that calls the server, starts with no description.

## Prerequisites

- A clone of the repository. Where you have none, make one with `git clone <collection>/<project>/_git/<repository> <clone-folder>`, with the three values from your settings file and a folder that does not exist yet.
- `Contribute` and `Create branch` on the repository, and `Contribute to pull requests`, to open a pull request into the repository's default branch, `<default-branch>`. The default branch is the one the repository's Branches page on the server marks as default. [Server Requirements](../Reference/Server-Requirements.md) lists the permissions.
- The name of the integration branch, `<integration-branch>`, from the `code` section of your settings file.

## Steps

### Make The Branch

Make a branch for the templates from the default branch. `<clone-folder>` is the folder of the clone.

PowerShell:

```powershell
git -C <clone-folder> fetch origin
git -C <clone-folder> switch -c pull-request-templates origin/<default-branch>
```

Bash:

```bash
git -C <clone-folder> fetch origin
git -C <clone-folder> switch -c pull-request-templates origin/<default-branch>
```

Git prints `Switched to a new branch 'pull-request-templates'`.

### Save The Feature Branch Template

Save this text in the clone as `.azuredevops/pull_request_template.md`, making the `.azuredevops` folder at the top of the clone. It is the definition of done for a pull request into a feature branch. Where the repository has the file already, open it and compare it with this text. Keep the project's own work item type names in the first item where it has them, and bring the other items into line with the text here.

```markdown
## Change

<!-- What the change does, in a sentence or two. -->

## Definition of Done

- [ ] Feature, Story, or Bug linked under Work items (the pull request build links the Feature from the branch)
- [ ] Trace comments around each member added or altered
- [ ] ATC artifacts in place: unit test cases, manual verifications, design elements
- [ ] Pre-commit hook run on each commit
- [ ] Feature branch merged into this branch just before the pull request completes
```

### Save The Integration Branch Template

Save this text as `.azuredevops/pull_request_template/branches/<integration-branch>.md`, making the two folders under `.azuredevops`. It is the definition of done for a pull request into the integration branch. The first item is the unit test evidence the audit looks for. It has the words `unit test` in it, which the settings file's `unit_test_evidence` line can change.

```markdown
## Change

<!-- What the change delivers, in a sentence or two. -->

## Definition of Done

- [ ] Unit test evidence: plan <file>, run by <person> on <YYYY-MM-DD>, <outcome>
- [ ] Feature, Story, or Bug linked under Work items (the pull request build links the Feature from the branch)
- [ ] Trace comments and artifacts in place
- [ ] Every pull request into the feature branch completed
- [ ] <integration-branch> merged into this branch just before the pull request completes
```

Before you save the file, write the integration branch's name in place of `<integration-branch>` in the last item. The other values in angle brackets stay in the template as they are. The developer fills them in each pull request, and checks the last item after merging the integration branch into the branch and pushing, as [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) gives under Fill The Definition Of Done and Ask For The Review. The audit reads a checked evidence item that still has text in angle brackets with no space in it, such as `<person>`, as `unit test evidence missing`.

### Push The Templates

Commit the templates and push the branch.

PowerShell:

```powershell
git -C <clone-folder> add .azuredevops
git -C <clone-folder> commit -m "Add the pull request templates"
git -C <clone-folder> push -u origin pull-request-templates
```

Bash:

```bash
git -C <clone-folder> add .azuredevops
git -C <clone-folder> commit -m "Add the pull request templates"
git -C <clone-folder> push -u origin pull-request-templates
```

Git prints the branch it pushed, `pull-request-templates`.

### Complete The Pull Request

Open a pull request from `pull-request-templates` into `<default-branch>` on the server, and complete it once it is approved. The server reads the templates from the default branch alone, so they apply from that completion on.

## Check

In the server's web portal, open a pull request into the integration branch. Its description opens with `## Change`, and its definition of done starts with the unit test evidence item. A pull request into a feature branch has the other list. Abandon the two pull requests if you opened them only to check.

## Failures

| What you see | Cause | Fix |
| --- | --- | --- |
| A new pull request has no description | The pull request was not made in the web portal | Make pull requests in the web portal |
| A new pull request's description has the commit messages and no definition of done | The templates are not in the default branch yet, or a folder name or a filename differs from the ones on this page | Complete the pull request that adds the templates. Compare the folder names with the ones under Save The Feature Branch Template and Save The Integration Branch Template. The server does not mind capitals in them |
| A pull request into the integration branch has the feature branch list | The branch template's filename is not the integration branch's name | Rename the file to `<integration-branch>.md` and complete another pull request into the default branch |
| `cm pipeline audit` reads `unit test evidence missing` on a pull request whose evidence item is checked | The item does not contain the settings file's `unit_test_evidence` words, or it still has text in angle brackets with no space in it, such as `<person>` | Have the developer fill in the item, as Save The Integration Branch Template says. Keep the words of the template's first item, or set the line to the words your template uses |
