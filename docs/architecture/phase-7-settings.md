# Phase 7: one settings layout, every line declared once

Status: the architect's plan, 2026-12-15. It carries out the decision in
`settings-layouts.md` ("Decided"), with the research in `research-2026-12-15.md` (sections 2,
4 and 9). It runs after Phase 9, because once the workspace holds no data the settings get
simpler.

## Where it starts

- **Two layouts.** The one-file layout and the split layout, each read, checked and explained.
- **Settings are known in three places that must agree:** `KNOWN` in
  `cmkit/settings/model.py` (15 sections, 93 lines), the parse functions in `parse.py`, and the
  placement tables in `split.py` and `placement.py`. The package is about 2,650 lines.
- **The first fault stops the read.** Release 0.25.19 began listing a file's faults together,
  but not everywhere.
- **One collection per app's file.** Repositories in another collection need another workspace.
- **The `warehouse` section names the CM database's server.** That section now serves the
  records schema (Phase 9) as well as the warehouse.
- **No help in the editor:** nothing tells a team what lines their `cm-repository.toml` may
  hold until they run a command.

## Where it ends

```mermaid
flowchart TB
    table["The settings table<br/>every line declared once:<br/>name, type, default, file, meaning"]
    table --> parser["The parser<br/>every fault in a file at once"]
    table --> placement["Placement<br/>which file a line belongs in"]
    table --> show["cm settings show"]
    table --> page["The manual's settings reference<br/>generated, checked by the gate"]
    table --> schema["JSON Schemas<br/>completion and checks in the editor"]
    parser --> settings["Settings"]
```

## Design

### The table

Each line of every settings file is declared once, in `cmkit/settings/lines.py`:

```python
Line(
    "database.certificate", PATH, default="",
    files=(LOCAL,), project=False,
    doc='The certificate of the authority that signed the server\'s; "none" accepts an '
        "unencrypted connection",
)
```

| Field | Meaning |
| --- | --- |
| name | the section and line, such as `database.certificate`; a table of lines, such as `[repositories.<name>]`, is declared with a placeholder |
| type | `TEXT`, `INT`, `BOOL`, `PATH`, `URL`, `DATE`, `LIST_OF_TEXT`, or a choice of words |
| default | the value when the line is absent, or required |
| files | where it may be written: the app's file, a repository's file, the local file |
| project | whether a `[projects.<project>]` table may set it for one project |
| doc | one sentence a person reads, in the editor and in the manual |
| check | an extra rule where the type isn't enough, such as "under the workspace" for `output.folder` |

Modules other packages add (the `SECTIONS` of `cm.modules`) declare their lines the same way,
so their lines are checked, shown and documented like the kit's own.

### The order of precedence, written down

```mermaid
flowchart LR
    d["Defaults<br/>from the table"] --> a["The app's file"]
    a --> p["The project's table<br/>[projects.&lt;project&gt;]"]
    p --> r["The repository's<br/>cm-repository.toml"]
    r --> l["cm-local.toml<br/>this computer"]
    l --> e["Secrets alone, from the<br/>environment or Credential Manager"]
```

A later layer may set only the lines its file is declared for, so a repository's file can't
change the server, and the local file can't change a team's rules. The environment supplies
secrets, never settings (research section 2, "not adopted").

### One layout

- **The one-file layout goes:** its reading, its placement rules, `layout_warning`, and the
  `format = 1` and `format = 2` split. The app's file starts again at `format = 1`, since no one
  runs the kit yet.
- **`cm record start` writes the split layout:** an app's file, and a `cm-local.toml` with this
  computer's lines. A one-repository setup is a short app's file whose settings repository may
  be the product repository itself.

### The `database` section

The `warehouse` section's server and sign-in lines (`server`, `port`, `authentication`,
`user`, `password_variable`, `certificate`) move to a `database` section, together with the CM
database's name. The `warehouse` section keeps only what's the warehouse's own: its database,
when it's separate, and its schema. The CMDB's `cmdb` section reads the same `database` lines,
so the CM database is named once.

### A collection for each repository

