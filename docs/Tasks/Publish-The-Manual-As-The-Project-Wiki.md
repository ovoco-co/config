# Publish The Manual As The Project Wiki

Show this manual as a wiki in the Azure DevOps Server project, so the team reads it where it works. The configuration management lead asks a project administrator, who has the permission, to do this once; a lead who is a project administrator does it alone. The server reads the pages from the repository, so the wiki changes when the `docs` folder changes on the branch you publish.

## Prerequisites

- The kit's repository in the project on the server, with the `docs` folder on a branch. Where the kit's repository is not on the server, the lead pushes it to a repository of the project first.
- Permission to create a wiki in the project. A member of the Project Administrators group has it.

## Steps

### Open The Wiki

On the server, open the project, then Overview, then Wiki.

### Start The Publication

Select Publish code as wiki. In a project that has a wiki already, the choice is in the menu that opens from the wiki's name at the top of the page list.

### Fill In The Form

Fill in the form.

| Field | Value to choose |
| --- | --- |
| Repository | The kit's repository |
| Branch | The branch the team reads the manual from |
| Folder | `/docs` |
| Wiki name | A name for the wiki, such as `Kit Manual` |

### Publish The Wiki

Select Publish.

The server opens the wiki on the page named Manual.

## Check

The wiki's page list shows Manual first, then Overviews, Tasks, and Reference. A section page opens to show its pages under it. The title of a page in the list is its filename with spaces in place of hyphens.

Open First Run under Tasks and select a link in its text. The server opens the linked page inside the wiki.

## Page Order

A file named `.order` in a folder under `docs` lists that folder's pages in the order the wiki shows them, one filename to a line, without `.md`. A page missing from the file comes after the listed ones. Add a line to the file when you add a page.

## Failures

| Symptom | Cause | Fix |
| --- | --- | --- |
| The form has no Publish button to select | Your account lacks permission to create a wiki | Ask a project administrator to publish it |
| The wiki opens on a page other than Manual | The folder in the form was the repository's top folder | Unpublish the wiki from its menu and publish it again with the folder `/docs` |
