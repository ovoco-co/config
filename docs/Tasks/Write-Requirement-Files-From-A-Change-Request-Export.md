# Write Requirement Files From A Change Request Export

Put a change request export into a repository, have ATC turn each change request into a requirement file, and complete the files so ATC accepts them. The requirements developer does this in a clone of the repository, after an export arrives and after the pipeline engineer has added ATC to the repository. [Convert A Change Request Export](Convert-A-Change-Request-Export.md) records the same export in the kit and makes the Features, and [Write The ATC Files For A Change](Write-The-ATC-Files-For-A-Change.md) writes the test cases and the trace comments that follow.

The export documents go in the repository, in the folder `requirements/cr-exports`. ATC's converter writes one requirement file for each change request into the run's output folder. You copy each new file into the requirements folder, fill in the fields the export lacks, and commit it. The requirements folder is the one `atc_config.yaml` names on the `directory_paths` line under `adaption`, then `requirements`. A repository that keeps high level and low level requirements apart names two folders there, on that line or in an entry for each level, and your files go in the high level one, such as `high_level_requirements`. The commands write the folder as `<requirements-folder>`. The converter writes its files again on each run, so you complete the copy in the requirements folder and leave the file it wrote as it is.

The branch you make here has a name of your own, so the build's link step adds no link to its pull request. You link the pull request by hand to one Feature the export made, in the step that makes it. The product owner reads the files on your branch before approving that Feature, so complete the pull request after the approval.

## Prerequisites

- A clone of the repository, with `atc_config.yaml` at its top. `<clone-folder>` is the clone's folder. [Add ATC To A Repository](Add-ATC-To-A-Repository.md) makes the file.
- ATC and the team's additions installed in an environment, active in your terminal. [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md) makes the environment, and in PowerShell sets `PYTHONUTF8` under After A Restart. That page also installs the commit hook and adds a line to the clone's `.gitignore`, so where `git status --short` lists that file, name it in the first command of the step that commits.
- The export folder, with one document for each change request, as the customer's tracker wrote it. `<export-folder>` is that folder. [Export Format](../Reference/Export-Format.md) shows a document's layout.
- The identifiers of the requirements in the repository that the change requests trace to, such as the specification paragraphs in the requirements folder, and the pattern those identifiers follow, which the step that adds the converter needs.
- The responsible engineers' answer on whether each change request bears on safety and on security, as `Yes` or `No` with the reason for a `Yes`. [Role Guide](../Overviews/Role-Guide.md) says under Responsible Engineer what they decide, and the configuration management lead gives you their names. Ask them before you start, and name them in the pull request's description. The product owner reads their answer in the file before approving the change.
- The ids of the Features the export made, from the create report of [Convert A Change Request Export](Convert-A-Change-Request-Export.md). The pull request links one of them.

## Steps

1. Open a terminal at the top of your clone, and make a branch for this work from the integration branch. `<branch>` is a name you choose, and `<integration-branch>` is the branch pull requests complete into, which the configuration management lead names from the settings file.

   PowerShell:

   ```powershell
   cd <clone-folder>
   git fetch origin
   git switch -c <branch> origin/<integration-branch>
   ```

   Bash:

   ```bash
   cd <clone-folder>
   git fetch origin
   git switch -c <branch> origin/<integration-branch>
   ```

   Git prints the branches it fetched, or no line when your clone has them. Then it prints that the branch is set up to track `origin/<integration-branch>`, and `Switched to a new branch` with the branch's name.

   Where the switch leaves no `atc_config.yaml` in your clone, the pipeline engineer's pull request that adds ATC has yet to complete, and this task comes after it. A branch made from the integration branch before then lacks the pipeline definition too, and fails its pull request build. Wait for that pull request. Where your work cannot wait, make your branch from the pipeline engineer's branch, with its name in place of `<integration-branch>`. Your pull request then has the pipeline engineer's commits too until theirs completes, and the team lead completes theirs first.