```toml
[database]
server = "sql.example"
cm_database = "CM"

[work_tracking]
collection = "https://ado.example/Main"       # the default
token_variable = "CM_TOKEN"

[repositories.billing]
project = "Payments"
integration_branch = "develop"
collection = "https://ado.example/Partner"    # another collection
token_variable = "CM_PARTNER_TOKEN"
```

- Every server call resolves its collection and token from the repository it's for, through
  one function, `settings.server_of(repository)`.
- The loaders and `cm settings check` work per collection, with one client for each.
- Facts already carry their collection in their key (Phase 9), so two collections' work items
  never meet.

### Every fault at once

The parser checks every line of a file against the table, gathers every fault (an unknown
line, a wrong type, a line in the wrong file, a failed check), and raises one
`BadSettingsFile` that lists them all, each naming its file and its dotted key. Python's
`tomllib` gives no line numbers, so the key path is the address. That matches pydantic's
behavior (research section 9), with no dependency.

### JSON Schemas for the editor

- `tools/settings_schema.py` writes one JSON Schema (Draft 4, as Taplo reads) for each kind of
  file: `settings.schema.json`, `repository.schema.json` and `local.schema.json`, all in
  `docs/manual/reference/schemas/`.
- The gate checks the schemas against the table, as it checks the command reference.
- **Design call:** the files the kit writes begin with a schema line naming the published
  schema at the kit's release tag:
  ```toml
  #:schema https://raw.githubusercontent.com/ovoco-co/config/v<version>/docs/manual/reference/schemas/repository.schema.json
  ```
  Then Even Better TOML in VS Code completes and checks the file as a team edits it. Where the
  network can't reach GitHub, a `taplo.toml` in the settings repository points to a copy.

## The steps

```mermaid
flowchart LR
    t1["7.1 The table, and<br/>generated schemas and page"] --> t2["7.2 The parser<br/>driven by the table"]
    t2 --> t3["7.3 One layout"]
    t3 --> t4["7.4 The database section"]
    t4 --> t5["7.5 A collection<br/>for each repository"]
```

1. **7.1 The table (done).** Every line is declared in `cmkit/settings/lines.py`, 150 of
   them across the three files; `tools/settings_reference.py` writes
   `docs/manual/reference/settings.md` and the three schemas in `docs/manual/reference/schemas/`, and the
   gate checks them. **Design calls:** the parser's `KNOWN` is worked out from the table now,
   so the two can't disagree (a test holds them equal), and the rest of the parser moves onto
   the table in 7.2; whether a project's table may set a line is worked out from the rule the
   code already kept (the app's sections, but the server's lines and the app-alone
   sections), not declared line by line; the schemas give `code.repositories` its table form,
   since the one-file layout's list form goes in 7.3.
2. **7.2 The parser.** Make reading, placement and `cm settings show` work from the table,
   with every fault at once. Remove the old tables `KNOWN`, `REPOSITORY_FILE_LINES`,
   `LIST_HOME` and the like. **Design call: in two parts.**
   - **7.2a (done):** `lines.faults` checks each section, line and type of a file against the
     table, the tables of tables (a repository's, a design database's) included, and the
     parser raises one `BadSettingsFile` naming every fault, a module's sections' faults with
     them. It replaces the `KNOWN` loop, and its messages read as the old ones did.
   - **7.2b (done, after 7.3):** placement from the table. `lines.home_of(name, file)` says
     where a line written in the wrong file belongs, and the app's, a repository's and the
     local file's placement ask it; `REPOSITORY_HOME`, `LIST_HOME`, `LOCAL_HOME` and
     `REPOSITORY_FILE_LINES` went. Comparing the lists with the table found three lines it had
     wrong, now right: `branching.*` and `atc.requirements` belong in a repository's file,
     `warehouse.certificate` in the local file, and `work_tracking.approvers` in no file (a
     repository's approvers are its entry's or its file's). **Design call:** a line written
     in a repository's or the local file that the kit copies into the joined settings
     (`branching.work_item_in_branch`, `atc.requirements`, `warehouse.certificate`) has both
     homes, its file and `joined`, so the parser reads it and the schemas place it right.
3. **7.3 One layout (done).** The one-file layout's reading goes (`settings.load`, `parse`,
   the layout warning, the `single` layout). `cm record start` writes the app's file, with an
   entry for each repository and the first as the settings repository, and a `cm-local.toml`
   with the clones it was given. Every command reads through the app's file and the
   repositories' files. **Design calls:**
   - a new workspace's repositories carry their lines in their entries, which the joined
     reader already reads for a repository with no `cm-repository.toml`, so start works
     before any repository file is pushed;
   - what the app's file alone says (start's check of a started folder, the workspaces a
     local file names) is read by `load_app` and `parse_app`, the same joining with no
     repository file, rather than a second, offline layout;
   - the app's file keeps `format = 2`: renumbering it to 1 would change every file for no
     reader's benefit;
   - a line the kit makes while joining the files (`code.repositories`, `work_tracking.project`
     and the like) is declared with the home `joined`: the parser reads it, and no file's
     schema or reference lists it.
   - Placement from the table (7.2b) follows on its own branch.
