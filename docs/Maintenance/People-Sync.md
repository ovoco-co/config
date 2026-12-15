# People Sync

Read the accounts in the project's groups on Azure DevOps Server, and bring the groups and the CMDB's person records in line with the people on the team. The configuration management lead does this when a person joins the project, leaves it, or changes groups. The project administrator changes a group's members on the server.

The load only reads the server. It keeps each account's display name, its unique name, and the groups it is a direct member of, and those three alone.

The accounts stay in the store on this computer. `cm record export` leaves the record types `account` and `group_member` out, unless `--type` names them. See [Record Export Files](../Reference/Record-Export-Files.md).

## Before You Begin

- A terminal in cm-kit's workspace folder. See [Workspaces](../Installation/Workspaces.md).
- A token with the scope Identity (Read), set in the terminal. See Token on [Tokens](../Installation/Tokens.md).
- Membership of Project Administrators, for a change to a group's members.
- The CMDB module installed and started in the workspace, where the team keeps person records in the CMDB. See [Workspaces](../Installation/Workspaces.md).

## Load

### First Load

Run the load once after [Server Project](../Configuration/Server-Project.md), so the store has the accounts to compare each reading after it with.

PowerShell:

```powershell
cm record load people
```

Git Bash:

```bash
cm record load people
```

The first load lists each account under `Added`, since the store reads each one for the first time. This example is a project with two accounts.

```text
Load people, 2026-11-13T05:06:12Z to 2026-11-13T05:06:12Z
Read: group 24, account 2, membership 3
Added: 2
  EXAMPLE\ana.diaz (Ana Diaz): Contributors, Team Leads
  EXAMPLE\lee.park (Lee Park): Readers
Changed: 0
No longer on the server: 0
```

An account's line starts with its unique name, the domain and the sign-in name the server has for it. The name in brackets is the display name, and the groups follow the colon.

### Load After A Change

Run the same command after a person joins, leaves, or changes groups. To see the differences and leave the store as it was, add `--dry-run`.

PowerShell:

```powershell
cm record load people --dry-run
```

Git Bash:

```bash
cm record load people --dry-run
```

The load compares the server with the reading in the store, and names each account that differs.

```text
Load people, 2026-11-20T14:00:03Z to 2026-11-20T14:00:04Z
Dry run: nothing written
Read: group 24, account 2, membership 3
Added: 1
  EXAMPLE\kim.vale (Kim Vale): Contributors
Changed: 1
  EXAMPLE\ana.diaz (Ana Diaz): joined DBA; left Team Leads
No longer on the server: 1
  EXAMPLE\lee.park (Lee Park): was in Readers
```

A load that finds the server as the store has it reads `Added: 0`, `Changed: 0`, and `No longer on the server: 0`. The load exits 0 whatever it names. It writes its report to `output/reports/people-<time>.json` in the workspace folder, where `<time>` is when the load ran. A dry run shows the same lines and leaves `output/reports` as it was.

## Differences

### Groups Read

The load reads the groups of the project. A team's group, such as `<project> Team`, is one of them.

It records an account under a group it is a direct member of. The load reads each group's own members, and stops there. A person in a team's group that is in Contributors reads as in the team's group alone. The server's page for the group shows the groups it is in, under Member of.

A build service's account in a group is listed too, with `Build` as its domain.

### Lines

| Line | Reading | Action |
| --- | --- | --- |
| `Added` | An account in a group of the project, read for the first time | Check the person is one the lead named, and that the groups are theirs. Then add the person to the CMDB |
| `Changed`, with `joined` | The account joined the group the line names | Check the lead asked for the move. A group that approves, such as the product owners' group, gives the account a vote the kit counts |
| `Changed`, with `left` | The account left the group the line names | Check the group still has the members it needs. A group that approves pull requests needs a member besides the author |
| `Changed`, with `display name was` | The server shows another name for the account | Where the settings file lists the person by name on an `approvers` or `board` line, give the account there in place of the name. Change the person's Name in the CMDB |
| `No longer on the server` | The account left the last group of the project it was in | Check the person left. Then end the person's records in the CMDB |

