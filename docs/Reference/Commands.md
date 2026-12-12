# Commands

The kit's commands are grouped by module. Each command has a section of its own, headed by the command as you type it. The section says what the command does and which options it takes, then lists its exit codes. A command is `cm`, then the module, then a verb. [Reports](Reports.md) explains what a command shows, and [Exit Codes](Exit-Codes.md) explains what each code means in general.

## Options For Any Command

These options go between `cm` and the module, as in `cm --json record status`.

| Option | Effect |
| --- | --- |
| `--workspace <workspace-folder>` | Uses that folder as the workspace folder. When the option is left out, the kit uses the folder in the `CM_WORKSPACE` environment variable, then the folder the terminal is in |
| `--json` | Shows the result as JSON, for a command that has a JSON form. [Reports](Reports.md) says which do |
| `--project <project>` | Reports on one project alone. The command reads the repositories of that project in the app's list, and the store shows it only their records and the work items under the project's area path. A command that writes the store refuses the option. `<project>` is the project's name on the server |
| `--version` | Shows the kit's version and exits |
| `--help` | Shows what the kit is and its commands, and exits. After a module or a verb, it shows that module's or verb's options |

A command exits 2 with a message when the settings file is missing or has a fault, when the store is missing, in use, or unreadable, and when a file or folder it needs cannot be read or written. The tables give the other causes.

A command in a workspace folder whose `workspace.toml` pins another cm-kit version runs in that version's environment. The kit you typed passes the whole command to the `cm` of `envs\cm-kit-<version>` in the workspace folder, and exits with its exit code. `cm workspace environment` and `cm workspace upgrade --kit` run in the kit you typed. See Workspace Pin on [Workspaces](../Installation/Workspaces.md).

A command in a workspace folder with a store takes the workspace lock while it runs. The lock is the file `cm.lock` in the folder. Commands share it, so several commands can run in the folder at once. `cm workspace upgrade` takes it alone, so an upgrade waits for the commands running to finish, and a command waits for an upgrade. Either waits up to 30 seconds.

## Messages From Any Command

| Message | Cause | Fix |
| --- | --- | --- |
| An option's name, or `An argument`, then `needs a value` | The value after that option, or an argument, is blank | Give the value |
| `cm.lock is in use by another run` | An upgrade ran in the workspace for more than 30 seconds, or a command ran while an upgrade waited to start | Wait for it to finish, and run the command again |
| `record.db is format 1; cm-kit`, then the version, `writes format 2` | The command writes a record type whose key a waiting migration changes, such as a governance decision, the gate's flags, or a problem declaration | Run `cm workspace upgrade --dry-run`, then `cm workspace upgrade`. See Store Format on [Concepts](../User-Guide/cm-kit/Concepts.md) |
| The workspace folder, then `runs cm-kit`, the version, and `whose environment is not built` | The workspace pins a version whose environment is not in `envs` | Run `cm workspace environment` |
| `This pinned run is cm-kit`, then two versions | The environment of the pinned version has another version installed | Delete the environment's folder in `envs`, and run `cm workspace environment` |
| `workspace.toml is format`, then a number | A higher cm-kit version wrote the pin | Install the cm-kit release that wrote it |
| `Could not finish:`, then a reason from the computer | A file or folder could not be read or written, or the store is damaged | Read the reason. For a file it names the path, and for the store it says what the database reported |
| `An argument is not text the kit can read` | A value has a line break, a control character, or a byte Python could read only as a lone surrogate | Type the value again |
| `has no <column> column; save it with commas between the columns` | A sheet was saved with semicolons or tabs between its columns | Save it as CSV with commas |
| `has the <column> column more than once` | A sheet has that column name on more than one column | Remove the extra column |
| `could not be read as a CSV file` | A cell of a long sheet opens a quotation mark and leaves it open | Find the cell and correct it |
| `has a cell that runs over a line end` | A cell opens a quotation mark and leaves it open, so the reader took the lines after it as one cell | Find the cell and correct it |
| `The load is done, but its report file could not be written` | The load wrote the store, and the copy of its report under `output/reports` could not be made | Read the report on the screen, and correct the folder's permissions |
| `The report file could not be written, so the load wrote nothing` | `cm install expect` could not save its report under `output/reports`, and left the store as it was | Correct the folder's permissions, and load the sheet again |

`cm` alone shows the help, then `cm needs a command, such as cm record status` on standard error, and exits 2. A module typed alone, such as `cm record`, is a usage fault and exits 2 too. `cm --help` shows the help and exits 0.

## Record

### `cm record start`

It writes `settings.toml` from the values and creates `record.db`, each where it is absent. On a started folder it compares the file's lines with the values given and leaves the folder as it was. [Reports](Reports.md) lists the lines it shows.

`--clone <clone-folder>`, given once for each repository, reads the collection, the project, and the repository from the clone's `origin`, and the integration branch from `origin`'s default branch. The first clone's repository is the default, and each clone is in the first clone's project. `--repository <name>=<integration-branch>`, given once for each repository you name by its branch alone, names that repository and its branch. Each repository gets a table under `code.repositories`, with a `default` line where there are two or more. A settings file the command writes takes the folder's name as the workspace's name and `local` as its network. It also gets a `manual` section with the kit's environment, the kit's folder where the kit runs from a clone of its repository, and the clone. It takes `--name <workspace-name>`, `--network <network>`, `--collection <collection> --project <project>`, `--token-variable <token-variable>`, `--repository <repository> --integration-branch <integration-branch>`, and `--dry-run` where you need them, and a value given wins over one read or defaulted.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when it refuses a value or the folder.

### `cm record create`

It creates `record.db` in the workspace folder at the store's latest format. On a store the kit made before, it brings the store to the format `<target-version>` writes and adds the tables and columns the store lacks. It first copies the store into `backups\<time>`, and shows that folder after `Backed up to`. It makes the copy only when it changes the store, so a store with each table and column at the latest format is left as it is. Where a migration would change the key of a record type the store has, the command adds the tables and columns alone, leaves the keys, and shows a line that names `cm workspace upgrade`. See Store Format on [Concepts](../User-Guide/cm-kit/Concepts.md).

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when `settings.toml` is missing from the workspace folder, or when the store's format is above the one the kit writes.

### `cm record status`

It shows the row count of the record types.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when `record.db` is missing from the workspace folder.

### `cm record join <project-workspace>`

It copies the records of another workspace's store into the store in the workspace folder. `<project-workspace>` is the other workspace's folder, with its `record.db` and its settings file. A record of a branch's decisions takes the repository whose integration branch it names in the other workspace's settings file. A record whose number the store assigns, such as a load run, takes the next number. A line of the component map follows the app's lines, and a line that fits each repository fits the default repository of the other workspace's settings file. A record or a line the store has with the same values is kept once, so a second join leaves the store as the first one left it. A record whose key the store has with other values is left out and named. The other workspace's store stays as it was. The command writes the counts and the records left out to `output\evidence\record-join-<time>.json`. `--dry-run` shows the counts and leaves the store as it was. The join works on a copy of the other workspace's store in `output\join-<time>` and deletes it at the end. Where Windows keeps the copy in use, the command shows `Remove <folder>; the join could not, and it has a copy of the earlier store`. Delete that folder.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when `<project-workspace>` lacks a store or a settings file the kit can read, or with `--project`.

### `cm record types`

It shows the record types with their fields. With `--markdown` it shows the Records page of this manual.

It returns these exit codes.

- Exit 0 when it runs to the end.

### `cm record find <file-or-sha256>`

It names each record whose stored SHA-256 checksum is the file's, or is the checksum given: a document revision and each submission it went out in, a transfer item before it crossed and on arrival, a receipt item, a release media file, a delivery bundle, and a file an ATC run record in the evidence store lists. A value names a file where one is at that path, and is read as a checksum where it is 64 hexadecimal letters.

It returns these exit codes.

- Exit 0 when the checksum matches a record.
- Exit 1 when the store lacks the file.
- Exit 2 when the value is neither a file nor a checksum, or the file cannot be read.

### `cm record fields <work-item-type>`

It shows the fields of a work item type on the server, each with its reference name. The `intake.fields` and `service` lines of the settings file use the reference names. For a field with a fixed list of values, the row gives the values the list allows.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the project's work item types leave out that type, the token's variable is unset or the server refuses the token, or the settings file lacks the `work_tracking` section.

### `cm record model`

It writes `elements.csv`, `relations.csv`, and the UML file `model.xmi` under `output/cameo`, from the kit's modules and record types.

It returns these exit codes.

- Exit 0 when it runs to the end.

### `cm record manual <docs-folder>`

It writes a copy of the manual under `output/manual`, with each command that has a known placeholder shown again with your values. The text gets your values too, where a placeholder is in backticks, except on the Placeholders pages.

It reads the pages of `<docs-folder>`, which is cm-kit's `docs` folder, and of each module's folder beside it: `core/docs`, which has the pages every kit shares, `platform/docs`, and `cmdb/docs`, whose pages go under `CMDB` in the manual. `--with <docs-folder>` adds another kit's pages to the manual, such as atcv1's, and can be given more than once. Where two folders have a page at the same place, it stops and names both folders.

It fills the folders from the default folder layout when the workspace folder lacks `settings.toml`, and makes the workspace folder when the path is missing. Its first line then names the folder.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a line of the `manual` section names a value that matches zero placeholders in the pages.
- Exit 2 when `Manual.md` is missing from the folder, or the section has a `token` line.

### `cm record export`

It writes one CSV file for a record type, and `manifest.json` with the count of rows, the size, and the SHA-256 hash of each file, into `output/records` under the workspace folder. `--type <record-type>`, given once or more, writes those types alone. When `--type` is left out, it writes every type but `account` and `group_member`, the accounts the people load read, so account names leave the computer only where you name those types.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when a `--type` names a word outside the list `cm record types` shows, the folder has a file or folder outside each export's list, or a `manifest.json` another program wrote, or it could not run.

### `cm record load work-items`

It loads the project's work items and their state history, each revision with its iteration path, area path, story points, severity, and state category, the states of each work item type with their categories, and the project's iterations with their days. With `--dry-run` it shows the report and leaves the store unchanged. With `--reload` it reads the revisions of each work item again, including those the store has, and fills each value that differs on a revision the store has, as a store loaded before the kit kept a value needs. It also fills the account of each change of state the store has with a blank account. Its report counts the revisions it filled as `filled`, and the accounts as `accounts_filled`. It reads each repository, so it refuses `--repository`, which is for the files load.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report's `Parents absent from the store` line or its `Absent from the server` line names a work item.
- Exit 2 when it could not run.

