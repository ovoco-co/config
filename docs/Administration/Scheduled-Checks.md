# Scheduled Checks

Have the computer run the loads and the branch check each day, and report a failed run. The configuration management lead does this once in each domain.

## Steps

### Record The Control Day First (A/B)

Record the control day, so the check's exit code reads only the commits the rule governs. For the commands, see [Record The Control Change](../Tasks/Record-The-Control-Change.md).

### Write The Check Script (A/B)

Write the script of the loads and the check. For the commands, see [Run The Checks On A Schedule](../Tasks/Run-The-Checks-On-A-Schedule.md).

### Run The Script By Hand (A/B)

Run the script once from the workspace folder. For the commands, see [Run The Checks On A Schedule](../Tasks/Run-The-Checks-On-A-Schedule.md).

### Give The Schedule's Account The Token (A/B)

Give the account the schedule runs as its `CM_TOKEN`. For the commands, see [Run The Checks On A Schedule](../Tasks/Run-The-Checks-On-A-Schedule.md).

### Add The Script To The Scheduler (A/B)

Add the script to the scheduler. For the commands, see [Run The Checks On A Schedule](../Tasks/Run-The-Checks-On-A-Schedule.md).

### Report A Failed Run (A/B)

Have the scheduler report a run that ends with a code other than 0. For the commands, see [Run The Checks On A Schedule](../Tasks/Run-The-Checks-On-A-Schedule.md).