The kit counts an approval where the `approvers` line gives the account of the person who made the move, or the name the server showed for that account at the move. A rename leaves the account the same, so an account on the line keeps counting the person's moves. See the line on [Settings File](../Reference/Settings-File.md).

## Server Groups

Change a group's members on the server when the load shows an account in a wrong group, or when the project lacks a person. You need membership of Project Administrators.

### Added Member

1. Open the project in your browser, and select Project settings at the bottom left.

2. Under General, select Permissions. If the menu has no Permissions, select Security. The page lists the project's teams and groups.

3. Select the group in the list.

4. Select the Members tab. The tab lists each member's name and account.

5. Select `Add...` above the list. The Add users and groups dialog opens.

6. Type the person's sign-in name in the box. The page lists the accounts that match under the box.

7. Select the person in that list. The person's name is in the box, with an X beside it.

8. Select Save changes. The dialog closes.

9. Select the group in the list again, then the Members tab. The person's row is in the list.

### Removed Member

1. Open the group's Members tab, by steps 1 to 4 of Added Member.

2. Move the mouse over the person's row. Remove shows at the end of the row.

3. Select Remove. The person is out of the group. The row stays in the list in grey, and Remove reads Undo. Select Undo only to put the person back.

4. Select the group in the list again, then the Members tab. The row is gone.

A person who leaves the team comes out of each group the report names for them. Members on [Server Project](../Configuration/Server-Project.md) says which groups a person needs.

Run the load again. The report names the account with the change you made.

## Role Change

Do this when a different person takes over a role. A role is held in one of three places: a group on the server, a line in the settings file, or the name on a recorded decision. Changes already approved and decisions already recorded keep the earlier person's name.

### Group Member

These roles are groups on the server. Each has a line in the settings file that names its group.

- Product owner. The line is `approver_group` in the `work_tracking` section.
- Team lead. The line is `team_lead_group` in the `code` section.
- Project lead. The line is `project_lead_group` in the `code` section.
- A person who tags releases. The line is `tag_groups` in the `code` section.
- A reviewer of some files. The line is `group` in a `policies.required_reviewers` section.

1. Add the person who takes over to the role's group. See Server Groups.

2. Take the earlier person out of the group.

3. Run the load again.

   PowerShell:

   ```powershell
   cm record load people
   ```

   Git Bash:

   ```bash
   cm record load people
   ```

   The report names both accounts with the change you made.

The settings file stays as it is, since it names the group and not the person.

### Some Roles Kept (only when the person gives up some of several roles)

Take the person out of the group of each role they give up. Leave the person in the groups of the roles they keep. The load's report lists each account with its groups, so read the person's line to check.

### Approvers Line (only when the settings file names approvers)

Your settings file can name the people who may approve, on an `approvers` line. The line can be in the `work_tracking` section, in a repository's table, or in both. Do this for each `approvers` line that has the earlier person's name.

1. Add the name of the person who takes over to the line.

2. Keep the earlier person's name on the line. The kit counts an approval only from a person on the line. If you take the name off, each change that person approved reads `unapproved`.

   ```toml
   approvers = ['SITE\pat.lee', 'SITE\k.osei']
   ```

3. List the branch. The changes the earlier person approved still read `authorized`.

   PowerShell:

   ```powershell
   cm change list
   ```

   Git Bash:

   ```bash
   cm change list
   ```

The earlier person is out of the group, so the server's approval rule refuses a later approval from them.

The `board` line of the `service` section names the change board's members, and the kit reads it the same way. Add the member who takes over, and keep the earlier member's name.

A build reads the settings file it checks out, and not the one in your workspace folder. Bring the changed line to that file with a pull request, so a build counts the same approvals as you do. See Pipeline File on [Pipelines](../Configuration/Pipelines.md).

### Chief Engineer

The chief engineer is not in a group or on a line. The kit records the name you type after `--by` on each decision. From the next decision on, type the name of the person who takes over. Earlier decisions keep the earlier name.

One person can propose an acceptance and another can approve it. So an acceptance that waits for a decision needs no change.

Give the person who takes over the Decision Form under Chief Engineer on [Roles](../Introduction/Roles.md).

### Other Roles

Each other role is a set of permissions on the server, and the kit does not read who has it. Permissions on [Server Requirements](../Reference/Server-Requirements.md) lists each role, its permissions, and the page where each is set. Give the person who takes over the same permissions. Where the table names a group, add the person to the group.

