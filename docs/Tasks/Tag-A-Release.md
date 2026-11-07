# Tag A Release

Mark the commit a release is built from with a tag, so the kit can read the release. A tag is a name fixed to one commit, such as `Release-1.0.0-FR-B2`. It says this exact code is that release. The tag stays on its commit while later work goes on the branch, so anyone can get the release's code back by its name. The build engineer tags each release before its build, of the kinds [Release](../Overviews/Release.md) lists under Release Kinds, and the configuration management team may tag as well. The configuration management lead then loads the tag and audits the release, and Release explains how the kit reads a tag.

The easiest way to tag is on the server's web page for the repository, with no Git command. The steps give that way first, then the same tag made from a clone.

## Prerequisites

- `Create tag` on the repository, which [Server Requirements](../Reference/Server-Requirements.md) lists under Tags. The project's Contributors group has it unless your team changed it.
- The release the tag is for: its version and its kind, such as the fourth engineering build of 1.0.0. The configuration management lead says which when the release is due.
- For the steps from a clone, a clone of the repository and Git on your computer, your own name and email address in the clone's Git settings, and a credential for the push, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) gives under Token For Git. `git config user.name` and `git config user.email` print the name and address. The tag records them as its tagger.

## Steps

### Find The Tags Already There

On the server, open the project, then Repos, then Tags, and choose the repository at the top of the page. The page lists the repository's tags. Each row shows the commit the tag is on, and who made the tag and when. Type the start of the release's name in the Search tag name box, such as `Release-1.0.0`, and press Enter. The list then shows that release's tags, and the highest build number among them is the last one made.

The configuration management lead can list them in the workspace instead, with `cm release list`, which shows each tag's type and the release before it.

### Choose The Name

Name the tag in one of your team's forms. The forms are on Release under Tag Forms, and the configuration management lead writes them in the settings file. A name has no spaces, tildes, or colons.

| The release | The tag before it | The new tag |
| --- | --- | --- |
| The next engineering build of a version | `Release-1.0.0-ER-B3` | `Release-1.0.0-ER-B4` |
| The first final release of the version | the engineering builds of 1.0.0 | `Release-1.0.0-FR-B1` |
| A rebuild of a final release | `Release-1.0.0-FR-B1` | `Release-1.0.0-FR-B2` |
| A maintenance release after the final release | `Release-1.0.0-FR-B2` | `Release-1.0.1-FR-B1` |
| The first build of the next version | `Release-1.0.0-FR-B2` | `Release-1.1.0-ER-B1` |

A build number starts at 1 for each version and goes up by one with each tag of that version and kind. Give each tag a name of its own. For a tag made by mistake, make the next one, as Tag Rules says.

### Choose The Commit

Most releases are built from the newest commit of the integration branch, the branch pull requests complete into. To tag that commit, you name the branch, and the server tags its newest commit. Go on to Make The Tag On The Server.

To tag an older commit, find it on the server. Open Repos, then Commits, and choose the integration branch in the branch list at the top. The page lists the branch's commits, newest first, each with its message, its author, and its id, a short run of letters and numbers. A commit a pull request brought has the pull request's title in its message. The configuration management lead names the commit when it is not the newest.

A final release on the release branch, and a maintenance release, are tagged on the release branch, as Final Release On The Release Branch and Maintenance Release give.

### Make The Tag On The Server

On the Tags page, select Create tag. Fill in the form.

| Box | What to enter |
| --- | --- |
| Name | The tag's name, such as `Release-1.0.0-ER-B4` |
| Tag from | The integration branch, or the release branch for a final or maintenance release |
| Description | The release in words, such as `Engineering build 4 of 1.0.0`. The box has to be filled |

Select Create. The tag joins the list on the Tags page, with your name as its tagger.

To tag an older commit, open Repos, then Commits, on the branch. Right-click the commit's row, or open the menu at the end of the row, and choose Create tag. Fill in Name and Description the same way, and select Create.

Go on to Tell The Lead.

### Fetch The Commit

From here to Push The Tag, the steps make the same tag from a clone. Skip them where you made the tag on the server.

