# ATC Configuration

`atc_config.yaml` tells ATC where a repository keeps its files, which reports to write, and which quality gates to check. The pipeline engineer writes and keeps the file. Who may change the file, and what the build needs permission for, are under their own headings. [ATC](../Configuration/ATC.md) gives the steps that write the file, and [ATC Artifacts](ATC-Artifacts.md) describes the files the developers write.

## File Location

A repository that ATC reads has one configuration file, at the top of the repository. ATC reads `atc_config.yaml` there unless the command names another file after `-c`.

Run ATC from the top of the repository. ATC reads each folder in the file from the folder it runs in, and it reads the commit from there too. A run started in another folder finds 0 files, writes an `atc_output` folder where it ran, and exits 0.

## Complete Example

This file ran as it stands on a repository with one C# source file and the files that describe it, under your build `6.13.0+local.1` of ATC's release 6.13.0, on Linux and on Windows. Copy it, then change the values the sections below name.

```yaml
metadata:
  project: sample-project
  team: sample
  output_directory: ./atc_output
  project_root: "."
  disable_telemetry: true

command_data:
  include_authors: true

adaption:
  requirements:
    plugins:
      - name: Markdown high level requirements
        plugin_id: requirements_md
        skip_validation_failures: false
        available_locally: true
        settings:
          required:
            directory_paths: ./high_level_requirements
      - name: Markdown low level requirements
        plugin_id: requirements_md
        skip_validation_failures: false
        available_locally: true
        settings:
          required:
            directory_paths: ./low_level_requirements

  design_elements:
    plugins:
      - name: Markdown design elements
        plugin_id: design_elements_md
        skip_validation_failures: false
        available_locally: true
        settings:
          required:
            directory_paths: ./design_elements

  source_code:
    tag_configuration:
      allowable_tags:
        - "llr"
    plugins:
      - name: CSharp trace comments
        plugin_id: source_code_traces_source_comments
        skip_validation_failures: false
        available_locally: true
        settings:
          required:
            directory_paths: ./source_code
            filename_regex: ".*\\.cs$"
            function_regex: ".*[a-zA-Z]+ ([A-Za-z0-9_]+)\\(.*\\)"
            function_group: 1
          optional:
            requirement_start_regex: ".*/// @RequirementSourceStart (.*).*"
            requirement_end_regex: ".*/// @RequirementSourceEnd (.*).*"
            tag_regex: ".*/// @[Tt]ag (.*).*"

  test_cases:
    tag_configuration:
      allowable_tags:
        - "llr"
    plugins:
      - name: Markdown test cases
        plugin_id: test_cases_md
        skip_validation_failures: false
        available_locally: true
        settings:
          required:
            directory_paths: ./test_cases

  test_procedures:
    tag_configuration:
      allowable_tags:
        - "llr"
    plugins:
      - name: JSON test procedures
        plugin_id: test_procedures_json
        skip_validation_failures: false
        available_locally: true
        settings:
          required:
            directory_paths: ./test_procedures

  test_results:
    plugins:
      - name: JUnit results
        plugin_id: test_results_junit
        skip_validation_failures: true
        available_locally: true
        settings:
          required:
            directory_paths: ./test_results
            environment: DTE

generic:
  custom:
    - name: ADO gate status
      plugin_id: lab.plugins.ado_status.report_gate_status
      settings:
        required:
          gate_outcome: $ATC_GATE_OUTCOME
          ado_base_url: $ATC_ADO_COLLECTION_URL
          ado_project: $ATC_ADO_PROJECT
          ado_repository_id: $ATC_ADO_REPOSITORY_ID
          token_env_variable: ATC_ADO_TOKEN
        optional:
          pull_request_id: $ATC_PULL_REQUEST_ID
          ado_api_version: "7.0"

reports:
  traceability_gaps_report:
    - name: Traceability Gaps Report
      plugin_id: traceability_gaps_report
      settings:
        required:
          applied_filter: ""
          ordering: "ID"
          output_format: "CSV"

  implementation_report:
    - name: Implementation Report
      plugin_id: lab.plugins.implementation_report
      settings:
        required:
          applied_filter: ""
          ordering: "NAME"
          output_format: "MD"

  verification_report:
    - name: Verification Report
      plugin_id: lab.plugins.verification_report
      settings:
        required:
          applied_filter: ""
          ordering: "NAME"
          output_format: "MD"

  test_results_report:
    - name: Test Results Report
      plugin_id: test_results_report
      settings:
        required:
          applied_filter: ""
          ordering: "NAME"
          output_format: "MD"

quality_gates:
  - gate_type: UNIQUE_ID_COUNT
    threshold: 0
  - gate_type: ORPHAN_ARTIFACT_COUNT
    threshold: 0
  - gate_type: TESTS_PASSING_PERCENT
    threshold: 100
    settings:
      required:
        test_type: "ALL"
```

