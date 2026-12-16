# Model

The CMDB module is built from the Unified Architecture Framework, as the rest of cm-kit is. These
pages are the strategic view of the work the module serves. The mission states the effect the
module exists to bring
about. A capability is the team's ability to achieve part of that effect. A module is the
means cm-kit gives the team for one capability, and its specification names the framework view it
creates.

| Page | View |
| --- | --- |
| `mission.md` | Strategic motivation |
| `capabilities.md` | Strategic taxonomy: the capabilities the module serves, shared with the rest of cm-kit |
| `modules.md` | The module for each capability, the view its specification creates, and the build order |

## Two Parts

Each layer of the framework has one owning tool. The CMDB owns Actual Resources: the configuration
items, and the record of each. The CMDB module is that tool. The rest of cm-kit keeps the
configuration management process. It ties each commit to an approved change request, stops a build
whose change is not approved, and audits and reports on the releases. The two parts serve the same capabilities from
two sides, and a module of one names the module of the other it works with.

| Part | Keeps | Writes |
| --- | --- | --- |
| The CMDB module | The configuration items and their records, and the CM database | The CM database, and the export of the items cm-kit reads |
| The rest of cm-kit | The changes and the facts of how they moved: work items, commits, pull requests, tags, test runs, gate runs, and audits | Its own record store, the reports, and the warehouse |

The parts meet through files and through the CM tables. The CMDB module writes the configuration
items
into the files cm-kit reads, and cm-kit builds the warehouse from the CM tables and its own record
store.

## Security Domains

A settings file names the security domain its records serve. Where the two parts keep their records
in two security domains, the exchange files go from one domain to the other as a transfer cm-kit
records. Every exchange file is a plain file a transfer can hash and check on arrival.
