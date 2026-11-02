# Ask For A Database Change

Ask for a change to a database's tables or its data with a Feature on the server, so the DBA group makes the change and the kit can tie it to your request. A developer does this when a piece of work needs a table, a column, a key, or default data that the database does not have. You run no kit command. A member of the DBA group writes the script, as [Make A Database Change](Make-A-Database-Change.md) gives it, and the product owner approves your Feature first. Ask before you write the code that reads the change, so the DBA group scripts it while your code is reviewed.

## Prerequisites

- `Edit work items in this node` on the project's area, which lets you create a Feature. [Server Requirements](../Reference/Server-Requirements.md) lists it under Permissions.
- The change you need, worked out with the DBA group where you are not sure. Write The Description lists what the DBA group needs.
- The database's name, and the table's name for a change to a table, from the DBA group. The configuration management lead writes the same name after `designs.` in the settings file, and that section's `designed` and `delivered` lines name the two databases made from it. A table's name is in the group's definition scripts under the database's folder in the repository.
- The id of the change your work is under, which is the Feature or the parentless Bug the code that reads the database change is made for. [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) says under Check The Change Above Your Work Item how you find it.

## Steps

### Create The Feature

On the server, create the Feature. Open Boards, then Work items, select New Work Item, and choose Feature. Type a title that says what the database gains, such as `Record each order's region`.

### Leave The Change Request Fields Empty

Leave empty the field for a customer change request's number and the field for its CR Type. A database change the team asks for is no customer change request, and the empty fields show that to a reader of the Feature. The project administrator added both fields to the Feature's form and tells you their names as the form shows them. The form can group them under a heading of the project's own. The configuration management lead can also read both fields from the settings file's `intake.fields` section. The kit itself tells a customer's change from the team's own by the change request record `cm intake create` makes, and not by these fields.

### Write The Description

Write the description. Give each item of this table on a line of its own, so the DBA group can script the change from it without asking.

| Item | What to write |
| --- | --- |
| Database | The database the change is in, by the name the DBA group gives it, as Prerequisites says |
| Kind | Structure, for a table, a column, or a key, or data, for rows the database starts with |
| New table | For a table the database does not have, its name and what it is for |
| Columns | Each column to add or change, with the table it is in, its type, and whether it allows an empty value |
| Existing rows | What a column added to a table with rows takes in those rows |

### Link The Change

Link the change your work is under to the Feature as a related work item, so the product owner and the DBA group open the change and its requirement file from your Feature. Select the Links tab on the Feature's form, select Add link, then Existing item, choose the link type `Related`, type the change's id, and select OK. The Links tab then lists the change under Related. A sentence of the description that names the change's id sets no link.

### Ask For Approval

Save the Feature, and ask the product owner to approve it. A database change Feature has no requirement file of its own, so the owner reads the description's items and the safety and security lines of the linked change's requirement file, as [Role Guide](../Overviews/Role-Guide.md) says under Product Owner. The product owner moves the Feature to the approved state. The settings file gives that state's name on the `approved_state` line of its `work_tracking` section, as [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) shows.

### Send The Feature Id

Give the DBA group the Feature's id, which is the number beside its title.

## Check

The Feature's `State` box reads the approved state, and its Links tab lists the change your work is under, under Related. When the pull request of the DBA group member links it, the Feature's Development group lists the pull request.

## Failures

| Problem | Cause | Fix |
| --- | --- | --- |
| The configuration management lead's branch check, `cm change list`, lists the pull request's commits as `unapproved` | The product owner has not approved the Feature | Have the product owner approve it. The lead's next loads read the approval |
| The DBA group asks what a column's type is, or what existing rows take | The description lacks an item of the table | Add the item to the description |
| The product owner or the DBA group asks which change the database change serves | The Feature names the change in its description and not under Links | Add the related link, as Link The Change gives it |
| The DBA group reads another name for the database than the description gives | The description's `Database` item has a name taken from a folder or a component, and not the name the DBA group gave | Ask the DBA group for the name and correct the item before the group scripts the change |
