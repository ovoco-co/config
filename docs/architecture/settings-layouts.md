# The settings layouts: what the split layout is, and where it should go

Status: architect's read and decision, 2026-12-15. It's taken from the code in
`cmkit/settings/`, not from the old manual. Its decision is Phase 7 of `restructure-plan.md`.

## In one paragraph

The kit reads its settings in one of two shapes. The **one-file layout** puts everything in
one `settings.toml` in the workspace. The **split layout** puts the same settings into three
kinds of file, each kept by the people who own it: the CM lead's app file, a file in each
product repository, and a file on each person's computer. Before any command runs, the kit
merges the three back into the one-file shape. So most of the kit never knows which layout it
was given. The split layout exists so that several teams can each own their repository's CM
rules without editing a shared file.

## The two layouts

### One-file layout
```
workspace/
  settings.toml     everything: the server, the project, every repository and its rules
  cm-local.toml     optional: this computer's paths
```
`settings.toml` says `format = 1` and has no `[repositories]` section. Repositories are listed
under `[code.repositories.<name>]`. This is the file `cm record start` writes.

### Split layout
```
settings repository (on the server; its clone is the workspace)
  settings.toml          the app's file: format = 2, and a [repositories] section
each product repository (on the server)
  cm-repository.toml     that repository's own lines
each person's computer
  cm-local.toml          this computer's lines
```

| File | Owner | Holds |
| --- | --- | --- |
| `settings.toml` (the app's file) | CM lead | The server (`work_tracking.collection`, `token_variable`). The settings repository and its branch (`[settings]`). The list of repositories, each with its `project` and `integration_branch` (`[repositories.<name>]`). Per-project rules (`[projects.<project>]`). The rules every repository shares: work tracking states, release types, intake and so on. The warehouse and output. |
| `cm-repository.toml` | The team that owns the repository | Its build, release branch, approvers, area and parent branch (`[repository]`). Its release and protected branches (`[branching]`). Its ATC runs and requirements (`[atc]`). Its SVD lines (`[svd]`). Its branch policies (`[branch_policies]`). |
| `cm-local.toml` | Each person | Clone folders (`[clones]`). The warehouse certificate. The wheel folder (`[kit]`). Other workspaces (`[workspaces]`). The CMDB's database section (`[cmdb]`). |

The kit tells the two layouts apart by one fact: an app's file has a `[repositories]`
section, and it must say `format = 2`.

```mermaid
flowchart TB
    subgraph server["On the server"]
        app["settings.toml<br/>the app's file<br/>settings repository"]
        r1["cm-repository.toml<br/>repository A, on its integration branch"]
        r2["cm-repository.toml<br/>repository B, on its integration branch"]
    end
    local["cm-local.toml<br/>this computer"]
    app --> joined["joined()<br/>one Settings"]
    r1 --> joined
    r2 --> joined
    local --> joined
    joined --> commands["Every command"]
    clone["A clone's origin branch"] -. "when the server is out of reach" .-> joined
```

## How the split layout is read

1. Read the app's file, and refuse any line that belongs in another file. Each such line is
   named with the file it belongs in (`placement.py`, `_app_layout`).
2. Read `cm-local.toml`, with the same check.
3. For each repository in `[repositories]`, read its `cm-repository.toml` from the server, on
   **that repository's own integration branch**. If the server is out of reach, read it from
   the clone `cm-local.toml` names, as `origin/<branch>` stood at the clone's last fetch, and
   print a note saying so.
4. If a repository has no `cm-repository.toml`, its lines may be written inline in its
   `[repositories.<name>]` entry, unless `settings.refuse_full_copy` is true.
5. Merge everything into the one-file shape (`joined()`): the app's lines, then the project
   table of the chosen repository's project, then each repository's own lines, then the local
   lines. From here on, the kit sees ordinary `Settings`.

Pipelines read the settings repository at its settings branch: `settings.branch`, else the
settings repository's integration branch, else `main`.

### The audit
`cm settings check` reads every repository's file from the server and reports:
- lines in the wrong file;
- repositories that aren't listed;
- fewer ATC gates than `atc.minimum_gates`;
- empty or ambiguous reviewer groups;
- a changed pipeline;
- a pipeline reading another settings ref.

A finding the CM lead has agreed to can be listed under `settings.known_differences`, with a
reason, an approval and an end date.

## What it costs

- **Code.** `split.py` and `placement.py` are about 700 lines. Code elsewhere also branches on
  the layout: placement rules, the merge, the audit, and the clone fallback. About half of the
  December review's settings findings were in this code.
- **Two ways to do one thing.** Every settings feature has to work, and be explained, in both
  layouts. Someone reading the kit has to learn both.
- **The network.** Every command needs the server, or fresh clones, just to read its
  settings, because the repositories' files live on the server.

## Where it falls short: more than one collection

The app's file names **one** collection, and `work_tracking.collection` is a line only the
app's file may set (`SERVER_LINES`). Each repository's file is read through that one
collection. So repositories in another collection need a second workspace with its own app's
file and token, and the warehouse brings the workspaces together. That's why facts, and now
`dim_iteration` and `dim_area_path`, carry `network` and `workspace` columns.

For a program whose teams work across collections, this means:
- the shared rules are copied into every app's file, and drift apart;
- the work is split across several workspaces, joined only in the warehouse;
- `cm settings check` audits one collection at a time.

## Proposal (Phase 7)

The program has several teams and several repositories, some in one collection and some in
others. So:

1. **Keep the split layout, and remove the one-file layout.** The split layout is what lets
   each team own its rules, and there should be one way to configure the kit. A one-repository
   setup is just a short app's file. `cm record start` will write an app's file.
2. **Let each repository name its collection.** It defaults to the app's, with a token
   variable per collection:
   ```toml
   [work_tracking]
   collection = "https://ado.example/Main"       # the default
   token_variable = "CM_TOKEN"

   [repositories.billing]
   project = "Payments"
   integration_branch = "develop"
   collection = "https://ado.example/Partner"    # lives in another collection
   token_variable = "CM_PARTNER_TOKEN"
   ```
   Then one settings repository and one workspace cover the whole program, with the shared
   rules written once. The loaders, the settings check and every per-repository server call
   resolve the collection from the repository, not once per workspace.
3. **Keep `cm-local.toml`** as the place for machine-only lines, in either case.

### Decided (2026-12-15)
The owner left these calls to the architect. Each choice holds whatever the answers about the
collections turn out to be:
- **One layout, the split layout.** `cm record start` writes an app's file and a
  `cm-local.toml`. A one-repository setup is a short app's file whose settings repository may
  be the product repository itself.
- **A collection per repository, optional.** `collection` and `token_variable` on a
  `[repositories.<name>]` entry default to the app's. A program spread over collections can use
  one workspace. Collections that must stay apart, such as on different networks, can still
  each have a workspace of their own, joined in the warehouse as today.
- **One declarative table of settings.** Each line is declared once: its name, type, default,
  home file and meaning. Parsing, the placement rules, `cm settings show`, the manual's
  settings reference (generated and checked like the command reference), and a JSON Schema
  that editors use to complete and check the files are all made from that table. It uses the
  standard library alone, so kit-core keeps no dependencies.
