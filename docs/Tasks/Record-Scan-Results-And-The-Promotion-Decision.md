# Record Scan Results And The Promotion Decision

Load the results of a release's security scans, record an exception where one is granted, and record the customer's decision to promote the release. The configuration management lead does this after the product security engineers scan the release. [Release](../Overviews/Release.md) describes the module, and [Release Files](../Reference/Release-Files.md) shows the sheet's layout.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. These commands need no token.
- The release's tag in the store. [Load And Audit A Release](Load-And-Audit-A-Release.md) shows the tag load. That load needs a token.
- The count of findings each scan tool reported, by category, or the SARIF file a scan tool wrote.
- The categories of finding that stop a release, which your security manager can tell you. To name them, add a `release` section to `settings.toml` with a line such as `blocking_categories = ["I", "II"]` for the categories of the sheet, and a line such as `blocking_levels = ["error"]` for the levels of a SARIF file's results. Without a line, a finding in any category of the sheet, or at any level of a SARIF file, stops a release, so you can leave them out to start with. [Settings File](../Reference/Settings-File.md) describes the line.

## Steps

1. Make a sheet of the scan results, with these column names in its first row and one row for a tool and a category. Save it as a CSV file. Where each scan tool wrote a SARIF file, skip the sheet and go to the step that loads a SARIF file. Where some tools wrote SARIF files and others gave you counts, put the counts in the sheet, and load the sheet with the SARIF files in the step that loads a SARIF file.

   ```text
   Tool,Category,Findings,Scanned On
   Static scan,I,0,2026-10-10
   Static scan,II,2,2026-10-10
   ```

2. Load the sheet. `<tag>` is the release's tag, and `<scans-file>` is the path of the CSV file. To try the sheet first, add `--dry-run`.

   PowerShell:

   ```powershell
   cm release scans <tag> <scans-file>
   ```

   Bash:

   ```bash
   cm release scans <tag> <scans-file>
   ```

   The first line reads `Scans of`, then the tag, then `loaded`. The `Kept` line counts the rows in the store for this release after the load, and the `Skipped` line reads `none`. On a dry run the `Kept` line counts the rows a real run would keep. For a sheet with a skipped row, the first line ends `to load` in place of `loaded`, the report has no `Kept` line, and it has the line `Nothing written: correct the skipped rows and load the sheet again`. On a dry run that line reads `A real run would write nothing: correct the skipped rows first`.

3. Where a scan tool wrote its results as a SARIF file, load that file in place of the sheet. `<scans-file>` is the path of the SARIF file. The kit counts the findings at each level. Where more than one tool wrote a SARIF file, give each file's path after the tag in the one command, since one load replaces the release's scan results. Where you also have a sheet of other tools' counts, give its path in the same command. One load takes one sheet at most, with any number of SARIF files.

   PowerShell:

   ```powershell
   cm release scans <tag> <scans-file> --scanned-on <day>
   ```

   Bash:

   ```bash
   cm release scans <tag> <scans-file> --scanned-on <day>
   ```

   `<day>` is the day of the scan, written as year, month, and day with hyphens. Leave `--scanned-on` out where each run in the file has an end time, since such a run keeps its own day. The report has the same lines as for a sheet.

4. Print the state of the release.

   PowerShell:

   ```powershell
   cm release status <tag>
   ```

   Bash:

   ```bash
   cm release status <tag>
   ```

   The kit prints one row each for the scans, the media, and the promotion. The `Scans` row reads `clear` when no finding is in a blocking category of the sheet or at a blocking level of a SARIF file, and `blocked` when one is.

5. Where the scans block the release and the security manager grants an exception, record it. `<name>` is the manager's name, and `<reference>` says where the exception is written down, in quotation marks. Put quotation marks round a name that has a space in it.

   PowerShell:

   ```powershell
   cm release exception <tag> --by <name> --reference <reference>
   ```

   Bash:

   ```bash
   cm release exception <tag> --by <name> --reference <reference>
   ```

   The kit prints `Scan exception for`, the tag, `recorded, by`, and the name.

6. When the customer decides to promote the release, read the findings first. The kit records a promotion decision only for a release whose baseline is confirmed, which needs findings that let it ship.

   PowerShell:

   ```powershell
   cm governance findings <tag>
   ```

   Bash:

   ```bash
   cm governance findings <tag>
   ```

   The last line reads `The release may ship` or `The release may not ship`. [Run The Baseline Audit](Run-The-Baseline-Audit.md) explains the findings.

