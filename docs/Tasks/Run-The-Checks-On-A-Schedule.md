# Run The Checks On A Schedule

Have the computer load the record and run the branch check at a set time, so a problem is found on the day it appears. The configuration management lead sets this up once. The lead also sets the reporting schedule, which is the set of days on which the status reports of [Produce A Status Report](Produce-A-Status-Report.md) are run, and the script can run those reports too, as Check says. A check reads the store, so the script loads the record first. [Baselines And Audits](../Concepts/Baselines-And-Audits.md) lists the checks.

## Prerequisites

- The kit installed, and the workspace folder with its settings file and store.
- A personal access token with the scopes Work Items (Read) and Code (Read), for the account the schedule runs as.
- A scheduler on the computer, such as Task Scheduler on Windows or cron on Linux.

## Steps

1. Make a script file with these lines. `<kit-env>` is the folder of the kit's virtual environment, and `<workspace-folder>` is the workspace folder. The script names the kit by its full path, since a scheduled job has no activated environment. Save it in the workspace folder, as `cm-checks.ps1` for PowerShell or `cm-checks.sh` for Bash.

   PowerShell:

   ```powershell
   $cm = "<kit-env>\Scripts\cm"
   & $cm --workspace "<workspace-folder>" record load work-items
   if ($LASTEXITCODE -ge 2) { exit 2 }
   & $cm --workspace "<workspace-folder>" record load code
   if ($LASTEXITCODE -ge 2) { exit 2 }
   & $cm --workspace "<workspace-folder>" change list
   exit $LASTEXITCODE
   ```

   Bash:

   ```bash
   cm="<kit-env>/bin/cm"
   "$cm" --workspace "<workspace-folder>" record load work-items
   [ $? -ge 2 ] && exit 2
   "$cm" --workspace "<workspace-folder>" record load code
   [ $? -ge 2 ] && exit 2
   "$cm" --workspace "<workspace-folder>" change list
   ```

   The script stops with exit code 2 when a load could not run, such as when the token has expired. That way it does not go on to check a store that is out of date. Otherwise it ends with the exit code of the branch check, which is 1 when a commit needs a person. A load that ran and ends with code 1 has loaded the record and named an item in its report, such as a work item deleted on the server. The script goes on from it, so read the load reports under `output/reports` now and then.

2. Run the script once by hand, with the terminal in the workspace folder and the token in the `CM_TOKEN` environment variable. `<token>` is the token's text.

   PowerShell:

   ```powershell
   $env:<token-variable> = "<token>"
   .\cm-checks.ps1
   ```

   Bash:

   ```bash
   export <token-variable>=<token>
   sh cm-checks.sh
   ```

   The kit prints both load reports, then the branch list.

3. Give the account the schedule runs as the `CM_TOKEN` variable. Keep the token out of the script file. On Windows, set the variable for your account in the System Properties, under Environment Variables, where it lasts across sessions. On Linux, cron reads no profile, so put a line that reads `export CM_TOKEN=`, then the token, in a file that only your account can read. `<token-file>` is that file's path.

4. Add the script to the scheduler. These lines run it each day at 6:00 AM. On Windows the task runs while you are signed in. On Linux, add the line with `crontab -e`.

   PowerShell:

   ```powershell
   schtasks /Create /TN "cm checks" /TR "powershell.exe -NoProfile -ExecutionPolicy Bypass -File <workspace-folder>\cm-checks.ps1" /SC DAILY /ST 06:00
   ```

   Bash:

   ```bash
   0 6 * * * . <token-file>; sh <workspace-folder>/cm-checks.sh
   ```

   On Windows, `schtasks /Query /TN "cm checks" /V /FO LIST` shows the time of the last run and its result, which is the script's exit code.

5. Have the scheduler tell you when the script ends with a code other than 0, by the means your scheduler has. Record the control day first, as [Record The Control Change](Record-The-Control-Change.md) shows. Without it the commit that started the repository reads `unauthorized`, and the script ends with 1 on each run. A commit pushed without a pull request has the same effect until it is accepted, as [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) shows.

## Check

After the scheduled time, `output/reports` in the workspace folder has a load report from that time. Its name has the time in it.

To run another check on the schedule, add its command to the script after the loads. A check that counts days, such as `cm service support` or `cm document deliveries`, counts up to the day its sheet was last loaded, so load the sheet in the script first.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Environment variable CM_TOKEN is not set` | The scheduled account has no token | Set the variable for that account |
| `refused the credential (401)` | The token has expired | Make a new token and set the variable again |
| `record.db is in use by another run` | A person ran a command while the script was writing | Let the next scheduled run go ahead |
| PowerShell refuses to run `cm-checks.ps1` by hand | The computer's execution policy blocks scripts | Start it as the scheduler line does, with `powershell -ExecutionPolicy Bypass -File cm-checks.ps1`, where your site allows it |
