# Research summary: how the kit should be built, and the record store

Date: 2026-12-15. This summarizes the research and the decisions it led to. The full record of
the research, with every source's findings, conflicts and gaps, is in `research-2026-12-15.md`.
The decisions are in the documents linked at each step.

## Is an intermediate record store bad practice?

Not in itself. Staging copies are standard ETL practice, and the SQL Server sources treat
them as normal. What the sources agree on is narrower: **each piece of data needs exactly one
authoritative home**, and a copy that becomes a second authority drifts from the first.

By that rule, cm-kit's local SQLite store, `record.db`, is a problem:

| Kind of record | Types | Where the authority lives today |
| --- | --- | --- |
| **decision** | 12: acceptances, release decisions, transfers, control changes and others | **only in `record.db`, on one person's computer**: no access control, no shared backup, no audit. `cm record join` exists only to merge these files by hand. |
| **copy** | 6: expected installs, services, document revisions and others | copies of the CMDB, which is already in SQL Server |
| **fact** | 47: work items, commits, pull requests, ATC runs and others | three copies: `record.db`, then CSV, then the warehouse |
| bookkeeping | 4 | the kit's own state |

## The decision: SQL Server is the system of record

Recorded in `adr-0001-sql-server-system-of-record.md`:
- SQL Server, the CM database, is the one system of record.
- Decisions are written to SQL Server only, in transactions, with who made each and when.
- Copies of CMDB data go. The kit reads the CMDB's tables instead.
- Loaders write straight into SQL Server. Staging, where needed, happens inside the database.
- The warehouse is built inside SQL Server, not from a CSV export.
- The schema is versioned in the repository as numbered migrations.
- `record.db`, `cm record create` and `cm record join` go.

## The engineering rules from here

Recorded in `how-we-build.md`, drawn from *Architecture Patterns with Python* and the other
sources below:
- **Structure:** the src layout, layers that import in one direction only, and one shape for
  every module.
- **Domain logic is plain Python**, with no database, server or file in it.
- **Modules depend on narrow interfaces (repositories)**, written as `typing.Protocol`s.
  SQL Server and Azure DevOps sit behind adapters at the edges.
- **A unit of work wraps each write**, so a command's writes commit together or not at all.
- **Connections are built in one place**, the composition root in `cli.main`.
- **Tests:** in-memory fakes for unit tests, and real SQL Server for integration tests in CI.
- **The command line** follows clig.dev: results on stdout, errors on stderr, `--json`, and
  meaningful exit codes.
- **Gates against drift**, because AI-written code drifts:
  - no duplicated functions;
  - no compatibility code without a user;
  - an architecture decision record for every structural decision;
  - small files.

## Other findings

Recorded in `best-practices.md`:
- **Already in line:** stdout and stderr, `--json`, exit codes, plugins through entry points,
  secrets never in files, machine-only values kept apart, and a version on the settings format.
- **Settings:** declare every line once, report every fault together, and generate a JSON
  Schema (Draft 4) so editors such as VS Code can autocomplete and check the files.
- **Azure DevOps:** honor `Retry-After` and back off when throttled. Prefer Microsoft Entra ID
  tokens on Azure DevOps Services; personal access tokens stay for Azure DevOps Server.
- **Not adopted:** pydantic, to keep the kit free of dependencies for closed networks; and
  environment variables overriding settings, which would hide the differences
  `cm settings check` is there to find.

## The order of the work from here

1. **Phase 4b**: the src layout.
2. **Phase 9**: SQL Server as the system of record, one module at a time, decisions first.
3. **Phase 7**: one settings layout, every line declared once.
4. **Phase 8**: Azure DevOps retry and backoff, and Entra ID tokens.
5. The CMDB package's naming.
6. **Phase 6**: the new manual, written from the code.

Phase 9 comes before Phase 7 because once the workspace holds no data, the settings work gets
simpler. The details are in `restructure-plan.md`.

## Sources

- [Architecture Patterns with Python](https://www.oreilly.com/library/view/architecture-patterns-with/9781492052197/), [Unit of Work chapter](https://www.oreilly.com/library/view/architecture-patterns-with/9781492052197/ch06.html), [Service Layer chapter](https://www.oreilly.com/library/view/architecture-patterns-with/9781492052197/ch04.html), [Appendix C](https://www.oreilly.com/library/view/architecture-patterns-with/9781492052197/app03.html)
- [Hexagonal architecture](https://en.wikipedia.org/wiki/Hexagonal_architecture_(software)), [AWS hexagonal best practices](https://docs.aws.amazon.com/prescriptive-guidance/latest/hexagonal-architectures/best-practices.html), [Composition root in Python](https://dev.to/elpic/hexagonal-architecture-in-python-wiring-adapters-dependency-injection-and-the-application-layer-61l), [Fakes over mocks](https://dioxide.readthedocs.io/en/latest/TESTING_GUIDE.html)
- [One truth per datapoint](https://www.sqlservercentral.com/articles/Editorial/177961/), [Source of truth vs system of reference (TDWI)](https://tdwi.org/articles/2017/04/20/taming-cloud-data-integration-complexity.aspx), [Staging data (MSSQLTips)](https://www.mssqltips.com/tutorial/sql-server-business-intelligence-staging-data/), [ETL lifecycle (Redgate)](https://www.red-gate.com/simple-talk/?p=2188), [Data integration (Microsoft patterns)](https://msdn.microsoft.com/en-us/library/ff647273(v=pandp.10))
- [Alembic](https://alembic.sqlalchemy.org/), [Alembic cookbook](https://alembic.sqlalchemy.org/en/latest/cookbook.html), [Alembic best practices](https://dev.to/welel/best-practices-for-alembic-and-sqlalchemy-3b34)
- [src layout vs flat layout](https://packaging.python.org/discussions/src-layout-vs-flat-layout/), [Creating and discovering plugins](https://packaging.python.org/guides/creating-and-discovering-plugins/), [Command Line Interface Guidelines](https://clig.dev/)
- [Azure DevOps rate limits](https://learn.microsoft.com/en-us/azure/devops/integrate/concepts/rate-limits), [Azure DevOps authentication guidance](https://learn.microsoft.com/azure/devops/integrate/get-started/authentication/authentication-guidance), [Retirement of global PATs](https://devblogs.microsoft.com/devops/retirement-of-global-personal-access-tokens-in-azure-devops)
- [Maintainability in the AI era (LeadDev)](https://leaddev.com/ai/code-maintainability-plummets-in-the-ai-coding-era), [AI coding duplication (The New Stack)](https://thenewstack.io/ai-coding-duplication-rose/), [Agent-generated code maintenance (arXiv)](https://arxiv.org/pdf/2605.06464), [AI-assisted maintainability (Springer)](https://link.springer.com/article/10.1007/s10664-026-10889-1)
