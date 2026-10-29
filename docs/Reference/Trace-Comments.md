# Trace Comments

A trace comment ties a piece of source code to the requirement it implements. The developer writes a start comment and an end comment, each with the requirement's identifier, round the code a change adds or alters. ATC records the file, the function, and the lines for each pair. This page gives the form of the comment, says how ATC finds the function's name, and lists the mistakes ATC accepts, which a reviewer looks for. [ATC Artifacts](ATC-Artifacts.md) covers the other files a developer writes, and [Write The ATC Files For A Change](../Tasks/Write-The-ATC-Files-For-A-Change.md) gives the steps for one change.

## Form

```csharp
namespace Planner
{
    public class RouteFilter
    {
        public bool Keep(int routeLevel, int selectedLevel)
        {
            /// @RequirementSourceStart CR1001-LLR-1
            return routeLevel <= selectedLevel;
            /// @RequirementSourceEnd CR1001-LLR-1
        }
    }
}
```

- The start comment and the end comment name the same requirement.
- The identifier is a low level requirement from the change's requirement file.
- The comments go inside the function, under its first line, or round the whole function. Both forms record the function's name.
- Code that implements more than one requirement has one pair of comments for each.

ATC refuses a start comment with no end comment, with `Requirement CR1001-LLR-1 from line 7 not closed`. It refuses an end comment with no start comment, with `Requirement CR1001-LLR-1 not found for closing statement on line 9`. Neither message names the file. [Fix A Refused Commit Or A Failed ATC Run](../Tasks/Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md) gives a search that finds it.

The examples on this page use identifiers that start with a change request's number. ATC accepts an identifier in another form, so write the identifier as the requirement file has it.

## Function Name

ATC reads a file from the top. It compares each line outside a trace comment with a pattern from the repository's `atc_config.yaml`, on the line `function_regex`, and keeps the name from the last line that matched. When ATC reaches an end comment, it records that name for the trace.

The last matching line above the end comment gives the name, so a second function inside the block changes it. A block round two functions records the second one's name. Keep each block inside one function.

A line that is no function can match the pattern too. Where `function_regex` matches any name followed by a parenthesis, a call or a constructor inside the block, such as `new Radii()`, is the last matching line, and the trace records `Radii` in place of the function's name. Close the block above such a line, or move the call out of the block. The implementation list under [Check](#check) shows the name the trace recorded.

A trace above the first function of a file has no name to record. ATC refuses it with `ATCVR-SRT-0003: Missing Function or Missing Function Justification`.

## Other Languages

The same comments work in other languages, with the comment mark of the language. Each language has its own entry under `adaption`, `source_code` in `atc_config.yaml`, with these lines. The person who keeps that file adds the entry.

| Language | `filename_regex` | `function_regex` | Start and end comments |
| --- | --- | --- | --- |
| VB.NET | `".*\\.vb$"` | `"^\\s*(?:(?:Public\|Private\|Protected\|Friend\|Shared\|Overrides\|Overridable\|Async)\\s+)*(?:Function\|Sub)\\s+([A-Za-z_][A-Za-z0-9_]*).*"` | `' @RequirementSourceStart` and `' @RequirementSourceEnd` |
| Ada | `".*\\.ada$"` | `"^\\s*(?:function\|procedure)\\s+([A-Za-z_][A-Za-z0-9_]*).*"` | `-- @RequirementSourceStart` and `-- @RequirementSourceEnd` |
| FORTRAN | `".*\\.f90$"` | `"^\\s*(?:subroutine\|function)\\s+([A-Za-z_][A-Za-z0-9_]*).*"` | `! @RequirementSourceStart` and `! @RequirementSourceEnd` |

`function_group` is `1` for each. The entry's `requirement_start_regex` and `requirement_end_regex` lines follow the comment mark, as in `".*' @RequirementSourceStart (.*).*"` for VB.NET.

A VB.NET trace looks like this.

```vbnet
Public Class RouteFilter
    ' @RequirementSourceStart CR1001-LLR-1
    Public Function Keep(routeLevel As Integer, selectedLevel As Integer) As Boolean
        Return routeLevel <= selectedLevel
    End Function
    ' @RequirementSourceEnd CR1001-LLR-1
End Class
```

The patterns match capital and small letters as written, and read the forms of declaration in the table. A declaration a pattern misses is recorded under the function before it, or with no name, which ATC refuses. Widen a pattern before you use it on code with these forms.

| Language | Forms the pattern misses |
| --- | --- |
| VB.NET | `Overloads`, `NotOverridable`, `MustOverride`, `Shadows`, or `Iterator` before the declaration, a property, and keywords in small letters |
| Ada | `overriding` before the declaration, keywords in capital letters, and files whose names end in `.ads` or `.adb` |
| FORTRAN | Keywords in capital letters, a typed function such as `integer function`, the words `recursive`, `pure`, and `elemental`, and files whose names end in `.F90` or `.f` |

## Second Change On Traced Code

A later change often alters code that has trace comments from an earlier change. Leave the earlier comments in place, and add a pair for the later change's requirement. ATC pairs an end comment with the start comment of the same identifier, so one pair can be inside another or overlap it.

```csharp
public bool Keep(int routeLevel, int selectedLevel, bool includeTerminal)
{
    /// @RequirementSourceStart CR1001-LLR-1
    /// @RequirementSourceStart CR1002-LLR-1
    if (!includeTerminal && routeLevel == TerminalLevel) return false;
    /// @RequirementSourceEnd CR1002-LLR-1
    return routeLevel <= selectedLevel;
    /// @RequirementSourceEnd CR1001-LLR-1
}
```

