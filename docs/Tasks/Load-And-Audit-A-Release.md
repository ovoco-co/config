# Load And Audit A Release

Load a release's tag, list what the release installs, and audit it before it ships. The configuration management lead does this after the build engineers tag a release, as [Tag A Release](Tag-A-Release.md) shows. Where the audit fails, go on to [Run The Baseline Audit](Run-The-Baseline-Audit.md), which settles the findings. [Releases](../Concepts/Releases.md) explains how the kit reads a tag, and [Reports](../Reference/Reports.md) explains the columns.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. [Set Up The Settings File](Set-Up-The-Settings-File.md) covers them.
- A personal access token with the scopes Work Items (Read) and Code (Read), in the `CM_TOKEN` environment variable, or in the variable the settings file's `token_variable` line names. [Load The Work Items](Load-The-Work-Items.md) shows how to set the variable.
- The release's tag on the server. The build engineers make it, in Git or on the repository's Tags page.
- The build engineers' tag forms, to state in the settings file. The forms are their naming convention, and the tags the repository has show them. [Releases](../Concepts/Releases.md) gives a working set under Tag Forms, and under Release Type the patterns for them, in the order the kit needs.
- The control day recorded, as [Record The Control Change](Record-The-Control-Change.md) shows, before you audit the first release. The first release you audit reaches the commits made before the rule that no earlier tag reaches, and the audit flags each of them until the day is recorded. A later release adds commits made under the rule alone, so its audit needs no day. The branch check and the gate judge the whole branch, so they need the day in any case.

## Steps

1. Add the `release.types` section to `settings.toml`, where you name releases by a form. The section is optional, and without it the `Type` column is blank. A line names a release type and gives a pattern for the tag names of that type. Replace the example lines with your own. The kit takes the first line a tag fits, so put the maintenance form before the formal one.

   ```toml
   [release.types]
   "Engineering" = "Release-.*-ER-B[0-9]+"
   "Maintenance" = "Release-[0-9]+[.][0-9]+[.][1-9][0-9]*-FR-B[0-9]+"
   "Formal" = "Release-.*-FR-B[0-9]+"
   ```

   In a pattern, `.*` stands for any text, `[0-9]+` stands for a number, and `[.]` stands for a full stop. Where the repository has tags made before the team chose its forms, add a line that fits them, such as `"Earlier" = "Release-1[.].*"`, so `cm release list` reads them as releases of that type and exits 0.

2. Load the work items, then the commits and pull requests, then the files each commit altered, so the audit judges the server as it stands.

   PowerShell:

   ```powershell
   cm record load work-items
   ```

   Bash:

   ```bash
   cm record load work-items
   ```

   PowerShell:

   ```powershell
   cm record load code
   ```

   Bash:

   ```bash
   cm record load code
   ```

   PowerShell:

   ```powershell
   cm record load files
   ```

   Bash:

   ```bash
   cm record load files
   ```

   The kit prints a load report after each.

3. Load the tags.

   PowerShell:

   ```powershell
   cm record load tags
   ```

   Bash:

   ```bash
   cm record load tags
   ```

   The kit prints the load report. Its `Read` line counts the tags on the server, and its `New` line counts the tags and the commits it wrote. Where the settings file has a `code.repositories` section, the load reads each repository's tags, and the `Read` line counts each repository's apart, as [Reports](../Reference/Reports.md) shows under Tag Load Report. The `Moved tags` and `Absent from the server` lines read `none`. The load also keeps, for each work item a completed pull request links, the earliest release whose tag reaches a commit those pull requests brought, which the problem reports read as its fixed in release.

4. List the releases.

   PowerShell:

   ```powershell
   cm release list
   ```

   Bash:

   ```bash
   cm release list
   ```

   The kit prints one row for a tag, with its type in the `Type` column and the release before it in the `Previous` column. A tag with a blank type fits none of your forms. Where your settings file states forms and a tag fits none, the command exits 1.

   The list has the tags made before the kit too. Begin the audits with the first release due after the kit. An earlier tag needs no audit. Its commits were made before the rule, and read `before control` once the control day is recorded. For a tag on another branch, the audit reads the commits of that branch `off branch`.