### `cm record load tags`

It loads the tags of each repository the settings file names and the commits each reaches. With `--dry-run` it shows the report and leaves the store unchanged. It refuses `--reload` with exit 2, since only the work item load reads again what the store has. It reads each repository, so it refuses `--repository`, which is for the files load.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report names a moved tag or a tag absent from the server.
- Exit 2 when it could not run, or when two repositories have a tag of the same name, and then the store keeps the tags it had.

### `cm record load files`

It loads the files each commit on the default repository's integration branch changed, a commit once. Where the `code` section has a `clone` line, it also reads each commit's line counts from the clone, fetching a commit the clone lacks, a commit once. With `--dry-run` it shows the report and leaves the store unchanged. It refuses `--reload` with exit 2, since only the work item load reads again what the store has. It reads the default repository, or with `--repository <repository>` the one named, with that repository's `clone` line.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a commit's line counts could not be read.
- Exit 2 when the code load has not run, the `clone` line names a folder that is not a Git repository, or it could not run.

### `cm record load objectives <sheet>`

It reads the PI objectives from the release train's sheet, a CSV file whose layout [Status Files](Status-Files.md) gives, and keeps them as one load, with its time, beside the loads before it. A row with a blank required cell, a `Committed` other than `yes` or `no`, a business value outside the whole numbers 1 to 10, or an objective named again for its increment and team is skipped and named, and the load then leaves the store as it was. With `--dry-run` it shows the report and leaves the store unchanged. It refuses `--reload` with exit 2, and the other loaders refuse a sheet. It reads the sheet alone, so it refuses `--repository`, which is for the files load.

It returns these exit codes.

- Exit 0 when it reads every row.
- Exit 1 when it skips a row.
- Exit 2 when the sheet is missing or lacks a required column, the command line leaves out the sheet's path, or it could not run.

### `cm record load people`

It loads the accounts that are direct members of the project's groups on the server, each with its display name, its unique name, and those groups. A team's group is one of the project's groups. It reports the accounts added, changed, and gone from the server's groups since the load before it, and deletes from the store each account that has left every group on the server. It only reads the server. With `--dry-run` it shows the report and leaves the store unchanged. It refuses `--reload` with exit 2, since only the work item load reads again what the store has. It reads the server's groups alone, so it refuses `--repository`, which is for the files load.

It returns these exit codes.

- Exit 0 when it runs to the end, whatever the report names.
- Exit 2 when it could not run.

### `cm record load code`

It loads the commits and pull requests of each repository's integration branch. With `--dry-run` it shows the report and leaves the store unchanged. It refuses `--reload` with exit 2, since only the work item load reads again what the store has. It reads each repository, so it refuses `--repository`, which is for the files load.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when it could not run.


## Intake

### `cm intake convert <export-folder>`

It reads the export and records its change requests in the store. With the `intake.categories` section, it also records each change request's category, `ER` or `DR`, from its CR Type. It writes to the store alone. With `--dry-run` it shows the report and leaves the store as it was.

It also records the repository each change request is work on. `--repository <repository>` names it. When the option is left out, it is the repository whose clone the export folder is in, by the `clone` line of that repository's table. A change request converted again with neither keeps the repository it has. One converted with neither since its first conversion keeps NULL as its repository in the store.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report lists a skipped document or an unresolved reference.
- Exit 2 when it could not run.

### `cm intake create`

It creates a Feature and its branch for a change request that lacks one. It first reads the Feature type's fields from the server and stops where a line of the `intake.fields` section names a server field that is not the reference name of one of them. With `--dry-run` it reads the server, makes the same check, and shows what it would create, leaving the server as it was. It makes the feature branches in the default repository, or with `--repository <repository>` in the one named. A change request that the conversion recorded as work on another repository gets its Feature alone, and its branch comes from a run with `--repository` and that repository's name. Its line leaves out the branch, and ends with the reason `its work is on` and that repository, then `run with --repository` and its name.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the settings file has the `intake.categories` section and the command skipped a change request whose category is blank.
- Exit 2 when a line of the `intake.fields` section names a wrong server field, the server refused a Feature or a branch, or the command could not run. Where the server refused a Feature or a branch, it shows its report first, with the refused line.

### `cm intake list`

It shows the change requests with their Feature and approval. With the `atc.requirements` line it also says whether ATC's requirement file is there for a change request.

It returns these exit codes.

- Exit 0 when it runs to the end.


## Change

### `cm change list`

It shows the commits on each repository's integration branch, each with its change and its status, under a line with the repository's name and its branch. With one repository, it leaves out the repository's line. With `--repository <repository>`, it shows that repository's integration branch alone. With `--json` and several repositories, each row has two more entries, `Repository` and `Branch`. The repository is one the settings file lists under `code.repositories`, and its capital letters need not match the settings file's.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a row of any repository has a status that does not pass. See Branch List on [Reports](Reports.md).
- Exit 2 when the store has zero commits of that repository's branch, such as before its first code load, or zero work items, when the settings file lacks a `code` line, or when the repository `--repository` gives is missing from the settings file's sections.

### `cm change show <change-id>`

It shows one change with its pull requests, votes, and commits, then the files its commits on the integration branch altered, each once with its latest change. It names each of those commits whose files `cm record load files` has not read.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the id is a work item of a type other than a change, whatever its parent.
- Exit 2 when the id is missing from the store.


## Settings

### `cm settings check`

It audits each repository's settings against the app's file, where the workspace is a clone of the settings repository. It reads each listed repository's `cm-repository.toml` and `atc_config.yaml` from its integration branch on the server. Where the settings repository is listed, it leaves it out of these checks, since it has neither file nor a build of its own. It also reads each repository of the listed projects, the reviewer groups with their people, and the gate evidence of each repository's last two builds of its integration branch. It shows a row for each fault, and writes the faults to an evidence file. A fault the app's file lists under `known_differences` reads `expected` up to its end day and does not fail the audit. See Settings Audit on [Monitoring](../Maintenance/Monitoring.md).

It returns these exit codes.

- Exit 0 when each check passes, or each fault reads `expected`.
- Exit 1 when it finds a fault that does not read `expected`.
- Exit 2 when the workspace's settings file is not the app's file, a known difference lacks a part, or the server cannot be read or refuses the token.

### `cm settings show --repository <repository>`

It shows the settings a command reads for the repository, a row for each line with its value and the file it came from: `settings.toml`, `cm-repository.toml`, or `cm-local.toml`. Then it lists the repository's branch policies. For a single settings file it shows `Layout: single file` and each line from `settings.toml`. With the app's file it reads the repository's `cm-repository.toml` from the server, so it needs the token.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the name matches zero repositories in the settings, a line is in another file than its own, or the server cannot be read.

## Workspace

### `cm workspace upgrade`

It moves the workspace to the kit that runs it. It waits for the workspace lock, so it starts after each other command in the workspace folder ends. It copies `record.db`, `settings.toml`, `cm-local.toml`, and `workspace.toml` into `backups\<time>` in the workspace folder. Then it writes the kit's version into `workspace.toml`, the pin, with the version of each module package installed beside the kit, and makes the file in a workspace folder that lacks it. It writes the pin again at the same kit version where the module packages differ from the pin's. Then it runs each migration the store lacks, in order, and adds the tables and columns the store lacks. A migration is one numbered change to the store's tables. Where a migration fails, it puts back the pin it copied. See Workspace Pin on [Workspaces](../Installation/Workspaces.md).

It shows the backup folder first. A line follows for each migration it ran, and for each table and column it added. Then it gives the store's format, and the version it pinned, with each module package it pinned and the version before. A line such as `Pinned cm-kit 0.12.2 with cm-kit-platform 0.1.0 in workspace.toml, from 0.12.1` shows them. Where the store has each table, column, and migration, and the pin is the same version, it shows `nothing to upgrade` and leaves the workspace as it was. With `--dry-run` it lists each change and leaves the workspace as it was. See Store Format on [Concepts](../User-Guide/cm-kit/Concepts.md).

`--kit <version>` upgrades the workspace to that cm-kit version from the wheel folder. The kit builds that version's environment for a workspace that lacks it, then runs that version's `cm workspace upgrade` in it, with `--dry-run` where you gave it. Where `<version>` is the kit you typed, the kit builds the environment with the module packages installed beside it, then runs the upgrade itself. When the wheel folder is missing, it says the environment is not built, and runs the upgrade itself. `<version>` is a cm-kit version in the wheel folder, such as `0.12.0`. The kit refuses a version lower than the pin. `--wheels <wheel-folder>` names the wheel folder. The kit reads the line `kit.wheels` in `cm-local.toml` when `--wheels` is left out.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when `settings.toml` or `record.db` is missing from the workspace folder, when the format of the store or `workspace.toml` is above the kit's, when the pin names another kit or a higher version, or when another run kept the workspace lock for 30 seconds.
- Exit 2 with `--kit` when the version is lower than the pin, or the environment cannot be built from the wheel folder.

### `cm workspace environment`

It builds the environment of the version the workspace pins. The environment is the folder `envs\cm-kit-<version>` in the workspace folder. The kit makes it with Python's `venv` and installs that cm-kit version into it from the wheel folder alone, with each module package at the version the pin names, such as `cm-kit-platform`. When the pin lists zero module packages, it installs each module package installed beside the kit you typed. Where the environment is built, it leaves it as it is. Then it checks each installed wheel against its copy in the wheel folder. `--wheels <wheel-folder>` names the wheel folder. The kit reads the line `kit.wheels` in `cm-local.toml` when `--wheels` is left out. See Workspace Pin on [Workspaces](../Installation/Workspaces.md).

It returns these exit codes.

- Exit 0 when the environment is built and each installed wheel matches its copy.
- Exit 1 when an installed wheel differs from its copy, or its copy is missing from the wheel folder.
- Exit 2 when `workspace.toml` is missing from the workspace folder, the wheel folder is missing, or the environment cannot be built.

### `cm workspace wheels`

It lists the wheels of the wheel folder that are out of use, and deletes them with `--delete`. A wheel is in use where it is the newest version of its package, or where a pin names its version. The pins it reads are the workspace's own, those of the workspaces the line `workspaces` in `cm-local.toml` names, and the pin on the settings repository's branch on the server. A wheel a kept wheel requires at one version is kept too, such as the `kit-core` a pinned cm-kit names. `--folder <folder>` adds another wheel folder, such as `<package-wheel-folder>`, where the newest of each package is kept. The command reads the files whose names end in `.whl`, and leaves each other file in the folder as it is. `--wheels <wheel-folder>` names the wheel folder. The kit reads the line `kit.wheels` in `cm-local.toml` when `--wheels` is left out. The kit you type runs the command, not the version the workspace pins. See Unused Wheels under Bravo on [Upgrades](../Maintenance/Upgrades.md).

