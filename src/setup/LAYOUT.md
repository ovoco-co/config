# System Area Layout

This folder is the pattern of a configuration management system set up from the kits' manuals: where
each part lives, the settings files that drive it, and the variables the tests read. It is copied from
a development computer where the system was built from cm-kit, with its CMDB module, and atcv1 alone. Copy the
layout and the files, and put your own values in place of this computer's.

Each part below says whether it is built and proven on that computer, or still to come.

## Folders

| Folder | Contents | What reads or writes it | State |
| --- | --- | --- | --- |
| `C:\cm\kits\cm-wheels` | cm-kit's wheel and the wheels it needs | The kit's install, the pipelines' install step | Built |
| `C:\cm\kits\atc-wheels` | ATC's release wheel, the local build's wheel, the additions' wheel, and their dependencies | ATC's install, the ATC pipeline | Built |
| `C:\cm\kits\test-wheels` | pytest and the wheels it needs, for the system project's tests | The test step of the pull request build | Built |
| `C:\cm\env\kit-env` | The Python environment cm-kit runs in | Every `cm` command | Built |
| `C:\cm\env\atc-env` | The Python environment ATC and the additions run in | `atc-lab` on the workstation | Built |
| `C:\cm\projects\CM-System` | The clone of the system project's repository: the source, the requirement files ATC converts and keeps, `atc_config.yaml`, the pipeline definitions | Developers, ATC, the pull request build | Built |
| `C:\cm\projects\cm-workspace` | cm-kit's workspace, with `settings.toml`, the store `record.db`, and the `output` folder the commands write to | Every `cm` command | Built |
| `C:\cm\projects\cm-workspace\inputs` | What other roles hand the lead: the change request export, the sheets, the media folder | `cm intake convert`, the sheet loads, `cm release media` | Built for the change request export and the media. The sheets are to come |
| `C:\cm\projects\cm-workspace\svd` | The section files of the SVD that the records do not hold | `cm release svd` | Built |
| `C:\cm\projects\cm-workspace\inputs\exchange` | The sheets the CMDB module's exchange writes for cm-kit | `cm release values` and the other loads of the exchange's sheets | Built |
| `C:\cm\projects\cmdb-workspace` | The CMDB module's workspace: `settings.toml` and the model and records it keeps in the CM database | Every `cm cmdb` command | Built. The CMDB module runs from cm-kit's environment, `C:\cm\env\kit-env` |
| `C:\cm\evidence` | ATC's evidence store: one folder for each stored run | ATC's store step writes it, `cm pipeline collect` reads it | Built |
| `C:\cm-test` | The test area: the test workspace `cm-workspace`, the test evidence store `evidence`, the test project's clone under `clones`, and `test.env` | Each kit's gate, `check.py`, which runs the integration tests only with the test area file `CM_TEST_ENV` names | Built |

## Database

`CM` on SQL Server Express: the CMDB module's records in the `cm` schema, cm-kit's warehouse in the `wh`
schema. The `cm` tables hold the system's records, and the `wh` tables are loaded from them and from the record export.

## Settings Files