## Metadata

The `metadata` section names the project and says where ATC writes.

| Line | Value |
| --- | --- |
| `project` | The project's name. ATC writes a run under a folder of this name |
| `team` | A short name for the team. ATC starts the name of each export file with it, as in `sample-requirements.export.json`. Changing it renames the export files, so choose it once |
| `output_directory` | The folder ATC writes to, under the top of the repository. Add the folder to the repository's `.gitignore` file |
| `project_root` | Leave it as `"."`. ATC runs from the top of the repository |
| `disable_telemetry` | With `true`, ATC turns off the usage data it sends after a command. Set it on a closed network |

## Command Data

The `include_authors` line of the `command_data` section turns on the authorship export. ATC then reads the Git history of the lines of each file it traces, and the log of a run has lines that start `Resolving authorship`. With the line left out, the log reads `Skipping authorship extraction`, and the authorship export has zero entries. The build checks the repository out with its full history for this export.

Leave the branch, the build, and the pipeline out of the file. The command line gives them on each run, as Run Identity below shows.

## Artifact Types

ATC calls a file it traces an artifact. The `adaption` section has one entry for a type of artifact, and an entry lists one or more plugins. A plugin is the reader for one file format, and it has a name you choose, a plugin identifier, and the folders to read.

| Line | Value |
| --- | --- |
| `name` | A name you choose. ATC shows it in the log and in the validation summary |
| `plugin_id` | The reader, from the table below |
| `skip_validation_failures` | With `false`, a file that breaks a rule of its format stops the run. Keep `false` for each type except test results |
| `available_locally` | Keep `true`. ATC then reads the files from the checkout |
| `directory_paths` | The folder to read, or folders with commas between them. ATC reads the subfolders too, and those folders alone. ATC leaves a source file of the same name in another folder out of the trace |
| `allowed_custom_fields` | A list under an artifact type. A field in the list is required on each artifact of that type. ATC keeps a field outside the list too, so leave a field out of the list unless each artifact needs it |
| `allowable_tags` | Under `tag_configuration`, the tags a trace comment or a test file may name. With the list under `test_cases`, ATC also refuses a test case that lacks a `Tags` line. Under `source_code` and `test_procedures`, an artifact passes with its tags left out |

| Artifact type | Entry under `adaption` | Plugin identifier |
| --- | --- | --- |
| Requirements | `requirements` | `requirements_md` |
| Design elements | `design_elements` | `design_elements_md` |
| Test cases | `test_cases` | `test_cases_md` |
| Test procedures | `test_procedures` | `test_procedures_json`, `test_procedures_source_comments` |
| Test results | `test_results` | `test_results_junit`, `test_results_gtest` |
| Manual verifications | `manual_verifications` | `manual_verifications_md` |
| Source code traces | `source_code` | `source_code_traces_source_comments` |
| Code coverage | `code_coverage` | `code_coverage_cobertura`, `code_coverage_vectorcast`, `code_coverage_ldra` |
| Code coverage by analysis | `code_coverage_by_analysis` | `code_coverage_by_analysis` |
| Interface control documents | `interface_control_documents` | `interface_control_documents_md` |
| Data dictionaries | `data_dictionaries` | `data_dictionaries_json`, `data_dictionaries_md` |

The example on this page ran with the requirements, design elements, source code, test cases, JSON test procedures, and JUnit test results entries. The other identifiers are ATC's own and were not run for this page.

Leave out an artifact type the repository does not use. ATC shows `There appear to be no plugins configured for` and the type's name as a warning, and goes on.

### Source Code Traces

The `source_code` entry reads the trace comments in the code. [Trace Comments](Trace-Comments.md) describes the comments.

| Line | Value |
| --- | --- |
| `filename_regex` | A pattern for the names of the files to read, such as `".*\\.cs$"` for C# |
| `function_regex` | A pattern that matches the line a function starts on |
| `function_group` | The number of the group in `function_regex` that is the function's name |
| `requirement_start_regex` | A pattern for the comment that opens a trace |
| `requirement_end_regex` | A pattern for the comment that closes a trace |
| `tag_regex` | A pattern for the comment that names a tag |