It shows `Folder:` and each folder, then a line for each wheel, `unused` or `kept` with its reason. The last line is `Would delete`, the count, and `Run with --delete to delete them`, or with `--delete`, `Deleted` and the count.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the wheel folder, a folder `--folder` names, or a workspace folder `cm-local.toml` names is missing from the computer.

## Pipeline

### `cm pipeline gate`

It judges a commit of one repository, on its integration branch, or on a release branch or a protected branch of its branching scheme. See Branching Section on [Settings File](Settings-File.md). `--repository <repository>` names the repository, from the settings file's `code` section or its `code.repositories` section. When it is left out, the gate judges, in a build, the repository the build checked out, which the server names in the `BUILD_REPOSITORY_NAME` environment variable, and outside a build the `code` section's. It makes the store in a folder that lacks one. It reads the decisions from `cm-decisions.json` where the folder has that file. It runs the work item load, and the code load for that repository alone, which for the gate also reads each protected branch. It then judges the commit and each commit beneath it, and writes the evidence file and a gate run record. A commit on a release branch or a protected branch is judged by the same rule, with the integration branch's control point and acceptances, and the report names its branch on a line `Branch:`. The merge commit of a promotion into a release branch reads `promotion`, which passes. A repository whose table leaves out the branching lines is judged on its integration branch alone. `--commit <sha>` names the commit. When it is left out, the gate reads the commit from the `BUILD_SOURCEVERSION` environment variable, which a build sets. With `--no-load` the gate skips the loads and judges the one commit from that repository's rows in the store.

Through the end day of an approved report period, a gate that would exit 1 exits 0. It shows `Reported, not stopped:` with the period's acceptance and end day, and its evidence file names the mode `report`. From the day after the end day it exits 1 on a flagged commit again, and shows that the period ended. With `--stop` it stops on a flagged commit inside a period too, which the deployment gate uses.

It returns these exit codes.

- Exit 0 when the commit and each commit beneath it have a status that passes, or inside an approved report period when `--stop` is left out.
- Exit 1 when one of them has another status.
- Exit 2 when it could not judge, such as for a commit outside every branch the gate covers, or the decisions file is not one the kit wrote.

### `cm pipeline release-check`

It judges the release of a tag, as `cm governance findings <tag>` judges it, and checks that its baseline is confirmed. `--tag <tag>` names the tag. When it is left out, the check reads the tag from the `BUILD_SOURCEBRANCH` environment variable, which a build a tag starts sets to `refs/tags/<tag>`. It makes the store in a folder that lacks one. It reads the decisions from `cm-decisions.json` where the folder has that file, the release's findings and confirmation among them. It runs the work item load, the code load, and the tag load. It writes the evidence file and a gate run record of the tag's commit. With `--no-load` it skips the loads.

It returns these exit codes.

- Exit 0 when the release may ship and its baseline is confirmed.
- Exit 1 when a finding is open or overdue, or the baseline is not confirmed or is withdrawn.
- Exit 2 when both `--tag` and `BUILD_SOURCEBRANCH` leave the tag out, the tag is missing from the store, or the decisions file is not one the kit wrote.

### `cm pipeline decisions`

It writes the repository's `cm-decisions.json` into the workspace folder from the repository's integration branch on the server, so the gate reads the integration branch's control day and acceptances on any branch it judges. A release branch reads the integration branch's decisions file. It removes the copy in the workspace folder when `cm-decisions.json` is missing from the integration branch. `--repository <repository>` names the repository. When it is left out, it reads, in a build, the repository the build checked out, which the server names in the `BUILD_REPOSITORY_NAME` environment variable. The compliance stage runs it before the gate.

It returns these exit codes.

- Exit 0 when it wrote the file, or removed the copy because the integration branch lacks the file.
- Exit 2 when the workspace's settings file is a single settings file in place of the app's file, or the server refused the read.

### `cm pipeline link --pull-request <id>`

It links the pull request to the change its source branch names. It reads the pull request in one repository. `--repository <repository>` names it. When it is left out, it reads, in a build, the repository the build checked out, which the server names in the `BUILD_REPOSITORY_NAME` environment variable, and outside a build the `code` section's. With `--dry-run` it shows the link it would add.

When the branch's name matches zero changes, it posts the finding as a comment on the pull request, with what to fix, and shows `Comments posted:` and the count. The comment ends with the finding's identity, a digest of the step, the file, and the step's key, hidden from the reader. A finding whose thread is on the pull request already, open or closed, is not posted again. A run posts at most the settings section's `comment_limit` comments, and one more gives the count left out. In a build it posts as the build's identity, from the `SYSTEM_ACCESSTOKEN` variable. A post the server refuses shows `Comments not posted:` and the reason, and leaves the exit code as it is.

It returns these exit codes.

- Exit 0 when the link is added, was there, or was added by hand.
- Exit 1 when the branch's name matches zero changes and the pull request links zero changes.
- Exit 2 when it could not run.

### `cm pipeline audit`

It shows each completed pull request into the default repository's integration branch with its approvals, each approver's role as the `code` section's `team_lead_group` and `project_lead_group` lines name the groups, and its findings, and writes the list as a CSV file. With `--repository <repository>` it reads that repository, which a `code` section names, and its integration branch, in place of the `code` section's. With the `evidence_store` line of the `atc` section in the settings file, it also shows the result of each pull request's latest ATC run.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a row has a finding.
- Exit 2 when the code load has not run.

### `cm pipeline ready`

It reads the last finished build of a repository's integration branch from the server, by any pipeline. It only reads the server. `--repository` names the repository, which the settings file lists. Where the build failed, it names the first step that failed. Where that step is `Stop the build when the change is not approved`, it reads the step's log and lists each flagged commit with its status. With `--feature`, it also reads that Feature's state.

It returns these exit codes.

- Exit 0 when the last build passed, and the Feature, where `--feature` names one, is in the approved state.
- Exit 1 when the last build failed or the branch lacks a build, or the Feature is not approved.
- Exit 2 when the repository is missing from the settings file, or the token's variable is unset.

### `cm pipeline definitions`

It only reads each pipeline of each project on the collection. It shows a row for each pipeline whose file runs ATC. The row names the pipeline and the file it runs, and the additions version the file installs. `Stage` says whether the file extends the compliance stage. `Listed` says whether a settings file of this workspace, or of a workspace `cm-local.toml` names, lists the repository. The version is the file's `atcAdditions` value, `stage default` for a file that extends the stage and leaves out `atcAdditions`, or `highest` for a file that neither extends the stage nor names a version, which installs the highest additions in the wheel folder. A row whose file could not be read shows the server's reason in its `Note` column.

It returns these exit codes.

- Exit 0 when the listing ran.
- Exit 1 when the collection could not be read.

### `cm pipeline policies`

It reads the branch policies of the settings file's project and, for each repository the settings file names, compares those that cover its integration branch with the `policies` section. See Policies Section on [Settings File](Settings-File.md). Where the settings repository is listed, it gets no row of this kind and no Build row: its rows are the settings rows, with the configuration management group and the required template. Each repository's Build row names its own pipeline, the one the `build` line of its table names. It shows a row for each stated policy and for each other policy on the branch, and writes the rows to an evidence file. It also reads the gate step of the repository's pipeline file. One row, `Gate step`, is for the integration branch. A row `Gate step on <branch>` follows for each branch of the server that the repository's branching scheme names as a release branch or as protected. Only `--write` changes the server's policies.

With `--write` it adds each stated policy that reads `absent`, on and required, on the integration branch alone, and shows it as `added`. It leaves each policy the branch has as it is, so a policy that reads `different` stays as it is on the server. A build whose pipeline the project lacks, and a required reviewer whose group it lacks, stay `absent`, and the row names what to make first.

It returns these exit codes.

- Exit 0 when each stated policy is present or added.
- Exit 1 when a stated policy is absent or different, or a gate step row reads `absent` or `continues on error`.
- Exit 2 when the settings file lacks the `policies` section or its `build` line, or a line of the section has a value of the wrong kind. Exit 2 also when the server cannot be read, the project or repository the settings file names is missing from the server, or the integration branch is missing from the repository. It then stops before the evidence file is written.

### `cm pipeline collect`

It reads each run record under ATC's evidence store and writes one ATC run record for it, once. For a run with a bundle file, it also reads the run's exports and writes the run's evidence, once. With `--reload` it reads the evidence of each run the store has again and replaces that run's evidence rows, so a change to the `atc` section of the settings file reaches the stored runs. With `--dry-run` it shows the report and leaves the store unchanged, and the two options work together.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a file named `run.json` fails to read as a run record, or a run's evidence is refused.
- Exit 2 when the settings file lacks `atc.evidence_store`, or the folder it names is missing from the computer.

### `cm pipeline runs`

It shows the ATC runs, newest first, with the result of each. With `--verify` it works out the checksum of each file of each run again and shows `intact`, `altered`, or `missing`.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a run's evidence is checked and is not intact.
- Exit 2 when `--verify` is given and the settings file lacks the `evidence_store` line.

### `cm pipeline template`

It shows the pipeline definition for a Linux agent. With `--agent windows` it shows the form for a Windows agent. With `--media` it shows the media build's definition, which a release tag starts, with the release check before the place of the media steps.

Where the workspace has the app's settings file, the file extends the compliance stage of the settings repository on `<settings-branch>`, the branch the `branch` line of the app's `settings` section names. Its `runsAtc` comes from the repository's own file. With `--compliance` it shows the compliance stage itself, for the settings repository, with the evidence store the `atc` section names. See Compliance Stage on [Pipelines](../Configuration/Pipelines.md).

The definition's `trigger` names the integration branch. Where the workspace has a settings file whose branching scheme names release branches or protected branches for the repository, the `trigger` names each of those items too, so a merge into such a branch starts a build that runs the gate. `--repository <repository>` names the repository whose scheme is read. When it is left out, the command reads the default repository's.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the settings file cannot be read, or the repository `--repository` gives is missing from it.

### `cm pipeline create --branch <branch>`

