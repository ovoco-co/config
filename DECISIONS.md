# Decisions

This log gives the decisions the rest of cm-kit rests on. Each entry starts with the need for the decision. Then it gives the decision itself, and the choices set aside. It ends with what follows from the decision. An entry stays as it was written. A later decision that changes one is a new entry, which names the entry it replaces. The specifications record the decisions of each feature. See Decision Log in the book *Living Documentation*, chapter 12.

## Commit Status From The Change's Approval

Recorded Dec 2, 2026, from Change Rule on Concepts.

- **Context**: The control the kit enforces is that only approved changes get into a build. The server records which pull request brought each commit, which work items the pull request links, and each work item's state.
- **Decision**: The rule starts at a commit, finds the completed pull request that brought it to the integration branch, finds the change among the work items the pull request links, and reads whether that change is approved. The commit's status follows from that.
- **Alternatives set aside**: Reading a change's number from the commit message, the pull request's title, or the branch's name. A person types those freely, while the links and states are what the server records.
- **Consequences**: A pull request with no link to its change reads as unlinked, and a change approved outside its approved state reads as unapproved. The status follows the links as they are at the last load (Limits, Rule).

## One Repository, One Release Number, Modules Installed Apart


- **Context**: cm-kit and CMDB-kit were two repositories with two release numbers, and a site installed and upgraded each on its own.
- **Decision**: One repository and one release number. The CMDB is a module of `cm`, as `cm cmdb`, and each module is a package that installs on its own.
- **Alternatives set aside**: Keeping two kits that meet only through files. Importing CMDB-kit's history by rewriting it into a subfolder, which would change each of its commits' hashes. The history came in by a subtree merge instead.
- **Consequences**: One gate, one release, and one manual cover cm-kit and its modules. A module's version is the kit's.

## Modules By Layer, Each Loaded When Its Command Runs


- **Context**: Each command imported every module, so the smallest command paid for all of them, and no check kept one module from reaching into another.
- **Decision**: Each module is a package with a small commands file that imports only the standard library and names each handler as text, so the kit imports a handler only when its command runs. Each unit has a layer, and a unit imports only from its own layer or below. The gate checks the layers.
- **Alternatives set aside**: A generated list of commands and help, which would be one more file to keep in step with the code. Importing each module whole.
- **Consequences**: A new module adds its commands without changing the command line's code. A handler named as text is found by its name, not by an import.

## One Workspace For The System

Recorded Dec 2, 2026, from One Workspace For The System on Concepts.

- **Context**: The system the configuration management group controls spans repositories in more than one project on the server.
- **Decision**: One workspace serves the whole system on a network. Its settings list each repository the kit reads, in any project, and its store keeps all their records together. A project is where the server keeps work items and repositories, not a unit of the kit.
- **Alternatives set aside**: A workspace for each project, whose reports would each see only part of the system.
- **Consequences**: A status report, a release audit, or a trace report reads one record of the whole system. A repository in another project joins through the settings repository, by a pull request the configuration management group approves.

## Documentation From The Code, And Released Documentation Is A Configuration Item

Recorded Dec 2, 2026, from the constitution, version 1.0.0, Principles I and II.

- **Context**: A copy of what the code states, kept by hand, drifts from the code. Documentation shipped with a release is part of what the release delivers.
- **Decision**: A generator publishes from the code what the code states. A document that must repeat what the code says is checked against the code in the gate. Documentation shipped with a release is baselined with it, identified by the release and its source commit, and kept in the library with its checksum.
- **Alternatives set aside**: Keeping copies in step by hand. Treating a copy regenerated on each build as controlled.
- **Consequences**: The gate's `records` and `reference` steps compare the Records, Commands, and Settings File pages with the code. Each module's help text is stated once, in its parser.

## Product As The Configuration Item


- **Context**: The CMDB module numbered the components, each Software that fills a Component role, and no product. The program's CM plan names the product as the configuration item and its parts as its components, and its baselines, change requests, and audits name the product.
- **Decision**: The product, a System record, is the configuration item and gets the CI number. A component keeps its Name and gets no number, unless the program manages it as a configuration item of its own, when its Software Kind is `CSCI` and it gets a number too.
- **Alternatives set aside**: Numbering both the product and each component, which would give every part a number no baseline or change names. Keeping the components numbered, which would read the program's plan against its own words.
- **Consequences**: `cm cmdb records check` names each System that is not retired and has no CI Number alias. A data folder from before the change has its numbers on components, and those stay as they are, since a number is issued once. The constitution is unchanged, since it does not state the level.

## Account Beside The Typed Name


- **Context**: A decision recorded with a command kept the name typed after an option such as `--by` or `--agent`. The person at the keyboard can type any name, and the rule that two people handle a transfer compared typed names.
- **Decision**: Each record keeps, beside each name a command writes, the account signed in to the computer that ran the command. A transfer's approval is refused from the account that made the request.
- **Alternatives set aside**: One account field for each row, which loses the first account when a later command withdraws the decision. A separate table of accounts, which each report would join. A review command for the reviewer, which adds a step to each transfer for a check the approval gives.
- **Consequences**: Two people who share an account still read as one. A transfer's reviewer runs no command, so the reviewer's name stays the record of the review. Rows recorded before the change have a blank account.