2. Copy the export documents into the folder `requirements/cr-exports`. The command makes the folder where it is missing.

   PowerShell:

   ```powershell
   New-Item -ItemType Directory -Force requirements\cr-exports
   Copy-Item <export-folder>\*.md requirements\cr-exports\
   ```

   Bash:

   ```bash
   mkdir -p requirements/cr-exports
   cp <export-folder>/*.md requirements/cr-exports/
   ```

   PowerShell lists the folder. Bash prints no line. ATC reads a requirement from a file whose name ends in `.req.md`, so it reads none of the export documents as requirements.

3. Add the converter to `atc_config.yaml`. Open the file in a text editor and add this block at the end. Where the file has a `generic:` line and a `custom:` line under it already, add the lines from `- name` on under that `custom:` line instead.

   ```yaml
   generic:
     custom:
       - name: Change requests to requirements
         plugin_id: lab.plugins.change_request_conversion.change_requests_to_requirements
         settings:
           required:
             input_path: $ATC_CHANGE_REQUEST_EXPORT
             output_path: "./atc_output/change-requests"
             separate_md_files: true
           optional:
             default_requirement_type: HLR
             origin_system: "Change request export"
             requirement_id_regex: "<requirement-id-pattern>"
             unallocated_id_regex: "<unallocated-id-pattern>"
   ```

   | Line | What it does |
   | --- | --- |
   | `input_path` | Names the export folder. The converter reads the folder from the `ATC_CHANGE_REQUEST_EXPORT` environment variable, which the next step sets |
   | `output_path` | Names the folder the requirement files go to. The folder is under `atc_output`, which `.gitignore` keeps out of a commit |
   | `default_requirement_type` | Makes each converted change request a high level requirement |
   | `origin_system` | Fills the `Origin System` field of each file |
   | `requirement_id_regex` | Matches a requirement reference in the export. `<requirement-id-pattern>` is a regular expression that matches the identifiers of the requirement files in the repository, such as `SRS-\\d{4}` for identifiers like `SRS-0101`. A reference the pattern does not match yields no trace link |
   | `unallocated_id_regex` | Matches a reference to a requirement that has no number yet. `<unallocated-id-pattern>` is a regular expression for that form, such as `SRS-NEW\\b` |

   Tell the pipeline engineer that the export folder is in the repository, at `requirements/cr-exports`. The kit's pipeline definition has a step named `Convert the change request export`, which runs this same plugin once its `changeRequestExport` variable names that folder, and the build then prints the conversion's report in that step's log on each run. [Run ATC In The Pull Request Build](Run-ATC-In-The-Pull-Request-Build.md) lists the variable.

4. Run the converter. `<branch>` is the branch you are on.

   PowerShell:

   ```powershell
   $env:ATC_CHANGE_REQUEST_EXPORT = "./requirements/cr-exports"
   atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 generic_plugins -t custom -n "Change requests to requirements"
   ```

   Bash:

   ```bash
   export ATC_CHANGE_REQUEST_EXPORT=./requirements/cr-exports
   atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 generic_plugins -t custom -n "Change requests to requirements"
   ```

   ATC prints its banner, then a `Writing output file` line for each change request, then its report. The report's lines are in the table.

   | Line | Meaning |
   | --- | --- |
   | `Converted 2 change request records into requirement artifacts.` | The number of requirement files written |
   | `Skipped 1 records that are not of type change request`, then the files | Documents whose `Type` field names another kind of record, such as a problem report. They stay in the folder and get no file |
   | `change requests yield no trace link and need a decision`, then the numbers | Change requests whose `Requirement Reference` field names no requirement. Each needs a parent, or a reason it has none, before ATC accepts it |
   | `requirements carry no safety or security assessment` | Change requests whose safety and security answers you write in the step that completes the files |

