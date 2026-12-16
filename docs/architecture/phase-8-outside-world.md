# Phase 8: talking to Azure DevOps as Microsoft advises

Status: the architect's plan, 2026-12-15. It carries out `best-practices.md`, gaps 2 and 4,
with the research in `research-2026-12-15.md` (sections 7 and 10). The third gap there, SQLite's
settings, is superseded by ADR 0001.

## Where it starts

- **One request path, no retries.** `cmkit/ado.py` is the kit's Azure DevOps client: one
  `Client` with 92 methods, 89 of which go through `_call` and `_paged`, and from there through
  one `_send`. It maps 401 and 403 to `CredentialRefused`, and other errors to `ServerError` or
  `Unreachable`.
  - It reads no `Retry-After`.
  - It doesn't back off on 429 or 503.
- **Paging by position.** `_paged` pages with `$top` and `$skip`. That's fine for the Git
  APIs, but not for the work-item revisions the kit reads item by item. Microsoft names that
  pattern as the main cause of rate limits.
- **Personal access tokens, or Bearer.** Authentication is a personal access token as Basic,
  or a Bearer token when told, which is how a pipeline passes `System.AccessToken`.

## Design

### One request path that waits and backs off

```mermaid
flowchart TB
    send["_send(request)"] --> answer{"Answer"}
    answer -- "200, no Retry-After" --> done["Return the body"]
    answer -- "Retry-After on any status" --> wait["Wait the time it gives<br/>(seconds or an HTTP date)"]
    answer -- "429 or 503 without it" --> back["Back off: 2, 4, 8, ... s<br/>with jitter"]
    answer -- "401 or 403" --> cred["CredentialRefused"]
    answer -- "other 4xx" --> bad["ServerError, at once"]
    wait --> again{"Attempts or<br/>time left?"}
    back --> again
    again -- "yes" --> send
    again -- "no" --> gave["ServerError naming the waits"]
```

- **`Retry-After` is honored on any status**, including 200: Microsoft says a throttled
  response can still return 200, and forum answers report 429. Both are handled.
- **The ceiling is 6 attempts and 5 minutes for one request.** When it's reached, the error
  names how long the kit waited and why.
- **A load reports its waits**, so a person sees "throttled for 2 min" rather than a slow run.
- **The clock and the sleep are passed in**, so the tests run without waiting.

### Paging the way each API pages

- **The Git APIs** keep `$top` and `$skip`.
- **APIs that give a continuation token** (`x-ms-continuationtoken` in the header, or
  `continuationToken` in the body) page by it.
- **The work-item loader moves to the reporting revisions API**, which returns every revision
  of every work item in a project in pages, with a continuation token and a watermark to
  resume from. That replaces reading each work item's revisions one by one. The watermark goes
  in `load_run` (Phase 9, step 4), so the next load reads only what changed.

### Microsoft Entra ID tokens

A collection's settings name how the kit signs in:

```toml
[work_tracking]
collection = "https://dev.azure.com/example"
auth = "entra"        # or "pat", the default, with token_variable
```

- **`pat`**: a personal access token from `token_variable`, as now. It's the only choice for
  Azure DevOps Server, which isn't affected by the retirement of global tokens.
- **`entra`**: a Microsoft Entra ID access token for Azure DevOps, sent as Bearer.
  - **Design call:** the kit gets it from the **Azure CLI**:
    `az account get-access-token --resource 499b84ac-1321-427f-aa17-267ca6975798`, the
    Azure DevOps resource. People sign in with `az login`. Scheduled runs and pipelines sign
    in as a service principal or managed identity with `az login --service-principal` or
    `--identity`, or run in the pipeline's Azure CLI task.
  - That covers people, service principals and managed identities with no new Python
    dependency, such as `azure-identity`, which keeps the kit installable from its own wheels
    on closed networks.
- **`pipeline`**: `System.AccessToken`, as Bearer, inside an Azure Pipelines run.

The manual (Phase 6) recommends Entra ID on Azure DevOps Services, and scoped, short-lived
personal access tokens on Azure DevOps Server, as Microsoft's 2026 guidance does.

## The steps

1. **8.1 The request path (done):** `Client._send` waits out a `Retry-After` (seconds or an
   HTTP date) on a 429 or 503 and tries again, holds the next request where a 200 carries
   one, backs off 2, 4, 8 ... s with jitter where a 429 or 503 has none, gives up after 6
   tries or 300 s naming the waits, and refuses a 401, 403 or other 4xx at once. **Design
   calls:** the tests stub `urlopen` with answers in turn and pass the clock, the sleep and
   the jitter in, which proves every rule with no server and no waiting (an `http.server`
   would test the standard library's sockets, not the rules); the waits are told once per
   command, by `cm`, from `cmkit/waits.py`, so every command that reaches the server reports
   them, not the loads alone, and the command line needn't reach the server to read them.
2. **8.2 Continuation tokens (done)** where the API gives them: `Client._continued` follows
   the `x-ms-continuationtoken` header or the body's `continuationToken` to the last page, for
   the policy configurations, a tag's builds, the projects and the pipelines, which read only
   their first page before. **Design call:** a call that asks for a few on purpose (a branch's
   last 10 builds, the newest finished build) keeps its `$top`; the Git lists keep `$top` and
   `$skip`, which is how they page.
3. **8.3 The reporting revisions API** for the work-item loader, with its watermark in
   `load_run`. **Design call: deferred until it can be checked against the team's server.**
   The load already reads only the items whose revision moved since the last load, and
   since 8.1 it waits when the server asks; what the reporting API would add is fewer calls
   on a first load. Against that, it returns no relations, so the Duplicate Of link each
   revision carries would need the work item links reporting API merged in too, and the
   shapes of its identity references and link records have to match the team's Azure DevOps
   Server version, which no test here can confirm. It moves when a capture of the server's
   real answers can be the test's fixture.
   **The capture (done):** `tools/capture_reporting.py <collection> <project> capture.json`
   asks for the first page of `reporting/workitemrevisions` (the loader's fields, identity
   references, deleted items) and of `reporting/workitemlinks`, and writes them with every
   person as `Person n`, the server's address, the project and every GUID replaced, and each
   field's text reduced to its length or depth; ids, revisions, states, types, reasons and
   dates are kept, since the loader reads them. A list the server refuses is recorded as
   refused, which says the server is too old for it. **Design call:** a script in `tools/`,
   not a `cm` command, since it's run once to hand a fixture over, not by a workspace; it
   signs in as the kit does and sends nothing but to the server.
4. **8.4 Entra ID tokens (done)** through the Azure CLI, and `auth = "pipeline"`:
   `work_tracking.auth` is `pat` (the default), `entra` or `pipeline`; `cmkit/signin.py` gives
   the token, whether it's Bearer, git's header, and what to do where there's none, and every
   place the kit signs in asks it. An Entra ID token is asked of `az` once for the run.
   **Design call:** the tests pass a fake `az` as a function rather than a program on the
   path, which proves the call and the caching with no shell; one way of signing in covers
   the workspace, since a program's collections sign in alike.

## How each step is checked

| Check | What it proves |
| --- | --- |
| The fake server answers 429, then 200 | The kit backs off, and then succeeds |
| The fake server answers 200 with `Retry-After: 3` | The kit waits 3 seconds, measured on the passed-in clock |
| The fake server answers 503 every time | The kit gives up at the ceiling, naming its waits |
| The fake server pages with a continuation token | Every page is read once, in order |
| A fake `az` prints a token; another fails | `entra` sends the token, and a failed sign-in names `az login` |