### Unfinished Work

A corrective action and a finding each have an owner. Check for open work under the earlier person's name.

1. List the acceptances. The `Owner` column has each corrective action's owner, and `Action` reads `open` until it is closed.

   PowerShell:

   ```powershell
   cm governance settled
   ```

   Git Bash:

   ```bash
   cm governance settled
   ```

2. Tell the chief engineer which open actions the earlier person owns. The kit keeps the owner an acceptance was recorded with. `--reschedule` moves the due day and leaves the owner.

3. To record another owner, withdraw the acceptance and propose it again with that owner. The chief engineer approves it again. Its commits read flagged between the two. See Acceptance on [Governance](../User-Guide/cm-kit/Governance.md).

4. For a finding of a release, run `cm governance assign` again with the owner who takes over. See Baseline Audit on [Releases](../User-Guide/cm-kit/Releases.md).

### Tokens And Accounts

A token acts as the account that made it. A build that uses the earlier person's token fails once that account is closed or the token ends. Make a token from the account that takes over, and give it to the pipeline. See Two Tokens on [Pipelines](../Configuration/Pipelines.md).

The build agent's service runs as a Windows account. If it runs as the earlier person's own account, have it run as another account. See [Build Agent](../Configuration/Build-Agent.md).

## CMDB Workbook

Bring the load's differences to the CMDB with two commands. cm-kit writes its two account files, and the CMDB module proposes the person records from them in a workbook. The CMDB module's pages have the steps in full. See its User Guide, Exchange, cm-kit Accounts.

### Account Files

Write the two account files, in cm-kit's workspace folder. The export writes them only where `--type` names them.

PowerShell:

```powershell
cm record export --type account --type group_member
```

Git Bash:

```bash
cm record export --type account --type group_member
```

The export shows a row for `account.csv` and a row for `group_member.csv`, each with its count of records. It writes them in `output/records` under the workspace folder. That folder is `<records-folder>` in the next command, written in full.

```text
Record type   File              Rows
account       account.csv       26
group_member  group_member.csv  42
```

Its last line names the `manifest.json` it wrote beside `account.csv` and `group_member.csv`.

### Proposed Records

Have the CMDB module propose the person records, in the same workspace folder, `<workspace-folder>`. `<workbook-file>` is the workbook the command makes, such as `people.xlsx`.

PowerShell:

```powershell
Set-Location <workspace-folder>
cm cmdb exchange people <records-folder> --out <workbook-file>
```

Git Bash:

```bash
cd <workspace-folder>
cm cmdb exchange people <records-folder> --out <workbook-file>
```

The command shows what it read, the records it proposes, and the records it lists for you to end. It writes the workbook alone, and the records stay as they were until the read. Its last line names the workbook. This example leaves out the lines that name each record.

```text
Read account.csv: 26 accounts. Read group_member.csv: 42 memberships
Actual Person proposed: 26
Account Access proposed: 26
Wrote people.xlsx; review the proposed rows, then run cm cmdb workbooks read people.xlsx
```

Review the workbook, then take it in with `cm cmdb workbooks read <workbook-file>`. The CMDB module's pages have both under cm-kit Accounts, as Review and Workbook Read. A proposed `Account Access` row has the person, the domain, and the sign-in name. Choose its `accountType` and `accountStatus` from the lists the workbook offers in those columns, and fill `grantedDate` where you know it. The read writes the CMDB module's data files, and the records reach the CM database with its next load.

### Lines In The Workbook

| Line of the load | The CMDB module's command | Your part |
| --- | --- | --- |
| `Added` | It proposes an `Actual Person` row for each display name that the person records lack as a Name. It proposes an `Account Access` row with the person in `accountFor` and the sign-in name in `accountName` | Review each proposed row, and fill the person's other values |
| `No longer on the server` | It lists the account's record under `In the records and not in the export`, for you to end | Write the day the account ended in the row's `expirationDate`, and choose its status. For a person who left the team, give the person's Fills Post its `endDate` |
| `Changed`, with `display name was` | It proposes a person named for the display name the server has, since it compares by Name | By hand: change the person's Name on the `Actual Person` sheet, and delete the proposed row of that name |