5. Copy each new requirement file into the requirements folder. `<number>` is the change request's number, as the file's name shows it. Copy a file only where the folder has no file of that name, since a copy there has your completed fields.

   PowerShell:

   ```powershell
   Copy-Item atc_output\change-requests\<number>.req.md <requirements-folder>\
   ```

   Bash:

   ```bash
   cp atc_output/change-requests/<number>.req.md <requirements-folder>/
   ```

   The command prints no line.

6. Complete each file you copied. Open it in a text editor and change the lines in the table. Keep the other lines as the converter wrote them, since they come from the export. Among them are the lines the converter writes from the export's rows, such as `Formal Number` and `CR Type`, which [Export Format](../Reference/Export-Format.md) lists under Rows ATC Reads. [ATC Artifacts](../Reference/ATC-Artifacts.md) gives the rule for each line under Requirements, and the lines a repository's own requirements add.

   | Line as the converter writes it | Change it to |
   | --- | --- |
   | `Note`, then text that says the file is overwritten on every conversion | Delete the line. The copy in the requirements folder is yours, and the converter writes over the file in `atc_output` alone |
   | `Safety Relevant` UNSPECIFIED | `Yes` or `No`, as the responsible engineers answered. Add a `Safety Relevant Rationale` line where it is `Yes` |
   | `Security Relevant` UNSPECIFIED | `Yes` or `No`, as the responsible engineers answered. Add a `Security Relevant Rationale` line where it is `Yes` |
   | `Verification Method` UNSPECIFIED | `Test`, `Demonstration`, `Inspection`, or `Analysis` |
   | `Verification Method Rationale`, with no text | Text where the method is other than `Test`. Delete the line where the method is `Test` |
   | `Body`, with no text or with the text of the document's `## Description` section | The requirement's text, as one sentence with "shall" in it. Where the description says more, shorten it to that sentence |
   | No `Software Level` line | Add a `Software Level` line with the level, such as `D`, no lower than the parent's level |
   | `Trace Parent`, then the export's reference | The identifier of the requirement in the requirements folder that the reference names. Keep the line where the reference is that identifier already. Where the folder's other files write a parent as a link, write it in their form, as [ATC Artifacts](../Reference/ATC-Artifacts.md) gives under Parent Links |
   | No line for a field the folder's other requirements have, such as `Data Rights` or `Export Control` | Add the line, with the words those files use. A field `atc_config.yaml` lists under `allowed_custom_fields` is required, as [ATC Artifacts](../Reference/ATC-Artifacts.md) says under Requirements |
   | No `Relations` lines, and a second `Note` line that says the request names no requirement | The change request has no parent. Put `Derived` at the front of the heading, add a `Derived Rationale` line that says why, and delete the `Note` line |

7. Check the requirements. ATC reads each file in the requirements folder and refuses a run where one breaks a rule. Where `atc_config.yaml` names a plugin of the repository's own, whose `plugin_id` starts with `plugins.`, set `PYTHONPATH` to the top of the clone first, with the command under Build Checks on [Fix A Refused Commit Or A Failed ATC Run](Fix-A-Refused-Commit-Or-A-Failed-ATC-Run.md), or `validate` refuses the plugin's id.

   PowerShell:

   ```powershell
   atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 validate
   atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 pre_build
   ```

   Bash:

   ```bash
   atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 validate
   atc-lab --configuration_file atc_config.yaml --branch <branch> --build_id hand-1 --pipeline_id 1 pre_build
   ```

   `validate` ends with `Issues to address: 0`. `pre_build` exits 0, and its log has a line that the Markdown Requirements plugin discovered your requirement files. It can also print `WARNING: GitCommandError: Unable to extract author information from`, then a file's name, for a file no commit has yet. The warning reports no fault. The step that commits comes after this one, and the pull request's build, which reads committed files, prints no such line. Where `pre_build` exits 1, the lines that start `ERROR` name the file, the requirement, and the rule, and the table under Failures gives the fix.

