# Excerpt

Excerpt works out which components of the product a change touched. The configuration management lead runs it after a change's pull requests complete, and the systems engineering lead uses the result to extract that part of the architecture model as an excerpt. A component is a named part of the product, as the architecture model names it.

## Behavior

Record's files load reads the files each commit on the integration branch changed. It reads a commit once.

### Map Command

The database designer keeps the file to component map, a sheet whose rows give a path pattern and a component. A file belongs to the component of the first row whose pattern fits the file's path. The map command loads the sheet and makes the store equal to it.

### Interfaces Command

The designer also keeps a sheet of interfaces, with the component on each side. The interfaces command loads it and makes the store equal to it.

### Components Command

The components command takes a change. It gathers the files changed by the commits of the change's completed pull requests and finds the component of each. It lists the components, then the interfaces that have a listed component on either side. A component marked as not affected brings no interface with it. A file that fits no pattern is named under the list, and the command exits 1, so the map gets fixed. The kit has no value that means no component. So a file outside the product, such as a pipeline definition, gets a row too, with a component name the team chooses.

The command also writes the component and interface names to a CSV file. That file has no filenames in it, so it can go to the other network. The kit records that the list was produced.

### Mark Command

The team lead can say that a change did not affect a component, with a reason, and the configuration management lead marks it with the mark command and the team lead's name. A marked component stays on the screen with its reason and is left out of the written file.

### Check Command

The check command takes a release's tag. It lists the changes the release installs and says whether each has its component list.

## Commands

| Command | Result |
| --- | --- |
| `cm record load files` | Loads the files each commit on the integration branch changed |
| `cm excerpt map <map-file>` | Loads the file to component map |
| `cm excerpt interfaces <interfaces-file>` | Loads the interfaces |
| `cm excerpt components <change-id>` | Lists the components and interfaces a change touched, and writes their names to a file |
| `cm excerpt mark <change-id> <component>` | Marks a component as not affected by a change |
| `cm excerpt check <tag>` | Says whether each change a release installs has its component list |

The steps are on [Produce A Model Excerpt](../Tasks/Produce-A-Model-Excerpt.md) and [Fix The File To Component Map](../Tasks/Fix-The-File-To-Component-Map.md). [Excerpt Files](../Reference/Excerpt-Files.md) shows the layout of the sheets.

## Records

Excerpt owns the component map, interface, excerpt mark, and excerpt records, and the report files under `output/reports` whose names start with `excerpt-`. Record owns the commit file and commit scan records, since its loader writes them. [Records](../Reference/Records.md) lists the fields. [Exchanges](../Reference/Exchanges.md) says who takes the component list.
