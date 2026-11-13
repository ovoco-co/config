# People Sync

Read the accounts in the project's groups on Azure DevOps Server, and bring the groups and the CMDB's person records in line with the people on the team. The configuration management lead does this when a person joins the project, leaves it, or changes groups. The project administrator changes a group's members on the server.

The load only reads the server. It keeps each account's display name, its unique name, and the groups it is a direct member of. It keeps no email address.

The accounts stay in the store on this computer. `cm record export` leaves the record types `account` and `group_member` out, unless `--type` names them. See [Record Export Files](../Reference/Record-Export-Files.md).

## Before You Begin

- A terminal in cm-kit's workspace folder. See [Workspaces](../Installation/Workspaces.md).
- A token with the scope Identity (Read), set in the terminal. See Token on [Tokens](../Installation/Tokens.md).
- Membership of Project Administrators, for a change to a group's members.
- CMDB-kit's workspace and the CM Lead's workbook, where the team keeps person records in the CMDB.

## Load

### First Load

Run the load once after [Server Project](../Configuration/Server-Project.md), so the store has the accounts to compare a later reading with.

PowerShell:

```powershell
cm record load people
```

Bash:

```bash
cm record load people
```

The first load lists each account under `Added`, since the store had none. This example is a project with two accounts.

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

### Later Loads

Run the same command after a person joins, leaves, or changes groups. To see the differences and leave the store as it was, add `--dry-run`.

PowerShell:

```powershell
cm record load people --dry-run
```

Bash:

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

A load with no difference reads `Added: 0`, `Changed: 0`, and `No longer on the server: 0`. The load exits 0 whatever it names. It writes its report to `output/reports/people-<time>.json` in the workspace folder, where `<time>` is when the load ran. A dry run writes no file.

## Differences

### Groups Read

The load reads the groups of the project. A team's group, such as `<project> Team`, is one of them.

It records an account under a group it is a direct member of. Where a group is a member of another group, the load does not follow it. A person in a team's group that is in Contributors reads as in the team's group alone. The server's page for the group shows the groups it is in, under Member of.

A build service's account in a group is listed too, with `Build` as its domain.

### Lines

| Line | Reading | Action |
| --- | --- | --- |
| `Added` | An account in a group of the project that the store did not have | Check the person is one the lead named, and that the groups are theirs. Then add the person to the CMDB |
| `Changed`, with `joined` | The account is in a group it was not in | Check the lead asked for the move. A group that approves, such as the product owners' group, gives the account a vote the kit counts |
| `Changed`, with `left` | The account is out of a group it was in | Check the group still has the members it needs. A group that approves pull requests needs a member besides the author |
| `Changed`, with `display name was` | The server shows another name for the account | Change the name where the settings file lists it, on an `approvers` line. Change the person's Name in the CMDB |
| `No longer on the server` | The account is in no group of the project | Check the person left. Then end the person's records in the CMDB |

The kit counts an approval by the name the server shows. So a display name on an `approvers` line of the settings file has to read as the report's line does. [Settings File](../Reference/Settings-File.md) gives the line.

## Server Groups

Change a group's members on the server, where the load shows an account in a wrong group or a person the project lacks. Open the project, select Project settings at the bottom left, then Permissions. Open the group, select its Members tab, then Add, and add the person. To take a person out, remove them on the same tab.

A person who leaves the team comes out of each group the report names for them. Members on [Server Project](../Configuration/Server-Project.md) says which groups a person needs.

Run the load again. The report names the account with the change you made.

## CMDB Workbook

Copy each difference into the CM Lead's workbook by hand, and take the workbook in with CMDB-kit. CMDB-kit has no command that reads the load's report. See CMDB-kit's manual, User Guide, Workbooks, Workbook Round.

| Line | Sheet | Entry |
| --- | --- | --- |
| `Added` | Actual Person | A row for the person, where the sheet lacks one. See CMDB-kit's manual, Introduction, Everyday Records, Team Member |
| `Added` | Account Access | A row with the person in `accountFor` and the unique name in `accountName` |
| `Changed`, with `display name was` | Actual Person | The person's Name, where the team keeps it as the server shows it |
| `No longer on the server` | Account Access | The day the account ended, in `expirationDate`, and the account's status |
| `No longer on the server` | Fills Post | The person's `endDate`, where the person left the team |

A group is not a record of the CMDB, so a `joined` or `left` line needs no entry.

## Untested

- The load ran from Bash, against the evaluation server, with a token with full access. The PowerShell commands were not run on Windows. Run both blocks of Load in a workspace on Windows.
- No run used a token with the scope Identity (Read) alone. Make such a token, and run the dry run with it.
- The CMDB Workbook table was written from CMDB-kit's record types, and no workbook was filled from a report. Fill the two sheets for one person, and take the workbook in.
- Server Groups was not walked on the server's page for a person taken out of a group. Take one account out of a group there, and run the load.
- The `Changed` and `No longer on the server` lines of the example came from the kit's tests. On the server, no account was moved between two loads. Move one account, and run the load.

## Check

Run the load again after the changes.

PowerShell:

```powershell
cm record load people
cm record status
```

Bash:

```bash
cm record load people
cm record status
```

The load reads `Added: 0`, `Changed: 0`, and `No longer on the server: 0`. The status has a row `account` with the count of accounts, and a row `group_member` with the count the load's `Read` line gives as `membership`.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `Environment variable CM_TOKEN is not set` | The terminal has no token | Set the token. See Token on [Tokens](../Installation/Tokens.md) |
| `refused the credential (401)` | The token is wrong or expired, or it lacks the scope Identity (Read) | Make a token with the scope, or renew it. See [Token Renewal](Token-Renewal.md) |
| `Settings file names no work_tracking.collection`, or `work_tracking.project` | The settings file lacks the line | Add the line. See [Settings File](../Reference/Settings-File.md) |
| `No record store` | The workspace folder has no `record.db` | Run `cm record create`, or go to the workspace folder |
| The first load after an upgrade lists each account under `Added` | The store had no reading | None. The next load compares with this one |
| A person on the team is on no line | The account is in no group of the project, or it is in a group that is a member of a project group | Add the account to a group of the project. See Server Groups |
| `record.db is in use by another run` | Another command has the store open | Wait for it to end, and run the load again |
