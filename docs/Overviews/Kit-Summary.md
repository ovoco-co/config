# Kit Summary

The kit shows, from records the team already keeps on Azure DevOps Server, whether each commit in a build came from a change the product owner approved. It costs each team a small change in how it works, and it gives a branch check, a release audit with evidence, and its status reports from one command each. This page is for a manager who has to decide whether to adopt it.

## Results

| Result | From |
| --- | --- |
| A list of the integration branch's commits, each with the approved change behind it or the reason it has none | The branch check |
| A build that stops when its commit has no approved change | The gate, once its steps are in the pipeline that builds the product. It also stops on a commit of the branch beneath the one it builds |
| An audit of each release, with a file of evidence and a named owner for each finding | The release audit |
| The change status, approved changes, and peer review reports | The status commands |
| Each pull request's and each release's ATC result beside its approval, with a check that ATC's stored evidence is unchanged | The ATC commands, where you run ATC |
| For a release, the requirements with their code, tests, design elements, and parents, beside the changes that delivered them | The trace reports, where you run ATC |
| A record of what each site runs, of the controlled documents, and of each move of files between networks | The other modules |

## Changes To Each Team's Work

| Team | Change to its work |
| --- | --- |
| Product owner | Moves each Feature, and each Bug that has no parent, into an Approved state on the server |
| Developers | Link each pull request to the Story or Bug it was done under. Branch names and titles stay theirs. Each developer completes their own approved pull request as a squash |
| Team leads and project leads | Approve each pull request into the integration branch, which is the unit test audit |
| Project administrator | Adds the Approved state and turns on the branch policies, once |
| Pipeline engineer | Puts the kit's wheel where the build agent reads it and adds its pipeline, once. Replaces the pipeline's token when it expires |
| Build engineers | Tag each formal, update, and engineering release before its build, with an annotated tag on a commit of the integration branch, in a form you state |
| Requirements developer | Converts each change request export with the kit, in place of making the Features by hand |
| Configuration management | Runs the loads, the checks, and the reports, and keeps the kit's record |
| Records owner, data manager, database designer | Keep their sheets as before, and load each with one kit command in a terminal |
| Requester and data transfer agent | Record each transfer with a kit command, beside the site's own authorization |
| Chief engineer | Decides each finding of a release audit and the control day, and accepts a commit that reached the integration branch with no approved change. The lead records each decision under the engineer's name |

## Requirements

The kit installs from a folder of wheels, its own and those of the packages it needs, with no package index. It needs Python 3.12 or later on the computer that runs it, an account on the server, and a folder for its record.

## Limits

[Limits](../Concepts/Limits.md) states where each check stops and what is still to be proved. The main points are these. The gate judges the commit a build is made from and the commits of the branch beneath it, and the release audit is the check that states what one release adds. The kit judges a commit by its links and approvals, and not by what the commit changes. The kit ran with several commands at once in one workspace folder over a share on one computer.
