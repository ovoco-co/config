# Run The Baseline Audit

Audit a release from its tag, give each finding an owner, record the chief engineer's decisions, and see whether the release may ship. The configuration management lead does this on each release tag before delivery. To audit a candidate build before it goes to test, have the build engineer tag the candidate first. [Baselines And Audits](../Concepts/Baselines-And-Audits.md) explains the audit, and [Governance](../Overviews/Governance.md) describes the commands for findings.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. [Set Up The Settings File](Set-Up-The-Settings-File.md) covers them.
- The work items, the code, and the tags loaded since the release was tagged. [Load And Audit A Release](Load-And-Audit-A-Release.md) shows the loads, which need a token. The commands on this page read the store and need none.
- The release's tag.

## Steps

1. Audit the release. `<tag>` is the release's tag. Each audit writes another audit record and evidence file. Where you have audited this tag on [Load And Audit A Release](Load-And-Audit-A-Release.md) and it failed, start at the step that lists the findings.

   PowerShell:

   ```powershell
   cm release audit <tag>
   ```

   Bash:

   ```bash
   cm release audit <tag>
   ```

   The kit prints one row for a commit the release adds, then a `Result` line. A result of `pass` means no commit is a finding. Where you have audited or checked the release's database design, list the findings anyway, since a design finding is not in this result.

   Where the release delivers an increment, also compare it with the increment's plan and list its files, with `cm release audit <tag> --iteration '<iteration-path>'` and `cm release contents <tag> --files`, as [Load And Audit A Release](Load-And-Audit-A-Release.md) shows. The requirements developer gives you the iteration path. Give the `Plan:` lines and the files list to the chief engineer, since the findings of the next steps do not include them. Where the team plans no increment by iteration, leave the comparison out and tell the chief engineer so.

2. List the findings.

   PowerShell:

   ```powershell
   cm governance findings <tag>
   ```

   Bash:

   ```bash
   cm governance findings <tag>
   ```

   The kit prints one row for a commit the audit flags, with `open` in the `Disposition` column. Where you have audited or checked the release's database design, it prints a row for each difference found too, with the difference's id in the `Commit` column. The last line reads `The release may not ship`, with the count of findings that are open or overdue.

3. Give each finding an owner and a due date. The chief engineer names both, in the form [Role Guide](../Overviews/Role-Guide.md) gives under Decision Form, and the table gives the usual owner for each kind of finding. The due date is the day by which the owner has the cause fixed or has brought the finding to the chief engineer for acceptance. The chief engineer sets it by the size of the fix, before the day the release is to ship. `<commit>` is the value in the row's `Commit` column, which is a commit or a design finding's id. `<owner>` is the owner's name, and `<day>` is the due date, written as year, month, and day with hyphens.

   Record the owner before the cause is fixed and before the commit is accepted on the branch. A finding with an owner on record stays on the list as `resolved` once its cause is fixed. One with neither an owner nor an acceptance leaves the list, and the record then does not show it was a finding. A finding the chief engineer accepts as it is, in the step that records an acceptance, needs no owner.

   | Finding | Owner |
   | --- | --- |
   | A commit that a pull request brought | The developer who opened the pull request |
   | A commit pushed without a pull request | The person who pushed it, whom the server's Pushes page names, as [Check A Branch Before Integration Testing](Check-A-Branch-Before-Integration-Testing.md) shows under Person Who Pushed. Where the Pushes page is not open to you, the commit's author, from the `Author` column of the branch list |
   | A design finding | The member of the DBA group who applies the release's scripts, as [Apply The Scripts Of A Release](Apply-The-Scripts-Of-A-Release.md) gives it |

   PowerShell:

   ```powershell
   cm governance assign <tag> <commit> --owner <owner> --due <day>
   ```

   Bash:

   ```bash
   cm governance assign <tag> <commit> --owner <owner> --due <day>
   ```

   The kit prints `Finding`, the commit, the tag, the owner, and the due date.

