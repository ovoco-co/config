# System Area Layout

This folder is the pattern of a configuration management system set up from the kits' manuals: where
each part lives, the settings files that drive it, and the variables the tests read. It is copied from
a development computer where the system was built from cm-kit, CMDB-kit, and atcv1 alone. Copy the
layout and the files, and put your own values in place of this computer's.

Each part below says whether it is built and proven on that computer, or still to come.

## Folders

| Folder | Contents | What reads or writes it | State |
| --- | --- | --- | --- |
| `C:\cm\kits\cm-wheels` | cm-kit's wheel and the wheels it needs | The kit's install, the pipelines' install step | To come |
| `C:\cm\kits\atc-wheels` | ATC's release wheel, the local build's wheel, the additions' wheel, and their dependencies | ATC's install, the ATC pipeline | To come |
| `C:\cm\env\kit-env` | The Python environment cm-kit and CMDB-kit run in | Every `cm` and `cmdb` command | To come |
| `C:\cm\env\atc-env` | The Python environment ATC and the additions run in | `atc-lab` on the workstation | To come |
| `C:\cm\projects\CM-System` | The clone of the system project's repository: the source, the requirement files ATC converts and keeps, `atc_config.yaml`, the pipeline definitions | Developers, ATC, the pull request build | To come |
| `C:\cm\projects\cm-workspace` | cm-kit's workspace, with `settings.toml`, the store `record.db`, and the `output` folder the commands write to | Every `cm` command | To come |
| `C:\cm\projects\cm-workspace\inputs` | What other roles hand the lead: the change request export, the sheets, the media folder | `cm intake convert`, the sheet loads, `cm release media` | To come |
| `C:\cm\projects\cmdb-workspace` | CMDB-kit's workspace: `settings.toml` and the model and records it keeps in the CM database | Every `cmdb` command | To come |
| `C:\cm\evidence` | ATC's evidence store: one folder for each stored run | ATC's store step writes it, `cm pipeline collect` reads it | To come |
| `C:\cm-test` | The test area: the test workspace, the test evidence store, and `test.env` | The three kits' integration tests | To come |

## Database

`CM` on SQL Server Express: CMDB-kit's records in the `cm` schema, cm-kit's warehouse in the `wh`
schema. To come.

## Settings Files

| File | Kit | State |
| --- | --- | --- |
| `settings/cm-kit-settings.toml` | cm-kit, `C:\cm\projects\cm-workspace\settings.toml` | To come |
| `settings/cmdb-kit-settings.toml` | CMDB-kit, `C:\cm\projects\cmdb-workspace\settings.toml` | To come |
| `settings/atc_config.yaml` | ATC, at the top of the system project's repository, `C:\cm\projects\CM-System\atc_config.yaml` | Built: `validate`, `pre_build`, and `post_build` pass on the repository |
| `settings/test.env` | The variable names the tests read, with no values | To come |

## Kit Files

These are copies of the YAML files in the kits' repositories, at the path each has in its repository. The system's own pipeline definitions are made from the atcv1 ones and go in `settings` once they run.

| File | What it is |
| --- | --- |
| `kits/atcv1/lab/config/atc_config.lab.yaml` | The ATC configuration of atcv1's own sample repository |
| `kits/atcv1/lab/pipeline/azure-pipelines-atc-windows.yml` | The pull request build with ATC and the kit, for a Windows build agent |
| `kits/atcv1/lab/pipeline/azure-pipelines-atc.yml` | The same build, for a Linux build agent |
| `kits/atcv1/lab/pipeline/azure-pipelines-publish-bundle.yml` | The pipeline that builds and publishes the delivery bundle |

## Trace

How a change moves through the system, and where to look at each stage. To come.
