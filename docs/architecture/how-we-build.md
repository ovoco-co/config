# How this kit is built

Status: the engineering rules for ovoco-config from 2026-12-15, drawn from the research in
`research-2026-12-15.md` (the full record) and `best-practices.md`, and from the sources below. Every change is held to them. Where the code doesn't
meet a rule yet, the restructure plan says when it will.

The kit was written almost entirely by AI, and it drifted: the same idea written several ways,
compatibility code for users who never existed, a 2,300-line settings module, and a local
database that became a second system of record. Industry data from 2023 to 2026 shows the same
pattern across AI-written code, with far more duplication and far less refactoring. These
rules are the counterweight. They make drift visible and the right structure the easy one.

## 1. Structure

- **One repository, four packages, the src layout.** `packages/<name>/src/<package>/`, each with
  its own `pyproject.toml`. Tests run against the installed packages, never against the
  working folder.
- **Layers point one way.** Inside `cmkit`, `layers.py` gives every unit a layer, and the gate
  refuses an import that points up. New code takes a layer before it takes a file.
- **One module, one shape.** `cli.py` holds the verbs and their arguments, and stays light
  because `--help` imports it. `handlers.py` holds one function per verb. `run.py` holds the
  orchestration where needed. The logic lives in plain modules, with no argparse and no
  printing.

## 2. Architecture: the domain in the middle, the world at the edges

These are the patterns of *Architecture Patterns with Python* (Percival and Gregory), applied
to this kit:

```mermaid
flowchart LR
    cli["cli.main<br/>composition root"] --> handlers["handlers<br/>one per verb"]
    handlers --> domain["Domain logic<br/>plain Python"]
    domain --> ports{{"Ports<br/>typing.Protocol"}}
    ports -.-> sql["SQL Server adapter<br/>repositories, unit of work"]
    ports -.-> ado["Azure DevOps adapter"]
    ports -.-> files["Settings files adapter"]
    ports -.-> fakes["In-memory fakes<br/>unit tests"]
    cli -- "builds and wires" --> sql
    cli -- "builds and wires" --> ado
```

- **Domain logic is plain Python.** What makes a commit flagged, or a release shippable,
  depends on no database, no server and no file. It's tested with plain values.
- **Ports are `typing.Protocol`s.** A module that needs records names what it needs, such as
  `Commits.on_branch(...)` or `Acceptances.add(...)`, as a protocol. It never names SQL Server,
  a file or Azure DevOps.
- **Adapters implement ports at the edge.** These are the SQL Server repositories, the Azure
  DevOps client, and the settings files. Each has integration tests against the real thing:
  SQL Server 2022 in CI, and a fake Azure DevOps server.
- **A unit of work wraps each write.** One command's writes commit together or not at all. The
  unit of work owns the transaction, not the code that calls it.
- **One composition root.** `cli.main` builds the adapters from the settings and hands them to
  the handlers. Nothing else constructs a connection.
- **Fakes, not mocks.** Unit tests use in-memory fakes of the ports, which behave like the real
  thing. Mocks that assert on calls break whenever the code is refactored, so they're not used
  for ports.

## 3. Data

- **One system of record: SQL Server** (ADR 0001). Each fact has one authoritative home.
  Staging, where a load needs it, happens inside the same database and transaction.
- **The schema lives in the repository** as numbered migrations: forward and reversible, each
  in a transaction, recorded in the database, and reviewed like code. Constraints are named,
  because SQL Server's generated names can't be referred to by later migrations.
- **Every statement is parameterized**, and every identifier quoted. The December review found
  no injection, and that stays true.

## 4. Outside systems

- **Azure DevOps:** one request path that honors `Retry-After`, backs off on 429 and 503, and
  pages with continuation tokens where the API gives them. Prefer Microsoft Entra ID tokens
  where Azure DevOps Services runs. Use personal access tokens for Azure DevOps Server, scoped
  and short-lived.
- **Secrets:** never in a file. A setting names the variable, and the value comes from the
  environment or the OS keychain.

## 5. Settings

