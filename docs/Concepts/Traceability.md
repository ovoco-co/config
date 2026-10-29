# Traceability

Traceability is the path from a customer's request to the commit that answers it. The kit reads that path from records the tools already keep. This page walks the path and names the record at each step. [Exchanges](../Reference/Exchanges.md) describes the handoffs between people along it.

## Path

| Step | Record | Made by |
| --- | --- | --- |
| The customer asks for a change | A document in the export | The customer's tracker |
| The request enters the work | A change request record | `cm intake convert` |
| The request becomes work | A Feature and its feature branch | `cm intake create` |
| The change is approved | A state change on the Feature | The product owner, on the server |
| The work is done | A pull request linked to the Feature, or to a work item under it | The developer, or the link step in the pull request build |
| The work is reviewed | Votes on the pull request | The reviewers, on the server |
| The work reaches the integration branch | The completed pull request and its commits | The developer who opened it, on the server |
| The build is allowed | A gate run and its evidence file | `cm pipeline gate`, in the build |
| The release is marked | A tag on the commit the release is built from | The build engineers, in the repository |
| The release is audited | A release audit record and its evidence file | `cm release audit` |
| The release is installed | An install record for a site system | `cm install report`, from the field service representative's report |

## Identifiers

An identifier that one of the tools assigns ties a step to the next one. The kit follows these identifiers and reads no text a person typed freely.

| From | To | Tied by |
| --- | --- | --- |
| Change request | Feature | The change request's number, written to a field on the Feature |
| Feature | Feature branch | The Feature's id, which is the branch's name |
| Pull request | Work item | The work item link on the pull request |
| Pull request | Commits | The ids of the commits its completion put on the branch, which the kit asks the server for |
| Release | Commits | The commits the release's tag reaches |
| Install | Release | The release's name in the install table. The kit compares that name with the expected sheet, and reads no tag for it, so write the tag's name in both |

## Commands

You can read the path from either end.

| Start at | Command | Shows |
| --- | --- | --- |
| A commit | `cm change list` | The pull request, the change, and the approval behind the commit |
| A change | `cm change show <change-id>` | The pull requests, votes, and commits tied to the change |
| A change request | `cm intake list` | The Feature and the approval of the change request |
| A release | `cm release contents <tag>` | The changes the release installs, each with its change request and approval |
| A site | `cm install list --site <site>` | The releases installed at the site |
