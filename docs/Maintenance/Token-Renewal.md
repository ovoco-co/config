# Token Renewal

Replace a personal access token before it expires. A token stops on the day chosen when it was made, and the server sends the kit no warning. From that day a kit command prints `refused the credential (401)`, the same message a wrong token gets, and each build that uses it fails. The configuration management lead renews each token a few days before its day, with the pipeline engineer for the builds' token. The token's row on the Personal access tokens page shows the day it expires.

## New Token

### Token

Make the new token, with the same scopes as the one it replaces. See Token on [Tokens](../Installation/Tokens.md). The Personal access tokens page lists each token with its name, its scopes, and its day. Copy the new token's text when the server shows it, since it shows it once.

### Places It Is Set

Put the new token in each place the old one was set. Set the variable again in each terminal that has it open, or open a new terminal.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
```

Git Bash:

```bash
export <token-variable>=<token>
```

The command prints no line. Then the other places the token can be.

| Place | Action |
| --- | --- |
| Your Windows account | Open Edit environment variables for your account, select the token variable, select Edit, and paste the token |
| The scheduled checks' service account | Set the variable. See Schedule on [Scheduled Checks](../Configuration/Scheduled-Checks.md). |
| Each pipeline with the build's token: the pull request build, the ATC pipeline, the media build, and a deploying pipeline with the gate | Open Pipelines, the pipeline, Edit, then Variables, select `cm-token`, and replace its value with the new token. Keep this value secret stays selected. Select OK, then Save. The page shows `Changes applied to the pipeline for all runs` |

### Check

Run a command that reads the server, and queue a build of each pipeline whose variable you changed.

PowerShell:

```powershell
cm record fields Feature
```

Git Bash:

```bash
cm record fields Feature
```

The kit prints the Feature type's fields, and each build's kit steps pass.

## Old Token

On the Personal access tokens page, select the box at the end of the old token's row, then Revoke above the list. The page asks `Are you sure you want to revoke the following token:` with the token's name. Select Revoke. A copy of the token left in a file or a window is then of no use, and its row is gone from the list of active tokens.

## Examples

On the development computer, the build's token was renewed. The old token had the scopes Work Items (Read and write) and Code (Read), and was the `cm-token` variable of each pipeline of the `CM-System`, `Proto`, and `Mission-Planning` projects. A new token with the same scopes was made on the Personal access tokens page.

The new token was set on the deploying pipeline of `Proto` on its Variables page, with OK, then Save. The page showed `Changes applied to the pipeline for all runs`. The other pipelines got it through the server's REST call for pipeline definitions.

A build of each pipeline was queued on its integration branch, and the media build on a release tag. Each kit step read the server with the new token, and no log had `refused the credential (401)`.

| Pipeline | Build | Kit steps |
| --- | --- | --- |
| `Proto`, the deploying pipeline | 2153 | The gate read the commit `authorized`, and the deploy step ran |
| `Proto ATC build` | 2154 | The kit's install and gate steps passed |
| `Proto media build`, on a release tag | 2156 | The release check printed `The release may ship` |
| `CM-System ATC build` | 2157 | The kit's install and gate steps passed |
| `Route-Planner ATC build` | 2158 | The kit's install and gate steps passed |
| `Data-Viewer pull request build` | 2159 | The kit's install and gate steps passed |
| `Workflow-Control pull request build` | 2160 | The kit's install and gate steps passed |
| `Mission-Planning pull request build` | 2161 | The gate read the branch and stopped on its commits that read `unlinked`, which no change of token affects |

The old token was revoked. The page asked for the confirmation with the token's name, and the token's row left the list of active tokens.

![The confirmation the Personal access tokens page shows before it revokes a token](../../src/setup/examples/screenshots/revoke-a-token-confirmation.png)

## Check

Run a command that reads the server, and queue a build of each pipeline whose variable you changed.

PowerShell:

```powershell
cm record fields Feature
```

Git Bash:

```bash
cm record fields Feature
```

The kit prints the Feature type's fields, and each build's kit steps pass.

## Old Token

On the Personal access tokens page, select the box at the end of the old token's row, then Revoke above the list. The page asks `Are you sure you want to revoke the following token:` with the token's name. Select Revoke. A copy of the token left in a file or a window is then of no use, and its row is gone from the list of active tokens.

## Examples

On the development computer, the token in use was not renewed, since making and revoking a token is the CM Lead's alone. The check of New Token ran with it in the system's workspace, `C:\cm\projects\cm-workspace`. `cm record fields Feature` printed the Feature type's fields and exited 0.

```text
Field                      Reference name                         Allowed values
Activated By               Microsoft.VSTS.Common.ActivatedBy
Activated Date             Microsoft.VSTS.Common.ActivatedDate
...
```

## Check

The new token's row shows its new day. A load, `cm record fields Feature`, and each build run with it, and the old token's row is gone from the page.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `refused the credential (401)`, after the renewal | A place still has the old token, or the new token lacks a scope | Set the new token in that place, or compare its scopes with the old one's |
| `refused the credential (401)` in a build | The pipeline's `cm-token` still has the old token | Replace the variable's value on that pipeline |
| `Environment variable CM_TOKEN is not set`, in a scheduled run | The service account's variable was removed, not replaced | Set it again for the service account |
