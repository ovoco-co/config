# Token Renewal

Replace a personal access token before it expires. A token stops on the day chosen when it was made, and the kit learns of it when the server refuses the token. From that day a kit command shows `refused the credential (401)`, the same message a wrong token gets, and each build that uses it fails. The configuration management lead renews each token a few days before its day, with the pipeline engineer for the builds' token. The token's row on the Personal access tokens page shows the day it expires. After this page, each place that had the expiring token has its replacement, and the expiring token is revoked.

## Replacement Token

### Token

Make the replacement token, with the same scopes as the expiring one. See Token on [Tokens](../Installation/Tokens.md). The Personal access tokens page lists each token with its name, its scopes, and its day. Copy the replacement token's text when the server shows it, since it shows it once.

### Places It Is Set

Put the replacement token in each place the expiring token was kept. Store it in Credential Manager first. The command replaces the old token, and each terminal reads the new one.

PowerShell:

```powershell
cmdkey /generic:cm-kit/<token-variable> /user:<token-variable> /pass
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 cmdkey /generic:cm-kit/<token-variable> /user:<token-variable> /pass
```

The next prompt appears when the command ends. Then the other places the token can be.

| Place | Action |
| --- | --- |
| Your Windows account | Store the replacement token in Credential Manager. The command replaces the old one. See Stored Token on [Tokens](../Installation/Tokens.md). |
| The scheduled checks' service account | Store the replacement token for the account. See Schedule on [Scheduled Checks](../Configuration/Scheduled-Checks.md). |
| Each pipeline with the build's token: the pull request build, the ATC pipeline, the media build, and a deploying pipeline with the gate | Open Pipelines, the pipeline, Edit, then Variables, select `cm-token`, and replace its value with the replacement token. Keep this value secret stays selected. Select OK, then Save. The page shows `Changes applied to the pipeline for all runs` |

### Replacement Token Check

Run a command that reads the server, and queue a build of each pipeline whose variable you changed.

PowerShell:

```powershell
cm record fields Feature
```

Git Bash:

```bash
cm record fields Feature
```

The kit shows the Feature type's fields, and each build's kit steps pass.

## Expiring Token

On the Personal access tokens page, select the box at the end of the expiring token's row, then Revoke above the list. The page asks `Are you sure you want to revoke the following token:` with the token's name. Select Revoke. The server then refuses a copy of the token left in a file or a window, and its row is gone from the list of active tokens.

## Examples

On the development computer, the build's token was renewed. The expiring token had the scopes Work Items (Read and write) and Code (Read), and was the `cm-token` variable of each pipeline of the `CM-System`, `Proto`, and `Mission-Planning` projects. A replacement token with the same scopes was made on the Personal access tokens page.

The replacement token was set on the deploying pipeline of `Proto` on its Variables page, with OK, then Save. The page showed `Changes applied to the pipeline for all runs`. The other pipelines got it through the server's REST call for pipeline definitions.

A build of each pipeline was queued on its integration branch, and the media build on a release tag. Each kit step read the server with the replacement token, and a search of each log for `refused the credential (401)` found zero lines.

| Pipeline | Build | Kit steps |
| --- | --- | --- |
| `Proto`, the deploying pipeline | 2153 | The gate read the commit `authorized`, and the deploy step ran |
| `Proto ATC build` | 2154 | The kit's install and gate steps passed |
| `Proto media build`, on a release tag | 2156 | The release check showed `The release may ship` |
| `CM-System ATC build` | 2157 | The kit's install and gate steps passed |
| `Route-Planner ATC build` | 2158 | The kit's install and gate steps passed |
| `Data-Viewer pull request build` | 2159 | The kit's install and gate steps passed |
| `Workflow-Control pull request build` | 2160 | The kit's install and gate steps passed |
| `Mission-Planning pull request build` | 2161 | The gate read the branch and stopped on its commits that read `unlinked`, which a token change leaves as they are |

The expiring token was revoked. The page asked for the confirmation with the token's name, and the token's row left the list of active tokens.

![The confirmation the Personal access tokens page shows before it revokes a token](../../src/setup/examples/screenshots/revoke-a-token-confirmation.png)

## Check

The replacement token's row shows its expiry day. A load, `cm record fields Feature`, and each build run with it, and the expiring token's row is gone from the page.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `refused the credential (401)`, after the renewal | A place still has the expiring token, or the replacement token lacks a scope | Set the replacement token in that place, or compare its scopes with the expiring token's |
| `refused the credential (401)` in a build | The pipeline's `cm-token` still has the expiring token | Replace the variable's value on that pipeline |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN`, in a scheduled run | The service account's stored token was removed, not replaced | Store it again for the account |
