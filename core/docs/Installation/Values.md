# Values

Gather the values the Installation and Configuration pages ask for before you start, so each page has its answers when you reach it. The configuration management lead does this first, on Alpha and on Bravo. Start with Repository List, which you write yourself. Then ask each person the table names. After this page, you have each value or the name of the person who owes it, and you know where each one goes.

A command in this manual has placeholders in angle brackets, such as `<project>`, for your own values. You type each value once, in a settings file. The kit then writes a copy of the manual with your value in each command, ready to copy and paste. See [Filled Manuals](Filled-Manuals.md).

## Repository List

Write this list before you open another page. The pages after this one say "each repository" and "each workspace folder", and they mean the ones on your list.

1. Write the name of each repository you will work with, as the server shows it. Keep a space in a name as it is.

2. Beside each repository, write its project.

3. Beside each repository, write its integration branch, the branch its pull requests complete into. To learn it, open the repository on the server, and select Pull requests, then Completed. Read the branch after `into`.

4. Mark the repository you will read most. It is the default repository, the one a command reads when you leave out `--repository`.

5. Write your workspace folder. One workspace folder serves each repository on the list, whatever its project. Write a second folder only for repositories whose records stay apart, such as a copy you keep for trials.

6. Beside each workspace folder, write the repositories it reads.

A finished list reads so.

```text
Workspace folder C:\cm\projects\cm-workspace
  App         project Product   integration branch develop   the default repository
  Tools       project Product   integration branch main
  Field Data  project Field     integration branch develop

Workspace folder C:\cm\projects\trial-workspace
  App Copy    project CM Work   integration branch develop   the default repository
```

The list gives these values to the pages after this one.

- `<default-repository>` is the repository you marked, and `<repository>` is each other one.
- `<project>` is the default repository's project, and `<other-project>` is the project of a repository in another one.
- `<integration-branch>` is a repository's own branch.
- `<workspace-folder>` is the first folder, and `<other-workspace-folder>` is a second one.

[Computer](Computer.md) clones each repository on the list. [Workspaces](Workspaces.md) starts each workspace folder from its repositories, with the default repository first.

## Values From Other People

The table lists the values that stay the same from one run to the next, in the order the pages use them. The third column names the person who gives the value, and the fourth names the first page that uses it. Ask for each one now. Where an answer is still missing, go on with the pages before the one that uses it.

| Placeholder | Value | Given by | First used on |
| --- | --- | --- | --- |
| `<cm-kit-address>` | The address of cm-kit's repository, or the folder of a copy of it | The configuration management lead | [Computer](Computer.md) |
| `<additions-address>` | The address of the repository of the additions to ATC, or the folder of a copy of it | The configuration management lead | [Computer](Computer.md) |
| `<atc-release>` | The version of ATC as its maker releases it, such as `6.14.0` | The pipeline engineer | [Computer](Computer.md) |
| `<atc-build>` | The version of your build of ATC, such as `6.14.0+local.1` | The pipeline engineer | [Computer](Computer.md) |
| `<collection>` | The address of the collection on the server, such as `https://<server>/DefaultCollection` | The project administrator, and the lead writes it in the settings file | [Computer](Computer.md) |
| `<project>` | The name of the project on the server | The project administrator, and the lead writes it in the settings file | [Computer](Computer.md) |
| `<repository>` | The name of a repository the settings file names. In a command block, and in a TOML or YAML block such as a settings file example, `cm record manual` fills it with the default repository | The configuration management lead, from the settings file | [Computer](Computer.md) |
| `<python-version>` | A version of Python, such as `3.14` | You | [Kits](Kits.md) |
| `<additions-package>` | The name of the package of your additions to ATC, as the name of its wheel in the wheel folder starts | The pipeline engineer | [Kits](Kits.md) |
| `<workspace-folder>` | The folder with the settings file, the store, and the output folder | You, and the lead's is the folder the settings file is in | [Kits](Kits.md) |
| `<network>` | A short name for the network a workspace folder is on, such as `office`. The kit writes it in its evidence files and starts a transfer's reference with it | The configuration management lead, from the settings file | [Workspaces](Workspaces.md) |
| `<default-repository>` | The repository a command reads when `--repository` is left out, which the settings file's `code` section names on its `default` line | The configuration management lead, from the settings file | [Workspaces](Workspaces.md) |
| `<integration-branch>` | The name of the branch pull requests complete into | The configuration management lead, from the settings file | [Workspaces](Workspaces.md) |
| `<clone-folder>` | The folder of a clone of the repository | You. The lead writes the lead's own under `clones` in `cm-local.toml` | [Workspaces](Workspaces.md) |
| `<sql-server>` | The name of the SQL Server the warehouse is on, as the settings file's `warehouse.server` gives it | The database designer, and the lead writes it in the settings file | [Workspaces](Workspaces.md) |
| `<cm-database>` | The name of the CM database, where the CMDB module keeps the configuration items, as the settings file's `warehouse.cm_database` gives it | The database designer, and the lead writes it in the settings file | [Workspaces](Workspaces.md) |
| `<sql-user>` | The name of a SQL login, for a command that signs in to SQL Server | The database designer, or the DBA group for a design database, and the lead writes it in the settings file | [Workspaces](Workspaces.md) |
| `<token-variable>` | The name of your token's secret, such as `CM_TOKEN`. Credential Manager keeps the token as `cm-kit/` and this name, and a build passes it as a variable of this name. The kit shows the name alone | The configuration management lead, from the settings file | [Tokens](Tokens.md) |
| `<pipeline>` | The name of the pipeline that validates pull requests into the integration branch. See the server's Pipelines page. | The pipeline engineer. The repository's team writes it on the `build` line of its `cm-repository.toml` | [Server Project](../Configuration/Server-Project.md) |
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
| `<unallocated-id-pattern>` | A regular expression that matches a reference to a requirement that waits for its number, such as `SRS-NEW\\b` | The requirements developer, from the form the customer's tracker uses for such a reference | [ATC](../Configuration/ATC.md) |
| `<evidence-store>` | The folder ATC's store step keeps each run in | The pipeline engineer, and the lead writes it on the `evidence_store` line of the app's `settings.toml` | [ATC](../Configuration/ATC.md) |
| `<requirements-folder>` | The folder ATC writes its requirement files to. `atc_config.yaml` names it on the `directory_paths` line under `adaption`, then `requirements`. Where the file names a folder for each level, it is the high level one | The pipeline engineer. With the split layout, the repository's team writes it under `atc` in its `cm-repository.toml`, and with a single settings file the lead writes it there | [ATC](../Configuration/ATC.md) |
| `<authority-name>` | The name of the authority that signed the SQL Server's certificate. Windows lists it among the trusted root authorities | The DBA group | [CM Tables](../Configuration/CM-Tables.md) |
| `<database-certificate>` | The file of the certificate of the authority that signed the SQL Server's certificate, in Base-64 form | The database designer saves it, and the lead writes it in the settings file | [CM Tables](../Configuration/CM-Tables.md) |

