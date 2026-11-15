# Exit Codes

A `cm` command returns a code when it ends, and the table gives what each code means. A script or a pipeline step reads the code to decide whether to go on. [Commands](Commands.md) says which codes each command returns and why.

| Code | Meaning |
| --- | --- |
| 0 | The command ran, and its output has no item for a person to look at |
| 1 | The command ran, and its output lists an item for a person to look at. The gate returns 1 to stop a build. `cm record resume` returns 1 while a page of the walk is not done or has findings, and `cm record restart` returns 1 when you answered other than `yes` |
| 2 | The command could not run. It prints the reason on standard error. `cm intake create` prints its report first, with the line that was refused |

To read the code of the last command, use the line for your shell.

PowerShell:

```powershell
$LASTEXITCODE
```

Git Bash:

```bash
echo $?
```
