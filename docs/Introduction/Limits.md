# Limits

The kit's claim is that a build has only approved changes in it. Each check covers some of a build's commits, and a person who relies on a result reads which ones below. Read Change Rule on [Concepts](../User-Guide/cm-kit/Concepts.md) and Decisions on [Concepts](../User-Guide/cm-kit/Concepts.md) first.

## Coverage Of Each Check

| Check | Covers | Leaves out |
| --- | --- | --- |
| The gate, `cm pipeline gate` | The commit a build is made from, and each commit of its branch beneath it. The branch is the integration branch, or a release branch or a protected branch of the repository's branching scheme | Commits on a branch the scheme names neither as a release branch nor as protected. With `--no-load` it covers the one commit |
| The branch check, `cm change list` | Each commit on the integration branch. It passes the ones made before the control day | Commits on other branches |
| The release audit, `cm release audit` | Each commit a release adds since the release before it | Commits the release reaches from a branch other than the integration branch and the release branch, which it lists as `off branch` and leaves out of its result |

The gate covers the commit it builds and the commits of the branch beneath it, at each build. The branch check covers each commit on the branch, when a person runs it. The release audit covers what one release adds. Run the release audit before a release ships, and treat its result as the statement about that release.

The gate runs when its pipeline runs. [Pipelines](../Configuration/Pipelines.md) says what starts it.

## Rule

| Fact | Consequence |
| --- | --- |
| The rule ties a commit to a pull request by the commit's id, and a pull request to a change by its work item link | The kit reads the commit's id and the pull request's links alone. A commit that arrives in a pull request linked to an approved change is authorized, whatever it changes. The pull request's reviewers read what it changes |
| A link, or a work item's parent, can be added or changed after the pull request completes | The commit's status follows the links as they are at the last load. The store keeps the link alone. The work item's History tab on the server shows who made the link and when |
| A pull request can link work under more than one change | Its commits read `authorized` when any one of those changes is approved |
| An approval counts whenever it is given | A change approved after its work was merged reads the same as one approved before. The report shows both times, and the configuration management lead compares them to find an approval given after the merge |
| A deleted work item stays in the lead's store | Its commits keep their status there, and the load names the work item and exits 1. A build loads a store of its own from the server, which has the work items the server keeps, so the gate reads the same commits as `unlinked` |
| The control day is compared with a commit's author date, which the author's own computer writes | A commit can have a date before the control day whenever it was pushed, and it then passes as `before control` |
| The gate in a build has a store of its own | It has the governance decisions only from the file `cm-decisions.json` on the repository's integration branch, which the compliance stage takes before the gate. A decision recorded in the lead's store reaches the builds when the lead writes the file again and brings it to the integration branch |
| The gate takes the decisions file in place of the decisions in its store | Run in a folder that has both a store and the file, the gate replaces the store's governance decisions with the file's |
| The decisions file is a plain JSON file, and it reaches the branch through a pull request | A person who can complete a pull request can change which commits a build accepts. The review of that pull request is the control |
| An accepted commit passes the branch check, the gate, and each release audit | The commit is still what it was. The acceptance records who allowed it and why |
| An accepted finding lets a release ship | The commit is still what it was. The acceptance records who allowed it and why |

## Names

A decision recorded with a command has the name that was typed after an option such as `--by`, `--agent`, `--owner`, or `--received-by`. The kit records the name as typed. Beside it, the record keeps the account signed in to the computer that ran the command. [Records](../Reference/Records.md) lists the account fields, which end in `_account`.

| Limit | What to rely on |
| --- | --- |
| The person at the keyboard can type any name | The account field shows who was signed in. Compare it with the name |
| Two people who share one account record the same account | Give each person an account of their own |
| The account is the one the computer reports. On a computer outside the domain, it is the local user | Run the commands on the site's computers, signed in with domain accounts |
| A transfer's reviewer runs no command, so the record has the reviewer's name and no account. The rule that the reviewer is another person than the requester compares the typed names | The kit refuses an approval from the account that made the request. So the request and the approval come from two accounts |
| A decision recorded by an earlier kit has a blank account field | The name as typed is the record of that decision |
| The decisions file a build reads, and the records the CMDB module reads from a workbook, keep the names alone | The account is in the workspace's store, or in the CMDB's cutover |

The `approvers` line and the `board` line match a person by the account or by the name the server shows. The server records the name an account had at each change. The work item load keeps that name and the account, such as `SITE\pat.lee`, with each change of state.

