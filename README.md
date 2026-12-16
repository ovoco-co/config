# cm-kit

Configuration management for programs that build software in Azure DevOps. The kit keeps the
decisions people make in a SQL Server database, reads the work items, commits, pull requests
and tags Azure DevOps already holds, and judges each change against the rules: a gate in the
pipeline stops a build whose commit isn't tied to an approved change, and an audit judges every
commit a release adds. Beside it, a CMDB keeps the program's configuration items in the same
database.

**Read the [manual](docs/manual/index.md)**, starting with
[Your first workspace](docs/manual/tutorials/first-workspace.md).

## The packages

| Package | Folder | Holds |
| --- | --- | --- |
| `cm-kit` | [packages/cm](packages/cm) | the `cm` command and its modules |
| `cmdb-kit` | [packages/cmdb](packages/cmdb) | the CMDB, as `cm cmdb` |
| `kit-core` | [packages/core](packages/core) | what the others share |
| `cm-kit-platform` | [packages/platform](packages/platform) | the platform module |

## For the kit's maintainers

- `python check.py` runs every check the gate runs: format, lint, types, layers, the tests,
  and the generated reference pages.
- The integration tests run against SQL Server where `CM_TEST_SQLSERVER` names one; CI runs
  SQL Server 2022 in a container.
- How the kit is built, and why, is in [docs/architecture](docs/architecture/), starting with
  [how we build](docs/architecture/how-we-build.md). What changed is in the
  [changelog](CHANGELOG.md).
