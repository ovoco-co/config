# Rehearsals

Empty both workspaces and rebuild the rehearsal database, so the setup pages start again from the top. The configuration management lead does this to rehearse the pages.

## Schedule

Do this before a rehearsal.

## Steps

### Back Up The Rehearsal Database (A)

Back up the rehearsal database before the workspaces are emptied. For the commands, see CMDB-kit's manual, page Back Up The Database, under Backup.

### Go To The Workspace Folders (A)

Change the terminal to each workspace folder. For the commands, see [Begin Again In The Same Folder](../Tasks/Begin-Again-In-The-Same-Folder.md), under Go To The Workspace Folder.

### See What cm-kit Empties (A)

Print what `cm record restart` would empty. For the commands, see [Begin Again In The Same Folder](../Tasks/Begin-Again-In-The-Same-Folder.md), under See What It Empties.

### Empty cm-kit's Workspace (A)

Empty the store's rows and the output folder, keeping the settings file. For the commands, see [Begin Again In The Same Folder](../Tasks/Begin-Again-In-The-Same-Folder.md), under Empty The Folder.

### See What CMDB-kit Empties (A)

Print what `cmdb restart` would empty. For the commands, see CMDB-kit's manual, page Restart The Workspace, under See What Restart Empties.

### Empty CMDB-kit's Workspace (A)

Empty CMDB-kit's workspace, keeping its settings file and model. For the commands, see CMDB-kit's manual, page Restart The Workspace, under Empty The Folder.

### Rebuild The Rehearsal Database (A)

Drop the CM tables, build them from the model, and load the data files. For the commands, see CMDB-kit's manual, page Rebuild A Rehearsal Database, under Rebuild.