4. The owner settles the finding. The table gives what the owner does for each kind of finding and what you run afterwards. The next list then reads the finding `resolved`.

   | Finding | What the owner does | What you run |
   | --- | --- | --- |
   | A commit with a status the table under Check on [Load And Audit A Release](Load-And-Audit-A-Release.md) gives a fix for | Fixes the cause on the server, as that table says | The loads |
   | An `unauthorized` commit the chief engineer accepts on the branch | Brings you the decision | `cm governance settle`, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) shows, after the owner is recorded |
   | An `unauthorized` commit made before the rule | No fix. The commit is older than the rule | `cm governance control`, as [Record The Control Change](Record-The-Control-Change.md) shows, then the loads. The next list leaves the commit off |
   | A design finding whose id has `/audit/` | The fix [Audit The Database Design Of A Release](Audit-The-Database-Design-Of-A-Release.md) gives under Check | The reading of the delivered database, then the audit |
   | A design finding whose id has `/check/` | The fix [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) gives under Check | The reading of the side that changed, then the comparison |

   A commit made before the rule is a finding only of the release that adds it, which is the first release you audit. For a later release the control day changes the branch check and the gate, and not this list.

5. Where the chief engineer decides a finding is acceptable as it is, record the acceptance. `<name>` is the chief engineer's name, and `<reason>` is the reason in a few words, in quotation marks. Put quotation marks round a name that has a space in it. The chief engineer gives both in the form [Role Guide](../Overviews/Role-Guide.md) gives under Decision Form.

   PowerShell:

   ```powershell
   cm governance accept <tag> <commit> --by <name> --reason <reason>
   ```

   Bash:

   ```bash
   cm governance accept <tag> <commit> --by <name> --reason <reason>
   ```

   The kit prints `Finding`, the commit, the tag, and `accepted by` with the name.

6. List the findings again.

   PowerShell:

   ```powershell
   cm governance findings <tag>
   ```

   Bash:

   ```bash
   cm governance findings <tag>
   ```

   A fixed finding reads `resolved`, and an accepted one reads `accepted` with the name and the reason. The last line reads `The release may ship` once no finding is open.

   Where you audited the release with `--since`, add the same `--since` to the findings, assign, and accept commands. Each of them works the audit out again, and without the option it compares with the release the kit chooses.

7. Confirm the baseline, once the last line reads `The release may ship`. The configuration management lead confirms it. The confirmation keeps your name and your reason with the time. It also keeps the commit the tag names, so a tag moved later withdraws it. `<name>` is your name, and `<reason>` is the reason in a few words, in quotation marks, such as `"Findings settled for delivery"`. Put quotation marks round a name that has a space in it.

   PowerShell:

   ```powershell
   cm release confirm <tag> --by <name> --reason <reason>
   ```

   Bash:

   ```bash
   cm release confirm <tag> --by <name> --reason <reason>
   ```

   The kit prints `Baseline of`, the tag, `confirmed, by`, the name, and the commit. While a finding is open or overdue, it prints that the release may not ship with the count and the findings, leaves the store as it was, and exits 1. Where the tag is moved later, the confirmation reads withdrawn, and you confirm the release again. A release with no finding reads `The release may ship` at once, and still needs the confirmation, since the media build's release check and the promotion stop without it. Then declare the problems the release ships with, as [Declare The Problems A Release Ships With](Declare-The-Problems-A-Release-Ships-With.md) gives.

## Check

The baseline audit compares the changes authorized for the release with the changes the release installs. These commands give it what it reads, and the chief engineer receives their findings.

| Command | What it gives the audit |
| --- | --- |
| `cm release audit <tag>` | Each commit the release adds, and whether an approved change is behind it |
| `cm release audit <tag> --iteration '<iteration-path>'` | The planned changes the release does not deliver, and the changes it delivers that were not planned |
| `cm release contents <tag> --files` | The files each change altered in the release |
| `cm governance findings <tag>` | Each finding with its owner and disposition, and whether the release may ship |

