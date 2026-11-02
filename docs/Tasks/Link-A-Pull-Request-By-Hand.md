# Link A Pull Request By Hand

Link a pull request to the work item it was done under, where the pull request build did not add the link. A developer does this for a pull request whose source branch has a name other than a change's id. The kit follows the link to the change, so the link can be to the change itself or to a Story, a Task, or a Bug under it. [Branch And Open A Pull Request That Traces](Branch-And-Open-A-Pull-Request-That-Traces.md) covers the usual case, where you add the link in the form as you open the pull request.

## Prerequisites

- An open pull request into the integration branch, and `Contribute to pull requests` on the repository, which lets you edit its links. [Server Requirements](../Reference/Server-Requirements.md) lists it under Permissions.
- The id of the work item the work was done under.

## Steps

### Open The Pull Request

Open the pull request on the server and stay on its Overview page.

### Start A Link

In the Work items section at the side of the page, select the plus sign.

### Link The Work Item

Type the work item's id, and select the work item when the server lists it.

The work item appears under Work items.

### Queue The Build Again

Queue the pull request's build again. In the list of checks at the top of the Overview page, select Re-queue beside the build.

The build's link step prints `Pull request <id> is linked to <work-item> by hand; its change is <change-id>`, and the step passes. In that line `<id>` is the pull request's id, `<work-item>` is the work item you linked, and `<change-id>` is the Feature or Bug above it.

## Check

The pull request's build passes. After the pull request is completed and the loads have run, `cm change list` shows its commits with the change's id in the `Change` column.

## Completed Pull Request

A pull request that is completed already takes a link the same way, from its Overview page. It has no build to queue again. After the link is added, give the configuration management lead the pull request's id. The lead runs the loads, and the pull request's commits then have their change.

## Failures

| Message in the build | Cause | Fix |
| --- | --- | --- |
| `Branch <name> names no work item`, after the link is added | The linked work item has no Feature above it and is no parentless Bug | Link the pull request to a work item under the change, or give the work item its parent on the server. Where the project files its changes as work items of a type of its own, each needs a Feature, which the requirements developer makes as [Convert A Change Request Export](Convert-A-Change-Request-Export.md) gives and [Server Requirements](../Reference/Server-Requirements.md) says under Work Items. Ask the configuration management lead whether the Feature for yours is made |
