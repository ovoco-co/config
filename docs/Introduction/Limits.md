# Limits

The kit's claim is that a build has only approved changes in it. Each check covers some of a build's commits, and a person who relies on a result reads which ones below. Read Rule on [Change Control](../User-Guide/cm-kit/Change-Control.md) and Decisions on [Governance](../User-Guide/cm-kit/Governance.md) first.

## Coverage Of Each Check

| Check | Covers | Leaves out |
| --- | --- | --- |
| The gate, `cm pipeline gate` | The commit a build is made from, and each commit of its branch beneath it. The branch is the integration branch, or a release branch or a protected branch of the repository's branching scheme | Commits on a branch the scheme names neither as a release branch nor as protected. With `--no-load` it covers the one commit |
| The branch check, `cm change list` | Each commit on the integration branch. It passes the ones made before the control day | Commits on other branches |
| The release audit, `cm release audit` | Each commit a release adds since the earlier release | Commits the release reaches from a branch other than the integration branch and the release branch, which it lists as `off branch` and leaves out of its result |

The gate covers the commit it builds and the commits of the branch beneath it, at each build. The branch check covers each commit on the branch, when a person runs it. The release audit covers what one release adds. Run the release audit before a release ships, and treat its result as the statement about that release.

The gate runs when its pipeline runs. [Pipelines](../Configuration/Pipelines.md) says what starts it.

## Rule

| Fact | Consequence |
| --- | --- |
| The rule ties a commit to a pull request by the commit's id, and a pull request to a change by its work item link | The kit does not read what a commit changes. A commit that arrives in a pull request linked to an approved change is authorized, whatever is in it |
| A link, or a work item's parent, can be added or changed after the pull request completes | The commit's status follows the links as they are at the last load. The store keeps no time and no person for a link |
| A pull request can link work under more than one change | Its commits read `authorized` when any one of those changes is approved |
| An approval counts whenever it is given | A change approved after its work was merged reads the same as one approved before. The report shows both times, and the kit flags neither |
| A deleted work item stays in the lead's store | Its commits keep their status there, and the load names the work item and exits 1. A build loads a store of its own from the server, without the deleted work item, so the gate reads the same commits as `unlinked` |
| The control day is compared with a commit's author date, which the author's own computer writes | A commit can have a date before the control day whenever it was pushed, and it then passes as `before control` |
| The gate in a build has a store of its own | It has the governance decisions only from the file `cm-decisions.json` on the repository's integration branch, which the compliance stage takes before the gate. A decision recorded in the lead's store reaches the builds when the lead writes the file again and brings it to the integration branch |
| The gate takes the decisions file in place of the decisions in its store | Run in a folder that has both a store and the file, the gate replaces the store's governance decisions with the file's |
| The decisions file reaches the branch through a pull request, and has no signature | A person who can complete a pull request can change which commits a build accepts. The review of that pull request is the control |
| An accepted commit passes the branch check, the gate, and each release audit | The commit is still what it was. The acceptance records who allowed it and why |
| An accepted finding lets a release ship | The commit is still what it was. The acceptance records who allowed it and why |

## Names

A decision recorded with a command has the name that was typed after an option such as `--by`, `--agent`, `--owner`, or `--received-by`. The kit does not check who is at the keyboard. The rule that a transfer's reviewer is another person than its requester compares the typed names.

The `approvers` line and the `board` line match a person by the name the server shows, and two accounts can show one name.

## Records

| Fact | Consequence |
| --- | --- |
| The store is a database file in the workspace folder, and an evidence file is a text file | A person who can write to the folder can edit either, and the kit does not detect it. Limit who can write to the workspace folder |
| A later record replaces an earlier one, with no trace of the earlier | That goes for a control day, an accepted commit, a scan exception, a promotion decision, a finding's owner, a withdrawn acceptance, a release's recorded media, a transfer checked again on arrival, a cleared mark, and a rebuilt bundle |
| The evidence of a build is an artifact of that build | The server deletes it when its retention rules delete the build |
| The audit compares a release with the earlier release the kit chooses, or the one named after `--since` | The evidence file names the earlier release, so read that line. The kit passes over a second tag on the same commit when it chooses. Named after `--since`, such a tag gives an audit that passes with no commits |
| The gate judges from the store without loading when it is given `--no-load` | The verdict is as old as the last load |
| A tag made without `-a` has no name from Git and no time of its own | The kit shows the account that pushed the tag and the time of the commit it marks |
| The kit records the hashes of the media folder it is given | It does not check that the media was built from the tag |
| The kit reads a pull request's votes from the server, and the server accepts no vote on a completed pull request | A review made after a pull request is completed is in no record of the kit. The row of the unit test audit stays, and the audit exits 1 on each run. The lead keeps a note of the later review. See Unit Test Audit on [Change Control](../User-Guide/cm-kit/Change-Control.md). |
| The kit reads a commit's author and its pull request. The server alone keeps the push that brought a commit to the branch | The kit keeps no record of who pushed a commit, and the branch list shows the author. Read the person who pushed on the server. See Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md). |

To read what a check recorded, Build Steps on [Change Control](../User-Guide/cm-kit/Change-Control.md) describes the evidence files, [Reports](../Reference/Reports.md) the lists, and [Records](../Reference/Records.md) the tables of the store.

## Settings In The Repository

A build reads the app's settings from the settings repository, at the tag its pipeline file names. It reads the repository's own file, `cm-repository.toml`, from the integration branch on the server, not from the branch it builds. So a pull request that changes `cm-repository.toml` changes no build until it completes into the integration branch. A change to the app's settings reaches a build when its pipeline file names a later tag. The settings repository takes a pull request only with the configuration management group's approval.

The pipeline file is in the repository, and a pull request's build runs that pull request's own copy of it. The server's required template check refuses a pipeline that reads the settings repository and does not extend the compliance stage. The copy can still change the team's own steps, and the parameters it passes to the stage, such as whether ATC runs. A pipeline that reads no settings repository reads `settings.toml` from the repository itself, so a pull request's build runs that pull request's own copy of the settings too.

The pipeline's token can write work items, and a pull request's build has it. Use a token of an account that cannot move a Feature into the approved state. An account can write work items and still be kept from that move by a rule on the Feature work item type in the process, which limits who may change the state. Where your server's process has no such rule, keep the token to an account the product owner trusts. Then have the configuration management lead compare the `Approved by` column with the people who may approve. A review by the lead of each pull request that changes a pipeline file keeps a changed file from reaching the integration branch.

## Still To Be Proved

The table gives what the kit as a whole is yet to prove. A page with a step that no run proved lists the step under Untested, near the page's end, with the run that would prove it.

| Item | Page |
| --- | --- |
| A SARIF file written by your own scan tools. The kit read one written by another tool | [Release Files](../Reference/Release-Files.md) |
| Typing into the long text fields of a service request's form in the browser. The test filled them in through the server's interface for programs | Service Request on [Shared Services](../User-Guide/cm-kit/Shared-Services.md) |
| The import of `model.xmi` and of the CSV files into the modeling tool. The kit checked that the UML file is well formed and that each reference in it leads to an element | Model Export on [Records](../User-Guide/cm-kit/Records.md) |