CMDB records one Account Access for an account, and the server keeps the groups. So a `joined` or `left` line stays on the server, and the groups the command shows after `in` are for you to read.

## Examples

On the development computer, the load ran for the first time in the workspace of the project `Proto`, `C:\cm\projects\proto-workspace`. The project had two accounts. The server gives the computer's name as their domain, written `EXAMPLE` here. The dry run listed both under `Added` and left `output\reports` as it was, and the load showed the same lines.

```text
Load people, 2026-11-14T16:06:30Z to 2026-11-14T16:06:31Z
Read: group 15, account 2, membership 11
Added: 2
  EXAMPLE\cm-lead (cm-lead): Build Engineers, Configuration Management, DBA, Product Owners, Project Administrators, Proto Team, Team Leads
  EXAMPLE\ProjectLead (ProjectLead): Contributors, DBA, Project Leads, Team Leads
Changed: 0
No longer on the server: 0
```

The load wrote `output\reports\people-20261114-160630.json`. The dry run after it read `Added: 0`, `Changed: 0`, and `No longer on the server: 0`. `cm record status` then read `account` 2 and `group_member` 11.

`cm record export --type account --type group_member` wrote `account.csv` and `group_member.csv`.

```text
Record type   File              Rows
account       account.csv       2
group_member  group_member.csv  11
Wrote C:\cm\projects\proto-workspace\output\records\manifest.json
```

In the system's workspace, `C:\cm\projects\cm-workspace`, the load ran with a token that had the scope Identity (Read) alone. Its first run read `Added: 0`, `Changed: 0`, and `No longer on the server: 0`. Three changes were then made on the project's Security page. One account was taken out of Team Leads. Another, in Readers alone, was taken out of Readers. A third was added to Integration Test. The dry run and the load then named each change.

```text
Load people, 2026-11-14T21:27:49Z to 2026-11-14T21:27:49Z
Read: group 24, account 25, membership 41
Added: 0
Changed: 2
  EXAMPLE\dev1-wc (dev1-wc): joined Integration Test
  EXAMPLE\lead-wc (lead-wc): left Team Leads
No longer on the server: 1
  EXAMPLE\cm-reader (cm-reader): was in Readers
```

The three changes were undone on the Security page, and the load named each again.

```text
Added: 1
  EXAMPLE\cm-reader (cm-reader): Readers
Changed: 2
  EXAMPLE\dev1-wc (dev1-wc): left Integration Test
  EXAMPLE\lead-wc (lead-wc): joined Team Leads
No longer on the server: 0
```

The next load read `Added: 0`, `Changed: 0`, and `No longer on the server: 0`, and `cm record status` read `account` 26 and `group_member` 42. `cm cmdb exchange people` then proposed one person and one account, and read `Already recorded: 25`.

## Check

Run the load again after the changes.

PowerShell:

```powershell
cm record load people
cm record status
```

Git Bash:

```bash
cm record load people
cm record status
```

The load reads `Added: 0`, `Changed: 0`, and `No longer on the server: 0`. The status has a row `account` with the count of accounts, and a row `group_member` with the count the load's `Read` line gives as `membership`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN` | Credential Manager has no token for your account, and the terminal has no variable | Store the token. See Stored Token on [Tokens](../Installation/Tokens.md). |
| `refused the credential (401)` | The token is wrong or expired, or it lacks the scope Identity (Read) | Make a token with the scope, or renew it. See [Token Renewal](Token-Renewal.md) |
| `Settings file names no work_tracking.collection`, or `work_tracking.project` | The settings file lacks the line | Add the line. See [Settings File](../Reference/Settings-File.md) |
| `No record store` | The terminal is in another folder than the workspace folder, or the store is yet to be made | Run `cm record create`, or go to the workspace folder |
| The first load after an upgrade lists each account under `Added` | This load is the store's first reading of the accounts | Leave it. The next load compares with this one |
| A person on the team is missing from the lines | The account is outside the project's groups, or it is in a group that is a member of a project group | Add the account to a group of the project. See Server Groups |
| `record.db is in use by another run` | Another command has the store open | Wait for it to end, and run the load again |
