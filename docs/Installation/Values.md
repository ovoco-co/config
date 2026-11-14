# Values

Gather the values the Installation and Configuration pages ask for before you start, so no page stops while you wait for a person's answer. A command in this manual has placeholders in angle brackets for your own values. You type each value once, in a settings file, and the kit then writes a copy of the manual with the value in each command, ready to copy and paste. The configuration management lead does this first, in each domain, and asks each person the table names.

## Values From Other People

The table has each value that stays the same from one run to the next, in the order the pages use them. The third column names the person who gives the value. Ask for each one now. A page whose value is still missing can wait, and the pages before it go on.

| Placeholder | Value | Given by | First used on |
| --- | --- | --- | --- |
| `<cm-kit-address>` | The address of cm-kit's repository, or the folder of a copy of it | The configuration management lead | [Computer](Computer.md) |
| `<cmdb-kit-address>` | The address of CMDB-kit's repository, or the folder of a copy of it | The configuration management lead | [Computer](Computer.md) |
| `<additions-address>` | The address of the repository of the additions to ATC, or the folder of a copy of it | The configuration management lead | [Computer](Computer.md) |
| `<atc-mirror>` | The address of the repository with ATC's source and the tags of ATC's release and of your build | The README of your additions, under ATC | [Computer](Computer.md) |
| `<atc-release>` | The version of ATC as its maker releases it, such as `6.13.0` | The pipeline engineer | [Computer](Computer.md) |
| `<atc-build>` | The version of your build of ATC, such as `6.13.0+local.2` | The pipeline engineer | [Computer](Computer.md) |
| `<collection>` | The address of the collection on the server, such as `https://<server>/DefaultCollection` | The project administrator, and the lead writes it in the settings file | [Computer](Computer.md) |
| `<project>` | The name of the project on the server | The project administrator, and the lead writes it in the settings file | [Computer](Computer.md) |
| `<repository>` | The name of a repository the settings file names. In a command block, and in a TOML or YAML block such as a settings file example, `cm record manual` fills it with the default repository, and each repository's filled copy with that repository | The configuration management lead, from the settings file | [Computer](Computer.md) |
| `<python-version>` | A version of Python, such as `3.14` | You | [Kits](Kits.md) |
| `<additions-package>` | The name of the package of your additions to ATC, as the name of its wheel in the wheel folder starts | The pipeline engineer | [Kits](Kits.md) |
| `<workspace-folder>` | The folder with the settings file, the store, and the output folder | You, and the lead's is the folder the settings file is in | [Kits](Kits.md) |
| `<network>` | A short name for the network a workspace folder is on, such as `office`. The kit writes it in its evidence files and starts a transfer's reference with it | The configuration management lead, from the settings file | [Workspaces](Workspaces.md) |
| `<default-repository>` | The repository a command reads when `--repository` is left out, which the settings file's `code` section names on its `default` line | The configuration management lead, from the settings file | [Workspaces](Workspaces.md) |
| `<integration-branch>` | The name of the branch pull requests complete into | The configuration management lead, from the settings file | [Workspaces](Workspaces.md) |
| `<clone-folder>` | The folder of a clone of the repository | You, and the lead writes the lead's own in the settings file | [Workspaces](Workspaces.md) |
| `<sql-server>` | The name of the SQL Server the warehouse is on, as the settings file's `warehouse.server` gives it | The database designer, and the lead writes it in the settings file | [Workspaces](Workspaces.md) |
| `<cm-database>` | The name of the CM database, where CMDB-kit keeps the configuration items, as the settings file's `warehouse.cm_database` gives it | The database designer, and the lead writes it in the settings file | [Workspaces](Workspaces.md) |
| `<sql-user>` | The name of a SQL login, for a command that signs in to SQL Server | The database designer, or the DBA group for a design database, and the lead writes it in the settings file | [Workspaces](Workspaces.md) |
| `<token-variable>` | The name of the environment variable your token is in, such as `CM_TOKEN`. The kit reads the token from it and prints the variable's name alone | The configuration management lead, from the settings file | [Tokens](Tokens.md) |
| `<test-project>` | The test area's project on the server | The project administrator | [Test Area](Test-Area.md) |
| `<test-repository>` | The code repository of the test area's project | The project administrator | [Test Area](Test-Area.md) |
| `<test-integration-branch>` | The branch the test area's pull requests complete into | The project administrator | [Test Area](Test-Area.md) |
| `<test-cm-database>` | The test area's CM database | The DBA group | [Test Area](Test-Area.md) |
| `<pipeline>` | The name of the pipeline that validates pull requests into the integration branch. See the server's Pipelines page. | The pipeline engineer, and the lead writes it in the settings file | [Server Project](../Configuration/Server-Project.md) |
| `<scripts-folder>` | A folder of the repository a database's scripts are in, from the top of the repository, as the `designs` section's `folders` line names it | The DBA group, and the lead writes it in the settings file | [Server Project](../Configuration/Server-Project.md) |
| `<decision-group>` | The name of the server group whose vote approves a pull request that changes `cm-decisions.json`, the chief engineer's group | The project administrator, on the team's decision, and the lead writes it in the settings file | [Server Project](../Configuration/Server-Project.md) |
| `<agent-folder>` | The folder a build agent is extracted into and runs from | The pipeline engineer | [Build Agent](../Configuration/Build-Agent.md) |
| `<agent-pool>` | The name of the agent pool a pipeline runs in | The pipeline engineer | [Build Agent](../Configuration/Build-Agent.md) |
| `<agent-name>` | A name you choose for a build agent, such as the computer's name | The pipeline engineer | [Build Agent](../Configuration/Build-Agent.md) |
| `<service-account>` | The Windows account the kits sign in to the CM database as, and the build agent and the scheduled checks run as, written `domain\name` | The site's account administrators | [Build Agent](../Configuration/Build-Agent.md) |
| `<default-branch>` | The name of the repository's default branch, which its Branches page on the server marks as default | The project administrator | [Pipelines](../Configuration/Pipelines.md) |
| `<product-name>` | The name of the product a release is a version of, as its software bill of materials names it | The configuration management lead | [Pipelines](../Configuration/Pipelines.md) |
| `<supplier>` | The name of the organization that supplies the product, as its software bill of materials names it | The configuration management lead | [Pipelines](../Configuration/Pipelines.md) |
| `<pipeline-name>` | A pipeline's name | The pipeline engineer | [Pipelines](../Configuration/Pipelines.md) |
| `<requirement-id-pattern>` | A regular expression that matches the identifiers of the requirement files in the repository, such as `SRS-\\d{4}` | The requirements developer, from the identifiers in the repository's requirement files | [ATC](../Configuration/ATC.md) |
| `<unallocated-id-pattern>` | A regular expression that matches a reference to a requirement that has no number yet, such as `SRS-NEW\\b` | The requirements developer, from the form the customer's tracker uses for such a reference | [ATC](../Configuration/ATC.md) |
| `<evidence-store>` | The folder ATC's store step keeps each run in | The pipeline engineer, and the lead writes it in the settings file | [ATC](../Configuration/ATC.md) |
| `<requirements-folder>` | The folder ATC writes its requirement files to. `atc_config.yaml` names it on the `directory_paths` line under `adaption`, then `requirements`. Where the file names a folder for each level, it is the high level one | The pipeline engineer, and the lead writes it in the settings file | [ATC](../Configuration/ATC.md) |
| `<authority-name>` | The name of the authority that signed the SQL Server's certificate. Windows lists it among the trusted root authorities | The DBA group | [CM Database](../Configuration/CM-Database.md) |
| `<database-certificate>` | The file of the certificate of the authority that signed the SQL Server's certificate, in Base-64 form | The database designer saves it, and the lead writes it in the settings file | [CM Database](../Configuration/CM-Database.md) |

