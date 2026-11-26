# Placeholders

A value in angle brackets, such as `<database>`, stands for a value of your own. Type your value in its place and leave the brackets out. A value with a space in it goes in quotation marks. `cm cmdb manual` writes a copy of the manual with the values your settings file gives in place. See CMDB-kit Manual on Filled Manuals, in the Installation part of cm-kit's manual.

| Placeholder | Value |
| --- | --- |
| `<kit-folder>` | The CMDB module's folder, `cmdb`, in your clone of cm-kit |
| `<kit-env>` | The folder of cm-kit's environment, which the CMDB module is installed in |
| `<workspace-folder>` | The folder with the settings file |
| `<workspace-name>` | The name the settings file's `name` line gives, such as your team's name |
| `<days>` | A whole number of days, such as `30`, the window `cm cmdb records approvals` reads ahead from today |
| `<day>` | A day written year, month, and day, such as `2026-11-15` |
| `<network>` | The security domain the workspace is in, such as `north` |
| `<sql-server>` | The SQL Server's host name |
| `<database-certificate>` | The file of the certificate of the authority that signed the SQL Server's certificate, in Base-64 form |
| `<authority-name>` | The name of the authority that signed the SQL Server's certificate. Windows lists it among the trusted root authorities |
| `<sql-port>` | The port the SQL Server listens on, `1433` unless the server is set to another port |
| `<sql-user>` | Your SQL login |
| `<database>` | The CM database's name, as the settings file spells it |
| `<model-folder>` | The model folder, with `schema-structure.json` and `schema-attributes.json` |
| `<item>` | A Library Item's Name, such as `PLN 6.0.0 FR-B1 release media` |
| `<listing-file>` | The file cm-kit's `cm --json release verify` wrote, with the media's files |
| `<sums-file>` | A release's `SHA256SUMS.txt` |
| `<zip-file>` | The name of a release's zip, as `SHA256SUMS.txt` gives it |
| `<version>` | A Version record's Name, such as `PLN 6.0.0` |
| `<place>` | A place in the definitive media library, written from the library's folder, which the `folder` line of the settings file's `library` section names, such as `pln/scm-master-library/Release-6.0.0-FR-B1/build/` |
| `<reference>` | A receipt's reference, as cm-kit gave it |
| `<receipts-file>` | The file cm-kit's `cm --json transfer receipts` wrote |
| `<items-file>` | The file cm-kit's `cm --json transfer receipts --reference` wrote, with a receipt's files |
| `<tag>` | A release's Git tag |
| `<release-folder>` | A release's folder in the definitive media library, named for its tag |
| `<working-set-folder>` | The folder of a working set |
| `<new-model-folder>` | The folder of the model the records move onto, with its `move-map.json`, such as the kit's `schema\uaf`, which a wheel installs in `<kit-env>\share\cmdb-kit\schema\uaf` |
| `<moved-folder>` | The new folder the moved model and records go in, such as `model-uaf` beside the model folder |
| `<team>` | A team's name, as `cm cmdb workbooks teams` prints it |
| `<workbook-file>` | The path of a team's workbook, ending in `.xlsx` |
| `<wave-name>` | A wave's name, such as `Directory` |
| `<wave-folder>` | A wave's folder of type files, under `waves` in the workspace, such as `waves\directory` |
| `<types-file>` | A text file in a wave's folder, with one type's name on each line, such as `waves\directory\project-management.txt` |
| `<exchange-folder>` | The folder the exchange sheets go in |
| `<cm-kit-folder>` | cm-kit's workspace |
| `<records-folder>` | The folder cm-kit's `cm record export` writes its record files in, `output\records` in cm-kit's workspace |
| `<your-name>` | Your name |
| `<contract>` | A contract's number, as the contract prints it |
| `<order>` | A delivery order's or task order's own number |
| `<charge-code>` | A charge code, as the company timekeeping system shows it |
| `<note>` | A note kept with the cutover |
| `<docs-folder>` | The folder of the manual, with `Manual.md` at its top, such as `docs` in the kit's folder |
| `<path>` | The path of a file, where a message names one |
| `<variable>` | The variable the settings file's `password_variable` line names, `CMDB_PASSWORD` unless it names another |
| `<file>` | The name of a file, where a message names one |
| `<attribute>` | An attribute's name. In a table's name it is in lower case with underscores. In a message it is as the model spells it, such as `startDate` |
| `<type>` | A type's name, such as `"Fielded Capability"`, in quotation marks where it has a space, in a command or where a message names one |
| `<count>` | A number. In a message it is the count the message gives. In a command it is the number you give, such as `150` for `--lines` |
| `<date>`, `<time>`, `<name>`, `<names>`, `<sheet>`, `<row>`, `<column>`, `<step>`, `<why>`, `<layout>`, `<heading>`, `<lines>` | A value a message prints in that place |
| `<decisions-folder>` | The folder of decision files `cm cmdb records add` reads, such as a clone's `cm-decisions` folder |
| `<reviews-file>` | The reviews sheet cm-kit's `cm document reviews` loads, a CSV file |
| `<domain>` | The domain part of an account, before the backslash |
| `<repository>` | The name of a repository on Azure DevOps Server, as a Controlled Branch's `repository` gives it |
| `<branch>` | The name of a branch, as a Controlled Branch's `branchName` gives it |
| `<attributes>` | The attributes a message names, separated by commas |
| `<fields>` | The fields a decision file lacks, separated by commas |
| `<folder>` | The folder a message names |
| `<number>` | The number a decision gives, such as an acceptance's `A-3` |
| `<value>` | The value a decision file wrote |
| `<document>` | A document's identifier in the reviews sheet's `Document` column |
| `<revision>` | A revision in the reviews sheet's `Revision` column |
| `<reviewer>` | A reviewer in the reviews sheet's `Reviewer` column |
| `<line>` | The line of a sheet a message names, counting the header as line 1 |