It reads `cm-pipeline.yml` on the branch of the default repository, or the file `--file <pipeline-file>` names, and the agent pool the file names. With `--repository <repository>` it reads the file on the branch of that repository, which a `code` section names, and makes that repository's pipeline. Where the file names the pool by a variable, such as `$(agentPool)`, it reads the variable's value in the file's `variables` section. It shows a row for the repository's pipeline, which is the one its line in the `policies.builds` section names, else the one the `policies` section's `build` line names, a row for the pipeline's trigger, and a row for the pipeline's right to use the pool. The trigger row reads `present` where the pipeline starts a build from the branches the file's `trigger` lines name, and `different` where the pipeline's own branch trigger overrides them. With `--name <pipeline-name>` it reads and makes the pipeline of that name in place of the `policies` section's, such as the media build's. With `--write` it makes the pipeline on the file, with that trigger, and grants it the pool, each where it reads `absent`, and adds the trigger to a pipeline on the file that lacks it. A pipeline of that name on another file or another repository reads `different`, and the command leaves it and its trigger as they are.

It returns these exit codes.

- Exit 0 when each row reads present or added.
- Exit 1 when a row reads absent or different.
- Exit 2 when `cm-pipeline.yml`, or the file `--file` names, is missing from the branch, the settings file lacks the `policies` section or the default repository, or the server cannot be read or refuses a call.

## Project

### `cm project setup`

It reads the process the settings file's project is on, and shows a row for each item the settings file needs on it. The rows are the work item types the `change_types`, `feature_type`, `request_type`, and `change_type` lines name, and Bug. They are the approved state and the withdrawn states on each type a change can be. They are the fields the `intake.fields`, `design_document_field`, `requirement_field`, `service_field`, and `change_field` lines name, each on its type. Last comes the rule that limits the move into the approved state to the group the `approver_group` line names. Each row reads `present`, `absent`, or `different`. The first line names the process and the projects on it, since a change to the process reaches each of them.

A Groups table follows, with a row for each group the settings file names and a row for its membership of the project's Contributors group. The groups are the ones the `approver_group`, `team_lead_group`, `project_lead_group`, and `tag_groups` lines name, and the group of each `policies.required_reviewers` section. Then a Repository permissions table gives, on each repository the settings file names, the permissions the tag groups, the project's build service, and Contributors need. It also reads `different` where Contributors, Build Administrators, Project Administrators, or the build service has `Create tag`, and where a group or person other than the collection's own administrators and service accounts has `Force push`. It reads `held` for each such group or person with `Bypass policies when pushing` or `Bypass policies when completing pull requests`. A `held` row lists the holder and does not change the exit code.

With `--write` it adds each item that reads `absent` and that it can add, and shows it as `added`. It makes the groups first, each in the project with a description that names its settings line, and adds each to Contributors. It gives each absent permission on the repository and keeps the holder's others. It makes a field named `Custom.<Name>` as a text field, and puts it on the type's form in a group named Configuration management. It leaves each item the server has as it is, and keeps each right a holder has. A rule that names another group reads `different`, and stays. A rule whose group the project lacks, and a field whose reference name does not start with `Custom.`, stay `absent`.

It returns these exit codes.

- Exit 0 when each item is present or added.
- Exit 1 when an item is absent or different.
- Exit 2 when the project is on a system process, such as Agile, which the server locks against change, or the server cannot be read or refuses a call. Items added before a refused call stay, and the next run reads them as present.


## Status

### `cm status changes`

It shows the change status report and writes it as a CSV file. `--type <type>` lists the changes of one work item type. `--state <state>` lists the changes in one state.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the work item load has not run.

### `cm status approved`

It shows the approved changes report and writes it as a CSV file. `--iteration <iteration-path>` lists only the approved changes whose iteration path is the one given or below it.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the work item load has not run, or, with `--iteration`, when zero work items are in the iteration.

### `cm status planned --iteration <iteration-path>`

It shows the changes planned for an iteration and writes them as a CSV file: each Feature, and each Bug whose Parent field is blank, whose iteration path is the one given or below it, with its state and its iteration path. It reads the work items alone, so it lists the changes of each area.

It returns these exit codes.

- Exit 0 when the iteration plans a change.
- Exit 1 when the list has zero changes.
- Exit 2 when the work item load has not run, or when zero work items are in the iteration.

### `cm status design-documents`

It shows each Feature, in a state outside the `withdrawn_states` line, whose field the `design_document_field` line names is blank, and writes them as a CSV file.

It returns these exit codes.

- Exit 0 when each such Feature names a design document.
- Exit 1 when that field is blank on a Feature.
- Exit 2 when the settings file lacks the `design_document_field` line, when the work item load has not run, or when the latest work item load did not read the field.

### `cm status lines --release <tag> | --period <from>:<to>`

It counts the files and the lines added and removed of the product's source, by language, over the commits that delivered each change: the merge commits of the pull requests completed into the default repository's integration branch that the release adds, or that completed on a day from `<from>` to `<to>`, in UTC. It counts the other files apart, and writes the rows as a CSV file. The settings file's `tracked_files` section says which files are source. See Tracked Files Section on [Settings File](Settings-File.md). Give `--release` or `--period`, not both. It counts the default repository's commits, or with `--repository <repository>` the one named.

It returns these exit codes.

- Exit 0 when the files load counted each of those commits.
- Exit 1 when one is not counted.
- Exit 2 when the settings file lacks the `tracked_files` section or the `code` section, or when the files load has not run.
- Exit 2 also when the tag is not in the store, or the options are given wrongly.

### `cm status lines --month <YYYY-MM> [--commit <commit>] [--release <release>]`

It counts a line's source at a commit and records it as the line's entry for the month, in the warehouse's `fact_code_count`. A line is a repository and a branch: the default repository, or `--repository <repository>`, and its integration branch, or `--branch <branch>`. It reads the files at the commit from the clone with Git, not the clone's working folder, so an uncommitted edit leaves the count as it was. It counts each file's physical lines by the `tracked_files` section, each language apart, and the generated files apart from the source. The change is the lines added and removed since the line's month entry before this one. Without `--commit`, the month takes that entry's commit, with no change. `--release` names the release the month's work is toward, in place of the repository's `release` line. Counting a month again replaces its rows. `--churn` adds the lines each merge between the two commits added and removed, and `--modified` adds an estimate of the lines changed: in each changed block, the fewer of its removed and added lines. See Lines Of Code By Month on [Reports](../User-Guide/cm-kit/Reports.md).

### `cm status lines --release-end <tag> [--from <commit>]`

It counts a line's source at a release's tag and records it as the release's entry, in `fact_code_count`. The change is the release's own work: the lines added and removed from the point where the release branch left its parent, the repository's `parent_branch` line or `master`, to the tag. `--from` gives that point where Git's is not the one wanted. The tag has to be on the line's branch. `--branch`, `--churn`, and `--modified` work as they do with `--month`.

### `cm status lines --report [--months <n>]`

It prints each line's months, the last 12 or `--months`. Each month gives its commit and the lines added and removed. The net change is the added less the removed, and the size is the source lines at the commit. The generated lines are given apart, and the last column is the average of the last three months' net change. Under them it sets each line's last month against the month before, then prints each release with its size and its net change. It writes the monthly page as `status-code-months-<time>.csv`, and the release page as `status-code-releases-<time>.csv`. It reads every line of the workspace, or the line `--repository` and `--branch` name.

These three return these exit codes.

- Exit 0 when the entry is written, or the pages are printed.
- Exit 2 when the month is not `YYYY-MM`, when a month has no `--commit` and the line no earlier month, or when it has no `--release` and the repository no `release` line.
- Exit 2 also when the clone lacks the commit or the tag.
- Exit 2 also when the tag is not on the branch, or when the tag and the parent branch share no commit and `--from` is not given.
- Exit 2 also when more than one of `--month`, `--release-end`, `--report`, `--release`, and `--period` is given.
- Exit 2 also when the settings file lacks the `tracked_files` section, the repository's clone, or the `warehouse` section.

### `cm status metrics --iteration <iteration-path> | --period <from>:<to> [--area <area-path>]`

It reads the warehouse's revisions of the work items and the iterations' days, counts the work metrics of the iteration, or of the iterations whose days overlap the period, and writes them as three CSV files. With `--area`, it counts only the work items whose area path is the one given or under it. Give `--iteration` or `--period`, not both. [Work Metrics](Work-Metrics.md) gives the counting rules.

It returns these exit codes.

- Exit 0 when each finished work item passes the data checks.
- Exit 1 when a data check names a finished work item whose story points are unfilled, a finished defect whose severity is unfilled, or a finished work item that went to its finish straight from a `Proposed` state, past `InProgress` and `Resolved`.
- Exit 2 when the settings file lacks the `warehouse` section, or `cm warehouse facts` has yet to load the warehouse from the workspace.
- Exit 2 also when the iteration is missing from the warehouse or has zero days, the period is written wrongly or overlaps zero iterations with days, or the options are given wrongly.

### `cm status engineering --iteration <iteration-path> | --period <from>:<to> [--repository <name>]`

It reads the warehouse's pull requests, ATC runs, and ATC measures, and the iterations' days. It counts the engineering metrics of each repository the settings file's `code` section names, and of the program, and writes them as a CSV file. With `--repository`, it counts that repository alone. Give `--iteration` or `--period`, not both. [Work Metrics](Work-Metrics.md) gives the counting rules under Engineering Metrics.

It returns these exit codes.

- Exit 0 when each pull request completed into an integration branch had another person's review, and each failed run was restored.
- Exit 1 when a pull request was completed with its author's review alone, or a failed run of an integration branch is still its latest run, with zero passed runs after it.
- Exit 2 when the settings file lacks the `warehouse` section, or `cm warehouse facts` has yet to load the warehouse from the workspace.
- Exit 2 also when the iteration is missing from the warehouse or has zero days, the period is written wrongly or overlaps zero iterations with days, or the options are given wrongly.
- Exit 2 also when the repository `--repository` names is missing from the settings file.

### `cm status delivery --iteration <iteration-path> | --period <from>:<to>`

It reads the warehouse's releases, installs, submissions, and work item revisions, and the iterations' days. It counts the release and delivery metrics of the iteration, or of the iterations whose days overlap the period, and writes them as a CSV file. Give `--iteration` or `--period`, not both. [Work Metrics](Work-Metrics.md) gives the counting rules under Release And Delivery Metrics.

It returns these exit codes.

- Exit 0 when each submission due within the days was made on time, and each deliverable's latest decision within the days accepted it.
- Exit 1 when a submission due within the days is late or overdue, or a deliverable's latest decision within the days did not accept it.
- Exit 2 when the settings file lacks the `warehouse` section or the `release.types` section, or `cm warehouse facts` has yet to load the warehouse from the workspace.
- Exit 2 also when the iteration is missing from the warehouse or has zero days, the period is written wrongly or overlaps zero iterations with days, or the options are given wrongly.