A backslash in a pattern is written twice inside double quotation marks, as the example has it.

### Test Procedures

The `test_procedures_json` plugin reads test procedure files whose names end in `.tpw.json`. The `test_procedures_source_comments` plugin reads the procedure comments in the test code in place of those files. It takes a `filename_regex` for the test files and a `comment_pattern` for the mark the comments start with, such as `"///"` for C# and `"'''"` for Visual Basic.

### Test Results

The `test_results_junit` plugin reads the JUnit XML files a test run writes, and `test_results_gtest` reads Google Test's. `environment` names where the tests ran, such as `DTE`. ATC ties a result to the test procedure whose identifier is the test's name in the results file, matching capital and small letters alike.

The results entry has `skip_validation_failures: true`, so a results file that is badly formed does not stop the run.

ATC reads the results in `post_build` and the other files in `pre_build`. The test run writes its results into the folder before `post_build` starts.

## Gate Status Post

The entry under `generic.custom` is a plugin of your additions. In a pull request's build it posts a status named `atc/quality-gates` to the pull request, with the state `succeeded` or `failed`.

A value that starts with `$` is the name of an environment variable, and the plugin reads the variable when it runs. The pipeline sets each variable on the step that runs the plugin. `token_env_variable` is the name of the variable with the token, so the token stays in the variable, outside the file.

The pipeline step that posts the status asks for the plugin by the name `ADO gate status`. Keep that name. With the section left out, the step shows `There appear to be no plugins configured for CUSTOM plugins`, exits 0, and the pull request's status is left unset.

## Reports

The `reports` section has one entry for a report type, and an entry lists one or more reports. `post_build` writes each report the file lists, on each run.

| Line | Value |
| --- | --- |
| `name` | The report's title. ATC names the report file for it, as in `Implementation_Report.report.md` |
| `plugin_id` | The report's writer, from the table below |
| `applied_filter` | An expression that limits the report to the artifacts it selects, such as `artifact_type == REQUIREMENTS and requirement_type == LLR`. Leave it as `""` for the whole run |
| `ordering` | `ID` or `NAME` |
| `output_format` | `MD`, `CSV`, `HTML`, or `ADOC`. A report type takes some of these |

An identifier that starts with `lab.plugins.` is your copy of an ATC report. The copy adds the commit and the ATC version to the report's heading.

| Report type | Plugin identifier | Contents |
| --- | --- | --- |
| `traceability_gaps_report` | `traceability_gaps_report` | Requirements that lack code, a test, or a verification |
| `implementation_report` | `lab.plugins.implementation_report` | Requirements with the code that implements them |
| `verification_report` | `lab.plugins.verification_report` | Requirements with their test cases |
| `test_results_report` | `test_results_report` | Test outcomes by test type |
| `requirements_report` | `lab.plugins.requirements_report` | Each requirement with its fields |
| `requirements_traceability_report` | `requirements_traceability_report` | Requirements with their parents and children |
| `traceability_report` | `traceability_report` | The trace from requirement to code to test |
| `implementation_lineage_report` | `implementation_lineage_report` | One row for a trace |
| `design_elements_report` | `design_elements_report` | Design elements with their traces |
| `data_dictionaries_report` | `lab.plugins.data_dictionaries_report` | Data dictionary elements with their traces |
| `interface_control_documents_report` | `lab.plugins.interface_control_documents_report` | Interface control documents with their traces |
| `requirements_decomp_report` | `requirements_decomp_report` | Requirement trees across levels |
| `requirements_specification_data_report` | `requirements_specification_data_report` | Requirement data for a requirements specification |

The runs for this page wrote the first five. The others were not run for this page.

`atc-lab` checks each `applied_filter` before ATC starts. ATC writes a report of zero rows and exits 0 for a filter it cannot read, so `atc-lab` stops the run with exit code 64 and names the report. To select by tag, write `tags any_in ["llr"]`, which ATC's release and your build both read. The form `"llr" in tags` passed under your build `6.13.0+local.1` and stopped the run under ATC's release 6.13.0 alone.

## Quality Gates

A quality gate compares one measure of the run with a threshold. `post_build` checks the gates last. When a gate fails, `post_build` exits 1 and the build fails.

