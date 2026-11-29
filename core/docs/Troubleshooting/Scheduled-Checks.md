# Scheduled Checks

This page says how to read a scheduled run's result and what to do when it fails. The configuration management lead and the analyst read it, after the lead sets up the run on the Configuration part's [Scheduled Checks](../Configuration/Scheduled-Checks.md). Setting up and changing the schedule stay on that page. After reading it, you can fix a failed scheduled run.

## Failed Run

Read the last run's result each morning, or have your site's monitoring read it. The result is the script's exit code: `0` where each commit passes, `1` where a commit needs a person, and `2` where a load could not run.

PowerShell:

```powershell
schtasks /Query /TN "cm checks" /V /FO LIST | Select-String "Last Run Time|Last Result"
```

Git Bash:

```bash
MSYS_NO_PATHCONV=1 schtasks /Query /TN "cm checks" /V /FO LIST | grep -E "Last Run Time|Last Result"
```

The command shows the time of the last run and its result. Before the task's first run, `Last Run Time` reads `11/30/1999 12:00:00 AM` and `Last Result` reads `267011`, which is Windows' code for a task that has not run yet. On a result of 1, read the branch list in the newest report under `output/reports`, and act on each row that does not pass. See Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md). On 2, read the load's report for the reason, such as an expired token. See [Token Renewal](../Maintenance/Token-Renewal.md). A run whose report is missing from the reports folder stopped before its first load, such as when the token variable is missing from the account the task runs as.
