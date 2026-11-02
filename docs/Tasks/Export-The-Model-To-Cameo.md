# Export The Model To Cameo

Write the kit's own model as files a modeling tool such as Cameo imports. The configuration management lead does this for the modeler, after the kit gains a module or a record type. The files name the capabilities, the modules that serve them, and the record types each module owns. [Kit Overview](../Overviews/Kit-Overview.md) describes the modules.

## Prerequisites

- The workspace folder with its settings file, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. This command needs no token and no store.

## Steps

### Write The Files

Write the files.

PowerShell:

```powershell
cm record model
```

Bash:

```bash
cm record model
```

The kit prints the paths of the files it wrote under `output/cameo` in the workspace folder. They are `elements.csv`, `relations.csv`, and `model.xmi`.

### Give The Files To The Modeler

Give the files to the modeler. `model.xmi` is the whole model as one UML file in the XMI format, which the modeler opens with the modeling tool's UML XMI import. The CSV files have the same elements and relations as tables, for a tool's CSV import, where the modeler maps the columns in the tool.

## Check

`elements.csv` has the columns `Kind`, `Name`, and `View`. A row is a capability, a module, or a record type. For a module, the `View` column names the framework view the module creates. For a record type it reads `Rs-If Resources Information Model`, and for a capability it is empty.

`relations.csv` has the columns `From`, `Relation`, and `To`. A row says which capability a module serves, or which record type a module owns.

`model.xmi` has a package named `Capabilities` and one named `Modules`. A capability is a class, and a module is a component with a note that names the framework view it creates. The package `Record Types` has a class for each record type, with its fields as attributes and a note on each. The package `Relations` has a dependency named `serves` or `owns` from a module to the capability or the record type. The file is plain UML, with no profile and no stereotype, so the modeler applies the framework's stereotypes in the tool. The identifiers in the file stay the same from run to run.

Run the command again after an upgrade of the kit. It writes the files again from the kit's own definitions, in place of the earlier ones.

## Untested

The import of these files into a modeling tool has not been run. The kit's own tests check that `model.xmi` is well formed and that each reference in it leads to an element in the file. The run that proves it is the modeler opening `model.xmi` with the tool's UML XMI import and finding the four packages.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `No settings file` | The terminal is in another folder than the workspace folder | Go to the workspace folder |
