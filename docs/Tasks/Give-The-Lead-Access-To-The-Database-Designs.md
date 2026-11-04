# Give The Lead Access To The Database Designs

Give the configuration management lead's SQL login the right to read the objects of the design database and of the delivered database, so the kit can read each database's design. A member of the DBA group does this once for each database the lead reads, and again for a new login. The lead's commands read SQL Server's own list of a database's objects and change no data. [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) gives the lead's steps.

## Prerequisites

- The two databases on the server, `<design-database>` and `<delivered-database>`. Where the team has neither yet, the DBA group makes both first, with names agreed with the lead, and gives the lead the names, the server, and its port for the `designs` section of the settings file, as [Role Guide](../Overviews/Role-Guide.md) gives under DBA Group.
- The name of the lead's SQL login, `<sql-user>`, which the lead's settings file then names on the `user` line of that section. Where the lead signs in with a Windows account, the account's name in place of the login's. A login in `sysadmin`, or one that owns the database, reads every object already; for such a login, skip to Tell The Lead.
- A sign-in to the SQL Server that can create a user in each of the two databases and grant a permission in it, such as the database's owner, and a tool that runs SQL against the server, such as SQL Server Management Studio or `sqlcmd`.

## Steps

### Make The User

In each of the two databases, make a user for the login, where the database has none. Run this in the database, with the tool you run SQL in.

```sql
CREATE USER [<sql-user>] FOR LOGIN [<sql-user>];
```

The tool reports no error.

### Grant The Permission

In each of the two databases, give the user the right to see the database's objects.

```sql
GRANT VIEW DEFINITION TO [<sql-user>];
```

The tool reports no error.

### Tell The Lead

Tell the lead the access is in place, and give the lead the login's password by the way your team passes a secret, where the lead does not have it.

## Check

The lead reads the database, as [Read And Compare The Database Designs](Read-And-Compare-The-Database-Designs.md) gives it, and the kit prints the count of tables, columns, keys, functions, and stored procedures it read. SQL Server shows a login only the objects it has a permission on and reports no error for the rest, so a login without the grant reads no object, and the kit refuses the reading with `The design of <design-database> on <design-server> has no table`. Before the first script is applied the database has no table either, and the kit refuses the reading with the same message, so the message cannot tell a missing grant from an empty database. Read the permission itself. Run this in each database, signed in as the lead's login, with the tool you run SQL in.

```sql
SELECT HAS_PERMS_BY_NAME(DB_NAME(), 'DATABASE', 'VIEW DEFINITION');
```

It prints `1` where the login has the permission in that database and `0` where it lacks it. With `1`, the `has no table` message means the database has no table yet, and not that the grant is missing. The database has no table until the first script is applied, and the kit reads it once that script is in.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `User, group, or role '<sql-user>' already exists in the current database.` | The database has a user for the login already | Go on to the grant |
| `Cannot find the login '<sql-user>'` | The server has no login of that name | Have the server's administrator make the login, then make the user |
| The lead's reading says `The design of <design-database> on <design-server> has no table`, or the same for the delivered database | The user has no `VIEW DEFINITION` in that database, or the database has no table yet | Run the query under Check as the lead's login. Where it prints `0`, run the grant in that database. Where it prints `1`, the database has no table yet, and the kit reads it once the first script is applied |