4. **7.4 The database section (done).** `[database]` holds the CM database's server, port,
   sign-in, password variable and name (`cm_database`), and `cm-local.toml`'s `[database]` its
   certificate; `[warehouse]` keeps its own database, schema and rebuild login. The settings
   name them `database_*` and `cm_database`, and the warehouse's place is the CM database's.
   **Design calls:** `cm warehouse settings` becomes `cm database settings`, which writes the
   database section from the workspace folder alone (no server needed to write a file); the
   warehouse's database and schema have defaults, so a team that wants others edits them;
   the default password variable is `CM_DATABASE_PASSWORD`.
5. **7.5 A collection for each repository**, through the loaders and the settings check, tested
   with two fake collections. **Design call: in three parts**, the kit working after each:
   - **7.5a (done):** a `[repositories.<name>]` entry may name `collection` and
     `token_variable`; the joined settings take them from the app's entry alone, so a
     repository's file can't change its server; `Settings.server_of(repository)` gives a
     repository's collection and token variable, the app's where its entry names none.
   - **7.5b (the code load, done):** `ado.clients_of` makes one client for each collection
     and token, when a repository first needs it, and names a variable with no token; the
     code load reads each repository with its own and writes its facts through
     `records.code_in(its collection)`. **Design call:** the facts stay keyed by the collection
     they came from, since a pull request's number is its collection's; `records.code` is
     one collection's facts where the workspace has one, and `CollectionsCode`, which reads
     each collection's in turn and refuses writes, where it has more, so no report changes.
   - **7.5b (the tag and file loads, done):** the tag load reads each repository with its own
     server's client; the file load, which loads one repository, reads it with that
     repository's server and token and keeps its files with its commits, under its
     collection. **Design call:** tags stay under the workspace's collection, through
     `records.tags`: a tag is keyed by its repository too, and a workspace's repository names
     are its own, so two collections' tags can't meet, and the moved-tag check keeps seeing
     every repository's tags together. Code facts needed their collection because pull
     request numbers repeat across collections; tags don't.
   - **7.5c (done):** the work item load reads its project from that project's server
     (`Settings.server_of_project`, its repositories' collection) and keeps the items under
     that collection (`records.work_items_in`); `records.work_items` reads every collection's
     where there are several (`CollectionsWorkItems`), as the code facts do. `cm settings
     check` and the settings reader itself read each repository from its own server
     (`settings.entry_server` over the app's file), a project's repository list from its
     first repository's, and the groups from the settings repository's.

With 7.5, Phase 7 is done.

## How each step is checked

| Check | What it proves |
| --- | --- |
| A test that every line the code reads is declared, and every declared line is read | The table and the code can't drift |
| Each line's type, file and check, tested from the table | Each rule holds, line by line |
| A file with several faults gives every one | Faults are gathered, not stopped at the first |
| The schemas validate the files the kit writes, and refuse a wrong one | The schemas match the parser |
| The gate compares the generated page and schemas with the table | The reference can't fall behind |
| The loaders with two fake collections | Each call goes to its repository's collection |