5. List what the release installs. `<tag>` is the release's tag, as the `Tag` column shows it.

   PowerShell:

   ```powershell
   cm release contents <tag>
   ```

   Bash:

   ```bash
   cm release contents <tag>
   ```

   The first line names the release and the earlier release it is compared with. The table has one row for a change the release installs. The last line gives the path of the CSV file the kit wrote. A table that reads `(no rows)` means no commit of the release came through a pull request linked to a change, and the audit in the next step says which status each commit has.

   To list the files each change altered in the release, add `--files`. The baseline audit reads this list too, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) says under Check.

   PowerShell:

   ```powershell
   cm release contents <tag> --files
   ```

   Bash:

   ```bash
   cm release contents <tag> --files
   ```

   The table has one row for a change and a file, with the kind of the file's latest change and the commit that made it. A line `Files not read for commit` names a commit the files load has not read. Run the files load, then this command again.

6. Audit the release.

   PowerShell:

   ```powershell
   cm release audit <tag>
   ```

   Bash:

   ```bash
   cm release audit <tag>
   ```

   The table has one row for a commit the release adds, with its status in the last column. Under it, the `Result` line reads `pass` or `fail` with the counts, and the `Evidence` line gives the path of the evidence file. Where the settings file names more than one repository, the first line names the repository the tag is in, as [Reports](../Reference/Reports.md) shows under Release Audit.

   To compare with a release other than the one the kit chose, add `--since` with that release's tag to `cm release contents` or `cm release audit`.

   PowerShell:

   ```powershell
   cm release audit <tag> --since <earlier-tag>
   ```

   Bash:

   ```bash
   cm release audit <tag> --since <earlier-tag>
   ```

   To compare the release with the changes planned for its increment, add `--iteration` with the increment's iteration path, as [Placeholders](../Reference/Placeholders.md) gives `<iteration-path>`. The requirements developer gives you the path, which is the iteration the increment's Features are planned in on the server. Where the team plans no increment by iteration, leave `--iteration` out, and the audit prints no `Plan:` line. Keep the quotes, since a path has a backslash and often a space.

   PowerShell:

   ```powershell
   cm release audit <tag> --iteration '<iteration-path>'
   ```

   Bash:

   ```bash
   cm release audit <tag> --iteration '<iteration-path>'
   ```

   The increment's planned changes are the changes whose iteration path is the one given, or one below it. A Bug with no parent counts by its path alone. A Feature counts where `cm intake create` made it for a change request, as [Convert A Change Request Export](Convert-A-Change-Request-Export.md) shows. The audit names a delivered change `delivered, not planned` in two cases.

   | Case | Cause |
   | --- | --- |
   | A Feature `cm intake create` made, still in the project's own iteration | The command gives the Feature the project's iteration. The person who plans the increment moves it into the increment's iteration on the server |
   | A Feature made by hand on the server, in any iteration | It has no change request, so the audit does not count it as planned |

   A `Plan:` line names a planned change that no release up to this one delivers, or a change this release delivers for the first time that the increment did not plan. A `Plan:` line leaves the result as the commits make it, and makes the command exit 1. `cm governance findings` does not list the `Plan:` lines, so give them to the chief engineer with the findings, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) shows. `cm status planned --iteration '<iteration-path>'` lists the planned changes themselves.

## Check

A release with no finding reads `Result: pass`, and `cm release audit` exits 0. A release with a finding reads `fail`, also after the chief engineer accepts the finding with `cm governance accept`. Whether such a release may ship is what `cm governance findings` says, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) shows. A commit accepted on the branch with `cm governance settle` reads `accepted`, and the audit passes it. The command exits 1 when a commit has one of the statuses in this table, and with `--iteration` when a `Plan:` line is present.

| Status | Cause | Fix |
| --- | --- | --- |
| `unauthorized` | The commit reached the integration branch without a completed pull request | Have the chief engineer accept the commit on the branch, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) shows. That clears the branch check and the gate too. The audit of a later release covers only what that release adds, so it does not list this commit again. To accept it as a finding of this release alone, see [Run The Baseline Audit](Run-The-Baseline-Audit.md). For a commit of a further repository, [Settings File](../Reference/Settings-File.md) says under Code Repositories Section how the chief engineer accepts it |
| `unlinked` | The commit's pull request links no work item under a change. A change is a work item of a type the `change_types` line names, a Feature where the file has no line, or a parentless Bug | Have the developer link the pull request to work under a change, as [Link A Pull Request By Hand](Link-A-Pull-Request-By-Hand.md) shows, then run the loads and audit again. Where the project keeps its changes as work items of another type, name the type in the `change_types` line, as [Settings File](../Reference/Settings-File.md) says under Work Tracking Section |
| `unapproved` | The commit's change has no approval that stands | Ask the product owner to approve the change, run the work item load, and audit again |
| `not merged back` | A commit a hotfix brought to the release branch whose change no completed pull request into the integration branch links | Merge the release branch back into the integration branch by a pull request that links the change, as [Tag A Release](Tag-A-Release.md) gives under Maintenance Release, then load the code and audit again |
| `bypassed` | The commit's pull request was completed with the branch policies bypassed, and no approved change is behind it | Where the row names no change, have the developer link the pull request first. Have the product owner approve the change and audit again, or have the chief engineer accept the finding |

