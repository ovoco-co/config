# Traceability

Traceability is the path from a customer's request to the release that delivers it. The kits read that path from records the tools already keep. cm-kit reads the server's records, ATC reads the requirement files and the code, and the CMDB module keeps the configuration items. This page names the record at each step, for the configuration management lead and the chief engineer, who show an auditor where a change came from. [Exchanges](../Reference/Exchanges.md) describes the handoffs between people along the path.

## Path

| Step | Record | Made by |
| --- | --- | --- |
| The customer asks for a change | A document in the export | The customer's tracker |
| The request enters the work | A change request record | `cm intake convert` |
| The request becomes work | A Feature and its feature branch | `cm intake create` |
| The request becomes a requirement | A requirement file in the repository | ATC's converter, completed by the requirements developer, where you run ATC |
| The change is approved | A state change on the Feature | The product owner, on the server |
| The work is done | A pull request linked to the Feature, or to a work item under it | The developer, or the link step in the pull request build |
| The code traces to the requirement | Trace comments round the code, and ATC's run of the build | The developer, and ATC in the build |
| The work is reviewed | Votes on the pull request | The reviewers, on the server |
| The work reaches the integration branch | The completed pull request and its commits | The developer who opened it, on the server |
| The build is allowed | A gate run and its evidence file | `cm pipeline gate`, in the build |
| The release is marked | A tag on the commit the release is built from | The build engineers, in the repository |
| The release is audited | A release audit record and its evidence file | `cm release audit` |
| The media is recorded | A media record with each file's hash, and the release's folder in the DML | `cm release media` |
| The release's values are given | The release values sheet, from the release's record in the CM database | The CMDB module's exchange, loaded with `cm release values` |
| The release is installed | An install record for a site system | `cm install report`, from the field service representative's report |

## Identifiers

An identifier that one of the tools assigns ties a step to the next one. The kits follow these identifiers alone, and leave the text a person typed freely out of the trace.

| From | To | Tied by |
| --- | --- | --- |
| Change request | Feature | The change request's number, written to a field on the Feature |
| Change request | Requirement file | The change request's number, on the file's `Formal Number` line |
| Feature | Feature branch | The Feature's id, which is the branch's name |
| Code | Requirement | The requirement's identifier in the trace comments round the code |
| Pull request | Work item | The work item link on the pull request |
| Pull request | Commits | The ids of the commits its completion put on the branch, which cm-kit asks the server for |
| Release | Commits | The commits the release's tag reaches |
| Media record | Release | The release's tag, which names the release's folder in the DML |
| Install | Release | The release's name in the install table. cm-kit compares that name with the expected sheet's, name to name, so write the tag's name in both |

## Commands

Read the path from either end.

| Start at | Command | Shows |
| --- | --- | --- |
| A commit | `cm change list` | The pull request, the change, and the approval behind the commit |
| A change | `cm change show <change-id>` | The pull requests, votes, and commits tied to the change |
| A change request | `cm intake list` | The Feature and the approval of the change request |
| A release | `cm release contents <tag>` | The changes the release installs, each with its change request and approval |
| A release | `cm release status <tag>` | The release's scans, media, bill of materials, baseline, and promotion |
| A site | `cm install list --site <site>` | The releases installed at the site |

`<change-id>` is a change's work item id, `<tag>` a release's tag, and `<site>` a site's name.