### `cm status release-quality --iteration <iteration-path> | --period <from>:<to>`

It reads the warehouse's releases, scan results, design readings and findings, expected site systems, and installs, and the iterations' days. It counts the release quality metrics of the iteration, or of the iterations whose days overlap the period, and writes them as a CSV file. Give `--iteration` or `--period`, not both. [Work Metrics](Work-Metrics.md) gives the counting rules under Release Quality Metrics.

It returns these exit codes.

- Exit 0 when each release within the days is free of blocking findings.
- Exit 1 when a release within the days has a blocking finding.
- Exit 2 when the settings file lacks the `warehouse` section or the `release.types` section, or `cm warehouse facts` has yet to load the warehouse from the workspace.
- Exit 2 also when the iteration is missing from the warehouse or has zero days, the period is written wrongly or overlaps zero iterations with days, or the options are given wrongly.

### `cm status commitment --pi <increment> [--area <area-path>]`

It reads the warehouse's revisions of the work items and the iterations' days, and lists the Features of category ER or DR that name the program increment in the field the settings file's `planned_increment_field` line names, with the story points planned, now, and done of their children, and writes them as two CSV files. It lists apart the Features in the increment's iteration that name another increment or leave the field unfilled, and those whose category is unfilled. The settings file's `work_tracking.increments` section gives the increment's iteration. With `--area`, it lists only the Features whose area path is the one given or under it. [Work Metrics](Work-Metrics.md) gives the counting rules under Increment Commitment.

It returns these exit codes.

- Exit 0 when each Feature in the increment's iteration names an increment and has a category.
- Exit 1 when one has a blank increment field or a blank category.
- Exit 2 when the settings file lacks the `warehouse` section, `cm warehouse facts` has yet to load the warehouse from the workspace, or the increment's iteration is missing from the warehouse or has zero days.

### `cm status predictability --pi <increment> [--area <area-path>]`

It reads the PI objectives of the increment's latest load in the warehouse, and shows a row for each team and one for the program. A row counts the committed objectives and the uncommitted ones. It gives the business value planned for the committed objectives and the value achieved by all of them, and their share, which is the predictability. It writes the rows as a CSV file. With `--area`, it counts only the team whose area path is the one given and the teams under it. [Work Metrics](Work-Metrics.md) gives the rule under PI Predictability.

It returns these exit codes.

- Exit 0 when each objective has an achieved value, or the increment's last day is still ahead.
- Exit 1 when the increment's last day passed and an objective's achieved value is blank, which it names.
- Exit 2 when the settings file lacks the `warehouse` section, `cm warehouse facts` has yet to load the warehouse from the workspace, or the warehouse has zero objectives for the increment.

### `cm status problems [--area <area-path>]`

It reads the warehouse's revisions of the work items and each work item's delivering release, and lists the problems, which are the work items of a type the settings file's `defect_types` line names and the Features of category DR. Each problem has its state, Board Priority, found in release, fixed in release, closed time, and the age of an open one, open ones first, and the command writes them and its figures as two CSV files. A problem marked a Duplicate of another is left out and listed apart. With `--area`, it lists only the problems whose area path is the one given or under it. [Work Metrics](Work-Metrics.md) gives the counting rules under Problem Status.

It returns these exit codes.

- Exit 0 when each problem has a Board Priority and a found in release.
- Exit 1 when a problem's Board Priority or found in release field is blank.
- Exit 2 when the settings file lacks the `warehouse` section, or `cm warehouse facts` has yet to load the warehouse from the workspace.

### `cm status pareto [--release <release>] [--area <area-path>]`

It counts the problems `cm status problems` lists by their Cause, largest first, each with its share of the problems with a Cause and the running share, and writes them as a CSV file. The problems whose Cause field is unfilled on the server are counted apart and named. With `--release`, it counts only the problems found in that release, as their found in release field names it. With `--area`, it counts only the problems whose area path is the one given or under it. [Work Metrics](Work-Metrics.md) gives the counting rules under Pareto Of Causes.

It returns these exit codes.

- Exit 0 when each problem counted has a Cause.
- Exit 1 when a problem counted has a blank Cause field.
- Exit 2 when the settings file lacks the `warehouse` section, or `cm warehouse facts` has yet to load the warehouse from the workspace.

### `cm status screening [--since <day>] [--area <area-path>]`

It screens each open problem `cm status problems` lists, and writes the screenings and their figures as two CSV files. The non-conformance screening reads `yes` for a problem of Board Priority 1 in a release a site system runs, as the site system's latest install states. The corrective action screening reads `yes` for a problem whose Cause at least two other problems share. With `--since <day>`, the other problems counted are those first saved on or after that day. Each screening reads `undetermined` where an input it needs is missing, and its reason names the input. With `--area`, it screens only the problems whose area path is the one given or under it. [Work Metrics](Work-Metrics.md) gives the rules under Problem Screening.

It returns these exit codes.

- Exit 0 when every screening reads `no`.
- Exit 1 when one reads `yes` or `undetermined`.
- Exit 2 when the settings file lacks the `warehouse` section, `cm warehouse facts` has yet to load the warehouse from the workspace, or `--since` is written in a form other than year, month, and day.

### `cm status evidence <deliverable>`

It shows the state of each piece of a deliverable's evidence, and writes them as an evidence file. With `--contract <contract>` it reads the deliverable on that contract, and with `--contract all` on any contract. When `--contract` is left out, it reads the contract the settings file names under `[document]`, or any contract when that section leaves the contract out. With `--order <order>` it reads the deliverable on that delivery order.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a row shows a gap.
- Exit 2 when the deliverable is missing from the submissions, when its number is on more than one contract or delivery order and the options do not choose one, or when the submissions sheet has not been loaded.

### `cm status reviews`

It shows the peer review report and writes it as a CSV file. It reads the default repository's pull requests, or with `--repository <repository>` the one named.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a row reads `self-approved` or `no approval`.
- Exit 2 when the code load has not run.

### `cm status file-status`

It shows Get File Status for the default repository's integration branch, and writes a CSV file for each table. Each file the branch's commits changed has one row. The row is of the file's last change. It names the change and the pull request behind that commit, and the commit's author and day. It also gives the pull request's approvers and its unit test audit finding. File Status Report on [Reports](../User-Guide/cm-kit/Reports.md) describes the other tables.

With `--release <tag>` it covers the commits that release adds since the release before it, and `--since <tag>` names another base. With `--iteration <path>` the build list is the changes planned for that iteration. When `--iteration` is left out, the build list is the approved changes those commits are tied to. With `--repository <repository>` it reads the repository named.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a commit's arrival does not pass, a commit is outside the build list, a pull request has a finding, or a commit's files are not read.
- Exit 2 when the tag or the iteration is not in the store, or the work-items load, the code load, or with `--release` the tags load has not run.

### `cm status unimplemented <tag>`

It shows the requirements that zero source files implement, as the ATC runs of a release found them, and writes the list as a CSV file.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a requirement is listed, or the store has zero ATC runs of the release's build.
- Exit 2 when the tag is not in the store, or the tags load or the collect has not run.

### `cm status test-trace <tag>`

It shows each requirement of a release with the tests that verify it and their results, and writes a CSV file for each table.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a requirement reads `failing` or `unverified`, or the store has zero ATC runs of the release's build.
- Exit 2 as for `cm status unimplemented`.

### `cm status requirements-trace <tag>`

It shows each change a release installs with the requirements its work items name. A row also has the design elements ATC traced the requirement to, and the pull requests that delivered the change. Writes the table as a CSV file.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the release installs zero changes.
- Exit 2 when the tag is not in the store, or a load has not run.

### `cm status matrix <tag>`

It shows the traceability matrix of a release, with one row for a change and three lists under it, and writes a CSV file for each.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a list has a row.
- Exit 2 as for `cm status requirements-trace`.

### `cm status requirement-changes <tag>`

It shows each requirement file the release's commits changed, with the change request of each commit, then each change request the release installs, with its category, its requirement reference as the export wrote it, and the parents its requirement names in the ATC run of the release's build. It writes a CSV file for each table.

It returns these exit codes.

- Exit 0 when each file changed under a change request and the run has each change request's requirement.
- Exit 1 when a commit changed a file outside every change request, or the run lacks a change request's requirement.
- Exit 1 also when the scan skipped a commit of the release, or the store has zero ATC runs of the release's build.
- Exit 2 when the collect or the tag load has not run, or the store lacks the tag.

### `cm status parents [<tag>]`

It shows, for each specification the settings file names, the requirements with their parent paragraphs, then the requirements whose parent paragraph is blank, then the parents whose prefix matches zero listed specifications, and writes a CSV file for each table. With `<tag>` it reads the ATC run of that release's build. When `<tag>` is left out, it reads the run of the highest build number among the builds of a branch of the default repository, or with `--repository <repository>` of that repository.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a requirement's parent paragraph is blank, the store has zero ATC runs of that build, or the run has zero requirements.
- Exit 2 when the collect has not run, the store lacks the tag, or, when `<tag>` is left out, the settings file lists zero repositories.


## Release

### `cm release list`

It shows the tags as releases, with the type of each and the release before it.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the settings file states tag forms and a tag fits zero forms.
- Exit 2 when the tag load has not run, or a pattern in the settings file is malformed.

### `cm release contents <tag>`

It shows the changes a release installs and writes them as a CSV file. `--since <base-tag>` names the release to compare with.

With `--files`, it shows one row per change and file the change's commits in the release altered, each file once with its latest change and the commit that made it, and writes that list as the CSV file. It adds a line for each of the release's commits whose files `cm record load files` has not read.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the tag is missing from the store or a load has not run.

### `cm release audit <tag>`

It judges the commits a release adds on the integration branch of the repository its tag is in. See Code Repositories Section on [Settings File](Settings-File.md). A commit not on that branch reads `off branch`. Writes an evidence file and a release audit record. [Reports](Reports.md) says under Release Audit where the audit names the repository. `--since <base-tag>` names the release to compare with.

With `--iteration <iteration-path>`, it also compares the release with the changes planned for that iteration: each Feature, and each Bug whose Parent field is blank, whose iteration path is the one given or below it. Where the table of the tag's repository has an `area` line in the settings file, a planned change that zero releases deliver is named only where its area path is that area or one under it. When the table leaves the line out, it is named whatever its area. A change the release delivers counts as planned where the iteration plans it, in any area. A `Plan scope:` line says which. A `Plan:` line names each planned change that zero releases up to the tag deliver, and each change this release is the first to deliver that the iteration left out of its plan. The result stays the `pass` or `fail` of the commits. A `Plan:` line makes the command exit 1 and goes to the evidence file. `cm governance findings` leaves the `Plan:` lines out, so the chief engineer reads them at the baseline audit.

