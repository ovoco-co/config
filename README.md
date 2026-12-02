# cm-kit

cm-kit shows that a build has only approved changes in it. It reads the approval the product
owner records, ties each commit to it, and stops a build that has an unapproved change.

The manual under `docs/` is written for the people who run it. To check one repository's branch
first, start at `docs/Introduction/First-Run.md`. The model under `model/` states the mission, the capability each module
serves, and the framework view each module creates.

## Build Order

| Step | Module | Purpose |
| --- | --- | --- |
| 1 | Record | Keeps the record and loads it from the systems the work runs in |
| 2 | Intake | Turns a customer change request into an approved change |
| 3 | Change | Ties a commit on the integration branch to the approved change its pull request links |
| 4 | Pipeline | Checks the pull request build and stops a deployment whose change is not approved |
| 5 | Status | Produces the status reports on their schedule from the record |
| 6 | Release | Audits a release from its tag and records what shipped |
| 7 | Install | Compares what a site system should run against what it runs |
| 8 | Document | Controls a document by revision and records its reviews and its delivery |
| 9 | Transfer | Records a move between the networks with its owner and its hashes |
| 10 | Excerpt | Gives a delivered change request the part of the architecture model it touched |
| 11 | Service | Records a shared service request and the change board's approval |
| 12 | Governance | Records an approval and an audit finding with its owner |
| 13 | Warehouse | Builds the reporting warehouse in SQL Server and loads it from the CM tables and the record export |

The decisions the rest of the kit rests on are in `DECISIONS.md`.

The modules in the table are built. Each has a specification under `specs/`, and the decisions made in place
of an answer from the configuration management lead are listed in `specs/standins.md`, each with
where it is and how to change it.
