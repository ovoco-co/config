# People Sync

Read the accounts in the project's groups on Azure DevOps Server, and bring the groups and the CMDB's person records in line with the people on the team. The configuration management lead does this when a person joins the project, leaves it, or changes groups. The project administrator changes a group's members on the server.

The load only reads the server. It keeps each account's display name, its unique name, and the groups it is a direct member of, and those three alone.

The accounts stay in the store on this computer. `cm record export` leaves the record types `account` and `group_member` out, unless `--type` names them. See [Record Export Files](../Reference/Record-Export-Files.md).

## Before You Begin

- A terminal in cm-kit's workspace folder. See [Workspaces](../Installation/Workspaces.md).
- A token with the scope Identity (Read), set in the terminal. See Token on [Tokens](../Installation/Tokens.md).
- Membership of Project Administrators, for a change to a group's members.
- The CMDB module installed, with its workspace, where the team keeps person records in the CMDB. See [Workspaces](../Installation/Workspaces.md).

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
| `Changed`, with `display name was` | The server shows another name for the account | Change the name where the settings file lists it, on an `approvers` line. Change the person's Name in the CMDB |
| `No longer on the server` | The account left the last group of the project it was in | Check the person left. Then end the person's records in the CMDB |

The kit counts an approval by the name the server shows. So a display name on an `approvers` line of the settings file has to read as the report's line does. [Settings File](../Reference/Settings-File.md) gives the line.

## Server Groups

Change a group's members on the server, where the load shows an account in a wrong group or a person the project lacks. Open the project, select Project settings at the bottom left, then Permissions. Some versions of the server name that page Security, under General. Open the group, select its Members tab, then Add. In the Add users and groups dialog, type the person's sign-in name, choose the person from the list, and select Save changes. To take a person out, move the mouse over the person's row on the same tab and select Remove. The page takes the row off at once.

A person who leaves the team comes out of each group the report names for them. Members on [Server Project](../Configuration/Server-Project.md) says which groups a person needs.

Run the load again. The report names the account with the change you made.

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

Have the CMDB module propose the person records, in the CMDB module's workspace folder, `<cmdb-workspace-folder>`. `<workbook-file>` is the workbook the command makes, such as `people.xlsx`.

PowerShell:

```powershell
Set-Location <cmdb-workspace-folder>
cm cmdb exchange people <records-folder> --out <workbook-file>
```

Git Bash:

```bash
cd <cmdb-workspace-folder>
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

In `C:\cm\projects\cmdb-workspace`, `cm cmdb exchange people` read that folder and proposed both people and both accounts.

```text
Read account.csv: 2 accounts. Read group_member.csv: 11 memberships
Actual Person proposed: 2
  cm-lead
  ProjectLead
Account Access proposed: 2
  EXAMPLE\cm-lead for cm-lead, proposed, in Build Engineers, Configuration Management, DBA, Product Owners, Project Administrators, Proto Team, Team Leads
  EXAMPLE\ProjectLead for ProjectLead, proposed, in Contributors, DBA, Project Leads, Team Leads
Already recorded: 0
Not proposed: 0
Groups not recorded: Account Access has no attribute for a group
In the records and not in the export: 0
Wrote people.xlsx; review the proposed rows, then run cm cmdb workbooks read people.xlsx
```

The workbook was deleted before a read, so the system's person records stayed as they were.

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

The account export wrote 25 accounts, and `cm cmdb exchange people` proposed a person and an account for each in `people.xlsx`. In the review, each proposed `Account Access` row took `Development Network` from the list of `accountType`, and `Granted` from the list of `accountStatus`. The read with `--dry-run` named the files it would write, and the read wrote them.

```text
Actual Person: added 25, filled 0 blanks
Account Access: added 25, filled 0 blanks
Actual Person: 65 rows with no Source
Account Access: 3 rows with no Source
Wrote 2 data files in C:\cm\projects\cmdb-workspace\model\data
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
