# Configuration

The CM database is set up once, from cm-kit's manual. This manual leaves that work to cm-kit's manual. The database designer builds the CM tables, or writes the script that builds them, and the configuration management lead checks them.

The table names the page of cm-kit's manual for each piece of that work, in its Configuration part.

| Work | Page of cm-kit's manual |
| --- | --- |
| The plan of the CM tables, from `cm cmdb tables plan` | CM Database, under CM Tables. |
| The script that builds them, from `cm cmdb tables script`, for a login that may create tables | CM Database, under CM Tables. |
| The tables built with `cm cmdb tables apply`, and checked with `cm cmdb tables check` | CM Database, under CM Tables. |
| The certificate the kit checks the server with | CM Database, under Server Certificate. |

[Record Files](User-Guide/Records.md) says how the model becomes the tables, under CM Tables. [Settings File](Reference/Settings-File.md) lists the lines of `settings.toml`.