Fetch from the server, so your clone has the commit. The first line turns the token in `<token-variable>` into the header Git sends, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) shows under Token For Git. Where Git signs in with your Windows account, leave out the first line and the `-c` option.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
git -c http.extraHeader="Authorization: Basic $pair" fetch origin
```

Bash:

```bash
pair=$(printf ':%s' "$<token-variable>" | base64 -w0)
git -c http.extraHeader="Authorization: Basic $pair" fetch origin
```

Git prints the branches it brought up to date, or no line where the clone had them.

### Make The Tag

Make the tag on the commit. `<tag>` is the tag's name, and `<sha>` is the commit's id, from Choose The Commit. For the newest commit of the integration branch, use `origin/<integration-branch>` as the id. The `-a` option makes an annotated tag, which records who made it and when, as the server's Create tag does. The `-m` option gives the tag its message, and this command uses the tag's name as the message.

PowerShell:

```powershell
git tag -a <tag> <sha> -m <tag>
```

Bash:

```bash
git tag -a <tag> <sha> -m <tag>
```

The command prints no line.

### Push The Tag

Push the tag, with the same header as the fetch.

PowerShell:

```powershell
git -c http.extraHeader="Authorization: Basic $pair" push origin <tag>
```

Bash:

```bash
git -c http.extraHeader="Authorization: Basic $pair" push origin <tag>
```

Git prints `* [new tag]` with the tag's name. In a repository that keeps large files with Git Large File Storage, Git first prints `Locking support detected on remote "origin"` and a `git config` line that offers to turn the locking on. Those lines ask for no action.

### Tell The Lead

Tell the configuration management lead the tag is on the server, with its name.

## Check

The repository's Tags page on the server lists the tag. In your clone, `git ls-remote --tags origin` lists it too, with the same header as the fetch. After the lead loads the tags, `cm release list` shows the tag as a row.

| Column | What it shows |
| --- | --- |
| `Tagged by` | Your name: the account you signed in with, for a tag made on the server, or the name from your Git settings, for one made from a clone |
| `Type` | The release type your tag's name fits. The column is blank until the lead writes the forms in the settings file |
| `Tagged at` | The time your computer gave the tag, in UTC with `Z`, where the settings file's `code.clone` line names a clone that has the tag. Without such a clone it is your local time as the server gives it, followed by `local` |

A tag made without `-a` has no time of its own, so `Tagged at` shows its commit's time in UTC with `Z`. A time followed by `local` does not order with the others, so read the order of the rows from the `Commits` column.

## Final Release On The Release Branch

Where the settings file's `code` section has a `release_branch` line, the final release is tagged on that branch. The configuration management lead promotes the integration branch into it first: a pull request from the integration branch into the release branch, completed with Merge (no fast forward), so the integration branch's commits reach the release branch as themselves. The promotion's links name no change of the release, since each change came by its own pull request into the integration branch. Tag the promotion's merge commit, from Fetch The Commit to Push The Tag.

## Maintenance Release

A maintenance release fixes a problem found after a final release, and is tagged on the release branch the settings file's `code` section names on its `release_branch` line, such as `main`. Its tag has the final form with one added to the third part of the version, such as `Release-1.0.1-FR-B1` after `Release-1.0.0-FR-B2`. The fix comes to the release branch as a hotfix: a branch made from the release branch, and a pull request into it that links the fix's approved change. Make the Feature and the branch as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives, with the release branch in place of the integration branch where it makes the branch. Complete the hotfix with a squash merge. Tag the release branch's head after the hotfix pull request is completed, from Fetch The Commit to Push The Tag, with that branch's commit.

Merge the release branch back into the integration branch by a pull request that links the same change, completed with Merge (no fast forward), so the integration branch has the fix too. The merge back's review is the hotfix's review, since the hotfix's own pull request into the release branch is under no branch policy. Until that pull request is completed, the release audit reads the hotfix's commit `not merged back`, a finding. The unit test audit lists the merge back with its review, as it lists any pull request into the integration branch.

## Untested

The server's steps, Make The Tag On The Server, follow Microsoft's page Use Git tags for Azure DevOps Server 2022, and have not been walked on the evaluation server. The run that proves them is a tag made with Create tag on a repository's Tags page, and another from a commit's menu on its Commits page, each then listed by `cm release list` after `cm record load tags`, with the signed-in account as its tagger.

## Tag Rules

| Rule | Reason |
| --- | --- |
| Tag a commit that is on the integration branch, or a maintenance release on the release branch | The audit judges the commits the code load read, which are on those branches. A commit on another branch reads `off branch` and is left out of the audit's result |
| Leave a tag on its commit | A release that changes after its audit is another release. The tag load names a moved tag, and the release is audited again. For a rebuild, make a tag with the next build number |
| Leave a tag in place when the gate stops the commit's build | The tag marks the commit whether its build passed or not. The commit the gate flagged is a finding of the lead's audit, and [Act On A Stopped Build](Act-On-A-Stopped-Build.md) says who fixes it. A fix that changes no commit, such as an approval of the change, needs no new tag, since the tag marks the commit. A build of a later commit is another release, with the next build number |
| Leave a mistyped tag in place | `Force push`, the permission that deletes a tag, is unset for every group, as [Server Requirements](../Reference/Server-Requirements.md) says under Tags. Make a tag with the right name and the next build number, and tell the configuration management lead which tag was mistyped |
| Name the tag in one of your forms | Where the settings file states forms, `cm release list` exits 1 for a tag that fits none of them |
| Make an annotated tag | A tag made without `-a` has no name from Git and no time of its own. The kit then shows the account that pushed the tag and the time of the commit it marks |
| Leave the tags made before the kit in place | The lead begins the audits with the first release due after the kit, and audits no earlier tag. The commits of an earlier tag were made before the rule, and read `before control` once the control day is recorded |

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `fatal: tag '<tag>' already exists` | Your clone has a tag of that name | Use the next build number in the name |
| `fatal: Failed to resolve '<sha>' as a valid ref` | The clone lacks the commit, or the id is mistyped | Fetch, and check the id |
| The server refuses the push | Your account lacks permission to create a tag | Ask a project administrator for it |
| The Tags page has no Create tag | Your account lacks permission to create a tag | Ask a project administrator for it |
| The server refuses the name | The name has a space, a tilde, or a colon, or the repository has a tag of that name | Name it in your form, with the next build number |
| Create stays greyed out | The Description box is empty | Describe the release, such as `Engineering build 4 of 1.0.0` |
