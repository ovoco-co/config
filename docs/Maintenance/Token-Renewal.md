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

Bash:

```bash
export <token-variable>=<token>
```

The command prints no line. Then the other places the token can be.

| Place | Action |
| --- | --- |
| Your Windows account | Open Edit environment variables for your account, select the token variable, select Edit, and paste the token |
| The scheduled checks' service account | Set the variable. See Schedule on [Scheduled Checks](../Configuration/Scheduled-Checks.md). |
| Each pipeline with the build's token: the pull request build, the ATC pipeline, the media build, and a deploying pipeline with the gate | Open Pipelines, the pipeline, Edit, then Variables, select `cm-token`, replace its value with the new token, leave Keep this value secret selected, and select Save |

### Check

Run a command that reads the server, and queue a build of each pipeline whose variable you changed.

PowerShell:

```powershell
cm record fields Feature
```

Bash:

```bash
cm record fields Feature
```

The kit prints the Feature type's fields, and each build's kit steps pass.

## Old Token

On the Personal access tokens page, select the old token and select Revoke, so a copy of it left in a file or a window is of no use.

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

## Untested

Making a token, setting it in each place, and revoking the old one are the CM Lead's alone, so New Token and Old Token were not run. The pipelines' `cm-token` variable is a secret she sets. A renewal of her token would prove the page: the check passes with the new token, a build of each pipeline passes, and the old token's row is gone.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `refused the credential (401)`, after the renewal | A place still has the old token, or the new token lacks a scope | Set the new token in that place, or compare its scopes with the old one's |
| `refused the credential (401)` in a build | The pipeline's `cm-token` still has the old token | Replace the variable's value on that pipeline |
| `Environment variable CM_TOKEN is not set`, in a scheduled run | The service account's variable was removed, not replaced | Set it again for the service account |