| Limit | What to rely on |
| --- | --- |
| Two accounts can show one name, so a name on the line counts a move by either | Give the account on the line |
| A renamed account gives its earlier moves the earlier name, so a name on the line counts the moves made under that name alone | Give the account on the line. It stays the same through a rename |
| An account deleted and made again under the same name is another identity to the server, which gives the moves of the deleted account its name and a colon and a number, such as `SITE\pat.lee:1` | Give each account the person approved with on the line, the earlier one with its colon and number |
| A change of state an earlier kit loaded has a blank account, so the kit matches that move by its name | Run `cm record load work-items --reload`, which fills the account of each change of state the server still has |

## Records

| Fact | Consequence |
| --- | --- |
| The store is a database file in the workspace folder, and an evidence file is a text file | A person who can write to the folder can edit either, and the kit reads the edited file as it finds it. Limit who can write to the workspace folder |
| A record of the same thing replaces the one before it, and the store keeps the last one alone | That goes for a control day, an accepted commit, a scan exception, a promotion decision, a finding's owner, a withdrawn acceptance, a release's recorded media, a transfer checked again on arrival, a cleared mark, and a rebuilt bundle |
| The evidence of a build is an artifact of that build | The server deletes it when its retention rules delete the build |
| The audit compares a release with the release before it, which the kit chooses, or with the one named after `--since` | The evidence file names the release it compared with, so read that line. The kit passes over a second tag on the same commit when it chooses. Named after `--since`, such a tag gives an audit that passes with `commits 0` |
| The gate judges from the store as it stands when it is given `--no-load` | The verdict is as old as the last load |
| A lightweight tag, made by `git tag <name>`, records the commit alone | The kit shows the account that pushed the tag and the time of the commit it marks |
| The kit records the hashes of the media folder it is given | The record says what the folder held. The media build's log on the server names the commit it built |
| The kit reads a pull request's votes from the server, and the server closes the voting when a pull request completes | The kit records the votes it read before the pull request completed. A review made after that stays on the server alone. The row of the unit test audit stays, and the audit exits 1 on each run. The lead keeps a note of that review. See Unit Test Audit on [Change Control](../User-Guide/cm-kit/Change-Control.md). |
| The kit reads a commit's author and its pull request. The server alone keeps the push that brought a commit to the branch | The branch list shows the commit's author. Read the person who pushed on the repository's Pushes page on the server. See Branch List on [Change Control](../User-Guide/cm-kit/Change-Control.md). |

To read what a check recorded, Build Steps on [Change Control](../User-Guide/cm-kit/Change-Control.md) describes the evidence files, [Reports](../Reference/Reports.md) the lists, and [Records](../Reference/Records.md) the tables of the store.

## Settings In The Repository

A build reads the app's settings from the settings repository, at the tag its pipeline file names. It reads the repository's own file, `cm-repository.toml`, from the integration branch on the server, also when it builds another branch. So a pull request that changes `cm-repository.toml` reaches the builds when it completes into the integration branch. A change to the app's settings reaches a build when its pipeline file names a tag that has the change. The settings repository takes a pull request only with the configuration management group's approval.

The pipeline file is in the repository, and a pull request's build runs that pull request's own copy of it. The server's required template check passes a pipeline that reads the settings repository only when it extends the compliance stage. The copy can still change the team's own steps, and the parameters it passes to the stage, such as whether ATC runs. A pipeline that reads `settings.toml` from the repository itself runs a pull request's own copy of the settings in that pull request's build too.

The pipeline's token can write work items, and a pull request's build has it. Use a token of an account that cannot move a Feature into the approved state. An account can write work items and still be kept from that move by a rule on the Feature work item type in the process, which limits who may change the state. A server's process can lack such a rule. Then keep the token to an account the product owner trusts. Then have the configuration management lead compare the `Approved by` column with the people who may approve. A review by the lead of each pull request that changes a pipeline file keeps a changed file from reaching the integration branch.

## Still To Be Proved

The table gives what the kit as a whole is yet to prove. A page with a step still to be proved by a run lists the step under Untested, near the page's end, with the run that would prove it.

| Item | Page |
| --- | --- |
| A SARIF file written by your own scan tools. The kit read one written by another tool | [Release Files](../Reference/Release-Files.md) |
| Typing into the long text fields of a service request's form in the browser. The test filled them in through the server's interface for programs | Service Request on [Shared Services](../User-Guide/cm-kit/Shared-Services.md) |
| The import of `model.xmi` and of the CSV files into the modeling tool. The kit checked that the UML file is well formed and that each reference in it leads to an element | Model Export on [Records](../User-Guide/cm-kit/Records.md) |