It returns these exit codes.

- Exit 0 for `pass` with zero `Plan:` lines.
- Exit 1 for `fail`, or for a `Plan:` line.
- Exit 2 when the tag is missing from the store or a load has not run.
- Exit 2 also with `--iteration` when zero work items are in the iteration.
- Exit 2 also when the tag's repository is missing from the settings file, or the store has zero commits on that repository's branch.

### `cm release media <tag> <media-folder>`

It records the files of a release's media, each with its size and SHA-256 hash, and replaces the release's last media record. With `--dry-run` it shows the files and leaves the store as it was.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the tag is missing from the store, or the folder is missing or has zero files.

### `cm release verify <tag> <copy-folder>`

It compares a copy of the media with the record.

It returns these exit codes.

- Exit 0 for `intact`.
- Exit 1 for `differs`.
- Exit 2 when the store has zero media records for the tag.

### `cm release scans <tag> <scans-file>`

It makes the release's scan results equal to the sheet, to the counts in a scanner's SARIF file, or to both. A sheet with a skipped row leaves the store as it was. One sheet and any number of SARIF files can follow the tag, and the kit loads them together. `--scanned-on <day>` gives the day of the scan for each run whose `endTimeUtc` is missing from the SARIF file. With `--dry-run` it shows the report and leaves the store unchanged.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report names a skipped row.
- Exit 2 for a missing file or column, a SARIF file the kit cannot count, two sheets, `--scanned-on` with a sheet alone, or a tag that is missing from the store.

### `cm release exception <tag>`

It records an exception to the release's scan findings, and replaces the release's last exception. `--by <name>` and `--reference <reference>` are required. It records one only while the `Scans` row of `cm release status <tag>` reads `blocked` or `exception`. With `--dry-run` it checks the tag and the row and leaves the store as it was.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the tag is missing from the store.
- Exit 2 when the `Scans` row reads `clear` or `not loaded`. The message says what the row reads, and the store is left as it was.

### `cm release confirm <tag>`

It records the configuration management lead's confirmation of the release's baseline, with the commit the tag names, and replaces the release's last confirmation. `--by <name>` and `--reason <reason>` are required. `--dry-run` as above.

It returns these exit codes.

- Exit 0 when it records the confirmation.
- Exit 1 while `cm governance findings <tag>` says the release may not ship. The store is left as it was.
- Exit 2 when the tag is missing from the store.

### `cm release problems <tag>`

It records the problems open on the release's day: the day of its baseline's confirmation, or of its tag for a release whose baseline is still unconfirmed. A release that declared its problems already keeps the store as it was, and the command lists the declaration with each problem's state now. `--dry-run` as above.

`--area <area-path>` declares the problems whose area path on that day is the path or one under it. When `--area` is left out, the area is the `area` line of the table of the tag's repository in the settings file, or the whole project when the table leaves that line out. Give the option for a project with more than one product whose table leaves out the `area` line, so a release lists its own product's problems. The report names the area on its first line. Before it declares, on a dry run too, the command reads the project's areas from the server, which needs the token, and refuses a path missing from the project's areas. Reading a declaration the release has reads the store alone.

`--again` declares anew for a release that has a declaration, with who declares again after `--by <name>` and why after `--reason <reason>`. The declaration before it and its problems stay in the store, marked withdrawn with the name, the time, and the reason, and each report after it has a line for it.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the tag is missing from the store.
- Exit 2 when the path given, or the settings file's `area` line, is missing from the project's areas. The message names the path, and the store is left as it was.
- Exit 2 with an area when the token's variable is unset or the server cannot be read.
- Exit 2 with `--again` for a release with zero declarations, or when `--by` or `--reason` is left out.

### `cm release values <release-values-file>`

It loads the release values sheet the CMDB module's exchange writes, with the values of each tagged release's Software Version Description. The rows of each tag in the sheet replace those the store had for that tag. A sheet with a skipped row leaves the store as it was. `--dry-run` as above.

It returns these exit codes.

- Exit 0 when it loads the sheet.
- Exit 1 when it skips a row. The store is left as it was.
- Exit 2 when the sheet cannot be read.

### `cm release svd <tag>`

It writes the release's Software Version Description under `output/reports`, from the store, the files of the settings file's `svd.sections_folder`, and the `svd` section. It shows each value with the record it came from.

It returns these exit codes.

- Exit 0 when it writes the document.
- Exit 1 when a value, a setting, a section file, the media, the declaration, or a problem's Proposed Fix or Workaround is absent. It names each one, and stops before it writes the document.
- Exit 2 when the tag is missing from the store.

### `cm release sbom <tag> [<sbom-file>]`

It records the release's software bill of materials, an SPDX 2.2 or 2.3 file in JSON, and replaces the release's last record. With `<sbom-file>` it reads that file. When `<sbom-file>` is left out, it reads `_manifest/spdx_2.2/manifest.spdx.json` from an artifact of the newest completed build of the tag, with the token the settings file's `token_variable` line names. `--dry-run` as above.

`--compare <base-tag>` lists the packages added, removed, and changed in version since the release of `<base-tag>`. `--check` compares the packages with the components and supplied products of the release values sheet. `--media` compares the files the bill of materials lists with the release's media record. Each reads the recorded bill of materials and leaves the store as it was, and each runs alone.

It returns these exit codes.

- Exit 0 when it records the file, and when a comparison runs to the end and, for `--check` and `--media`, finds zero differences.
- Exit 1 when `--check` or `--media` finds a difference.
- Exit 2 when the tag is missing from the store, the file fails to read as an SPDX 2.2 or 2.3 file in JSON, the tag's builds kept zero bills of materials, the token's variable is unset, or a comparison's record is missing from the store.

### `cm release promote <tag>`

It records the decision to promote the release. `--by <name>` and `--decision <decision>` are required. `--dry-run` as above.

It returns these exit codes.

- Exit 0 when it records the decision.
- Exit 1 while the release's baseline is not confirmed, or reads withdrawn. The store is left as it was.
- Exit 2 when the tag is missing from the store.

### `cm release design <tag> --database <database> --side designed|delivered`

It reads the design of one of the two databases the settings file's `designs.<database>` section names, from SQL Server's own list of the database's objects, and keeps it as the reading of that database, side, and tag, replacing the reading the store had. With `--dry-run` it reads the design and shows the counts, and the store stays as it was.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the settings file lacks the section or a line the reading needs.
- Exit 2 when the tag is missing from the store.
- Exit 2 when the database cannot be reached or opened.
- Exit 2 when the reading has zero tables.

### `cm release design-check <tag> --database <database>`

It compares the designed reading of the tag with the delivered reading, and writes the evidence file under `output/evidence`. It keeps each difference as a finding of the release, in place of those its last comparison of the database and tag kept, and `cm governance findings <tag>` lists them.

It returns these exit codes.

- Exit 0 when the two readings have the same design.
- Exit 1 when they differ.
- Exit 2 when a reading is missing.

### `cm release design-audit <tag> --database <database> [--since <base-tag>]`

It compares the delivered reading of the tag with the delivered reading of the release before, and credits each difference to the change whose database script asked for it. It reads the scripts each commit of the release changed from the clone the `clone` line of the repository's table names, under the folders the `designs` section's `folders` line names. It writes the evidence file under `output/evidence`. It keeps each change not requested and each request not shown as a finding of the release, in place of those its last audit of the database and tag kept, and `cm governance findings <tag>` lists them.

It returns these exit codes.

- Exit 0 when each difference was asked for and each request shows.
- Exit 1 when a difference was not asked for, or a request does not show.
- Exit 2 when the settings file lacks the `folders` line or the `clone` line.
- Exit 2 when the tag is the first release, or a reading is missing.

With `--since <base-tag>`, it audits the commits since that release in place of the release before, as `cm release audit` does with the same option, and reads the delivered reading of that release as the one before.
- Exit 2 when the clone is not a Git repository, or cannot give a commit.

### `cm release status <tag>`

It shows the state of the release's scans, media, bill of materials, baseline confirmation, problem declaration, and promotion, and with the `evidence_store` line of the `atc` section the result of its ATC run.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 while the scans block the release, its ATC run reads `failed`, or its baseline is not confirmed.
- Exit 2 when the tag is missing from the store.


## Install

### `cm install expect <sheet-file>`

It makes the store's record of what the site systems should run equal to the sheet. With `--dry-run` it shows the report and leaves the store unchanged.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report names a skipped row.
- Exit 2 for a missing file or column, or when the report file under `output/reports` cannot be written. The store is then unchanged.

### `cm install report <table-file>`

It writes each install in the table once. With `--dry-run` it shows the report and leaves the store unchanged.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report names a skipped row.
- Exit 2 for a missing file or column.

### `cm install list`

It shows the installs, newest first. `--site <site>` lists one site's installs.

It returns these exit codes.

- Exit 0 when it runs to the end.

### `cm install compare`

It shows the site systems whose latest install differs from what they should run, and writes them as a CSV file. With `--all` it lists the matching site systems too.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a site system differs.
- Exit 2 when the sheet or a table has not been loaded.


## Document

### `cm document register <revisions-file>`

It writes each approved revision in the sheet once, with the SHA-256 checksum of its file. With `--dry-run` it shows the report and leaves the store unchanged.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report names a skipped row or a changed revision.
- Exit 2 for a missing file or column.

### `cm document verify`

It works out the checksum of each registered file again and shows `intact`, `altered`, or `missing`.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a file reads `altered` or `missing`.

### `cm document reviews <reviews-file>`

It writes each review in the sheet once. With `--dry-run` it shows the report and leaves the store unchanged.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report names a skipped row.
- Exit 2 for a missing file or column.

### `cm document list`

It shows the registered revisions with the state of their reviews. With `--latest` it shows the latest revision of each document.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a row reads `no review` or `open comments`.

### `cm document cdrls <cdrls-file>`

It makes the store's CDRL list equal to the sheet the CMDB module's exchange writes, with the CDRLs of every contract. It tells a CDRL by its contract, delivery order, and number. With `--dry-run` it shows the report and leaves the store unchanged.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report names a skipped row.
- Exit 2 for a missing file or column.

### `cm document submissions <submissions-file>`

