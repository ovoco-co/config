# Test Accounts

The worked example runs each step signed in as the account that has the role. This page lists those accounts, the groups and teams each is in on the server, and what each can do on the repositories. Use it as a pattern for your own test accounts.

## Accounts

The accounts are local Windows accounts on the computer that runs the evaluation server. Each has `CM worked example` as its description. They share one test password, which is kept outside the repository with the setup's other passwords.

| Account | Role | Groups and teams on the server |
| --- | --- | --- |
| `Artist` | Configuration management lead | Configuration Management, Project Administrators |
| `ProjectLead` | Project lead in the earlier steps | Project Leads |
| `cm-projlead` | Project lead | Project Leads |
| `cm-chief` | Chief engineer | Chief Engineers |
| `cm-build` | Build engineer | Build Engineers |
| `cm-rte` | Release train engineer | Release Train Engineers |
| `cm-prodmgr` | Product management | Product Management |
| `cm-architect` | Lead architect | Architects |
| `cm-reqdev` | Requirements developer | Requirements Developers |
| `cm-dba1` | DBA group member | DBA |
| `cm-dba2` | DBA group member | DBA |
| `cm-testlead` | Test lead | Integration Test |
| `cm-security` | Product security | Product Security |
| `cm-reader` | Reader | Readers |
| `cm-ops1` | Operations | Operations |
| `owner-rp` | Product owner of Route-Planner | Route-Planner Team, Product Owners |
| `lead-rp` | Team lead of Route-Planner | Route-Planner Team, Team Leads |
| `scrum-rp` | Scrum master of Route-Planner | Route-Planner Team |
| `dev1-rp` | Developer of Route-Planner | Route-Planner Team |
| `dev2-rp` | Developer of Route-Planner | Route-Planner Team |
| `owner-dv` | Product owner of Data-Viewer | Data-Viewer Team, Product Owners |
| `lead-dv` | Team lead of Data-Viewer | Data-Viewer Team, Team Leads |
| `dev1-dv` | Developer of Data-Viewer | Data-Viewer Team |
| `owner-wc` | Product owner of Workflow-Control | Workflow-Control Team, Product Owners |
| `lead-wc` | Team lead of Workflow-Control | Workflow-Control Team, Team Leads |
| `dev1-wc` | Developer of Workflow-Control | Workflow-Control Team |

## Teams

Route-Planner Team, Workflow-Control Team, Operations, Architects, Requirements Developers, Release Train Engineers, Product Management, and DBA are in Contributors. Integration Test and Product Security are in Readers.

Data-Viewer Team is in neither group. It has `Read`, `Contribute`, `Create branch`, and `Contribute to pull requests` on Data-Viewer alone, and its own area path. Its members cannot see the other repositories or their work items.

Each team has an area path of its own name. The Route-Planner, Data-Viewer, and Workflow-Control teams have the sprints of `PI 26.4`.

## Rights On The Repositories

The server reports what an account may do on a repository through its permissions interface. Signed in as each account, the server gives these rights.

| Account | Route-Planner | Data-Viewer |
| --- | --- | --- |
| `dev1-rp` | Read, contribute, and branch. No tag, no force push, and no bypass of policies | The same |
| `dev1-dv` | No right. The server answers as if the repository and its commits did not exist | Read and contribute |
| `lead-rp`, `owner-rp`, `cm-chief` | Read, contribute, and branch. No tag | The same |
| `cm-build` | Read, contribute, branch, and tag | The same |
| `cm-reader`, `cm-testlead` | Read alone | Read alone |

## Account Setup

Make an account in a PowerShell window opened as administrator. Put the test password in place of `<test-password>`.

PowerShell:

```powershell
$password = ConvertTo-SecureString '<test-password>' -AsPlainText -Force
New-LocalUser -Name 'dev1-rp' -Password $password -Description 'CM worked example' -PasswordNeverExpires
```

The server knows a Windows account once the account is in one of its groups. Add it with the server's own tool, on the server's computer. Put the computer's name in place of `<computer>`.

PowerShell:

```powershell
& 'C:\Program Files\Azure DevOps Server 2022\Tools\TFSSecurity.exe' /g+ '[CM-System]\Team Leads' 'n:<computer>\lead-rp' /collection:http://172.25.224.1/DefaultCollection
```

Before that, the account's sign-in answers `401`. Add a developer to a line's team under Project settings, then Teams.

## Rights Check

Check an account's rights again after a change to a group or a right. Run this from Windows PowerShell, signed in as the account. It reads the project's list of repositories and changes no setting.

PowerShell:

```powershell
$credential = Get-Credential dev1-dv
Invoke-RestMethod -Credential $credential -Uri 'http://172.25.224.1/DefaultCollection/CM-System/_apis/git/repositories?api-version=7.0' | Select-Object -ExpandProperty value | Select-Object name
```

For `dev1-dv` the list shows `Data-Viewer` alone. For `dev1-rp` it shows each repository of the project.

## Account Removal

Remove the worked example's accounts in a PowerShell window opened as administrator.

PowerShell:

```powershell
Get-LocalUser | Where-Object Description -eq 'CM worked example' | Remove-LocalUser
```

The server keeps each removed account in its groups until you take it out under Project settings, then Permissions.
