# Backups

Copy the system's records to a safe place, so a lost or damaged record can be put back. The configuration management lead does this.

## Schedule

Back up the CM database before each amend that changes a row, since the amend refuses until the database has a full backup since its last write. Copy cm-kit's store and ATC's evidence store on the schedule you set.

## Steps

### Back Up The CM Database (A/B)

Back up the CM database and verify the backup. For the commands, see CMDB-kit's manual, page Back Up The Database, under Backup.

### Ask For The Database Administrators' Backup (A)

Where database administrators run the database server, have them make the backup. No kit page has these commands.

### Back Up The Warehouse (A/B)

Back up the warehouse. For the commands, see [Rebuild The Warehouse](../Tasks/Rebuild-The-Warehouse.md).

### Make The Backup Folder (A/B)

Make the folder for this copy, with an `output` folder in it. For the commands, see [Back Up The Store](../Tasks/Back-Up-The-Store.md).

### Copy cm-kit's Store (A/B)

Copy `record.db`. For the commands, see [Back Up The Store](../Tasks/Back-Up-The-Store.md).

### Copy The Evidence Files (A/B)

Copy the evidence files into the backup's `output` folder. For the commands, see [Back Up The Store](../Tasks/Back-Up-The-Store.md).

### Copy The Transfer Manifests (A/B)

Copy the transfer manifests into the backup's `output` folder. For the commands, see [Back Up The Store](../Tasks/Back-Up-The-Store.md).

### Decide Whether To Copy The Report Files (A/B)

Decide whether the report files are worth a copy, and copy them if so. For the commands, see [Back Up The Store](../Tasks/Back-Up-The-Store.md).

### Copy ATC's Evidence Store (B)

Copy ATC's evidence store. For the commands, see [Back Up The Store](../Tasks/Back-Up-The-Store.md).

### Copy cm-kit's Settings File (A/B)

Copy `settings.toml` into the backup. For the commands, see [Back Up The Store](../Tasks/Back-Up-The-Store.md).

### Check The Copies (A/B)

Check each copy against the original. For the commands, see [Back Up The Store](../Tasks/Back-Up-The-Store.md), under Check.