A gate that counts fails when the count is greater than its threshold. A gate that measures a percentage fails when the percentage is lower than its threshold.

| Gate | Measure |
| --- | --- |
| `UNIQUE_ID_COUNT` | The count of identifiers that more than one artifact has |
| `ORPHAN_ARTIFACT_COUNT` | The count of artifacts that trace to zero other artifacts |
| `TESTS_PASSING_PERCENT` | The share of tests that pass |
| `UNIMPLEMENTED_REQUIREMENTS` | The count of requirements that zero source files trace to |
| `REQUIREMENTS_TEST_COVERAGE_PERCENT` | The share of requirements with a test |
| `CHILDLESS_REQUIREMENTS` | The count of requirements with zero child requirements |
| `CODE_COVERAGE_PERCENT` | The code coverage percentage |

The example on this page ran the first three. With a failing test in the results file, `post_build` showed these lines and exited 1.

```text
WARNING: The ALL tests passing percentage (50.0) is less than the configured threshold (100.0).
CRITICAL: One or more quality gates failed their checks. Exiting.
```

`UNIMPLEMENTED_REQUIREMENTS` and `CHILDLESS_REQUIREMENTS` need a `requirement_type` setting, which is `SYSTEM`, `HLR`, or `LLR`. A gate counts one type, so a file has a gate for each type it counts. This gate stops a build where a low level requirement lacks a trace comment in the code.

```yaml
quality_gates:
  - gate_type: UNIMPLEMENTED_REQUIREMENTS
    threshold: 0
    settings:
      required:
        requirement_type: "LLR"
```

On the development computer, a pull request deleted the trace comments of one low level requirement. With the gate left out of the file, its build passed. The Implementation Report showed `Unimplemented Requirements` 1, and the Traceability Gaps Report had a row for the requirement. With the gate, `post_build` showed this line and exited 1.

```text
ERROR: The number of unimplemented LLR requirements (1) is higher than the configured threshold (0.0).
```

A gate in the file stops the build. To watch a measure and keep builds going, leave its gate out of the file and read the measure in the Traceability Gaps Report and in the export file whose name ends in `traceability-summary.export.json`.

The list `quality_gates: []` turns each gate off. ATC then shows `There are no quality gates defined, so this check passes by default`.

## Run Identity

The command line gives a run its identity, before the command's name. ATC writes the identity into each export file, and the store step refuses a run that lacks it.

| Option | Value | When left out |
| --- | --- | --- |
| `-c`, `--configuration_file` | The configuration file | `atc_config.yaml` |
| `-b`, `--branch` | The branch the run reads | `main` |
| `-i`, `--build_id` | The build's identifier. ATC writes the run under a folder of this name | `build_123` |
| `-p`, `--pipeline_id` | The pipeline's identifier, a whole number | `9999999` |
| `-s`, `--is_protected_branch` | Present when the branch has a policy that blocks a merge | Recorded as unprotected |

[ATC](../Configuration/ATC.md) says which value of the build the pipeline gives each option.

## Commands

Run ATC as `atc-lab`. It takes the arguments `atc` takes and passes them on. Before it starts ATC it makes the checks in the next table, and it stops with exit code 64 and a message when one fails. Where ATC runs, `atc-lab` returns ATC's own code. ATC 6.14.0 returns 2 from `adapt` and `pre_build` where adapted artifacts fail validation, and still writes them.

| Check | Stops the run when |
| --- | --- |
| ATC version | The installed ATC is another release than the one the additions were made for. Your build of that release passes |
| Git | `git` is missing from the path. ATC reads the commit with Git |
| Pipeline identifier | The value after `-p` is blank, or other than a whole number |
| Test procedure comments | A comment ends at its name, with its value left out, a procedure's identifier differs from the name of its test method, or a procedure is above a Google Test `TEST_P` or a pytest test under `parametrize`. [ATC Artifacts](ATC-Artifacts.md) says under Result Tie which procedures the check passes over |
| Report filters | ATC cannot read an `applied_filter` |

| Command | Work |
| --- | --- |
| `version` | Shows the ATC version, from the installed package alone |
| `validate` | Checks the configuration file alone |
| `pre_build` | Reads the artifacts that are there before the build, checks each against the rules of its format, and writes each type as a JSON file |
| `post_build --skip_publish` | Reads the test results and the code coverage, works out the trace measures and the authorship, writes the reports, and checks the quality gates. `--skip_publish` stops ATC from sending the measures to a metrics service |

