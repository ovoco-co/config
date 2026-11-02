# Tag A Release

Mark the commit a release is built from with a tag, so the kit can read the release. The build engineer does this before the build of a release, of the kinds [Release](../Overviews/Release.md) lists under Release Kinds, and the configuration management team may tag as well. The configuration management lead then loads the tag and audits the release, and Releases explains how the kit reads a tag. The steps tag from a clone. A tag made on the repository's Tags page on the server does the same, and the Check applies to it.

## Prerequisites

- A clone of the repository, and Git on your computer.
- Your own name and email address in the clone's Git settings. `git config user.name` and `git config user.email` print them. The tag records them as its tagger, and `cm release list` shows them to the configuration management lead. In a clone another person made, set both before you tag, with the same two commands followed by the value in quotation marks, or tag from a clone of your own.
- `Create tag` on the repository, which [Server Requirements](../Reference/Server-Requirements.md) lists under Tags, and a credential for the push, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) gives under Token For Git.
- The id of the commit the release is built from. It is a commit on the integration branch, or on the release branch for a final or maintenance release where the settings file names one, and the configuration management lead names it when the release is due. Where the lead has not named one, tag the head of the integration branch and tell the lead which commit you tagged.
- The tag's name, in one of the forms your team uses, such as `Release-1.0.0-FR-B2` for a final release. [Release](../Overviews/Release.md) shows a working set under Tag Forms. The configuration management lead writes each form as a pattern on a `release.types` line of the settings file, and `cm release list` then shows each tag's type. Where the lead has not written the forms yet, name the tag as the repository's earlier tags are named, with the next build number in that series, and tell the lead the form you used.

## Steps

### Fetch The Commit

Fetch from the server, so your clone has the commit. The first line turns the token in `CM_TOKEN` into the header Git sends, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) shows under Token For Git. Where your token is in a variable of another name, write that name in place of `CM_TOKEN`. Where Git signs in with your Windows account, leave out the first line and the `-c` option.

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

Make the tag on the commit. `<tag>` is the tag's name, and `<sha>` is the commit's id. The `-a` option makes an annotated tag, which records who made it and when. The `-m` option gives the tag a message, and this command uses the tag's name as the message.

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

Tell the configuration management lead the tag is on the server.

## Check

The repository's Tags page on the server lists the tag. In your clone, `git ls-remote --tags origin` lists it too, with the same header as the fetch. After the lead loads the tags, `cm release list` shows the tag as a row.

| Column | What it shows |
| --- | --- |
| `Tagged by` | The name from your Git settings |
| `Type` | The release type your tag's name fits. The column is blank until the lead writes the forms in the settings file |
| `Tagged at` | The time your computer gave the tag, in UTC with `Z`, where the settings file's `code.clone` line names a clone that has the tag. Without such a clone it is your local time as the server gives it, followed by `local` |

A tag made without `-a` has no time of its own, so `Tagged at` shows its commit's time in UTC with `Z`. A time followed by `local` does not order with the others, so read the order of the rows from the `Commits` column.

## Final Release On The Release Branch

Where the settings file's `code` section has a `release_branch` line, the final release is tagged on that branch. The configuration management lead promotes the integration branch into it first: a pull request from the integration branch into the release branch, completed with Merge (no fast forward), so the integration branch's commits reach the release branch as themselves. The promotion's links name no change of the release, since each change came by its own pull request into the integration branch. Tag the promotion's merge commit, from Fetch The Commit to Push The Tag.

## Maintenance Release

A maintenance release fixes a problem found after a final release, and is tagged on the release branch the settings file's `code` section names on its `release_branch` line, such as `main`. Its tag has the final form with one added to the third part of the version, such as `Release-1.0.1-FR-B1` after `Release-1.0.0-FR-B2`. The fix comes to the release branch as a hotfix: a branch made from the release branch, and a pull request into it that links the fix's approved change. Make the Feature and the branch as [Make A Feature And A Branch For A Setup Change](Make-A-Feature-And-A-Branch-For-A-Setup-Change.md) gives, with the release branch in place of the integration branch where it makes the branch. Complete the hotfix with a squash merge. Tag the release branch's head after the hotfix pull request is completed, from Fetch The Commit to Push The Tag, with that branch's commit.

Merge the release branch back into the integration branch by a pull request that links the same change, completed with Merge (no fast forward), so the integration branch has the fix too. The merge back's review is the hotfix's review, since the hotfix's own pull request into the release branch is under no branch policy. Until that pull request is completed, the release audit reads the hotfix's commit `not merged back`, a finding. The unit test audit lists the merge back with its review, as it lists any pull request into the integration branch.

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