## Folders

The kit fills a folder placeholder, such as `<kit-repository>` or `<workspace-folder>`, from the default folder layout, with each folder under `C:\cm`. See [Folder Layout](../Reference/Folder-Layout.md). Where you keep a folder elsewhere, give it a line in the `manual` section. See Settings File Lines.

## Settings File Lines

A value reaches the filled manual from one of four places.

| Place | Values |
| --- | --- |
| The default folder layout | Each folder placeholder, unless the `manual` section gives the folder. See [Folder Layout](../Reference/Folder-Layout.md) |
| A section of the settings that the kit reads for its own work, such as `work_tracking`, `warehouse`, or a repository's own settings | The values the kit works with, such as the collection's address and each repository's name and branch. Values The Settings File States on [Filled Manuals](Filled-Manuals.md) lists each one |
| The `manual` section | A folder you keep outside the default layout, and a value that this section alone states. With the settings split among files, the section is in `cm-local.toml`. With a single settings file, it is in `settings.toml`. See Section's File on [Filled Manuals](Filled-Manuals.md) |
| The terminal | A token or a password, which you set in the terminal alone. See [Tokens](Tokens.md) |

Give the `manual` section a line for each value the first two places leave over. The lines to add, with the values of the first table they take, are under Lines To Add on [Filled Manuals](Filled-Manuals.md). Then fill the manual again.

## Values For Each Run

These placeholders stand for a value that differs each time you run a command. They stay placeholders in the filled manual, and you type the value into the command. [Placeholders](../Reference/Placeholders.md) says what each one is.

- `<agent>`.
- `<agent-package>`.
- `<arrival-folder>`.
- `<artifact-folder>`.
- `<atc-package-folder>`.
- `<branch>`.
- `<classification>`.
- `<day>`.
- `<direction>`.
- `<email-address>`.
- `<file>`.
- `<id>`.
- `<items-folder>`.
- `<manifest-file>`.
- `<manifest-file-name>`.
- `<media>`.
- `<name>`.
- `<outcome>`.
- `<person>`.
- `<pipeline-file>`.
- `<plan-reference>`.
- `<pool-id>`.
- `<reason>`.
- `<reference>`.
- `<requester>`.
- `<requirement-file>`.
- `<reviewer>`.
- `<sha>`.
- `<sql-password>`.
- `<tag>`.
- `<token>`.

## Kit Commands

Once you do Kit Commands on [Kits](Kits.md), a terminal finds the kits' commands by name. These are `cm`, `atc`, and `atc-lab`. Until then, a page gives each command by its full path.

## Examples

On the development computer, the `manual` section of `cm-local.toml` had lines for ATC's versions, the additions' package, and the patches' address, and the folders filled from the default layout. The fill of cm-kit's manual in the system's workspace named two values of the first table on its `A settings line would fill` line. The system's settings file leaves out the `certificate` line and the `designs` section, so the system leaves both values unused.

```text
Manual filled: 90 pages, 451 blocks with your values
Values unused: none
A settings line would fill: database (designs.<database>), database-certificate (warehouse.certificate or designs.<database>.certificate), ..., scripts-folder (designs.<database>.folders), source-folder (tracked_files.folders), sources-folder (atc.sources_folders)
```

The `The reader's` line named the values of Values For Each Run, with `cm-kit-address`, `additions-address`, and `default-branch` among them, since the reader gives those three at each run.

## Check

Your repository list has each repository with its project and its integration branch, and one marked as the default repository. It has each workspace folder with the repositories it reads.

Each row of the first table has an answer, or the name of the person you asked. After [Filled Manuals](Filled-Manuals.md), the report of `cm record manual` names on its `A settings line would fill` line only the values of that table your system leaves unused. `<database-certificate>` is used only where Windows does not trust the SQL Server's certificate, and `<scripts-folder>` only where the settings file has a `designs` section.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| A person has not answered | The value is not decided yet | Go on with the pages that do not use it. The fourth column names the first page that does |
| `A settings line would fill`, then a placeholder of the first table, in the fill's report | The value's line is missing from the section the report names | Add the line it names, and fill the manual again |
| `Values unused:` names a line you added | The name on the line differs from each placeholder the commands use | Check the name against [Placeholders](../Reference/Placeholders.md) |
