# Maintenance

CMDB-kit is kept running from cm-kit's manual, with cm-kit and ATC. This manual repeats none of that work. The CM Lead does it, with the database designer for the database.

The table names the page of cm-kit's manual for each piece of that work, in its Maintenance part.

| Work | Page of cm-kit's manual |
| --- | --- |
| A later version of the kit installed over the earlier one, and the tables a later model adds | Upgrades. |
| The workspace's model taken to the later kit's with `cm cmdb model upgrade` | Upgrades, under CMDB-kit Model. |
| The CM database backed up and restored | Backups, under Database Backup, and Restores, under Database Restore. |
| The workspace emptied with `cm cmdb restart`, and a rehearsal database rebuilt with `cm cmdb rebuild` | Rehearsals, under Workspaces and under Database. |
| The records moved onto a later model with `cm cmdb records move` | Model Migration. |

After an upgrade, `cm cmdb --version` prints the version of the kit the environment has. See Options For Every Command on [Commands](Reference/Commands.md).

A backup before an amendment is part of the amendment's own work. See Backup on [Round Trip](User-Guide/Round-Trip.md).
