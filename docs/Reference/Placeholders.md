# Placeholders

A value in angle brackets, such as `<project>`, stands for a value of your own. Type your value in its place and leave the brackets out. The table names the person who gives each value. A value the configuration management lead gives from the settings file is one the lead got from the role that chose it, such as the project administrator for a group's name. [Filled Manuals](../Installation/Filled-Manuals.md) writes a copy of the manual with your values in their place. A page also explains a placeholder where it first uses it.

## Values You Supply

| Placeholder | Value | Given by |
| --- | --- | --- |
| `<authority-name>` | The name of the authority that signed the SQL Server's certificate. Windows lists it among the trusted root authorities | The DBA group |
| `<database-certificate>` | The file of the certificate of the authority that signed the SQL Server's certificate, in Base-64 form | The database designer saves it, and the lead writes it in the settings file |
| `<kit-repository>` | The folder your copy of the kit's repository is in | You |
| `<projects-folder>` | The folder your clones and the workspace folder go in, side by side | You |
| `<wheel-folder>` | The folder the kit's wheel is copied to and installed from | You |
| `<kit-env>` | The folder of the virtual environment the kit is installed in | You |
| `<python-version>` | A version of Python, such as `3.14` | You |
| `<all-users-python>` | The `python.exe` of a Python installed for all users, such as `C:\Python314\python.exe`. In Git Bash, the same with forward slashes, such as `/c/Python314/python.exe` | You |
| `<python-folder>` | The folder of a Python installed for all users, such as `C:\Python314` | You |
| `<email-address>` | Your email address, which Git writes on your commits | You |
| `<workspace-folder>` | The folder with the settings file, the store, and the output folder. The CMDB module keeps its files in its `cmdb` folder in it | You, and the lead's is the folder the settings file is in |
| `<other-workspace-folder>` | A workspace folder other than cm-kit's, one that `cm-local.toml` names under `workspaces`, written with forward slashes, such as `C:/cm/projects/proto-workspace` | The fill, from `workspaces` in `cm-local.toml`, where it names one |
| `<work-item-type>` | The name of a work item type on the server, such as `Feature` | The project administrator |
| `<text>` | A word to look for in what a command shows, such as part of a field's name | You |
| `<objects-file>` | The archive of the large files delivered beside a bundle | The command's output, or a message of the kit |
| `<workspace-name>` | The workspace's name as your team's documents give it, such as `Route Planner`. The kit writes it in its evidence files | The configuration management lead, from the settings file |
| `<network>` | A short name for the network a workspace folder is on, such as `office`. The kit writes it in its evidence files and starts a transfer's reference with it | The configuration management lead, from the settings file |
| `<server>` | The name of the computer that runs Azure DevOps Server | The project administrator, and the lead writes it in the settings file |
| `<server-address>` | The name in the server's `https` address, which is the name its certificate was made for | The server's administrator |
| `<computer>` | The name of the Windows computer you work on, as `hostname` shows it | You |
| `<collection>` | The address of the collection on the server, such as `https://<server>/DefaultCollection`. Where the collection's name has a space, write `%20` in its place. The settings refuse an address with a space in it | The project administrator, and the lead writes it in the settings file |
| `<project>` | The name of the project on the server. Where the name has a space, type it with the space, in quotation marks on a command line. The kit also reads it with `%20` in place of the space. An address you type yourself, such as the one after `git clone`, takes `%20` | The project administrator, and the lead writes it in the settings file |
| `<repository>` | The name of a repository the settings file names. A name with a space is typed as a project's is. See `<project>`. In a command block, and in a TOML or YAML block such as a settings file example, `cm record manual` fills it with the default repository | The configuration management lead, from the settings file |
| `<integration-branch>` | The name of the branch pull requests complete into | The repository's team, and the lead writes it in the settings file |
| `<default-repository>` | The repository a command reads when `--repository` is left out, which the settings file's `code` section names on its `default` line | The configuration management lead, from the settings file |
| `<release-branch>` | The branch a repository's final and maintenance releases are tagged on, from the `release_branch` line of its table | The configuration management lead, from the settings file |
| `<folder>` | A folder the settings file names, where a message of the kit names it, or an empty folder you give a command for its output | The command's output, a message of the kit, or you |
| `<source-folder>` | A folder of the repository with the product's source in it, from the repository's top, such as `src` | The configuration management lead, from the settings file |
| `<generated-pattern>` | The name pattern of a file a tool generates, such as `*.designer.cs` | The configuration management lead, from the settings file |
| `<language>` | The name of a programming language, as the lines of code report gives it, such as `Python` | The command's output, or a message of the kit |
| `<extension>` | A file extension with its dot, such as `.py` | The configuration management lead, from the settings file |
| `<pipeline>` | The name of the pipeline that validates pull requests into the integration branch. See the server's Pipelines page. | The pipeline engineer, and the lead writes it in the settings file |
| `<group>` | The name of a group on the server, such as `Team Leads` | The project administrator, and the lead writes it in the settings file |
| `<decision-group>` | The name of the server group whose vote approves a pull request that changes `cm-decisions.json`, the chief engineer's group | The project administrator, on the team's decision, and the lead writes it in the settings file |
| `<reviewed-path>` | A path in the repository a required reviewer group reviews, as the server's Required reviewers policy gives it, such as `/database/*` | The project administrator |
| `<default-branch>` | The name of the repository's default branch, which its Branches page on the server marks as default | The project administrator |
| `<category-field>` | The name of the export field with the change request's type, its CR Type, such as `Change Type` | The requirements developer, and the lead writes it in the settings file |
| `<cr-type>` | One value of that field, such as `ER Perfective` | The requirements developer |
| `<person>` | In a pull request's unit test evidence item, the person who ran the unit test plan | The developer |
| `<YYYY-MM-DD>` | In a pull request's unit test evidence item, the day the unit test plan ran, as the year, the month, and the day, such as `2026-10-24` | The developer |
| `<outcome>` | In a pull request's unit test evidence item, the result of the unit test plan's run, such as `pass` | The developer |
| `<iteration-path>` | An iteration path as the server shows it, the project's name then each level after a backslash, such as `<project>\Increment 2`. A work item in that iteration or one below it is in it. Capital letters do not matter. In a command, put the path in single quotes, since it has a backslash and often a space | The requirements developer |
| `<area-path>` | An area path as the server shows it in a work item's Area field, the project's name then each level after a backslash, such as `<project>\Team A`. An area path names a team. A work item in that area or one below it is in it. Capital letters do not matter. In a command, put the path in single quotes | The team lead |
| `<file-or-sha256>` | A file, by its path, or the 64 hexadecimal letters of its SHA-256 checksum | You |
| `<run-folder>` | The folder an ATC run's record, `run.json`, is in, under the evidence store | The pipeline engineer |
| `<other-repository>` | The name of a second repository, where a message names two | The command's output, or a message of the kit |
| `<unnamed-repository>` | The name of a repository the settings file does not name, where a message names one | The command's output, or a message of the kit |
| `<sheet>` | The path of the release train's objectives sheet, a CSV file | You |
| `<release>` | A release's name, as a problem's found in release field names it | You, from a problem's found in release on the server |
| `<increment>` | The name of a program increment, as a Feature's increment field names it and the settings file's `work_tracking.increments` section lists it | The configuration management lead, from the settings file |
| `<increment-iteration-path>` | The iteration path of a program increment, as the server shows it | The configuration management lead, from the settings file |
| `<sprint>` | The name of a sprint's iteration under its increment's iteration, such as `Sprint 1` | The project administrator |
| `<approved-state>` | The name of the work item state that means the product owner approved a change, as the `approved_state` line of the settings file has it. The kit fills it from that line, and with `Approved` while the settings file leaves the line out | The project administrator, and the lead writes it in the settings file |
| `<token-variable>` | The name of your token's secret, such as `CM_TOKEN`. Credential Manager keeps the token as `cm-kit/` and this name, and a build passes it as a variable of this name. The kit shows the name alone | The configuration management lead, from the settings file |
| `<token>` | The text of a personal access token for the server | You |
| `<certificate-file>` | The path of the certificate of the authority that signed the server's certificate, as a file in PEM form | The pipeline engineer |
| `<export-folder>` | The folder of change request documents from the customer's tracker | The requirements developer |
| `<export-type>` | The value of the `Type` field in an export document that is a change request | The requirements developer, and the lead writes it in the settings file |
| `<export-field>` | The name of an export field to copy to the Feature | The requirements developer |
| `<server-number-field>` | The reference name of the Feature field the change request's number is written to | The project administrator, and the lead writes it in the settings file |
| `<server-field>` | The reference name of a Feature field an export field is copied to | The project administrator |
| `<agent-pool>` | The name of the agent pool a pipeline runs in | The pipeline engineer |
| `<release-tag-pattern>` | The form of the release tags that start a media build, with `*` for the parts that change | The configuration management lead, after the release forms the team uses |
| `<media-steps>` | The place in the media build's pipeline file for the steps that build and write the media | The build engineers |
| `<product-name>` | The name of the product a release is a version of, as its software bill of materials names it | The configuration management lead |
| `<supplier>` | The name of the organization that supplies the product, as its software bill of materials names it | The configuration management lead |
| `<pool-id>` | The id of an agent pool, as the server lists it | The pipeline engineer |
| `<agent-package>` | The path of the build agent's package, as downloaded from the server | The pipeline engineer |
| `<agent-folder>` | The folder a build agent is extracted into and runs from | The pipeline engineer |
| `<agent-name>` | A name you choose for a build agent, such as the computer's name | The pipeline engineer |
| `<pipeline-id>` | The number the server gives a pipeline | The pipeline engineer |
| `<pipeline-name>` | A pipeline's name | The pipeline engineer |
| `<build-id>` | A build's identifier. The server gives a build its number, and in a run of ATC by hand it is the value after `-i` | The pipeline engineer |
| `<branch>` | A name you choose for a branch | You |
| `<change-id>` | The work item id of a change, which is a Feature or a parentless Bug | The command's output, or a message of the kit |
| `<sha>` | The id of a commit, or its first eight characters | The command's output, or a message of the kit |
| `<sheet-file>` | The path of the CSV file with what the site systems should run | The CMDB module's exchange, through the configuration management lead |
| `<table-file>` | The path of the CSV file with the reported installs | The field service representative |
| `<site>` | The name of a site | The field service lead |
| `<file>` | The path of a file, where a message of the kit names a command. In a pull request's unit test evidence item, the unit test plan's file | The command's output, or a message of the kit |
| `<revisions-file>` | The path of the CSV file with the approved document revisions | The CMDB module's exchange, through the records owner |
| `<reviews-file>` | The path of the CSV file with the document reviews | The records owner |
| `<cdrls-file>` | The path of the CSV file with the CDRL list, which the CMDB module's exchange writes | The CMDB module's exchange, through the data manager |
| `<release-values-file>` | The path of the release values sheet, `release-values.csv`, which the CMDB module's exchange writes | The CMDB module's exchange, through the CMDB's owner |
| `<contract>` | A contract number, as the CDRL sheet's `Contract` column gives it | The data manager |
| `<order>` | A delivery order's number under a contract, as the CDRL sheet's `Delivery Order` column gives it | The data manager |
| `<submissions-file>` | The path of the CSV file with the deliverables due and submitted | The data manager |
| `<path>` | The path of a file or folder, where a message of the kit names one | The command's output, or a message of the kit |
| `<items-folder>` | The folder with the files a transfer moves | The requester |
| `<arrival-folder>` | The folder the files of a transfer arrived in | The receiver of a transfer |
| `<artifact-folder>` | The folder you saved a build's artifact in, after downloading it from the build's page | The person who checks the artifact |
| `<manifest-file>` | The path of a transfer's manifest file | The data transfer agent |
| `<entry>` | The name of a file or folder inside a folder, where a message names one | The command's output, or a message of the kit |
| `<record-type>` | The name of a record type such as `install`. See [Records](Records.md). | The command's output, or a message of the kit |
| `<records-folder>` | The folder a record export is in, with its `manifest.json`. It is `output/records` under the workspace folder, or the folder a transfer's items arrived in | The command's output, or a message of the kit |
| `<from>` | The first day of a period, as year-month-day, such as `2026-10-01` | You |
| `<to>` | The last day of a period, as year-month-day, such as `2026-10-31` | You |
| `<reference>` | A transfer's or a receipt's reference, such as `north-3` for a transfer and `north-R3` for a receipt. After `--reference` on the exception command, it says where the exception is written down | The command's output, or a message of the kit |
| `<direction>` | The direction of a transfer, in your own words | The requester |
| `<requester>` | The name of the person who asks for a transfer | The requester |
| `<reviewer>` | The name of the person who read a transfer's files | The requester, who names the person who read the files |
| `<agent>` | The name of the data transfer agent | The data transfer agent |
| `<account>` | The account signed in to the computer that ran a command, written `domain\name` | The command's output, or a message of the kit |
| `<requester-account>` | The account that ran a transfer's request, written `domain\name` | The transfer's manifest |
| `<agent-account>` | The account that ran a transfer's approval, written `domain\name` | The transfer's manifest |
| `<media>` | The name or number of the media a transfer moves on | The requester |
| `<media-drive>` | The drive or the folder of the media a transfer moves on, as the computer in front of you shows it | The requester, and the person who receives the media |
| `<manifest-hash>` | The hash of a transfer's manifest file, which the requester works out and sends apart from the media | The requester |
| `<classification>` | The classification of a transfer's batch | The requester |
| `<map-file>` | The path of the CSV file with the file to component map | The database designer |
| `<interfaces-file>` | The path of the CSV file with the interfaces | The CMDB module's exchange, through the database designer |
| `<component>` | A component's name | The command's output, or a message of the kit |
| `<reason>` | A reason, in a few words | You |
| `<plan-reference>` | The part of the program's CM plan that names the milestone at which the branch comes under control | The configuration management lead, from the plan |
| `<report-end-day>` | The last day of a report period, as year-month-day | The configuration management lead, with the chief engineer's approval |
| `<class>` | An acceptance's classification, `minor` or `major`, by the criteria of the program's CM plan | The configuration management lead |
| `<cause>` | The condition that led to a departure from the rule, such as pull requests completed before the team linked them | The configuration management lead |
| `<action>` | The corrective action that keeps a departure from recurring | The configuration management lead |
| `<description>` | A departure and its effect, in a sentence | The configuration management lead |
| `<limitations>` | What an acceptance limits, such as a release that ships with an unreviewed commit | The configuration management lead |
| `<closure>` | How and when an acceptance closes | The configuration management lead |
| `<name>` | A person's name. After `--by` it is the person who decided the thing or made the record. After `--received-by` or `--authorized-by` it is the person that option names. In a message of the link step, it is a branch's name. In a message about a package, it is the module's name | You |
| `<package>` | The name of a package that adds a module to `cm`, such as `cm-kit-platform`. In a message of `cm`, the package the message is about | The package's maintainer |
| `<package-wheel-folder>` | The folder of a package's wheel | The package's maintainer |
| `<platform-baseline>` | A platform baseline's Name | `cm platform list` |
| `<workbook>` | The path of the platform team's software list or media log | The platform maintainer |
| `<date>` | A date as YYYY-MM-DD. For `cm platform read software-list`, the software list's date | The software list's filename or cover |
| `<fielded-system>` | The Name of the fielded platform's System record | The platform maintainer |
| `<lab-system>` | The Name of the lab's System record | The platform maintainer |
| `<program-ccb>` | The program office's change board, which approves a Class I change | The configuration management lead |
| `<chief-engineer>` | The program office's chief engineer, who concurs with a Class II change | The configuration management lead |
| `<issm>` | The lab's information system security manager | The platform maintainer |
| `<isso>` | The lab's information system security officer | The platform maintainer |
| `<range>` | The cm-kit versions a package works with, as `>=0.9.1,<1.0` | The package |
| `<services-file>` | The path of the CSV file with the shared services | The CMDB module's exchange, through the configuration management lead |
| `<service>` | The name of a shared service | The command's output, or a message of the kit |
| `<days>` | A count of days | You |
| `<commit>` | The first eight characters of a commit's id, as an audit shows it. Among the values the kit shows, it is the same eight characters | The command's output, or a message of the kit |
| `<from-commit>` | The first commit of a run, the oldest, as the branch list shows it | The command's output |
| `<through-commit>` | The last commit of a run, the newest, as the branch list shows it | The command's output |
| `<disposition>` | An acceptance's disposition: `proposed`, `approved`, `deferred`, `disapproved`, or `closed` | The command's output |
| `<acceptance-id>` | An acceptance's identifier, `A-` and a number | The command's output |
| `<count>` | A count the kit shows, such as the number of commits a short id matches | The command's output, or a message of the kit |
| `<owner>` | The name of the person a finding is assigned to, or who owns an acceptance's corrective action | The chief engineer, whose decision the lead records |
| `<day>` | A day, written as year, month, and day with hyphens | You |
| `<due-day>` | The day an acceptance's corrective action is due, as year-month-day | The chief engineer, whose decision the lead records |
| `<kind>` | A kind of approval, as the approvals list names it | The command's output, or a message of the kit |
| `<sender>` | The organization or person who sent received software | The software receiver |
| `<agreement>` | What received software is accepted against | The software receiver |
| `<check>` | An intake check and its result | You |
| `<authorizer>` | The name of the person who authorized an exception to the intake checks | The software receiver |
| `<exception>` | An exception to the intake checks, in a few words | You |
| `<media-folder>` | The folder with the files of a release's media | The build engineer |
| `<copy-folder>` | The folder or drive a copy of the media is on | You |
| `<dml-folder>` | The folder of the definitive media library, `C:\cm\dml` in the default layout | You |
| `<product>` | A product's short name, which names its folder in the definitive media library | The configuration management lead |
| `<release-folder>` | A release's folder in the definitive media library, named for its tag | The configuration management lead |
| `<zip-file>` | The name of the zip of a release's media, in the form the team's naming standard gives | The configuration management lead |
| `<extract-folder>` | A folder holding zero files, which the zip of a copy of the media is extracted into, to check it | You |
| `<evidence-file>` | The name of an evidence file in `output/evidence` | You |
| `<report-file>` | The name of a report's file in `output/reports` | You |
| `<document-file>` | The path of a registered document revision in the document library | The records owner |
| `<category>` | A category of the document library, such as specifications or design | The configuration management lead |
| `<scans-file>` | The path of the scans sheet, or of a scanner's SARIF file, with a release's scan results | The product security engineer |
| `<sbom-file>` | The path of a release's software bill of materials, the `manifest.spdx.json` file the media build wrote | The build engineer |
| `<decision>` | A decision, in a few words | You |
| `<docs-folder>` | The kit's `docs` folder, in the kit's repository | You |
| `<cm-kit-address>` | The address of cm-kit's repository, or the folder of a copy of it | The configuration management lead |
| `<additions-address>` | The address of the repository of the additions to ATC, or the folder of a copy of it | The configuration management lead |
| `<workbook-file>` | The workbook the CMDB module's `cm cmdb exchange people` writes, a file that is not there yet, such as `people.xlsx` | You |
| `<backup-folder>` | The folder the copies of the store are kept in | You |
| `<store-share>` | A folder on a server share that you and the service account can write, where the scheduled copy of the store goes each evening | You, with the server's administrators |
| `<check-folder>` | A folder holding zero files, which a copy of the store is put in, to read its counts | You |
| `<restore-folder>` | The folder a backup is put back in, where that is another folder than the first workspace folder | You |
| `<upgrade-backup>` | The folder `cm workspace upgrade` copied the store into, which it names after `Backed up to` | The command's output |
| `<current-version>` | The cm-kit version your workspaces pin before an upgrade, such as `0.17.0` | `cm --version` before the upgrade |
| `<other-workspace>` | A short name for another workspace folder of the lead's, in the `workspaces` section of `cm-local.toml`, such as `proto` | You |
| `<target-version>` | The cm-kit version an upgrade moves your workspaces and builds to, such as `0.18.0` | The version in the name of the `cm_kit` wheel you built |
| `<index-address>` | The address of your own package index | The pipeline engineer |
| `<column>` | A column's name, in a message about a sheet | The command's output, or a message of the kit |
| `<evidence-store>` | The folder ATC's store step keeps each run in | The pipeline engineer, and the lead writes it in the settings file |
| `<requirements-folder>` | The folder ATC writes its requirement files to. `atc_config.yaml` names it on the `directory_paths` line under `adaption`, then `requirements`. Where the file names a folder for each level, it is the high level one | The pipeline engineer, and the lead writes it in the settings file |
| `<requirement-id-pattern>` | A regular expression that matches the identifiers of the requirement files in the repository, such as `SRS-\\d{4}` | The requirements developer, from the identifiers in the repository's requirement files |
| `<unallocated-id-pattern>` | A regular expression that matches a reference to a requirement whose number the customer's tracker is yet to give, such as `SRS-NEW\\b` | The requirements developer, from the form the customer's tracker uses for such a reference |
| `<additions-package>` | The name of the package of your additions to ATC, as the name of its wheel in the wheel folder starts | The pipeline engineer |
| `<current-additions>` | The version of your additions to ATC the builds install before an upgrade, such as `0.2.12` | The pipeline engineer, from Pipeline Listing on Upgrades |
| `<target-additions>` | The version of your additions to ATC an upgrade moves the builds to, such as `0.2.13` | The version in the name of the additions wheel you built |
| `<requirement-field>` | The reference name of the work item field that names a work item's requirements | The project administrator, and the lead writes it in the settings file |
| `<sources-folder>` | The folder a build agent checks the repository out to | The pipeline engineer, and the lead writes it in the settings file |
| `<specification>` | The name of a specification your requirements trace to | The requirements developer |
| `<prefix>` | The text a parent in that specification starts with in ATC's requirement files | The requirements developer |
| `<requirement-file>` | The path of a requirement file in your repository, which is a file whose name ends in `.req.md` | The requirements developer |
| `<atc-release>` | The version of ATC as its maker releases it, such as `6.14.0` | The pipeline engineer |
| `<atc-build>` | The version of your build of ATC, such as `6.14.0+local.1` | The pipeline engineer |
| `<atc-wheel-folder>` | The folder with the ATC wheels, the wheel of your additions, and a wheel for each package they need | The pipeline engineer |
| `<atc-env>` | The folder of the virtual environment ATC is installed in | You |
| `<service-account>` | The Windows account the kits sign in to the CM database as, and the build agent and the scheduled checks run as, written `domain\name` | The site's account administrators |
| `<manifest-file-name>` | The filename of a transfer's manifest, `transfer-` and the transfer's reference, ending in `.json` | The kit, when it requests the transfer |
| `<atc-address>` | The address of ATC's repository on ATC's GitLab | ATC's makers |
| `<atc-source>` | The folder of your clone of ATC from ATC's GitLab | You |
| `<patches-address>` | The address of the repository of the program's patches to ATC, `atc-patches` | The configuration management lead |
| `<additions-clone>` | The folder of a clone of the repository of your additions to ATC | The pipeline engineer |
| `<repository-clone>` | The folder of your clone of a product repository, a repository whose builds run the kit. Under Configuration Change on [Workspaces](../Installation/Workspaces.md), the settings repository's clone too, which is your workspace folder | You |
| `<atc-package-folder>` | The folder your additions to ATC are installed in, which a command on the page shows | The command's output, or a message of the kit |
| `<atc-project>` | The `project` line of `atc_config.yaml`, the ATC configuration file | The pipeline engineer |
| `<atc-team>` | The `team` line of `atc_config.yaml` | The pipeline engineer |
| `<clone-folder>` | The folder of a clone of the repository | You, and the lead writes the lead's own in the settings file |
| `<other-project>` | The name on the server of a project whose repositories join the app's list | The project administrator |
| `<project-workspace>` | The folder of a workspace that served one project, with its `record.db` and its `settings.toml` | The configuration management lead |
| `<settings-repository>` | The repository of the app's settings, which the lead's workspace folder is a clone of | The configuration management lead |
| `<settings-branch>` | The settings repository's integration branch, the settings branch, which the builds read, such as `release/1`. The `branch` line of the app's `settings` section names it | The configuration management lead, from the settings file |
| `<branch-to-retire>` | The settings branch the builds read before Settings Branch Setup made another, such as `release/1`, or `main` where the settings repository had no settings branch | The configuration management lead |
| `<pin-commit>` | The id of the commit that pinned the kit at a version on the settings branch, as `git log -1 --oneline -- workspace.toml` shows it | The configuration management lead |
| `<settings-build>` | The build number of a settings release's tag: `1` for the first at a cm-kit version, and one more for each further settings release at that version | The configuration management lead |
| `<branch-to-make>` | The name you give the settings branch Settings Branch Setup makes, on Workspaces, in the team's pattern, such as `CM-Settings-Dev`. After the merge that names it in the `branch` line, it is `<settings-branch>` | The configuration management lead |
| `<work-item-id>` | The id of the work item a configuration change is for: the Feature, or the User Story under it where the Feature has a Story for each repository's part. A configuration change's branch is named by it | You, from the server |
| `<target-branch>` | The branch a configuration change goes into: `<settings-branch>` for the settings repository, and the repository's `<integration-branch>` for a product repository | The configuration management lead |
| `<files>` | The files a configuration change adds or changes | The section that makes the change |
| `<settings-project>` | The project on the server the settings repository is in | The configuration management lead |
| `<other-folder>` | The workspace folder the terminal is in, which a message of the kit names beside the one `CM_WORKSPACE` names | The command's output |
| `<wheel-backup-folder>` | A folder for a copy of a wheel folder, made before a wheel goes in, outside the wheel folders | You |
| `<bundle-file>` | The path of a bundle file | The command's output, or a message of the kit |
| `<target-folder>` | A folder that does not exist | You |
| `<deliverable>` | A deliverable's identifier, as the submissions sheet spells it | The data manager |
| `<tag>` | The name of a release's tag | The build engineer |
| `<base-tag>` | The name of the tag of the release the command compares with, a release that the one it reads builds on | The build engineer |
| `<state>` | The name of a work item state, such as `New` | The project administrator |
| `<sql-server>` | The name of the SQL Server the warehouse is on, as the settings file's `warehouse.server` gives it | The database designer, and the lead writes it in the settings file |
| `<sql-port>` | The port that SQL Server listens on, as the settings file's `warehouse.port` or a `designs` section's `port` gives it, 1433 by default | The database designer, and the lead writes it in the settings file |
| `<cm-database>` | The name of the CM database, where the CMDB module keeps the configuration items, as the settings file's `cmdb.database` gives it | The database designer, and the lead writes it in the settings file |
| `<warehouse-database>` | The name of the database the warehouse is in. It is the settings file's `warehouse.database`, or the CM database while the file leaves that line out | The database designer, and the lead writes it in the settings file |
| `<schema>` | The schema the warehouse's tables are in, `wh` unless the `warehouse.schema` line names another | The configuration management lead, who sets that line |
| `<sql-user>` | The name of a SQL login, for a command that signs in to SQL Server | The database designer, or the DBA group for a design database, and the lead writes it in the settings file |
| `<sql-password>` | The password of the account the settings file's `warehouse.user` names, for a SQL login | The database designer, or the DBA group for a design database |
| `<password-variable>` | The environment variable the settings file's `warehouse.password_variable` names, where it names one | The configuration management lead, from the settings file |
| `<database>` | The name a database's `designs` section gives it in the settings file, after `designs.` | The configuration management lead, from the settings file |
| `<design-server>` | The name of the SQL Server a database's designs are on, as its `designs` section's `server` gives it | The DBA group, and the lead writes it in the settings file |
| `<design-database>` | The name of the design database on that server, as the section's `designed` line gives it | The DBA group, and the lead writes it in the settings file |
| `<message>` | A commit message, one line that says what the commit does | You |
| `<scripts-folder>` | A folder of the repository a database's scripts are in, from the top of the repository, as the `designs` section's `folders` line names it | The DBA group, and the lead writes it in the settings file |
| `<delivered-database>` | The name of the delivered database on that server, as the section's `delivered` line gives it | The DBA group, and the lead writes it in the settings file |
| `<script>` | The path of a database script from the top of the repository, as the list of a release's scripts shows it | The command's output, or a message of the kit |