- **One layout, every line declared once** (Phase 7). The declaration produces the parser, the
  placement rules, `cm settings show`, the reference page and a JSON Schema.
- **Every fault in a file is reported together**, each naming its file and line.

## 6. The command line

Per clig.dev:
- Results go to stdout; messages and errors to stderr.
- `--json` on every command.
- Exit codes: 0 done, 1 findings, 2 refused.
- Errors say what to do next.

## 7. Documentation the team can follow

- **Diagrams teach.** Use few boxes, with arrows labeled in plain words, and one idea to a
  diagram. Explain each in a sentence.
- **Every command is given twice**, for Linux (bash) and for Windows (PowerShell). The two
  differ in line continuation (`\` against a backtick), in environment variables (`$VAR`
  against `$env:VAR`), and in paths.
- **Steps are numbered, and each ends with a check** that says how to know it worked.

## 8. Quality gates against drift

The gate (`check.py`) and CI run all of these, on Windows and Linux:

- `ruff` for format and lint, `mypy --strict`, and the layer check.
- Unit tests with no outside system, plus integration tests against SQL Server.
- The generated references, for commands and settings, checked against the code.
- One release number across the packages.

These rules apply to the review of every change, by a person or an AI:
- **Delete before adding.** A change that duplicates an existing function is rejected for
  reuse, not merged with a second copy.
- **No compatibility code without a user.** Nothing is kept "for an earlier release" while
  no one runs one.
- **Decisions are written down.** Anything that shapes the kit gets an ADR in
  `docs/architecture/`, so the next change can't quietly undo it.
- **Small files.** A module past about 500 lines is a sign that it holds two ideas.

## Sources

- [Architecture Patterns with Python (O'Reilly)](https://www.oreilly.com/library/view/architecture-patterns-with/9781492052197/), [Unit of Work chapter](https://www.oreilly.com/library/view/architecture-patterns-with/9781492052197/ch06.html), [Service Layer chapter](https://www.oreilly.com/library/view/architecture-patterns-with/9781492052197/ch04.html), [Appendix C](https://www.oreilly.com/library/view/architecture-patterns-with/9781492052197/app03.html)
- [Hexagonal architecture (Wikipedia)](https://en.wikipedia.org/wiki/Hexagonal_architecture_(software)), [AWS best practices](https://docs.aws.amazon.com/prescriptive-guidance/latest/hexagonal-architectures/best-practices.html), [wiring adapters and the composition root](https://dev.to/elpic/hexagonal-architecture-in-python-wiring-adapters-dependency-injection-and-the-application-layer-61l), [fakes over mocks](https://dioxide.readthedocs.io/en/latest/TESTING_GUIDE.html)
- [One truth per datapoint (SQLServerCentral)](https://www.sqlservercentral.com/articles/Editorial/177961/), [sources of truth and systems of reference (TDWI)](https://tdwi.org/articles/2017/04/20/taming-cloud-data-integration-complexity.aspx), [staging data (MSSQLTips)](https://www.mssqltips.com/tutorial/sql-server-business-intelligence-staging-data/), [ETL lifecycle (Redgate)](https://www.red-gate.com/simple-talk/?p=2188), [data integration (Microsoft patterns)](https://msdn.microsoft.com/en-us/library/ff647273(v=pandp.10))
- [Alembic](https://alembic.sqlalchemy.org/), [Alembic cookbook](https://alembic.sqlalchemy.org/en/latest/cookbook.html), [Alembic best practices](https://dev.to/welel/best-practices-for-alembic-and-sqlalchemy-3b34)
- [Code maintainability in the AI coding era (LeadDev)](https://leaddev.com/ai/code-maintainability-plummets-in-the-ai-coding-era), [AI coding duplication (The New Stack)](https://thenewstack.io/ai-coding-duplication-rose/), [maintenance of agent-generated code (arXiv)](https://arxiv.org/pdf/2605.06464), [maintainability of AI-assisted code (Springer)](https://link.springer.com/article/10.1007/s10664-026-10889-1)
- The sources in `best-practices.md`