[Releases](../Concepts/Releases.md) says under Off Branch Commits which commits the audit judges, and how it counts a commit that reads `off branch`. [Release](../Overviews/Release.md) says under Behavior which records of the tag's branch the audit reads. For a further repository, one the settings file names under `code.repositories`, [Settings File](../Reference/Settings-File.md) says under Code Repositories Section when its branch has these records and how the chief engineer accepts a commit of it that the audit flags.

The first release of a repository is compared with the start of the repository, so its audit includes the commit that started it. In the `code` section's repository that commit reads `unauthorized` until the control day is recorded, and `before control` after, as the Prerequisites say. In a further repository the chief engineer accepts it, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) shows under Check.

The folder `output/evidence` has a file named `release-audit-`, then the tag, the time, and the run's number. The folder `output/reports` has the contents file, named `release-contents-`, then the tag and the time. With `--files`, the file is named `release-contents-files-`, then the tag and the time.

## Untested

- The tag load in PowerShell on Windows, with a `code.repositories` section. To prove it, run the tag load in PowerShell on a workspace folder whose settings file names a further repository.
- The code load and the release audit with a further repository, in PowerShell on Windows. To prove them, run `cm record load code`, then `cm release audit <tag>` for a tag of the further repository, in PowerShell on a workspace folder whose settings file names that repository.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No tags load has run; run cm record load tags` | The tag load has not run | Run the tag load |
| `Settings file names the integration branch <integration-branch> twice; give each repository a branch of its own` | Two repositories have integration branches of the same name. The kit refuses the settings file | Rename the branch of one repository on the server, and correct its line, as [Settings File](../Reference/Settings-File.md) describes |
| `Settings file names the repository <repository> twice` | The settings file names one repository twice. Either a line under `code.repositories` names the `code` section's repository, or a line under `code.repositories` names a repository another line there names, in other capital letters. The kit refuses the settings file | Take out the line under `code.repositories` that names the repository again |
| `The tag <tag> is in <repository> and in <other-repository>; give the tag a name no other repository has` | Two repositories have a tag of the same name. The load stops before it writes, so the store keeps the tags it had, from each repository | Have the build engineer make a tag of another name on the same commit in one repository, and a project administrator delete the shared name there. Run the load again. Where the store had the tag under that repository, this load names it under `Moved tags` and exits 1, and the next load exits 0. Otherwise this load exits 0 |
| `No commits of <repository> on <integration-branch> in the store; run cm record load code` | The code load has not read the branch of the repository the tag is in, such as when the repository was named after the last code load | Run the code load, then audit again |
| `The tag <tag> is in <unnamed-repository>, which the settings file does not name; name it under code.repositories` | The tag's repository is not in the settings file, and the audit has no branch to judge it on | Name the repository under `code.repositories`, as [Settings File](../Reference/Settings-File.md) describes, and audit again |
| `No work item is in the iteration <iteration-path>; give the path as the server shows it, the project's name then each level after a backslash` | The path after `--iteration` is misspelled, or it lacks the project's name | Copy the path from a work item's Iteration field on the server, and put it in single quotes |
| `Tag <tag> is not in the store; run cm record load tags` | The tag is misspelled, or it was made after the last tag load | Check the name against `cm release list`, or run the tag load |
| `<earlier-tag> is not an earlier release of <tag>` | The tag after `--since` is the release itself, or one this release does not reach | Give a tag the release was built on top of |
| `<earlier-tag> marks the commit <tag> marks, so the release adds no commit to it` | The tag after `--since` is on the release's own commit, such as a second name for it | Give a tag on an earlier commit the release was built on top of |
| `Settings file release.types.<type> is not a valid pattern`, then the reason | The pattern on that line is malformed | Correct the pattern. A bracket or a parenthesis without its partner is the usual cause |
| `Moved tags:` names a tag, and the tag load exits 1 | The tag marks another commit than when it was loaded, or the load read it from another repository the settings file names | Find who moved it. Audit the release again, since the earlier audit judged other commits |
| `Absent from the server:` names a tag, and the tag load exits 1 | The tag was deleted on the server. The kit deletes it from the store, and the next load is quiet | Find who deleted it, and have it restored if the release shipped. A restored tag is loaded again |
