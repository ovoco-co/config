# Definitive Media Library

The definitive media library, the DML, is the set of folders where the team keeps the controlled copy of each version it delivers and each piece of software it receives. This page says which tier of the library a release goes in, how the folders are laid out, and which records say what each folder has. The configuration management lead keeps the DML. [Record And Verify Media](../Tasks/Record-And-Verify-Media.md) puts a release in it, and [Record A Library Receipt](../Tasks/Record-A-Library-Receipt.md) puts received software in it.

## Tiers

The library has tiers of software configuration management (SCM), and each one has more control than the one below it. CMDB-kit's Library Tier lookup names them.

The Developer Storage Area is a developer's own working area, on the developer's computer and in the feature branches. The developer controls it.

The Software Development Library is the integration branch in version control. The development team controls it, and a change reaches it through a pull request.

The SCM Baseline Library has the work products under configuration control, apart from the people who made them. Only the configuration management analysts write to it, and a copy leaves it on the configuration control board's direction.

The SCM Master Library has the versions the program approved for formal delivery to the customer. Only the configuration management analysts write to it, and a change to it needs an approved change request.

The two lower tiers are in version control. The DML is the two upper tiers, and a document library beside them.

## Releases In The Tiers

A version that leaves the team goes into the DML, so the team can say which version each receiver has and check a copy against the record. The release's kind decides its tier. [Releases](Releases.md) describes the kinds under Release Kinds.

The releases the customer receives go in the master library. Those are the formal releases, which are the post, final, and maintenance releases. The partner releases built from them and the updates the sites install go there too. An engineering release and a patch release leave the team without being formal deliveries, and go in the baseline library. Software another organization sent goes in the baseline library too. A build with no tag stays out of the DML.

## Folders

The DML has one folder for each product. `<dml-folder>` is the folder of the DML, and `<product>` is the product's short name, both of which the configuration management lead gives. A release's folder is named for its tag, since the kit names each release by its tag and a rebuild gets a tag of its own. The drawing gives the folders, with one release folder shown in full.

```text
<dml-folder>\<product>\
├── scm-master-library\                the SCM Master Library
│   └── <tag>\                         one formal release
│       ├── build\                     the media, which cm release media records
│       ├── <zip-file>                 the zip of build, as it goes to a receiver
│       ├── SHA256SUMS.txt             the hashes of the files that go out
│       ├── <tag>.bundle               the source and its history, where the source is delivered
│       ├── <tag>-lfs.tar              the large files the bundle leaves out, where there are any
│       ├── sbom\                      the software bill of materials the media build wrote
│       ├── docs\                      the documents the release delivers, as they shipped
│       ├── components\                a folder for each component build, named for its version
│       ├── certifications\            the scans, the exceptions, and the accreditation papers
│       ├── reports\                   the release's reports and the audit's evidence files
│       └── release-notes.md
├── scm-baseline-library\              the SCM Baseline Library
│   ├── releases\
│   │   └── <tag>\                     an engineering or patch release, laid out as above
│   └── received\
│       └── <reference>\               one library receipt, named for its reference
├── docs\                              the document library
│   ├── <category>\                    such as specifications, design, configuration, or operations
│   │   ├── current\                   the approved revision of each document
│   │   └── archive\                   the revisions a later revision superseded
│   └── drafts\                        working drafts and the PDFs for review
└── intake\                            the files that wait for their checks
```

The media is the folder `build`, and the kit records its files. A copy goes to a receiver as one zip of that folder, on a CD or by an electronic transfer, with the hash file, the bundle, and the `reports` and `docs` folders beside it. The record keeps the folder and not the zip, since the bill of materials lists the files inside the media and `cm release sbom <tag> --media` compares them with the record.

The bundle and the zip go beside `build`, not in it. The media record lists the media's files alone, so a file added to `build` after the record reads `not listed` when a copy is checked.

## Document Library

A controlled document's drafts go in `drafts`. The board approves a revision, and its file goes in the `current` folder of its category, where the records owner registers it, as [Register A Document Revision](../Tasks/Register-A-Document-Revision.md) gives. A release copies the revisions it delivers into its own `docs` folder.

A later revision moves the earlier one from `current` to `archive`. A revision stays in `archive` until the team moves it to long-term storage. The register keeps each file's path, so after a move the records owner writes the new path in the revisions sheet and loads it again, as [Register A Document Revision](../Tasks/Register-A-Document-Revision.md) gives. The kit checks that the file is the one registered, takes the new path, and names the revision on the report's `Moved` line.

## Records Of The DML

CMDB-kit keeps the records that say what each folder has. A Version record's `dmlPath` names the folder of a release. A Library Item record names an artifact accepted into the library, with its place and its checksum. It keeps the result of each intake check, and the person who accepted the item. Its distribution status reads `Held` until the item passes its last check, then `Releasable`, then `Distributed` once a copy has gone, or `Withdrawn`. An Information record's `dmlPath` names the place of a document revision.

A Baseline record names the versions and the documents that make up a baseline, and those files are already in the DML. So the DML has no folder for baselines. A product baseline's evidence goes in its release's `reports` folder, and the reports of the reviews and audits that approve a baseline go in the document library under `configuration`.

A retired release keeps its folder. Its Version record gets the day it was withdrawn, and its Library Items read `Withdrawn`, so the kits' records of it can still be checked.
