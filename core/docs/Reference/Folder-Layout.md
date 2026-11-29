# Folder Layout

This page gives the folder that keeps each kit's files and each workspace's files. The configuration management lead and the pipeline engineer look a folder up here while they install or configure a kit. It expects the computer set up. See [Computer](../Installation/Computer.md). After reading it, you can find the folder that keeps a kit's or a workspace's files.

The manuals take these folders as the default. A folder placeholder that the settings files leave out fills from this table, so a filled manual names these folders where you keep them. To keep another layout, use your own folders in place of these, and give each one a line in the `manual` section. See Section's File on [Filled Manuals](../Installation/Filled-Manuals.md). Keep the workspace folders outside the clones, so that Git does not offer a store for a commit. Keep the folders on a disk of the computer. A folder on a network drive, or one that a file sync program copies elsewhere, slows Git down and can lock the kit's store.

| Folder | Contents | Placeholder |
| --- | --- | --- |
| `C:\cm\kits\cm-kit` | cm-kit's clone, with its manual in `docs` and the CMDB module in `cmdb` | `<kit-repository>` |
| `C:\cm\kits\atcv1` | The clone of the additions to ATC | `<additions-clone>` |
| `C:\cm\kits\atc` | Your clone of ATC from ATC's GitLab, which the build of your ATC reads | `<atc-source>` |
| `C:\cm\kits\cm-wheels` | cm-kit's wheel, the CMDB module's, and the wheels they need | `<wheel-folder>` |
| `C:\cm\kits\atc-wheels` | ATC's wheels and the additions' wheel | `<atc-wheel-folder>` |
| `C:\cm\env\kit-env` | The Python environment cm-kit and the CMDB module run in | `<kit-env>` |
| `C:\cm\env\atc-env` | The Python environment ATC runs in | `<atc-env>` |
| `C:\cm\projects` | Each repository's clone and the two workspaces | `<projects-folder>` |
| `C:\cm\projects\cm-workspace` | cm-kit's workspace | `<workspace-folder>` |
| `C:\cm\projects\cmdb-workspace` | The CMDB module's workspace | `<cmdb-workspace-folder>` |
| `C:\cm\agent` | The build agent, on the computer that runs one. A short path, since a build makes deep folders under it | `<agent-folder>` |
| `C:\cm\evidence` | The evidence store ATC's pipeline keeps its runs in | `<evidence-store>`, which the settings file's `atc` section names |
| `C:\cm\dml` | The definitive media library, where each release's media is kept. The CMDB module's settings file names it in its `library` section. See Release Kinds on [Concepts](../User-Guide/cm-kit/Concepts.md) | `<dml-folder>` |