## Folders

A folder placeholder, such as `<kit-repository>` or `<workspace-folder>`, needs no answer. The kit fills each one from the default folder layout, where every folder is under `C:\cm`. See Folder Layout on [Computer](Computer.md). Where you keep a folder elsewhere, give it a line in the `manual` section of the settings file. See Settings File Lines, below.

## Settings File Lines

A value reaches the filled manual from one of three places.

| Place | Values |
| --- | --- |
| A section of the settings file that the kit reads for its own work, such as `work_tracking`, `code`, or `warehouse` | The values the kit works with, such as the collection's address and each repository's name. `cm record start` writes most of them, and a later page adds the rest. Values The Settings File States on [Filled Manuals](Filled-Manuals.md) lists each one |
| The `manual` section of the settings file | A value no other section has, and a folder you keep outside the default layout |
| The terminal | A token or a password, which goes in no file. See [Tokens](Tokens.md). |

These lines of the `manual` section hold the values that the Kits and Upgrades pages ask for on each install. Add them once [Workspaces](Workspaces.md) has made the settings file, under the `[manual]` line the kit wrote, with your value inside each pair of quotation marks. Missing Values on [Filled Manuals](Filled-Manuals.md) gives the other lines.

```toml
[manual]
atc-release = "<atc-release>"
python-version = "<python-version>"
atc-build = "<atc-build>"
additions-package = "<additions-package>"
default-branch = "<default-branch>"
```

