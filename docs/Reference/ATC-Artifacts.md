# ATC Artifacts

A developer writes files of several types for ATC, and each has a section below with a whole example and a way to check it by hand. ATC calls an item it traces an artifact. A requirement, a test case, and a trace comment in the code are artifacts. ATC Files For A Change on [ATC Files](../User-Guide/cm-kit/ATC-Files.md) gives the steps for one change, and [Trace Comments](Trace-Comments.md) covers the comment that ties code to a requirement.

## File Types

ATC finds each type of file in the folder the repository's `atc_config.yaml` names for it. Open that file and look under `adaption`, then under the type's name, for the line `directory_paths`. ATC reads that folder and the folders inside it. The examples on this page use the change request number `CR1001`.

| Artifact | File | Name of the type in a command | Written by |
| --- | --- | --- | --- |
| Requirement | A file whose name ends in `.req.md` | `requirements` | The requirements developer for the requirements of a change request, and the developer for the low level requirements |
| Design element | A file whose name ends in `.sdd.md` | `design_elements` | The developer |
| Test case | A file whose name ends in `.tc.md` | `test_cases` | The developer or the tester |
| Test procedure | Comments in the test source, or a file whose name ends in `.tpw.json` | `test_procedures` | The developer or the tester |
| Manual verification | A file whose name ends in `.ver.md` | `manual_verifications` | The developer |
| Trace comment | Comments in the source code | `source_code` | The developer |
| Code coverage by analysis | Comments in the source code | `code_coverage_by_analysis` | The developer |
| Interface control document | A file whose name ends in `.icd.md` | `interface_control_documents` | The developer |
| Test results | The file the test runner writes in a build | `test_results` | The build |
| Code coverage | The file the coverage tool writes in a build | `code_coverage` | The build |

## Identifiers

The examples on this page start an identifier with the change request's number. `CR1001-LLR-1` is a low level requirement of change request `CR1001`, and `CR1001-TC-1` is a test case of it. A sub-case adds its own ending to its test case's identifier, as in `CR1001-TC-1-SC1`.

That form is this manual's suggestion, and so is a file named for the change request. ATC accepts an identifier in another form, such as `rf-llr-2`, and a file with another name, such as `route-filter.req.md`, as long as the name has the ending the table above gives. A repository that has ATC files already has its own form. Look at a file of the same type in the same folder, and follow its identifiers and its name. A requirement file ATC's conversion wrote names the change's requirement by the change request's number alone, such as `CR1001`, and the low level requirements written under it follow the folder's form, with that number after `Trace Parent`.