## Values The Kit Shows

The kit shows these in its output. Where the table says so, you type the value back in another command.

| Placeholder | Value |
| --- | --- |
| `<line>` | The name of a line of a settings file section, which the message names |
| `<version>` | The kit's version, or in a message about a package, the package's version |
| `<n>` | A format number, in a message about a file's format line |
| `<number>` | A change request's number |
| `<id>` | A pull request's id, or a work item's id where the text says so. You also type it after `--pull-request` |
| `<work-item>` | A work item's id |
| `<process>` | The name of the process a project is on, such as Agile |
| `<pipeline-file>` | The name of a pipeline file at the top of the repository, such as `cm-pipeline.yml` for the pull request build or `cm-media.yml` for the media build. The step says which pipeline |
| `<agent-kit-folder>` | The folder on the build agent the pipeline installs the kit from, the folder after `--find-links` in the pipeline file's step `Install the kit from the wheel folder`, as you reach it from your computer | The pipeline engineer |
| `<windows-account>` | Your account's folder name under `C:\Users` on Windows |
| `<agent-version>` | The version in the agent package's filename |
| `<type>` | A work item type, such as User Story. After `--type` it is a value you supply, `Feature` or `Bug`. In a message about `release.types`, it is a release type's name |
| `<loader>` | A loader's name, such as `work-items` or `code` |
| `<start>`, `<end>`, `<time>` | A time |
| `<run>` | A gate run's number in the store |
| `<dimension>` | The name of a dimension of the warehouse, such as `dim_site` |
| `<table>` | The name of a table of the warehouse, in a message of `cm warehouse tables check` |
| `<field>` | A field's name, in a message about a file of the record export, or the reference name of a work item field the settings file names |
| `<value>` | A value in a file of the record export, in a message that refuses it |