It makes the store's record of the deliverables equal to the sheet. Once the CDRL list is loaded, it skips a deliverable not on it, and a deliverable whose number is on more than one contract or delivery order where the row does not say which. With `--dry-run` it shows the report and leaves the store unchanged.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report names a skipped row.
- Exit 2 for a missing file or column.

### `cm document bundle <tag>`

It has Git bundle the history of a release tag from a clone, verifies the bundle, and records its SHA-256 checksum. `--repository <clone-folder>` is required. With `--dry-run` it checks the clone and the tag and leaves the folder as it was. It names the files at the tag that are kept with Git Large File Storage, which a bundle leaves out.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when Git reads the folder as outside any repository, the clone lacks the tag, or Git is missing or fails.

### `cm document bundles`

It shows the bundles with the state of each file.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a file reads `altered` or `missing`.

### `cm document deliveries`

It shows the status of each deliverable and the government's decision, and writes them as a CSV file. With `--contract <contract>` it lists that contract's deliverables, and with `--contract all` every contract's. When `--contract` is left out, it lists the contract the settings file names under `[document]`, or every contract when that section leaves the contract out.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a deliverable reads `overdue`, or its latest row reads `disapproved`.
- Exit 2 when the submissions sheet has not been loaded.


## Transfer

### `cm transfer request <items-folder>`

It records a transfer of the folder's files, each with its size and SHA-256 hash, and writes the manifest. `--direction <direction>`, `--requester <requester>`, `--reviewer <reviewer>`, `--media <media>`, and `--classification <classification>` are required. With `--dry-run` it shows the items and leaves the store and the folder as they were.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the reviewer is the requester, or the folder is missing or has zero files.

### `cm transfer approve <reference>`

It records the approval of a requested transfer and writes it into the manifest, with the account that ran the command. `--agent <agent>` is required. The kit refuses the approval from the account that made the request. With `--dry-run` it checks the transfer and leaves it unapproved.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the transfer is unknown or in another state than requested, or its manifest file is gone.

### `cm transfer receive <manifest-file> <arrival-folder> --received-by <name>`

It compares each arrived file with the manifest and records the transfer with both hashes and the name `--received-by` gives, the person who checked the files. With `--dry-run` it shows the comparison and leaves the store unchanged.

It returns these exit codes.

- Exit 0 for `intact`.
- Exit 1 for `differs`.
- Exit 2 for a manifest still awaiting approval, or a file other than a manifest.

### `cm transfer receipt <items-folder>`

It records software received from another organization, each file with its size and SHA-256 hash. `--sender <sender>`, `--received-by <name>`, and `--accepted-against <agreement>` are required. `--check <check>` records an intake check and can be given more than once. `--exception <exception>` records an exception, and then `--authorized-by <name>` is required. With `--dry-run` it shows the items and leaves the store as it was.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when `--exception` is given and `--authorized-by` is left out, `--authorized-by` is given alone, or the folder is missing or has zero files.

### `cm transfer receipts`

It shows the receipts, newest first. `--reference <reference>` shows one receipt's files with their hashes.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the receipt is unknown.

### `cm transfer list`

It shows the transfers this store has, newest first.

It returns these exit codes.

- Exit 0 when it runs to the end.

### `cm transfer show <reference>`

It shows one transfer's facts and its items with their hashes.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the transfer is unknown.


## Excerpt

### `cm excerpt map <map-file>`

It makes the store's file to component map equal to the sheet. With `--dry-run` it shows the report and leaves the store unchanged.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report names a skipped row.
- Exit 2 for a missing file or column.

### `cm excerpt interfaces <interfaces-file>`

It makes the store's interfaces equal to the sheet. With `--dry-run` it shows the report and leaves the store unchanged.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report names a skipped row.
- Exit 2 for a missing file or column.

### `cm excerpt components <change-id>`

It shows the components and interfaces a change touched, writes their names to a CSV file, and records that the list was produced.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a file falls outside every pattern of the map, or the files load has yet to read a commit of the change.
- Exit 2 when the id is a work item other than a change, or a load has yet to run.

### `cm excerpt mark <change-id> <component>`

It marks a component of the map, or an interface of the interfaces sheet, as not affected by a change. `--reason <reason>` and `--by <name>` are required. With `--clear` it removes the mark.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when `--reason` or `--by` is left out, for a name missing from both the map's components and the interfaces sheet, and for `--clear` on an unmarked component.

### `cm excerpt check <tag>`

It shows each change a release installs with the state of its component list. `--since <base-tag>` names the release to compare with.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a row reads `unmapped files` or `not produced`.
- Exit 2 when the tag is missing from the store.


## Service

### `cm service register <services-file>`

It makes the store's register of shared services equal to the sheet. With `--dry-run` it shows the report and leaves the store unchanged.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the report names a skipped row or an unknown dependency.
- Exit 2 for a missing file or column.

### `cm service list`

It shows the services, in order of name.

It returns these exit codes.

- Exit 0 when it runs to the end.

### `cm service support`

It shows the services whose support ended, or ends within 90 days of the day of the last register load. `--days <days>` sets another count of days.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when it lists a service.
- Exit 2 when the register has not been loaded, or the count of days is below 0.

### `cm service impact <service>`

It shows each service that depends on the service, directly or through another, with the path.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the service is missing from the register.

### `cm service requests`

It shows the service requests and service changes the work item load stored, each with the service it names and a finding.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a row has a finding.
- Exit 2 when the settings file lacks a `service` line, or a load has not run.


## Governance

### `cm governance findings <tag>`

It shows each commit the release's audit flags with its owner, due date, and disposition, and says whether the release may ship. It shows the findings that the last database design audit and design comparison of each database kept for the release too. `--since <base-tag>` names the release to compare with.

It returns these exit codes.

- Exit 0 when the release may ship.
- Exit 1 when a finding is `open` or `overdue`.
- Exit 2 when the tag is missing from the store or a load has not run.
- Exit 2 also when the tag's repository is missing from the settings file, or the store has zero commits on that repository's branch.

### `cm governance assign <tag> <commit>`

It records a finding's owner and due date. In place of `<commit>`, give a design finding's id, as the findings list shows it. `--owner <owner>` and `--due <day>` are required. `--since <base-tag>` as above. With `--dry-run` it checks the finding and leaves the store as it was.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the commit is outside the audit's flagged commits and the id matches zero design findings, or the due date is written in a form other than year, month, and day.
- Exit 2 also when the tag's repository is missing from the settings file, or the store has zero commits on that repository's branch.

### `cm governance accept <tag> <commit>`

It records a person's acceptance of a finding. In place of `<commit>`, give a design finding's id, as the findings list shows it. `--by <name>` and `--reason <reason>` are required. With `--withdraw` it removes the acceptance. `--since <base-tag>` and `--dry-run` as above.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the commit is outside the audit's flagged commits and the id matches zero design findings, or `--by` or `--reason` is left out.
- Exit 2 also when the tag's repository is missing from the settings file, or the store has zero commits on that repository's branch.

### `cm governance control`

It shows the day from which the rule governs the integration branch. With `<day>`, `--by <name>`, and `--reason <reason>` it records that day, and replaces the day recorded before. With `--commit <commit>`, `--by`, and `--reason` in place of a day, it records the converted branch's control commit, which has to be a commit the store lists on the branch. With `--tag <control-tag>`, `--audit <audit-reference>`, `--by`, and `--reason` in place of a day, it records as the control commit the commit of a release audited before the kit was in use, so the commits it reaches read `before control` after the next code load. `--audit` names where the record of that audit is kept. Each form takes `--plan <plan-reference>`, the part of the program's CM plan that names the milestone at which the branch comes under control. With `--withdraw`, `--by`, and `--reason` alone, it withdraws the branch's control commit or control release. The record stays, marked with who withdrew it, when, and why, and the branch's commits read as they did before that control point. With `--dry-run` it checks the day, the commit, or the withdrawal and leaves the store as it was. When `--repository` is left out, it shows each repository's control change, each under a line with the repository's name and its branch, and it records on the default repository's integration branch. With `--repository`, it works on the integration branch of that repository, which a `code` section names.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when a day, a commit, or a tag lacks its name or reason, a tag lacks its audit reference or is not in the store, a day is written another way or is after today, a commit is shorter than seven characters, names a commit missing from the store's list of the branch, or names more than one, and when the settings file lacks a `code` line.
- Exit 2 with `--withdraw` when `--by` or `--reason` is left out, when a day, a commit, or a tag is given, and when the branch's control commit or control release is missing or withdrawn already.

### `cm governance settle <commit>`

It proposes an acceptance of a commit the rule flags on the integration branch, or on a release branch or a protected branch the gate judges. The acceptance belongs to the integration branch, whose acceptances the gate reads on each branch it judges. With `--report` and `--until <report-end-day>` in place of the commit, it proposes a report period from today through that day, in which the gate reports a flagged commit and lets the build go on. The end day is today or a day after it, up to the count of days the settings file's `report_period_days` line allows. With `--from <from-commit>` and `--through <through-commit>` in place of the commit, it proposes one acceptance of the flagged commits of a run: the commits the `--through` commit reaches beyond those the `--from` commit reaches, with the `--from` commit. The run reads each commit's history from the server, so it needs the token. Each commit of the run that passes stays outside the acceptance and keeps its status.

A proposal takes these options, each required except those the table marks Optional.

| Option | What it gives |
| --- | --- |
| `--by <name>` | The person who proposes it, the configuration management lead |
| `--reason <reason>` | The justification: why it is accepted, and what refusing it would cost |
| `--classification <class>` | `minor` or `major`, from the criteria of the program's CM plan |
| `--cause <cause>` | The condition that led to the departure |
| `--action <action>` | The corrective action that keeps it from recurring |
| `--owner <name>` | Who owns the corrective action |
| `--due <day>` | The day the corrective action is due |
| `--description <description>` | The departure and its effect. Optional. The kit writes one that counts the commits |
| `--limitations <limitations>` | What the acceptance limits, such as a release that ships with an unreviewed commit. Optional |
| `--closure <closure>` | How and when it closes. Optional. The kit writes `When the corrective action is done` when the option is left out |

The kit records the acceptance as `proposed` with its identifier, `A-` and a number, and writes the list of its commits, each with its pull request, status, and date, as an evidence file. Its commits keep the status they had until it is approved.

