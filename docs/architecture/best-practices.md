# Best practices for a kit like this one, and where cm-kit stands

Status: architect's review, 2026-12-15. This compares current guidance for Python command-line
tools that read settings files, call a web API, and keep a local store, against the code.
Several sources are community guides rather than standards, so each verdict below says which
kind of source supports it. The sources are at the end.

## Already in line
| Practice | Source | cm-kit |
| --- | --- | --- |
| Primary output on stdout; errors and messages on stderr; a `--json` for machines | clig.dev | `cli.py` prints results to stdout and refusals to stderr; `--json` on every command |
| Exit codes say what happened, not just 0 and 1 | clig.dev | 0 done, 1 findings (a gate that stops), 2 refused or failed |
| Plugins found through entry points and `importlib.metadata` | Python Packaging User Guide | the `cm.modules` and `cm.loaders` groups |
| Secrets never in committed files: the file names a variable, and the value comes from the environment or the OS keychain | common to every layered-config guide | `token_variable`, `password_variable`, Credential Manager |
| Machine-only values apart from shared ones | same | `cm-local.toml` |
| A version on the settings format, so it can change safely | same | `format = 1` / `2` |
| SQLite backed up with its backup API, not by copying the file | SQLite guides | `kitcore.backup` uses `Connection.backup` |
| A uv workspace: one root, members under `packages/*`, each with its own metadata | uv guides | Phase 4 |

## Decided today, and in line
- **One documented order of precedence, one shape for each setting**, declared once, with
  every fault in a file reported together. Pydantic collects all of a model's errors into one
  exception, and that's the behavior to match. The settings table in Phase 7 gives it without
  a dependency.
- **A JSON Schema for the settings files.** Taplo, which drives Even Better TOML in VS Code,
  completes and checks a TOML file against a JSON Schema named by a `#:schema` line at its top,
  or by a `taplo.toml` association. Taplo reads Draft 4 at most, so the generated schema keeps
  to Draft 4.

## Gaps, and what to do about each

### 1. The packages use the flat layout; the src layout is the recommendation (Phase 4b)
Community guides, and uv's default since 0.12, put a package's code under `src/`. Then tests
run against the installed package, not the copy in the working folder. A missing package-data
file, such as the CMDB's UAF model or `assistant-rules.md`, then fails the tests instead of
the user. **Do:** move each package to `packages/<name>/src/<package>/`, now, while nothing
outside the repository depends on the paths.

### 2. The Azure DevOps client neither backs off nor honors Retry-After (Phase 8)
Microsoft's rate-limit page says to wait the time a `Retry-After` header gives before the next
request, and community answers report HTTP 429 once the limit is passed. `cmkit/ado.py`
retries nothing. A loader that reads every revision of every work item is exactly the
"queries and individual get calls" load Microsoft says triggers the limits. **Do:** one
request path in `ado.py` that honors `Retry-After` and backs off on 429 and 503, with a
ceiling, and tests against a fake server. Then review the loaders against Microsoft's advice
to use the reporting revisions API in place of item-by-item gets.

### 3. The record store sets none of SQLite's recommended connection settings (Phase 8)
Every SQLite guide puts the settings in one connection factory: WAL journaling, so readers
don't block the writer, plus `synchronous=NORMAL` with WAL, and a busy timeout. The store's
`connect` sets a 30-second timeout, which is the busy timeout, but not WAL. Foreign keys
don't matter here, since the record types declare none. **Do:** set WAL in `store.connect` and
in `create`, keeping the store's own workspace lock, and test that a reader during a write
neither blocks nor fails.

### 4. Azure DevOps Services is moving away from personal access tokens (Phase 8)
Microsoft's authentication guidance says to use personal access tokens sparingly, and only
where Microsoft Entra ID isn't available. Global PATs are retiring in Azure DevOps Services.
**Azure DevOps Server**, which the kit's on-premises collections run, is unaffected. The
client already sends a Bearer token when told to, which is how pipelines pass
`System.AccessToken`. **Do:** let a collection's settings ask for an Entra ID token: from the
Azure CLI for people, and from a service principal or managed identity for scheduled runs.
Keep PATs for Server, and document scoped, short-lived PATs where they remain.

## Not adopted, and why
- **Pydantic or pydantic-settings for settings.** They're the most common choice, but kit-core
  has no dependencies, and the settings table needs very little of what they do. A small
  validator built on the standard library, driven by the table, reports every fault at once
  and keeps the kit installable from its own wheels on closed networks.
- **Environment variables over every setting**, as several config libraries offer. The kit's
  settings are a program's shared, audited configuration, which `cm settings check` compares
  across repositories. Letting the environment override them would hide differences that
  check is there to find. Environment variables stay for secrets and for `CM_WORKSPACE`.

## Sources
- [src layout vs flat layout (Python Packaging User Guide)](https://packaging.python.org/discussions/src-layout-vs-flat-layout/)
- [src layout vs flat layout (pydevtools)](https://pydevtools.com/handbook/explanation/src-layout-vs-flat-layout/)
- [Python project layout (Real Python)](https://realpython.com/ref/best-practices/project-layout/)
- [Creating and discovering plugins (Python Packaging User Guide)](https://packaging.python.org/guides/creating-and-discovering-plugins/)
- [Entry points specification](https://packaging.python.org/specifications/entry-points/)
- [Command Line Interface Guidelines](https://clig.dev/)
- [Config files and precedence (Cyclopts)](https://cyclopts.readthedocs.io/en/latest/config_file.html)
- [Comparing BatConf to other tools](https://batconf.readthedocs.io/en/latest/comparison.html)
- [lib-layered-config](https://pypi.org/project/lib-layered-config/)
- [How to set up a Python monorepo with uv workspaces (pydevtools)](https://pydevtools.com/handbook/how-to/how-to-set-up-a-python-monorepo-with-uv-workspaces/)
- [Schema validation for TOML](https://json-schema-everywhere.github.io/toml)
- [Taplo configuration schema (SchemaStore)](https://www.schemastore.org/taplo.json)
- [JSON Schema for netlify.toml](https://www.netlify.com/changelog/2026-11-04-json-schema-for-netlify-toml/)
- [Pydantic dataclasses](https://docs.pydantic.dev/dev/concepts/dataclasses)
- [Pydantic validators don't raise errors immediately](https://dev.to/wangonya/pydantic-validators-dont-raise-validation-errors-immediately-3p09)
- [Azure DevOps rate and usage limits (Microsoft Learn)](https://learn.microsoft.com/en-us/azure/devops/integrate/concepts/rate-limits)
- [Azure DevOps integration best practices (Microsoft Learn)](https://learn.microsoft.com/da-dk/azure/devops/integrate/concepts/integration-bestpractices?view=azure-devops)
- [Azure DevOps authentication guidance (Microsoft Learn)](https://learn.microsoft.com/azure/devops/integrate/get-started/authentication/authentication-guidance)
- [Service principals and managed identities (Microsoft Learn)](https://learn.microsoft.com/azure/devops/integrate/get-started/authentication/service-principal-managed-identity)
- [Retirement of global personal access tokens (Azure DevOps blog)](https://devblogs.microsoft.com/devops/retirement-of-global-personal-access-tokens-in-azure-devops)
- [Reduce PAT usage, 2026 refresh (Azure DevOps blog)](https://devblogs.microsoft.com/devops/reduce-pat-usage-in-azure-devops-2026-refresh/)
- [APSW best practice](https://sources.debian.org/data/main/p/python-apsw/3.46.0.1-1/doc/bestpractice.html)
- [Litestream tips and caveats](https://litestream.io/tips/)