| Exit code | Meaning |
| --- | --- |
| 0 | ATC ran and the command passed |
| 1 | The configuration has an issue, an artifact broke a rule, or a quality gate failed |
| 2 | ATC 6.14.0's `adapt` or `pre_build` found adapted artifacts that fail validation |
| 64 | A check of `atc-lab` failed, and ATC did not start |

## Output

ATC writes a run under the output folder, the project's name, and the build's identifier.

| Folder | Contents |
| --- | --- |
| `atc_output/<atc-project>/<build-id>/artifacts` | The artifacts ATC read, one folder for a type, as JSON |
| `atc_output/<atc-project>/<build-id>/exports` | The trace measures, the coverage, and the authorship, as JSON |
| `atc_output/<atc-project>/<build-id>/reports` | The reports, one folder for a report type |

`<atc-project>` is the `project` line of the file, and `<build-id>` is the value after `-i`.

## Settings That Go Wrong

Each row here passed `validate` or exited 0 in a run for this page while it left the run wrong.

| Setting | What happens | What to do |
| --- | --- | --- |
| A folder in `directory_paths` that is mistyped or missing | `validate` passes. `pre_build` shows `did not extract any artifacts. Skipping it` for the plugin and exits 0, and the gates pass on a run of zero artifacts | Read the `discovered` lines of `pre_build`, which give the count of files each plugin found |
| ATC run from a folder below the top of the repository | Each plugin finds 0 files, and the run exits 0 | Run from the top of the repository |
| `test_type` of `TESTS_PASSING_PERCENT` set to `RBUT` or another one type | ATC shows `found no test summary data for specified type RBUT` and passes the gate with a test failing | Set `test_type: "ALL"` |
| A results folder with zero test results | ATC shows `found zero total tests for specified type ALL` and passes the gate | Have the test run write its results before `post_build` |
| A `plugin_id` that starts with `lab.` on a computer whose ATC environment lacks your additions | `validate` reports `unrecognized plugin_id` and exits 1 | Install the additions beside ATC |
| The `generic.custom` section left out | The pull request's ATC status is left unset, and each step passes | Keep the section, with the name `ADO gate status` |
| `include_authors` left out | The authorship export has zero entries | Add the line under `command_data` |
| `-p` given a value other than a whole number | `atc-lab` stops with `is not a whole number` and exit code 64 | Give a whole number, such as `1` for a run by hand |
| `-i` or `-p` left out | The run takes `build_123` or `9999999`, and the store step refuses it | Give both on each run |
| Two runs by hand with different build identifiers and one output folder | The output folder has both runs, and the store step stores them as one set that lacks an export list | Delete `atc_output` before a run you mean to store |

## Access

ATC leaves users and permissions to the server and the file system. The server's permissions on the repository and the pipeline, and the file permissions of the evidence store, decide who can change what ATC reads and who can read what it writes.

### Configuration Changes

`atc_config.yaml` and the pipeline definition are files in the repository. A person with Contribute on the repository changes them on a branch, and the change reaches the integration branch through a pull request with the approvals that branch's policies ask for.

| Role | Work | Permission |
| --- | --- | --- |
| Pipeline engineer | Keeps `atc_config.yaml`, the pipeline definition, and the build agents | Contribute on the repository, and permission to edit the pipeline and the branch policies |
| Configuration management lead | Decides the threshold of each quality gate, and which gates are in the file | The pipeline engineer makes the change in the file |
| Developer | Writes the trace comments and the files ATC reads | Contribute on the repository |

A change to `quality_gates` can turn a gate off, and a change to the pipeline definition can drop an ATC command. Run `validate` on a changed file before its pull request completes, and read the `[quality_gates]` lines of the summary, which list each gate with its threshold.

### Build Identity

The pull request build runs as the project's build service. The store step runs as the account of the agent.

| Permission | Used for |
| --- | --- |
| Read on the repository, for the build service | The checkout, and the step that reads the branch's policies |
| Contribute to pull requests on the repository, for the build service | The status post |
| The project setting that limits the job authorization scope to the project | The server then checks the two permissions above |
| Write on the evidence store's folder, for the agent's account | The store step |

Give other accounts read access to the evidence store alone. The kit's link step and gate use the token in the pipeline's `cm-token` variable, which [Pipelines](../Configuration/Pipelines.md) describes.