8. Commit the export documents and the completed requirement files, push the branch, and open a pull request into the integration branch.

   PowerShell:

   ```powershell
   git add requirements/cr-exports <requirements-folder> atc_config.yaml
   git commit -m "Add the change requests of the export and their requirements"
   git push -u origin <branch>
   ```

   Bash:

   ```bash
   git add requirements/cr-exports <requirements-folder> atc_config.yaml
   git commit -m "Add the change requests of the export and their requirements"
   git push -u origin <branch>
   ```

   Git prints the commit's line and the push's lines. The run's output in `atc_output` stays out of the commit.

   Open the pull request on the server, as [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) gives in its steps that open one. In the `Work items to link` box, type the id of one Feature the export made. In the description, name the responsible engineers, and fill the definition of done as that page gives it. A requirement file has no unit test, so the `pre_build` run of the step that checks the requirements is its evidence. Write the item with the requirements folder as the plan's file, yourself as the person who ran it, the day, and `exit 0` as the outcome, and check it. An item left out reads `unit test evidence missing` in the unit test audit. The build's link step then prints that the pull request is linked by hand, and its change is that Feature.

9. Give the product owner the branch's name and the path of each requirement file, so the owner reads the safety and security lines on the server's Files page with the branch selected. Give the developers the branch's name, so they bring the files into their work once the pull request completes. Complete the pull request after the owner has approved the Feature it links. A pull request completed before that puts a commit on the integration branch that reads `unapproved` until the approval, and the gate stops each build on it.

## Check

`git status --short` lists no file under the requirements folder. `pre_build` exits 0 on the branch. The pull request's build runs ATC with your requirement files. Its `Adapt artifacts` step prints the requirements plugin's `discovered` line with the count of requirement files in the folder, and names no file. Compare the count with the same line in the last build of the integration branch. It is higher by the files you added.

## Untested

The PowerShell commands have not been run. A run of the steps in PowerShell on Windows, ending with a pull request build, proves them.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `ATCVR-REQ-0006: Missing or Invalid Safety Relevant Value.` | The file still has `UNSPECIFIED` from the converter | Write `Yes` or `No` |
| `ATCVR-REQ-0007: Missing or Invalid Security Relevant Value.` | The file still has `UNSPECIFIED` from the converter | Write `Yes` or `No` |
| `ATCVR-REQ-0010: Missing Body.` | The `Body` line has no text | Write the requirement's text |
| `ATCVR-REQ-0011: Missing or Invalid Verification Method.` | The file still has `UNSPECIFIED` from the converter | Write `Test`, `Demonstration`, `Inspection`, or `Analysis` |
| `ATCVR-REQ-0012: Missing Verification Method Rationale.` | The method is other than `Test`, and the rationale line has no text | Write the rationale |
| `ATCVR-REQ-0016: Missing or Invalid Software Level and/or Level of Rigor.` | The file has no `Software Level` line | Add the line with the level |
| `ATCVR-REQ-0023: Non Existent Trace Parents:`, then an identifier | The parent is the export's reference, or a requirement that is not in the repository | Write the identifier of a requirement in the requirements folder |
| `unrecognized plugin_id`, then an id that starts with `plugins.`, from `validate` | `atc_config.yaml` names a plugin of the repository's own, and `PYTHONPATH` is not the top of the clone | Set `PYTHONPATH` as the step that checks the requirements says, and run the command again |
| `ATCVR-REQ-0029: Missing Parent Trace, Derived Rationale, or specified as Child Trace.` | The change request's export named no requirement | Write a parent, or make the requirement derived with a `Derived Rationale` line |
| `Converted 0 change request records` | `ATC_CHANGE_REQUEST_EXPORT` names a folder with no export documents, or the terminal is not at the top of the clone | Set the variable again in this terminal, from the top of the clone |
| A requirement file in the requirements folder lost your completed lines | The converter's `output_path` names the requirements folder, so the converter wrote over your copy | Set `output_path` to `./atc_output/change-requests`, take the file back with `git restore`, and run the converter again |