| File | Kit | State |
| --- | --- | --- |
| `settings/cm-kit-settings.toml` | cm-kit, `C:\cm\projects\cm-workspace\settings.toml`, for a project with four repositories, each with a table of its own. A comment above each section says what it is for. The kit folders in its `manual` section are the default layout's | Built: the loads, the project setup, and the policy check read each repository from it |
| `settings/repository-settings.toml` | The copy of that file each repository holds at its top, where a build reads it. It leaves out each `clone` line, the `evidence_store` line, and the `manual` section | Built for Route-Planner |
| `settings/cmdb-kit-settings.toml` | The CMDB module, `C:\cm\projects\cmdb-workspace\settings.toml` | Built |
| `settings/route-planner/azure-pipelines-atc-windows.yml` | The pull request build of a repository that runs ATC, at the top of Route-Planner: ATC's Windows definition with the kit's install, link, test, gate, and evidence steps, its own environment folder on the agent, and its integration branch under `trigger` | Built: pull request build 1908 and the branch builds 1910 and 1912 pass |
| `settings/route-planner/atc_config.yaml` | ATC's configuration for Route-Planner, with its own project and team names, its code folder, and its requirement identifier pattern | Built: `validate` ends with no issue. Its quality gates stop a build where a low level requirement has no trace comment in the code: build 1796 failed at that gate |
| `settings/data-viewer/cm-pipeline.yml` | The pull request build of a repository that does not run ATC, as `cm pipeline template --agent windows` prints it, with the agent pool and the wheel folder in place. Workflow-Control's file is the same | Built: pull request builds 1774 and 1775 and the branch builds 1779 and 1780 pass |
| `settings/route-planner/cm-decisions.json` | A decisions file with a control day and three acceptances of commits pushed without a pull request | Built: the gate of build 1772 reads it and passes |
| `settings/workflow-control/cm-decisions.json` | A decisions file with a control day, one acceptance, and a report period, while another acceptance is deferred | Built: the gate of build 1779 prints `Reported, not stopped` and the build goes on |
| `settings/atc_config.yaml` | ATC, at the top of the system project's repository, `C:\cm\projects\CM-System\atc_config.yaml` | Built: `validate`, `pre_build`, and `post_build` pass on the repository |
| `settings/azure-pipelines-atc-windows.yml` | The system project's pull request build, at the top of its repository: the same definition with the kit's steps, its own test step, and the change request export's folder | Built: pull request build 1907 and the `DevMaster` builds 1909 and 1911 pass |
| `settings/cm-decisions.json` | The chief engineer's decisions, at the top of the system project's repository | Built: the gate reads it |
| `settings/.pre-commit-config.yaml` | The commit check, at the top of the system project's repository | Built: each commit runs the five checks |
| `settings/.azuredevops/` | The two pull request templates, at the top of the system project's repository | Built |
| `inputs/cr-exports/TST-0001.md` | The change request export, in the workspace's `inputs\cr-exports` folder, and in the repository's `requirements\cr-exports` folder | Built: converted into Feature 1460 and the requirement `TST-0001` |
| `svd/` | The section files of the SVD, `C:\cm\projects\cm-workspace\svd` | Built: `cm release svd` wrote the SVD of `Release-6.0.0-FR-B1` |
| `settings/test.env` | The variable names the tests read, with no values. `TEST_SECRETS` names the secrets, which the shell sets and no file has | Built: cm-kit's integration tests, the CMDB module's among them, pass from it |

## Examples

`examples/README.md` shows the process done once on the evaluation server: a change request from its export to a completed pull request, a change that lost a trace comment, a need in two repositories, a scrum team's sprint record, a kanban board with limits, a release, and the decisions. `examples/screenshots` has the pictures of the server's pages the page shows.

## Kit Files

These are copies of the YAML files in the kits' repositories, at the path each has in its repository. The system's own pipeline definition is made from the Windows one, and is in `settings`.

| File | What it is |
| --- | --- |
| `kits/atcv1/lab/config/atc_config.lab.yaml` | The ATC configuration of atcv1's own sample repository |
| `kits/atcv1/lab/pipeline/azure-pipelines-atc-windows.yml` | The pull request build with ATC and the kit, for a Windows build agent |
| `kits/atcv1/lab/pipeline/azure-pipelines-atc.yml` | The same build, for a Linux build agent |
| `kits/atcv1/lab/pipeline/azure-pipelines-publish-bundle.yml` | The pipeline that builds and publishes the delivery bundle |

## Trace

The System Map page of the kit's manual, filled with this computer's values, follows a change stage by stage, and names the tables each stage fills. `cm record manual` writes it to `output\manual\Reference\System-Map.md` in the workspace folder.