Then fill the manual again. See [Filled Manuals](Filled-Manuals.md).

## Values For Each Run

These placeholders stand for a value that differs each time, so they stay placeholders in the filled manual, and you type the value into the command: `<agent>`, `<agent-package>`, `<arrival-folder>`, `<artifact-folder>`, `<atc-package-folder>`, `<branch>`, `<classification>`, `<day>`, `<direction>`, `<email-address>`, `<file>`, `<id>`, `<items-folder>`, `<manifest-file>`, `<manifest-file-name>`, `<media>`, `<name>`, `<outcome>`, `<person>`, `<pipeline-file>`, `<plan-reference>`, `<pool-id>`, `<reason>`, `<reference>`, `<requester>`, `<requirement-file>`, `<reviewer>`, `<sha>`, `<sql-password>`, `<tag>`, `<token>`.

## Command Path

The commands `cm`, `cmdb`, `atc`, and `atc-lab` are on the path of a terminal once Command Path on [Kits](Kits.md) is done. Until then, a page gives each command by its full path.

## Examples

On the development computer, the system's settings file had a `manual` section with the ATC versions, the additions' package, and the clones outside the default layout. The fill of cm-kit's manual in the system's workspace named two values of the first table on its `A settings line would fill` line. The system's settings file has no `certificate` line and no `designs` section, so the system uses neither value.

```text
Manual filled: 85 pages, 396 blocks with your values
Values unused: none
A settings line would fill: database (designs.<database>), database-certificate (warehouse.certificate or designs.<database>.certificate), ..., scripts-folder (designs.<database>.folders), source-folder (tracked_files.folders), sources-folder (atc.sources_folders)
```

The `The reader's` line named the values of Values For Each Run, with `cm-kit-address`, `additions-address`, `atc-mirror`, and `default-branch` among them, since the settings file had no line for those four.

## Check

Each row of the first table has an answer, or the name of the person you asked. After [Filled Manuals](Filled-Manuals.md), the report of `cm record manual` names no value of that table on its `A settings line would fill` line, apart from a value your system does not use. `<database-certificate>` is used only where Windows does not trust the SQL Server's certificate, and `<scripts-folder>` only where the settings file has a `designs` section.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| A person has not answered | The value is not decided yet | Go on with the pages that do not use it. The fourth column names the first page that does |
| `A settings line would fill`, then a placeholder of the first table, in the fill's report | The settings file has no line for the value | Add the line to the `manual` section, and fill the manual again |
| `Values unused:` names a line you added | The name on the line fits no placeholder in a command | Check the name against [Placeholders](../Reference/Placeholders.md) |
