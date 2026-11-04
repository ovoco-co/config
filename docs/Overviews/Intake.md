# Intake

Intake brings a change request into the work. The requirements developer runs it after an export from the customer's tracker. [Change](Change.md) explains what a change request becomes on the server.

## Behavior

The export is a folder with one document for a change request, in the layout the kit reads. How you get that layout out of another tracker is your own step. [Export Format](../Reference/Export-Format.md) shows the layout Intake reads.

### Convert Command

The convert command reads the documents and writes a change request record in the store for a change request. It writes no file. It lists a document it left out, with the reason. It also lists a change request whose requirement reference is empty, so you can have it corrected in the tracker and exported again.

### Create Command

The create command makes a Feature on the server for a change request, with the fields the settings file maps from the export. It makes the feature branch off the integration branch and names the branch by the Feature's id. It links the branch to the Feature. Where a Feature with the change request's number is on the server already, the command records that Feature and creates no second one.

### List Command

The product owner then approves the change by moving the Feature to the approved state on the server. Record's work item load brings that approval into the store. The list command shows the change requests with their Features, and it shows the approver and the time once the approval is loaded.

ATC writes the requirement file of a change request from the same export, since ATC traces those files. With the `atc.requirements` line in the settings file, the list command says whether ATC's file is there for a change request. The requirement file ATC keeps for a change request has the safety and security lines, which say whether the requirement bears on safety and on security. [ATC](ATC.md) says how the kit and ATC divide the work.

## Commands

| Command | Result |
| --- | --- |
| `cm intake convert <export-folder>` | Records the change requests of an export in the store |
| `cm intake create` | Makes the Features and the feature branches on the server |
| `cm intake list` | Lists the change requests with their Feature and approval |

The steps are on [Convert A Change Request Export](../Tasks/Convert-A-Change-Request-Export.md).

## Records

Intake owns the change request record. It reads Record's work item states for the approval. [Records](../Reference/Records.md) lists the fields. [Exchanges](../Reference/Exchanges.md) says who hands Intake the export and who takes the Feature from it.