ATC lists both requirements against `Keep`. Each trace has its own last line. Where two start comments are on lines next to each other, ATC records both traces as starting at the line after the second.

## Repeated Blocks

A requirement can have more than one block in a function. ATC records each block, and numbers the blocks after the first.

Close a block before you open another for the same requirement. A second start comment for a requirement whose block is still open replaces the first, and ATC reports no error. The trace then starts at the second start comment, and the code between the two start comments is left out of it.

## Tags

A tag gives a trace a label, such as the name of a feature. Write it on the line after the start comment.

```csharp
    /// @RequirementSourceStart CR1001-LLR-1
    /// @Tag planning
    return routeLevel <= selectedLevel;
    /// @RequirementSourceEnd CR1001-LLR-1
```

ATC keeps a tag until the next end comment it reads, and gives the tag to that trace. Inside overlapping blocks, the next end comment can belong to another requirement than the one the tag was written for. Keep a block with a tag apart from other blocks.

Where `atc_config.yaml` has an `allowable_tags` list under `adaption`, `source_code`, `tag_configuration`, ATC refuses a tag outside the list with `ATCVR-TAG-VAL: Has invalid tags`, and the message gives the list. A trace with no tag passes. Where the other trace comments in your repository have a `@Tag` line, write the same line under your start comment.

## Comments After The Merge

Trace comments stay in the code after a change is merged. Each build reads the trace from the code as it is, and ATC keeps no trace from one run to the next. When the comments are removed, the next build reports those requirements as not implemented.

## Replaced Requirements

Where a later change alters behavior that an earlier requirement described, the later change's requirement replaces the earlier one. Change the identifier in the trace comments to the later requirement, in place of a second pair round the same code. The earlier requirement then reads `UNPOPULATED` in the trace, which shows the move is complete.

## Reviewer Checks

ATC and the commit check accept each of these mistakes, so the reviewer of a pull request looks for them.

| Mistake | Result |
| --- | --- |
| A trace comment names a requirement no file has | ATC accepts the comment. The requirement the developer meant reads `UNPOPULATED`, and the trace reads `ORPHAN`, in the check under [Check](#check) |
| A second function is above the end comment | The trace has the second function's name |
| A block is round more than one function | The trace has the last function's name |
| A call or a constructor inside the block matches `function_regex` | The trace has the called name in place of the function's. The `source_function` column of the implementation list under [Check](#check) shows it |
| A second start comment names a requirement whose block is still open | The first part of the block is left out of the trace |
| A tag is inside a block that overlaps another | The tag goes to the block that closes next |
| Trace comments were removed from code the change did not alter | Those requirements read as not implemented in the next build |
| A test was renamed and its `@procedureId` was not | `atc-lab` stops the commit check and the build, naming the procedure and the method. [ATC Artifacts](ATC-Artifacts.md) explains the name |

## Check

Check the trace comments alone with this command, from the top of the repository. [Set Up ATC On Your Workstation](../Tasks/Set-Up-ATC-On-Your-Workstation.md) installs `atc-lab`. Where `atc_config.yaml` names a plugin of the repository's own, set `PYTHONPATH` to the top of the clone first, with the command under Build Checks on [Fix A Refused Commit Or A Failed ATC Run](../Tasks/Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md).

PowerShell:

```powershell
atc-lab -c atc_config.yaml -p 1 adapt -t source_code
```

Bash:

```bash
atc-lab -c atc_config.yaml -p 1 adapt -t source_code
```

It exits 0, and near the end of its output is the line `All source code traces were validated successfully!!`.

That command accepts an identifier no requirement file has. To see each requirement with the function that implements it, build the trace and read ATC's list of implementations. The first command reads each type of file in the repository and writes the trace under the build name `local`. The second prints the list.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -i local --pipeline_id 1 metrics -t trace_metrics
(Get-Content atc_output\*\local\exports\atc\TRACE_METRICS\*-implementation.imp.tm.export.json | ConvertFrom-Json) | Select-Object requirement_id, status, source_function, source_start_line | Format-Table
```

Bash:

```bash
atc-lab -c atc_config.yaml -i local --pipeline_id 1 metrics -t trace_metrics
python3 -c "import json, glob
for f in glob.glob('atc_output/*/local/exports/atc/TRACE_METRICS/*-implementation.imp.tm.export.json'):
    for r in json.load(open(f)):
        print(r['requirement_id'], r['status'], r['source_function'], r['source_start_line'])"
```

The list has a row for each requirement. PowerShell prints it as a table, and Bash prints the same values with spaces between them.

```text
requirement_id status      source_function source_start_line
-------------- ------      --------------- -----------------
CR1001-HLR-1   UNPOPULATED                                 0
CR1001-LLR-1   POPULATED   Keep                            8
```

| Status | Meaning |
| --- | --- |
| `POPULATED` | A trace comment names the requirement. The row has the function and the line the traced code starts at |
| `UNPOPULATED` | No trace comment names the requirement. A high level requirement reads this way by design, because trace comments name the low level requirements under it |
| `ORPHAN` | A trace comment names an identifier no requirement file has. Correct the identifier in the comment |

A row with no identifier and the status `UNPOPULATED` is a design element, which has no trace comment of its own.

Read `source_function` on each `POPULATED` row. Where it is the name of a call inside the block and not the function's, the pattern matched the call, as Function Name says. Where the trace is yours, move the call out of the block or close the block above it, and build the trace again. Where it is another change's, tell the team lead, who has that change's developer correct it.

## Untested

The forms the patterns miss, which Reviewer Checks lists, have not been run through ATC. To prove them, write each form in a repository that runs ATC and read what the trace lists.