7. Record the decision as the customer gave it. `<name>` is the name of the person who decided, and `<decision>` is the decision in a few words, in quotation marks. Put quotation marks round a name that has a space in it.

   PowerShell:

   ```powershell
   cm release promote <tag> --by <name> --decision <decision>
   ```

   Bash:

   ```bash
   cm release promote <tag> --by <name> --decision <decision>
   ```

   The kit prints `Promotion decision for`, the tag, `recorded, by`, and the name. Where the baseline is not confirmed, it prints `The baseline of`, the tag, `is not confirmed`, leaves the store as it was, and exits 1. Confirm it as [Run The Baseline Audit](Run-The-Baseline-Audit.md) gives, then record the decision. [Baselines And Audits](../Concepts/Baselines-And-Audits.md) lists under Release Readiness the readings a release needs together.

## Check

Print the state again.

PowerShell:

```powershell
cm release status <tag>
```

Bash:

```bash
cm release status <tag>
```

| Check | State | Meaning |
| --- | --- | --- |
| `Scans` | `not loaded` | The store has no scan results for the release |
| `Scans` | `clear` | No finding is in a blocking category |
| `Scans` | `blocked` | A finding is in a blocking category, and no exception is recorded |
| `Scans` | `exception` | A finding is in a blocking category, and a named person's exception is recorded |
| `Media` | `recorded` or `not recorded` | Whether the media's files are recorded, as [Record And Verify Media](Record-And-Verify-Media.md) shows |
| `Baseline` | `confirmed`, `not confirmed`, or `withdrawn` | Whether the configuration management lead confirmed the baseline, as [Run The Baseline Audit](Run-The-Baseline-Audit.md) gives. `withdrawn` where the tag was moved after the confirmation |
| `Problems` | `declared` or `not declared` | Whether the release declared the problems it ships with, as [Declare The Problems A Release Ships With](Declare-The-Problems-A-Release-Ships-With.md) gives |
| `Promotion` | `decided` or `not decided` | Whether the promotion decision is recorded |
| `ATC` | `passed`, `passed with issues`, `failed`, or `not run` | The ATC run of the commit the release is built from. Shown where you run ATC |

`cm release status` exits 1 while the `Scans` row reads `blocked`, the `ATC` row reads `failed`, or the `Baseline` row reads other than `confirmed`, and 0 otherwise. The kit records a promotion with the scans `not loaded`; [Baselines And Audits](../Concepts/Baselines-And-Audits.md) lists under Release Readiness what each row reads before a release ships.

Loading a later sheet for the same release replaces its scan results. A later exception or promotion decision replaces the earlier one. A sheet with a skipped row is not loaded at all, as the step that loads the sheet says. The kit names the row, exits 1, and leaves the release's earlier scan results as they were. So a finding with a typing fault in its row cannot drop out and let the release read `clear`. A recorded exception stays with the release when a later sheet is loaded, so a later sheet with a new blocking finding reads `exception` at once. Have the security manager look at the new finding, and record the exception again with a new reference where it still stands.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `<scans-file> has no Category column`, or another column | The first row of the sheet lacks that column name | Add the column name |
| `Skipped: line 3 (Findings none is not a whole number)` | A count is written in words | Write the count as a number, with 0 for none |
| `Skipped: line 5 (Static scan category I is on line 2 already)` | A second row names the same tool and category | Delete one of the rows |
| `No file:`, then a path | The path of the sheet or of a SARIF file is mistyped | Correct the path |
| `has no run`, `names no tool`, `has the end time`, or `has a result with the level`, then a word | The SARIF file is not one a scan tool wrote whole | Load the file the scan tool wrote for a finished scan |
| `names no end time; add --scanned-on <day>` | The SARIF file does not say when the scan ended | Add `--scanned-on` with the day of the scan |
| `is not a SARIF file`, or `has no results; the scan did not finish` | The file is another JSON file, or the scan tool stopped before it wrote its results | Load the file the scan tool wrote for a finished scan |
| `Give one sheet, with SARIF files or without them` | The command names two sheets | Put every tool's counts in one sheet |
| `--scanned-on goes with a SARIF file; the sheet has its own column` | The option was given with a sheet | Remove the option |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Run the tag load |
