# Maintenance

CMDB-kit is kept running from cm-kit's manual, with cm-kit and ATC, and cm-kit's manual has the steps. The CM Lead does the work, with the database designer for the database.

The table names the page of cm-kit's manual for each piece of that work, in its Maintenance part.

| Work | Page of cm-kit's manual |
| --- | --- |
| The kit installed at the version you move to, and the tables its model adds | Upgrades. |
| The workspace's model taken to the installed kit's model with `cm cmdb model upgrade` | Upgrades, under CMDB-kit Model. |
| The CM database backed up and restored | Backups, under Database Backup, and Restores, under Database Restore. |
| The workspace emptied with `cm cmdb restart`, and a rehearsal database rebuilt with `cm cmdb rebuild` | Rehearsals, under Workspaces and under Database. |
| The records moved onto the UAF model with `cm cmdb records move` | Model Migration. |

After an upgrade, `cm cmdb --version` prints the version of the kit the environment has. See Options For Every Command on [Commands](Reference/Commands.md).

A backup before an amendment is part of the amendment's own work. See Backup on [Round Trip](User-Guide/Round-Trip.md).