A test procedure's identifier also decides whether a test's result reaches the procedure. ATC ties a result to the procedure whose identifier is the test's name in the build's results file, and the results file names a test by its method. So name each procedure for its test method, as the examples on this page do. `atc-lab` stops on a procedure in the test source named otherwise. See [Result Tie](#result-tie).

Use an identifier once. ATC refuses a requirement, a test case, a sub-case, or a test procedure whose identifier another one of the same type has, with a message that says `Duplicate ID` or `ID is used more than once`. Keep an identifier different from those of the other types too, since the build counts repeats across them.

## Requirements

A requirement file is a Markdown file. A requirement is a heading with its level and its identifier, and under it a list of fields. A field's name is in backticks.

```markdown
# CR1001 Requirements

## High Level Requirements

### Derived High Level Requirement (CR1001-HLR-1)

- `Name` Route filter
- `Derived Rationale` Stated by the change request.
- `Software Level` D
- `Safety Relevant` No
- `Safety Relevant Rationale` The filter changes no safety function.
- `Security Relevant` No
- `Security Relevant Rationale` The filter reads no protected data.
- `Verification Method` Test
- `Body` The planner shall filter routes by the selected threat level.

## Low Level Requirements

### Low Level Requirement (CR1001-LLR-1)

- `Name` Threat level comparison
- `Software Level` D
- `Safety Relevant` No
- `Security Relevant` No
- `Verification Method` Test
- `Relations`
  - `Trace Parent` CR1001-HLR-1
- `Body` The route filter shall drop a route whose threat level exceeds the selected level.
```

| Part | Rule |
| --- | --- |
| Heading | It names the level, which is `System Requirement`, `High Level Requirement`, or `Low Level Requirement`, then the identifier in parentheses. A derived requirement has `Derived` in front. Derived is ATC's word for a high level or a low level requirement that traces up to zero requirements |
| `Name` | Required |
| `Body` | Required. It is the text of the requirement |
| `Safety Relevant` | Required. `Yes` or `No` |
| `Security Relevant` | Required. `Yes` or `No` |
| `Verification Method` | Required. `Test`, `Demonstration`, `Inspection`, or `Analysis` |
| `Verification Method Rationale` | Required where the method is other than `Test` |
| `Software Level` | Required on a high level and a low level requirement, unless the requirement has `Level of Rigor`. A requirement's level is at least its parent's |
| `Development Assurance Level` | Required on a system requirement, unless the requirement has `Level of Rigor`. A letter from `A` to `E` |
| `Trace Parent`, under `Relations` | The identifier of the requirement above this one, or a link to it, as Parent Links below says. A high level or a low level requirement has a parent, or is derived. The parent is a requirement in the repository. ATC matches the identifier, capital and small letters alike |
| `Derived Rationale` | Required on a derived requirement. It says why the requirement is there, as a derived one |
| `Safety Relevant Rationale` | Required where `Safety Relevant` is `Yes` |
| `Security Relevant Rationale` | Required where `Security Relevant` is `Yes` |

ATC keeps a field it does not define, such as `Note`, under the field's own name and shows it in its reports.

A repository's requirements can have more lines than the example, such as `Data Rights` and `Export Control`. These lines are optional to ATC. Where the other requirements in the folder have such lines, write them in yours with the words those files use.

A repository can also require a line. A field in a list named `allowed_custom_fields` under the type's name in `atc_config.yaml` is required on each artifact of that type. ATC refuses an artifact that lacks it, with `ATCVR-CF-0001 - A custom field`, then the field's name, then `specified in the configuration does not exist`.

### Parent Links

A parent can also be written as a Markdown link, which a reader of the file can follow to the parent. After `Trace Parent` the line then has the parent's name in square brackets and the link's target in parentheses. The target is the parent's file, then `#`, then the parent's heading, as in `../high_level_requirements/CR1001.req.md#derived-high-level-requirement-cr1001-hlr-1`.

ATC reads one part of the link, which is the text after the `#` in the target. It takes the words for the level and the word `derived` out of that text, and what is left is the parent's identifier. So ATC reads `cr1001-hlr-1` from the target above, and it reads the same from a target that ends `#high-level-requirement-cr1001-hlr-1` or `#cr1001-hlr-1`.

| Part of the link | Read by ATC | Rule |
| --- | --- | --- |
| The text in square brackets | No | It is for the reader. Write the parent's name there |
| The file before the `#` | No | It is for the reader. ATC leaves the file unopened, so a path to a missing file passes. Write the path from your file's folder to the parent's file, so the link works where the file is shown. A parent in a file of the same folder needs the file's name alone |
| The text after the `#` | Yes | It ends with the parent's identifier. For the link to open at the parent, write the parent's heading in small letters with hyphens for the spaces, as the example does |

ATC refuses a link that lacks a `#`, and a link whose text after the `#` names a requirement the repository lacks, with `ATCVR-REQ-0023: Non Existent Trace Parents`. A repository's own links can differ from the example in the file part or in the words before the identifier, and ATC reads them the same way. Write yours as the folder's other requirements write theirs.

## Design Elements

A design element is a block in a Markdown design document. The block starts and ends with an HTML comment, so the document reads as usual and ATC reads the block.

```markdown
# CR1001 Design

<!-- Design Element (CR1001-DES-1)
- Name: Route filter
- Safety Relevant: No
- Security Relevant: No
- Verification Method: Test
- Trace Parent: CR1001-HLR-1
- Software Level: D
- Data Rights: Unlimited Rights
- Export Control: Not Export Controlled
-->

The route filter compares each route's threat level against the selected level.

<!-- End Design Element (CR1001-DES-1) -->
```

The field names are written plain here, and a colon follows each. `Data Rights` and `Export Control` are required, and ATC refuses a design element that lacks either. Write the words your document's marking uses. `Trace Parent` names the requirement the design element is for. The end comment names the same identifier as the start comment.

## Test Cases

A test case file has one test case under a heading, and three parts under it. The summary names the requirement the case covers. The equivalence class tables list each value the sub-cases use. The sub-cases table has one row for a sub-case.

```markdown
# CR1001 Test Cases

## Test Case (CR1001-TC-1)

### Summary

- `Relations`
  - `Requirement` CR1001-LLR-1
- `Name` Route filter threshold
- `Purpose` Verify the filter drops a route above the selected threat level.
- `Assumptions` The planner is loaded with one route.
- `Constraints` None
- `Testing Method` Requirements based unit test
- `Pass/Fail Criteria` Expected outputs match.

### Equivalence Class Partitions

#### Inputs

| Name          | Equivalence Class | Description        |
| ------------- | ----------------- | ------------------ |
| routeLevel    | 3                 | Route threat level |
|               | 2                 |                    |
| selectedLevel | 2                 | Selected level     |

#### Expected Outputs

| Name | Equivalence Class | Description |
| ---- | ----------------- | ----------- |
| keep | F                 |             |
|      | T                 |             |

### Sub-Cases Table

- `Condition` keep = routeLevel <= selectedLevel
- `Inputs`
  - routeLevel
  - selectedLevel
- `Expected Outputs`
  - keep
- `Preconditions` One route loaded.
- `Objectives` Verify the comparison at and above the boundary.
- `Pass/Fail Criteria` The table's expected output matches.

| routeLevel | selectedLevel | keep | Sub Case Labels              | Notes           | Sub-Case ID     |
| ---------- | ------------- | ---- | ---------------------------- | --------------- | --------------- |
| 3 (T)      | 2 (T)         | F    | NORMAL_RANGE_BOUNDARY_VALUES | Above the level | CR1001-TC-1-SC1 |
| 2 (T)      | 2 (T)         | T    | NORMAL_RANGE_BOUNDARY_VALUES | At the level    | CR1001-TC-1-SC2 |
```

| Part | Rule |
| --- | --- |
| `Requirement`, under `Relations` | The identifier of the requirement the case verifies. A test case names a requirement or a design element |
| `Name`, `Purpose`, `Testing Method` | Required. ATC accepts any text after `Testing Method`, so use the words the other test cases in the folder use. Testing Method below says more |
| Inputs table | It lists each input value a sub-case uses, under `Equivalence Class`. ATC refuses a sub-case with an input value the table lacks. Equivalence Classes below says how to choose the values |
| Expected outputs table | It lists each expected output value a sub-case uses. ATC refuses a sub-case with an expected output value the table lacks |
| A value in a sub-case, for an input or an expected output | A truth marker follows it, which is `(T)`, `(F)`, or `(X)`, as in `3 (T)`. A value that is itself `T` or `F` stands alone. Truth Markers below says what the letters are |
| `Condition` | Required. ATC's documents call it the boolean equation that says how the inputs are evaluated to give the outputs. ATC refuses sub-cases that lack a `Condition` line, with `ATCVR-TC-SCW-0003: No Sub-Case condition found`. It accepts any words after `Condition` and reads them as text alone, so write the rule the sub-cases test |
| `Sub Case Labels` | One label or more from ATC's own list, with a comma between two. Sub-Case Labels below has the list. `NORMAL_RANGE_VALUES` looks right and is not on the list |
| `Sub-Case ID` | The test case's identifier with an ending of its own |

### Equivalence Classes

ATC's documents call each entry of the inputs table and of the expected outputs table an equivalence class. They use the term for a part of an input's possible values that the code handles one way. Their example is code that gives one answer for a multiple of 5 and another for a multiple of 3, where the multiples of 5 are one class. One value from a class stands for the rest of it, so a test case has a sub-case for each class and not for each value.

ATC checks one thing about a class. A value in a sub-case is in the table, written the same way, or the table's entry is a condition the value meets. ATC's documents give `10.0 (T)` as a value that meets the entry `> 9.9`. The examples in this manual write a value in each entry, and ATC then compares the text, capital letters included.

Choose the entries from the requirement. This manual suggests these.

| Input | Entries to write |
| --- | --- |
| A number the requirement compares with a limit | A value at the limit and a value on each side of it that the requirement treats differently. The example above has a route level at the selected level and one above it |
| A value from a fixed set, such as a status, a mode, or a key | Each value the requirement names, and one value that stands for the others of the set |
| A true or false input | `T` and `F` |
| An input that can have a value the requirement does not allow | The entries above, and one such value, for a sub-case with a label that starts `ROBUSTNESS` |

This test case is for an input that takes text. Its requirement reads `The route filter shall keep a route whose status is ACTIVE and drop a route with another status.` Its inputs table has these entries for the input `status`. `ACTIVE` is the one status the requirement names, `CLOSED` stands for the other statuses, and `NOT_A_STATUS` is text outside the statuses.

```markdown
# CR1001 Route Status Test Cases

## Test Case (CR1001-TC-2)

### Summary

- `Relations`
  - `Requirement` CR1001-LLR-2
- `Name` Route status filter
- `Purpose` Verify the filter keeps an active route and drops a route with another status.
- `Assumptions` The planner is loaded with one route.
- `Constraints` None
- `Testing Method` Requirements based unit test
- `Pass/Fail Criteria` Expected outputs match.

### Equivalence Class Partitions

#### Inputs

| Name   | Equivalence Class | Description                         |
| ------ | ----------------- | ----------------------------------- |
| status | ACTIVE            | The status the filter keeps         |
|        | CLOSED            | Stands for the other route statuses |
|        | NOT_A_STATUS      | Text that is no route status        |

#### Expected Outputs

| Name | Equivalence Class | Description |
| ---- | ----------------- | ----------- |
| keep | T                 |             |
|      | F                 |             |

### Sub-Cases Table

- `Condition` keep = (status is ACTIVE)
- `Inputs`
  - status
- `Expected Outputs`
  - keep
- `Preconditions` One route loaded.
- `Objectives` Verify the filter for each class of status.
- `Pass/Fail Criteria` The table's expected output matches.

| status           | keep | Sub Case Labels    | Notes               | Sub-Case ID     |
| ---------------- | ---- | ------------------ | ------------------- | --------------- |
| ACTIVE (T)       | T    | NORMAL_RANGE_OTHER | The kept status     | CR1001-TC-2-SC1 |
| CLOSED (T)       | F    | NORMAL_RANGE_OTHER | Another status      | CR1001-TC-2-SC2 |
| NOT_A_STATUS (T) | F    | ROBUSTNESS_OTHER   | Text with no status | CR1001-TC-2-SC3 |
```

ATC accepts this file. A status is text, so each one has a truth marker after it in a sub-case, as Truth Markers below says. With `closed (T)` in the second row, ATC refuses the file with `ATCVR-TC-SCP-0005`, since the table has `CLOSED`.

### Sub-Case Labels

A label says what kind of test a sub-case is. ATC accepts the labels of this table and refuses other text with `ATCVR-TC-SC-0004`, then the sub-case, then `Invalid Sub-Case types`. It reads a label with capital and small letters alike, and checks its spelling alone, not that it fits its sub-case. The meanings are the ones ATC's source gives.

| Label | When ATC's source says to use it |
| --- | --- |
| `NORMAL_RANGE_BOUNDARY_VALUES` | The sub-case tests normal inputs. Real and integer inputs are exercised with valid equivalence classes and boundary values |
| `NORMAL_RANGE_TIME_RELATED` | Normal inputs to a time-related function, such as a filter, an integrator, or a delay, run for several iterations of the code |
| `NORMAL_RANGE_STATE_TRANSITIONS` | The state transitions that are possible in normal operation |
| `NORMAL_RANGE_LOGIC_EQUATIONS` | A requirement written as a logic equation. The sub-cases verify the use of each variable and the Boolean operators |
| `NORMAL_RANGE_OTHER` | Other tests of normal inputs and conditions, outside the labels above |
| `ROBUSTNESS_INVALID_VALUES` | The sub-case tests abnormal inputs. Real and integer inputs are exercised with invalid values chosen by equivalence class |
| `ROBUSTNESS_SYSTEM_INITIALIZATION` | System initialization under abnormal conditions |
| `ROBUSTNESS_EXTERNAL_FAILURE_MODES` | The failure modes of incoming data, such as data from an external system |
| `ROBUSTNESS_LOOP_COUNT_VALUES` | A loop whose count is computed, with an attempt to compute a count out of range |
| `ROBUSTNESS_FRAME_TIMES` | The protection against an exceeded frame time |
| `ROBUSTNESS_TIME_RELATED` | The protection against arithmetic overflow in a time-related function |
| `ROBUSTNESS_STATE_TRANSITIONS` | A state transition the requirements do not allow |
| `ROBUSTNESS_SECURITY_FOCUSED` | Security-focused testing of the validation of data from a user, a network, a file, or a database |
| `ROBUSTNESS_SATURATION_ROLLOVER` | Saturation or rollover, such as of a timer, a counter, or a bit shift |
| `ROBUSTNESS_MATHEMATICAL_EXPRESSIONS` | A mathematical expression driven to arithmetic overflow, division by zero, or a value that is not a number (NaN) |
| `ROBUSTNESS_DEGRADATION_SYSTEM_ON_TIME` | Degradation of the system after a long time switched on |
| `ROBUSTNESS_OTHER` | Other tests of abnormal inputs and conditions, outside the labels above |
| `DEFAULT` | A sub-case written with its label left out. ATC's source keeps it for those, and a sub-case you write takes a label of this table |

ATC 6.14.0 and your build `6.14.0+local.1` count each label of the table in the traceability summary, as your builds of 6.13.0 did. ATC's release 6.13.0 accepts `ROBUSTNESS_SECURITY_FOCUSED`, `ROBUSTNESS_SATURATION_ROLLOVER`, `ROBUSTNESS_MATHEMATICAL_EXPRESSIONS`, and `ROBUSTNESS_DEGRADATION_SYSTEM_ON_TIME`, and its `post_build` stops on them with `KeyError` and the label, since its summary lacks those four. `atc-lab` then names each sub-case that has one, and its file. A team that runs the release of 6.13.0 uses another label from the table.

ATC's source ties the labels for boundary values and invalid values to real and integer inputs, so an input that takes text uses the labels that end in `_OTHER`. The example under Equivalence Classes uses `NORMAL_RANGE_OTHER` for a status a route can have and `ROBUSTNESS_OTHER` for text outside the statuses. Where a label's meaning leaves you in doubt, use the label the folder's other test cases use for the same kind of sub-case, and ask the person who wrote them.

### Testing Method

ATC's documents describe `Testing Method` as text that says how the test case is tested. ATC checks that the line has text, and takes any text as it is, so each value means what your team says it means. The examples on this page write `Requirements based unit test`. A repository can write a short word of its own there, such as `SDIT`. ATC's own sample test cases have that word too, and its documents do not say what it stands for. Write the word the other test cases in the folder have, and ask your team lead or the person who wrote those test cases what it stands for.

The test type of a test procedure is another value, which ATC does check. [Test Procedures](#test-procedures) covers it.

### Truth Markers

A truth marker is a letter in parentheses after a value in a sub-case, with a space before it. ATC calls the letter a truth value.

| Marker | Meaning |
| --- | --- |
| `(T)` | True. ATC's own documents give `10.0 (T)` as a value that makes its equivalence class `> 9.9` true |
| `(F)` | False |
| `(X)` | A third value ATC accepts. ATC's source calls it an indeterminate state, and its documents stop there |

ATC checks that a value has a marker, and it does not check which marker you wrote. A value of `T` or `F` is its own marker. Other text needs one, so a number in an expected output column is written as in `2 (T)`. A value that lacks one makes ATC show `ATCVR-TC-SCP-0003`, then `INPUT parameter` or `EXPECTED_OUTPUT parameter`, the column's name, and `with no truth value`.

### Sub-Case Headings

ATC also reads a sub-case written under a heading of its own, in place of a row of a table. The heading is `### Sub-Case`, then the sub-case's identifier in parentheses. These two sections stand for the table and the list above it in the example. The summary and the equivalence class tables stay as they are.

```markdown
### Sub-Case (CR1001-TC-1-SC1)

- `Condition` keep = routeLevel <= selectedLevel
- `Objectives` Verify the filter drops a route above the selected level.
- `Preconditions` One route loaded.
- `Pass/Fail Criteria` The expected output matches.
- `Inputs`
  - `routeLevel` 3 (T)
  - `selectedLevel` 2 (T)
- `Expected Outputs`
  - `keep` F
- `Sub Case Labels`
  - NORMAL_RANGE_BOUNDARY_VALUES

### Sub-Case (CR1001-TC-1-SC2)

- `Condition` keep = routeLevel <= selectedLevel
- `Objectives` Verify the filter keeps a route at the selected level.
- `Preconditions` One route loaded.
- `Pass/Fail Criteria` The expected output matches.
- `Inputs`
  - `routeLevel` 2 (T)
  - `selectedLevel` 2 (T)
- `Expected Outputs`
  - `keep` T
- `Sub Case Labels`
  - NORMAL_RANGE_BOUNDARY_VALUES
```

An input or an expected output is a line with its name in backticks, then the value and its truth marker. The labels are a list under `Sub Case Labels`. ATC refuses a sub-case in this form that lacks a `Preconditions` line, with `ATCVR-TC-SCW-0002: No Sub-Case preconditions found`. Use the form the other test cases in the folder use.

## Tags

A `Tags` line in the summary of a test case gives the case a label, as in `` - `Tags` planning ``. Where the repository's `atc_config.yaml` has an `allowable_tags` list for test cases, ATC refuses a test case whose tag is outside the list, and it refuses a test case that lacks a `Tags` line as well. Look under `adaption`, `test_cases`, `tag_configuration` for the list. For a test case that lacks a `Tags` line the message is `ATCVR-TAG-VAL: Has invalid tags: . Valid tags are:`, then the list. [Trace Comments](Trace-Comments.md) covers a tag on a trace comment.

A test procedure takes a tag too. In the test source it is a line `@globalTags` at the top of the file or a line `@tags` above one test method, and in a `.tpw.json` file it is the `globalTags` line. Where `atc_config.yaml` has an `allowable_tags` list under `adaption`, `test_procedures`, ATC refuses a procedure with a tag outside the list. A procedure passes with its tags left out.

## Test Procedures

A test procedure for an automated test is a set of comments in the test source, above the test method. ATC calls the comments annotations.

| Annotation | Meaning |
| --- | --- |
| `@procedureId` | Starts a procedure and gives its identifier. The examples use the test method's name |
| `@testCaseId` | The test case the procedure runs |
| `@subCase` | One sub-case of that test case the procedure covers. Write one line for a sub-case |
| `@testStep` | One step, in the order the steps run |
| The lines that start with `@global` | Values for each procedure in the file. They go at the top of the file |

`@globalTestType` is `RBUT` for a requirements based unit test or `DBUT` for a developer based one. Only a procedure of type `RBUT` names a test case.

This is a C# test file. An annotation starts with `///`.

```csharp
/// @globalTestType RBUT
/// @globalFormalTestEnvRationale Unit tests run on the build agent only.
/// @globalFormalTestEnvs DTE
/// @globalSupportedTestEnvs DTE
/// @globalAssumptions The route list is loaded from a fixture.
/// @globalConstraints None
/// @globalIsAutomated True
/// @globalSupportedSoftwareConfigs DTE
/// @globalSupportedAssets LINUX
namespace Planner.Tests
{
    public class RouteFilterTests
    {
        /// @procedureId FiltersAtTheBoundary
        /// @testCaseId CR1001-TC-1
        /// @subCase CR1001-TC-1-SC1
        /// @subCase CR1001-TC-1-SC2
        /// @testStep Keep a route at the selected level and drop one above it.
        public void FiltersAtTheBoundary() { }
    }
}
```

The same in VB.NET starts each annotation with `'''`.

```vbnet
''' @globalTestType RBUT
''' @globalFormalTestEnvRationale Unit tests run on the build agent only.
''' @globalFormalTestEnvs DTE
''' @globalSupportedTestEnvs DTE
''' @globalAssumptions The route list is loaded from a fixture.
''' @globalConstraints None
''' @globalIsAutomated True
''' @globalSupportedSoftwareConfigs DTE
''' @globalSupportedAssets WINDOWS
Namespace Planner.Tests
    Public Class RouteFilterTests
        ''' @procedureId KeepsARouteAtTheLevel
        ''' @testCaseId CR1001-TC-1
        ''' @subCase CR1001-TC-1-SC2
        ''' @testStep Keep a route at the selected level.
        <TestMethod>
        Public Sub KeepsARouteAtTheLevel()
        End Sub
    End Class
End Namespace
```

`@testCase` is a different annotation. The tie to a test case comes from `@testCaseId` alone, so write that one.

An annotation that ends at its name, such as `/// @testStep` alone on its line, stops `atc-lab` before ATC starts.

The repository's `atc_config.yaml` says which test files ATC reads and what an annotation starts with. Look under `adaption`, `test_procedures` for an entry whose `plugin_id` is `test_procedures_source_comments`. Its `directory_paths` line is the folder, its `filename_regex` line selects the files, and its `comment_pattern` line is `"///"` for C# or `"'''"` for VB.NET. A plugin is ATC's word for the part of ATC that reads one format of file, and the `plugin_id` line names it.

### Result Tie

ATC ties a test result to its procedure by the test's name in the results file, capital and small letters alike. In a results file in the JUnit format, that name is the `name` of the test's `testcase` entry. A test framework writes the test method's name there, so a procedure gets its result where its identifier is its test method's name. A build step that writes the results file itself can write the procedure's identifier there instead. Ask the pipeline engineer which name your build writes.

ATC itself accepts a procedure named otherwise and passes the build, and the test trace reads the procedure `UNSPECIFIED` and its requirement `failing`. `atc-lab` compares each `@procedureId` with the name of the test method under it, capital and small letters alike, and stops before ATC starts where the two differ. The commit check runs `atc-lab`, so the commit stops as well as the build.

| `@procedureId` | Test method | Result |
| --- | --- | --- |
| `FiltersAtTheBoundary` | `FiltersAtTheBoundary` | The build's result for the test reads `PASS` beside the requirement |
| `CR1001-TP-1` | `FiltersAtTheBoundary` | `atc-lab` exits 2 and shows the file and line, then `the procedure CR1001-TP-1 annotates the test method FiltersAtTheBoundary; name the procedure FiltersAtTheBoundary`, then `1 procedures differ from their test methods. Name each procedure for its test method, renaming the two together, and run again.` |

When you rename a test, change its `@procedureId` in the same commit.

`atc-lab` passes over a procedure marked `@automated false`. It passes over each procedure of a plugin with `fixture_and_test_name_as_procedure_id` set, since that plugin names its procedures from the fixture and the test. It stops on a procedure above a parameterized test, a Google Test `TEST_P` or a pytest test under `parametrize`, since the results file gives each case a name of its own, such as `EachLevel/0`, and the procedure goes unmatched. Annotate a test that is not parameterized, or mark the procedure `@automated false`. `atc-lab` passes a procedure above a C# `[Theory]`, so for such a test, compare the names in a results file with the procedure yourself, as the table below shows.

`atc-lab` checks the procedures in the test source. For a procedure in a `.tpw.json` file, give its `procedureId` the test method's name yourself, since a result reaches it only where the results file names the test by that identifier. Keep its `globalScriptFileSourcePath` on the test's file too. A build that runs each procedure file's test from that path skips a path to a missing file, and the test trace reads the procedure `UNSPECIFIED`.

To see whether results reach your procedures, look in these places.

| Where to look | What it tells you |
| --- | --- |
| `atc_config.yaml`, under `adaption`, for an entry named `test_results` | A file that lacks the entry gives ATC zero test results, and each procedure reads `UNSPECIFIED`, whatever its identifier is. A file that has it gives, on its `directory_paths` line, the folder the build's test step writes the results file to |
| A results file of a build, in that folder | The `name` of a `testcase` entry is the test's name. Where a procedure in the repository has that name as its identifier, the names tie |
| The test trace of a build whose run was stored, which the configuration management lead shows | A procedure with a result tied to it reads `PASS` or `FAIL` under `Result`. A procedure the results leave unmatched reads `UNSPECIFIED` or blank, and its requirement reads `failing`. [Reports](Reports.md) shows the table under Test Trace |

Ask the pipeline engineer where the build keeps its results file, and the configuration management lead for the test trace.

In a run build 2108 of the repository `Proto` stored in the system's evidence store on the development computer, a procedure in a `.tpw.json` file named `RingCountStopsAtTen`, for the test method of that name, had its result tied. The build wrote the results file in the JUnit format, and the test trace of the release read the requirement `verified`, with `PASS` and the build's number on each sub-case's row.

```text
Requirement       Type  State     By hand  Test case        Procedure            Sub-case             Result  Build
DLN-1042-LLR-117  LLR   verified           DLN-1042-TC-117  RingCountStopsAtTen  DLN-1042-TC-117-SC1  PASS    2108
```

The build of `Proto` writes its results file itself. It runs the test each procedure file names on its `globalScriptFileSourcePath` line, and names the `testcase` entry by the procedure's `procedureId`. So when a pull request renamed that procedure `DLN-1042-TP-117`, the result still tied. The test trace of the release tagged on the merge read builds 2130 and 2131, with `PASS` beside `DLN-1042-TP-117`.

```text
Requirement       Type  State     By hand  Test case        Procedure        Sub-case             Result  Build
DLN-1042-LLR-117  LLR   verified           DLN-1042-TC-117  DLN-1042-TP-117  DLN-1042-TC-117-SC1  PASS    2131
```

The next pull request gave the procedure its first name again and renamed the test's file to `RingCountTests.cs`. It left the procedure file's `globalScriptFileSourcePath` on the file's first name, so build 2138 skipped the procedure's test. The test trace of the release tagged on that merge read the procedure `UNSPECIFIED`, its requirement `failing`, and exited 1.

```text
Release-8.1.0-ER-B17, builds read: 2138. 7 requirements verified, 1 failing, 6 unverified, and 0 tests ran with no requirement.
Requirement       Type  State    By hand  Test case        Procedure            Sub-case             Result       Build
DLN-1042-LLR-117  LLR   failing           DLN-1042-TC-117  RingCountStopsAtTen  DLN-1042-TC-117-SC1  UNSPECIFIED  2138
DLN-1042-LLR-117  LLR   failing           DLN-1042-TC-117  RingCountStopsAtTen  DLN-1042-TC-117-SC2  UNSPECIFIED  2138
```

A third pull request set the procedure file's `globalScriptFileSourcePath` to `test_procedures/RingCountTests.cs`, and the next build of the integration branch, 2149, read `RingCountStopsAtTen` `PASS` again.

## Test Procedure Files

A repository can also have its test procedures in files of their own, whose names end in `.tpw.json`. ATC reads them where `atc_config.yaml` has an entry whose `plugin_id` is `test_procedures_json`, from the folder that entry's `directory_paths` line names. The file has the same values as the annotations. This file has one procedure that covers two sub-cases.

```json
{
  "globalScriptFileSourcePath": "test_procedures/RouteFilterTests.cs",
  "globalTestType": "RBUT",
  "globalFormalTestEnvRationale": ["N/A"],
  "globalFormalTestEnvs": ["DTE"],
  "globalSupportedTestEnvs": ["DTE"],
  "globalSupportedSoftwareConfigs": ["DEFAULT"],
  "globalSupportedAssets": ["WINDOWS"],
  "globalAssumptions": ["The route list is loaded from a fixture."],
  "globalConstraints": ["None"],
  "globalIsAutomated": true,
  "testProcedureList": [{
    "procedureId": "FiltersAtTheBoundary",
    "testSteps": [
      "Ask the filter about a route above the selected level and confirm it is dropped.",
      "Ask the filter about a route at the selected level and confirm it is kept."
    ],
    "testCases": [{
      "testCaseId": "CR1001-TC-1",
      "subCaseId": "CR1001-TC-1-SC1"
    }, {
      "testCaseId": "CR1001-TC-1",
      "subCaseId": "CR1001-TC-1-SC2"
    }]
  }]
}
```

| Line | Rule |
| --- | --- |
| `globalScriptFileSourcePath` | Required. It is the path of the test's source file. The example writes it from the top of the repository, so write yours the way the other procedure files do. ATC writes the path into its record of the procedure and leaves the file unopened, so the check passes on a path to a missing file. A file that leaves out the line gets `'globalScriptFileSourcePath' is a required property` |
| `procedureId` | The procedure's identifier, as for `@procedureId`. The example uses the test method's name. A test's result ties to the procedure where the results file names the test by this identifier. Check yourself that it is the test method's name, since `atc-lab` checks only the procedures in the test source |
| `testSteps` | One text for each step, in the order the steps run |
| `testCases` | One entry for each sub-case the procedure covers, with the test case after `testCaseId` and the sub-case after `subCaseId`. A procedure that covers a second sub-case of the same test case has a second entry, with the same `testCaseId`. ATC refuses an entry that lacks a `subCaseId` |
| `globalTestType` | Required. `RBUT` or `DBUT`, as Test Procedures above says. A file that leaves it out gets `ATCVR-TP-0004: Missing or Invalid Test Type` |
| `globalFormalTestEnvs` | Required. A list, which ATC's source calls the formal test environments. ATC refuses a file that lacks it, with `ATCVR-TP-0006: Missing Formal Test Environments` |
| `globalFormalTestEnvRationale` | Required. A list with one text or more. ATC's source describes it as the rationale for the choice of formal test environment. ATC accepts any text, and its own examples write `N/A`. A file that leaves out the line gets `ATCVR-TP-0005: Missing Formal Test Environment Rationale` |
| `globalSupportedTestEnvs` | Required. A list, which ATC's source calls the supported test environments. A file that leaves it out gets `ATCVR-TP-0007: Missing Supported Test Environments` |
| `globalSupportedSoftwareConfigs` | Required. A list, which ATC's source calls the supported software configurations. ATC accepts any text. A file that leaves out the line gets `ATCVR-TP-0011: Missing Supported Software Configurations` |
| `globalSupportedAssets` | Required. A list, which ATC's source calls the supported test assets. ATC's own examples write `BENCH1` and `LINUX`, and ATC accepts any text. A file that leaves out the line gets `ATCVR-TP-0012: Missing Supported Assets` |
| `globalAssumptions` | Required. A list of the assumptions of the procedures in the file. A file that leaves it out gets `ATCVR-TP-0008: Missing Assumptions` |
| `globalConstraints` | Required. A list of their constraints, which can be `None`. A file that leaves it out gets `ATCVR-TP-0009: Missing Constraints` |
| `globalIsAutomated` | Whether the procedures in the file are automated. It is `true` or `false`, written bare, and ATC refuses `"True"` with `'True' is not of type 'boolean'`. With `false`, or with the line left out, ATC asks why the procedures are run by hand. It shows `ATCVR-TP-0015: Missing Non-Automated Rationale` until the file has a line such as `"globalNonAutomatedRationale": "Run by hand on the bench."` |
| `globalTags` | A list of tags for each procedure in the file, as in `"globalTags": ["planning"]`. Tags above says when ATC checks it |

The lines that start with `@global` in a test source file are the same lines, and ATC shows the same messages for them. There the values are written bare, as in `/// @globalIsAutomated True`, and the reason for a procedure run by hand is a line `/// @globalNonAutomatedRationale` with the reason after it.

ATC's documents name the lines for test environments, software configurations, and assets and do not say what belongs in them. ATC takes their text as it is. `DTE` and `DEFAULT` are words ATC's own examples use for a test environment and a software configuration. Write the words the other procedures in the folder have, and ask the person who wrote those procedures what your team means by each.

ATC reads the `.tpw.json` files alone for this form, so the test source stays free of annotations. Keep the test source where the other procedures' paths point, and write its path after `globalScriptFileSourcePath`.

A repository can have procedure files ahead of its test project. ATC accepts a path to a file that is not there, so you can write the procedure before the test. ATC Files For A Change on [ATC Files](../User-Guide/cm-kit/ATC-Files.md) says under ATC Files For A Change on ATC Files what to tell the reviewer then. Your own build runs the tests.

The check of the type shows a line such as `Extracted 1 test procedures from 1 .tpw.json files`, which counts the procedures and the files ATC read.

## Manual Verifications

A manual verification records that a requirement was verified by demonstration, inspection, or analysis, where a person does the check in place of an automated test.

```markdown
# CR1001 Manual Verifications

## Verification (CR1001-VER-1)

- `Name` Route filter demonstration
- `Verification Method` Demonstration
- `Purpose` Demonstrate the filter on the planning workstation.
- `Relations`
  - `Requirement` CR1001-HLR-1
- `Environment`
  - Planning workstation with the release candidate installed.
- `Acceptance Criteria` A route above the selected level is not offered.
- `Pass / Fail` PASS
- `Step Performed`
  - Load a route above the selected level.
  - Open the route list.
  - Confirm the route is not listed.
- `Verification Date` 09/23/2026
```

`Verification Method` is `Demonstration`, `Inspection`, or `Analysis`. The verification names a requirement or a design element under `Relations`. `Verification Date` is written as month, day, and year with slashes, or as year, month, and day with hyphens.

## Code Coverage By Analysis

Mark a piece of code the tests cannot reach as covered by analysis. Put a start comment and an end comment round the code, with the type of analysis and a description between the start comment and the code.

```csharp
namespace Planner
{
    public class RouteLoader
    {
        public bool Usable(object route)
        {
            /// @CoverageByAnalysisStart
            /// @AnalysisType ANALYSIS_STD
            /// @Description The defensive branch runs only on a corrupt route file.
            if (route == null) { return false; }
            /// @CoverageByAnalysisEnd
            return true;
        }
    }
}
```

ATC refuses a block that lacks `@Description` or an end comment, and an `@AnalysisType` outside its list.

## Interface Control Documents

An interface control document file stands for one revision of an interface document, so a requirement can name the interface's version.

```markdown
# Interface Control Document (CR1001-ICD-1)

## Interface Specifications

- `Name` Route exchange
- `Version` 2.1
- `Purpose` The route exchange message between the planner and the display.
- `Relations`
  - `Requirement` CR1001-HLR-1
- `Body` The message has each route with its threat level.
```

`Version` is required.

## Check By Hand

Check one type at a time while you write it. Write one artifact, run the command for its type, correct what ATC reports, and then write the rest. Run the command from the top of the repository, where `atc_config.yaml` is. The name after `-t` is the type's name from the table under [File Types](#file-types). The number after `-p` is the pipeline's number, which ATC requires and a run by hand gives as `1`. Developer Computers on [ATC](../Configuration/ATC.md) installs `atc-lab`.

PowerShell:

```powershell
atc-lab -c atc_config.yaml -p 1 adapt -t requirements
```

Git Bash:

```bash
atc-lab -c atc_config.yaml -p 1 adapt -t requirements
```

ATC shows a line for each folder it reads and each file it finds. When the files are right, the command exits 0 and its output ends with lines like these. ATC shows the date and the time before each line.

```text
INFO: Parsed 3 .req.md files.
INFO: Skipping authorship extraction.
INFO: All requirements were validated successfully!
```

Two more lines follow, which name the file ATC wrote under `atc_output`.

When a file has a mistake, the command exits 1. An `ERROR` line names the file by its whole path, which is shortened here. The line under it names the artifact, then the rule's number, then the fault.

```text
ERROR: Validation Error(s) in Requirements File at low_level_requirements/CR1001.req.md:
ERROR:   - Requirement CR1001-LLR-1 => ATCVR-REQ-0011: Missing or Invalid Verification Method.
CRITICAL: One or more plugins had validation failures that were not skipped. Exiting.
```

Go by the `ERROR` lines and the exit code. ATC shows `All requirements were validated successfully!` once for each entry under `adaption`, `requirements` in `atc_config.yaml`. So a good run of a repository with two such entries has the line twice, and a run with an `ERROR` line can still have it once, for the entry whose files are right.

Near the top of its output ATC shows a line with `Branch:` and a name, which can be `main` while you are on another branch. ATC does not read the name from Git. See Refused Commit Or Failed Run on [ATC Files](../User-Guide/cm-kit/ATC-Files.md).

The command checks one type alone. It accepts a test case, a test procedure, or a trace comment that names a requirement or a test case the repository's files lack. ATC Files For A Change on [ATC Files](../User-Guide/cm-kit/ATC-Files.md) shows the check that finds those, under Check. Refused Commit Or Failed Run on [ATC Files](../User-Guide/cm-kit/ATC-Files.md) lists each message with its fix.