With an acceptance's identifier in place of the commit, one of these records its disposition, each with `--by <name>`: `--approve`, `--defer`, `--disapprove`, or `--close` once its corrective action is done, each with `--reason <reason>` where the person gives one. `--approve` refuses where a commit of the acceptance reads otherwise than when it was proposed. `--reschedule` with `--due <day>` sets a new due day for the corrective action. `--withdraw` withdraws it, and keeps its record with who withdrew it and when. `--withdraw` with a commit in place of the identifier withdraws a commit that cm-kit 0.1.0 accepted on its own.

A commit reads `accepted` while an approved or closed acceptance covers it. With `--dry-run` it checks the command and leaves the store as it was. When `--repository` is left out, it works on the default repository's integration branch. With it, it works on the integration branch of that repository, which a `code` section names.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when a commit is missing from the branch, each commit given passes, a commit is covered by an acceptance in effect, a required option is left out, the `--through` commit does not reach the `--from` commit, a disposition does not follow the acceptance's own, or the acceptance's commits changed since it was proposed, and when the settings file lacks a `code` line.

### `cm governance settled`

It shows the acceptances of the integration branch: each one's identifier, classification, disposition, what it covers, the owner and due day of its corrective action, the action's state, `open`, `overdue` past its due day, or `closed`, and who withdrew it. Then a table lists each commit that cm-kit 0.1.0 accepted on its own. When `--repository` is left out, it shows each repository's acceptances, each under a line with the repository's name and its branch, and with it the acceptances of that repository's integration branch alone, which a `code` section names.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the settings file lacks a `code` line.

### `cm governance measures <tag>`

It shows the governance measures of the commits a release adds since the release before it, by the question each answers. `--trend` in place of the tag shows, for each release of the repository the store has, oldest first, its flagged commits and its findings, then their mean and standard deviation. The days to settle count from the first time the kit judged a commit flagged, in the branch list, a gate, a release audit, or an approval in this workspace folder, to the first time after that it read the commit as passing. When `--repository` is left out, it works on the default repository's integration branch. With it, it works on the integration branch of that repository, which a `code` section names.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when both the tag and `--trend` are left out, the store lacks the tag, or the settings file lacks a `code` line.

### `cm governance close <tag>`

It closes a release whose audit is decided, as the team's internal baseline of its development line, so the gate judges only the commits after it. `--by <name>` and `--reason <reason>` are required. It refuses the close until the release's findings list reads that the release may ship. Where findings were accepted at the audit, `--classification <class>` is required, and the close makes those findings one acceptance, which it records approved, then closed. After the next code load, a commit the release's commit reaches reads `closed` where its own status does not pass. With `--withdraw` and `--by` it withdraws the close and keeps its record. With `--dry-run` it checks the close and leaves the store as it was. It works on the integration branch of the repository the tag is in. `--repository <repository>`, where given, has to name that repository.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the store lacks the tag, a finding is open or overdue, `--classification` is left out for accepted findings, `--withdraw` names a release that is still open, `--by` or `--reason` is left out, `--repository` names another repository than the tag's, or the settings file lacks a `code` line.

### `cm governance decisions`

It writes the governance decisions of the integration branch to `cm-decisions.json`, the file a build reads at the top of the repository. Where `cm-local.toml` lists the repository's clone under `clones`, it writes the file at the top of that clone and shows the file's path, then the step that brings it to the integration branch: a commit on a branch named by the Feature's id, and a pull request. When `clones` leaves the repository out, it writes `decisions.json` under `output/decisions` and shows where the file belongs. [Reports](Reports.md) gives its entries under Decisions File.

With `--repository <repository>` it writes the decisions of that repository's integration branch, into that repository's clone, or under `output/decisions/<repository>` when `clones` leaves that repository out.

Before it writes over a `cm-decisions.json` in the clone, it compares the two. Where the clone's file has a decision this workspace has not recorded, such as an acceptance, an accepted commit, a release's confirmation, a closed release, the control day, or a report period, it names each, leaves the clone's file as it was, and exits 2. Record each decision, or give `--replace` where the decision was withdrawn in this workspace.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the settings file lacks a `code` line, or the clone's file has a decision this workspace has not recorded and `--replace` is not given.

### `cm governance approvals`

It shows the approvals the store has, newest first. `--kind <kind>` lists one kind. See Approvals List on [Reports](Reports.md) for the kinds.

It returns these exit codes.

- Exit 0 when it runs to the end.


## Warehouse

These commands read the `warehouse` section of the settings file, and leave the store as it was. Each exits 2 when the section lacks `server` or `cm_database`.

### `cm warehouse tables plan`

It shows the warehouse's tables, planned from the columns of the CM tables.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when the CM database lacks a table a dimension reads.
- Exit 2 when the server cannot be reached.

### `cm warehouse tables script`

It writes what the warehouse database lacks as a script to run by hand, under `output/scripts`. With `--empty` it writes the whole plan from the CM database alone. Otherwise it reads the CM database and the warehouse database.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the server cannot be reached.

### `cm warehouse tables check`

It compares the warehouse database with the plan. It reports each index the plan replaces, each statement the database lacks, and each description that `apply` sets. It names each column the database types otherwise, and each table the plan does not state.

It returns these exit codes.

- Exit 0 when the database matches the plan: each table, column, index, key, and check is there, each index the plan replaces is gone, and each column has the plan's type.
- Exit 1 otherwise.
- Exit 2 when the server cannot be reached.

### `cm warehouse tables apply`

It drops each index the plan replaces, creates what the warehouse database lacks, and sets its descriptions. With `--dry-run` it shows the script and leaves the database as it was.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the CM database lacks a table a dimension reads, the server cannot be reached, or a statement is refused.

### `cm warehouse tables drop`

It drops each table the plan names that the warehouse database has, the facts first, then the dimensions, then the load control table, in one transaction, and keeps each other table. `--confirm` takes the warehouse database's name, typed back, and the drop refuses unless the settings file's `warehouse` section has `rebuildable = true`. With `--dry-run` it shows the script and leaves the database as it was.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the settings file does not mark the warehouse rebuildable, `--confirm` names another database, the server cannot be reached, or a statement is refused.

### `cm warehouse dimensions`

It brings each dimension to its CM table in one transaction. It opens a row for a record the dimension lacks, closes a changed record's row and opens its next, and retires the row of a record that is gone. It records the run in `load_control`, under the settings file's network. With `--dry-run` it shows each row it would open, close, and retire, and leaves the warehouse as it was.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the CM database lacks a table a dimension reads, the warehouse lacks part of the plan, the server cannot be reached, or a statement is refused, and then the load's changes are rolled back.

### `cm warehouse facts --from <records-folder>`

It loads the facts from the record export in the folder, and the iterations and area paths with them, in one transaction. Each install's site, site system, and release join the dimension row in effect on the install's day. Each row gets the network the export's manifest names. It records the run in `load_control`, under the export's network, with the export's time. With `--dry-run` it shows each row it would add or change, and leaves the warehouse as it was.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 1 when a Name matches zero dimension rows, and the row keeps the unknown key.
- Exit 2 when a file differs from the manifest in size, hash, or rows, or lacks a field the load reads, and when the warehouse lacks part of the plan, the server cannot be reached, or a statement is refused, and then the load's changes are rolled back.

### `cm warehouse control`

It shows the warehouse's load control table, a row for each loader in each workspace and network, with its last run, its watermark, and what the run reported. It reads the warehouse and leaves it as it was.

It returns these exit codes.

- Exit 0 when it runs to the end.
- Exit 2 when the settings file lacks the `warehouse` section, the server cannot be reached, or the warehouse's `load_control` table is missing.

### `cm warehouse settings --server <sql-server> --cm-database <cm-database>`

It adds the `warehouse` section to the settings file, with the lines its options give. `--port`, `--authentication`, `--user`, `--password-variable`, `--database`, `--schema`, and `--certificate` give the other lines of the section. See Warehouse Section on [Settings File](Settings-File.md). It leaves the settings file as it was where the file has the section already, and it leaves the file as it was where the lines it would write are refused, such as a `sql` sign-in whose `--user` is left out.

It returns these exit codes.

- Exit 0 when it adds the section.
- Exit 2 when the file has the section already, or a line is refused.


## Server Access

These commands send requests to the server, so they need a personal access token kept in Credential Manager as `cm-kit/CM_TOKEN`. The table gives the scopes the token needs for each. In a workspace with a single settings file, the other commands read the store or a file you give them, so `CM_TOKEN` can stay unset. In the app's workspace, each command reads each repository's `cm-repository.toml` from the server, so each needs a token with Code (Read).

| Command | Scopes |
| --- | --- |
| `cm record load work-items` | Work Items (Read) |
| `cm record fields` | Work Items (Read) |
| `cm record load code`, `cm record load tags`, `cm record load files` | Code (Read) |
| `cm record load people` | Identity (Read). The run that proved it used a token with full access |
| `cm intake create` | Work Items (Read and write) and Code (Read and write). It makes a Feature and a branch |
| `cm pipeline link` | Work Items (Read and write) and Code (Read). It writes the link on the work item |
| `cm pipeline decisions` | Code (Read). It reads `cm-decisions.json` on the integration branch |
| `cm pipeline gate` | Work Items (Read) and Code (Read), for the two loads it runs. With `--no-load` it needs Code (Read) alone in the app's workspace, and `CM_TOKEN` can stay unset with a single settings file |
| `cm release design-audit` | Code (Read), to fetch a commit the clone lacks. With a clone that has each commit and a single settings file, `CM_TOKEN` can stay unset |
| `cm pipeline policies` | Code (Read) and Build (Read), for the policies and the pipeline's name, and Identity (Read), for the reviewer groups' names. With `--write`, Code (Read and write), and the account needs `Edit policies` on the repository |
| `cm pipeline create` | Code (Read) and Build (Read and execute). With `--write`, the account needs `Edit build pipeline`, and the Administrator role on the agent pool for the grant. The runs that proved it used a token with full access |
| `cm project setup` | Work Items (Read), Project and Team (Read), Code (Read), Identity (Read), and Security (Manage), which the server asks for to read a permission. With `--write`, Work Items (Read and write) and Identity (Read and manage), and the account is a Project Collection Administrator, which may change a process, and a member of the project's Project Administrators, which may make a group and give a permission. The runs that proved it used a token with full access |

A dry run of a command in the table reads the server, so it needs the token too.

## Environment Variables

| Variable | Use |
| --- | --- |
| `CM_TOKEN` | The personal access token the kit sends to the server. The `token_variable` line of the settings file can name another variable |
| `CM_WORKSPACE` | The workspace folder, when `--workspace` is left out |
| `BUILD_SOURCEVERSION` | The commit the gate judges, when `--commit` is left out. A build sets it |