`cm governance findings` exits 0 when the release may ship and 1 while a finding is open or overdue. Put it before the delivery step of a release, in a script that runs in your workspace folder. A build has a store of its own, with no owners and no acceptances of findings, so run the command in your folder, not in a build.

| Disposition | Meaning |
| --- | --- |
| `open` | The audit flags the commit, or the last design audit or comparison found the difference, and no person has accepted it |
| `overdue` | The same, and its due date is before the day of the audit's `As of` time. The day is that of the earliest of the tag, work items, and code loads, so run all three to bring it up to today |
| `accepted` | A named person accepted the finding, with a reason |
| `resolved` | The audit does not flag the commit, or the last design audit or comparison does not find the difference, and the finding has an owner or an acceptance on record |

The first release of a repository reaches the commit that started the repository, which no pull request could bring. In the `code` section's repository that commit reads `before control` once the control day is recorded, as [Record The Control Change](Record-The-Control-Change.md) shows. In a further repository, one the settings file names under `code.repositories`, the chief engineer accepts it with `cm governance accept`, as the step that records an acceptance shows, and accepts the repository's other flagged commits the same way, each as a finding of the release that adds it. [Settings File](../Reference/Settings-File.md) says under Code Repositories Section how the kit judges a further repository's commits.

The findings are about the commits of the release and the approvals behind them, and the kit prints `The release may ship` on those alone. A release is ready when several commands agree, and [Baselines And Audits](../Concepts/Baselines-And-Audits.md) lists them under Release Readiness, each with the reading that means ready. The `Plan:` lines of the audit with `--iteration` are among them, and the chief engineer reads those in the audit's output or its evidence file.

Where you run ATC, the audit of a release also has the release's trace reports, which say whether each requirement has code and a passing test and how each change traces to its tests. Produce them as [Produce The Trace Reports Of A Release](Produce-The-Trace-Reports-Of-A-Release.md) shows. Each writes its tables as CSV files under `output/reports`, with the tag in each file's name. [Baselines And Audits](../Concepts/Baselines-And-Audits.md) lists each report with the question it answers, under Trace Reports In An Audit.

To see who approved and accepted what across the record, list the approvals.

PowerShell:

```powershell
cm governance approvals
```

Bash:

```bash
cm governance approvals
```

To undo an acceptance recorded by mistake, withdraw it.

PowerShell:

```powershell
cm governance accept <tag> <commit> --withdraw
```

Bash:

```bash
cm governance accept <tag> <commit> --withdraw
```

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Commit <commit> is not a finding of the audit of <tag>` | The commit or the design finding's id is misspelled, or no finding of the release has it | Copy the commit from the `Commit` column of `cm governance findings` |
| `date <day> is not year-month-day` | The due date is written another way | Write it as `2026-10-20` |
| `Give --by and --reason, or --withdraw` | The accept command lacks the name or the reason | Add both |
| `has no acceptance to withdraw` | The finding was not accepted | None needed |
| `is not an earlier release of` | The tag after `--since` is the release itself, or one it does not reach | Give a tag the release was built on top of |
| `so the release adds no commit to it` | The tag after `--since` is on the release's own commit | Give a tag on an earlier commit the release was built on top of |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the tag | Run the tag load |
| `No tags load has run; run cm record load tags` | The tag load has not run | Run the loads of work items, code, and tags |
| `The tag <tag> is in <unnamed-repository>, which the settings file does not name; name it under code.repositories` | The tag's repository is not in the settings file, and the audit has no branch to judge it on. `cm release audit` exits 2. The findings, assign, and accept commands exit 2 too | Name the repository under `code.repositories`, as [Settings File](../Reference/Settings-File.md) describes, and run the command again |
| `No commits of <repository> on <integration-branch> in the store; run cm record load code` | The code load has not read the branch of the repository the tag is in. `cm release audit` exits 2. The findings, assign, and accept commands exit 2 too | Run the code load, then run the command again |
