# Record And Verify Media

Record the files of a release's media with a hash of each, and check a copy of the media against that record before it ships. The configuration management lead does this when the build engineer names the media folder. Where the release moves to another network, the lead then gathers its files for the transfer. A hash is a SHA-256 checksum, a short value worked out from a file's contents. [Release](../Overviews/Release.md) describes the module, and [Build The Delivery Bundle](Build-The-Delivery-Bundle.md) covers the bundle of the source, which goes beside the media and not in it.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. These commands need no token.
- The release's tag in the store. [Load And Audit A Release](Load-And-Audit-A-Release.md) shows the tag load. That load needs a token.
- The media's files, alone in one folder. The media is the files the release installs from. Where the pipeline writes the build's output, the media is that output, written from the tag. Where the build writes no media, the media is the repository's files as of the tag, or the installer the build engineer makes from them by hand. The build engineer puts the files in the folder and names the folder to you.

## Steps

1. List the media's files as a dry run. `<tag>` is the release's tag, and `<media-folder>` is the folder with the media's files.

   PowerShell:

   ```powershell
   cm release media <tag> <media-folder> --dry-run
   ```

   Bash:

   ```bash
   cm release media <tag> <media-folder> --dry-run
   ```

   The kit prints `Media of`, the tag, and `to record`, then the line `Dry run: nothing written`, then one row for a file with its size and its hash.

2. Record the media.

   PowerShell:

   ```powershell
   cm release media <tag> <media-folder>
   ```

   Bash:

   ```bash
   cm release media <tag> <media-folder>
   ```

   The first line reads `Media of`, then the tag, then `recorded`.

3. Make the copies that ship, on disc or another medium.

4. Check each copy before it ships. `<copy-folder>` is the folder or the drive the copy is on.

   PowerShell:

   ```powershell
   cm release verify <tag> <copy-folder>
   ```

   Bash:

   ```bash
   cm release verify <tag> <copy-folder>
   ```

   The kit prints one row for a file, with its recorded hash under `Hash before`, its hash on the copy under `Hash after`, and a result. The last line reads `Result: intact`.

5. Where the release moves to the network it ships from, gather its files in one folder for the requester. The folder has the media folder you recorded, the bundle where the release is delivered with its source, and the release's reports. The release's reports are the reports in `output/reports` with the release's tag in their file names, which are the release contents and the trace reports you produced for that tag. Tell the requester where the folder is. [Request And Record A Transfer](Request-And-Record-A-Transfer.md) moves that folder.

## Check

`cm release verify` exits 0 for `Result: intact` and 1 for `Result: differs`. A copy ships only when it reads intact.

| Result | Meaning |
| --- | --- |
| `intact` | The file on the copy has the recorded hash |
| `altered` | The file's contents differ from the record. Make the copy again |
| `missing` | The record lists the file, and the copy lacks it |
| `not listed` | The copy has a file the record does not list. Remove it, or record the media again if the media changed. A bundle copied into the media folder reads this way, so move it beside the media folder, as [Build The Delivery Bundle](Build-The-Delivery-Bundle.md) gives |

Recording the media of a tag again replaces the earlier record of that tag.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Tag <tag> is not in the store; run cm record load tags` | The tag load has not read the release's tag | Run the tag load |
| `No folder: <media-folder>`, or `No file in <media-folder>` | The folder path is wrong, or the folder is empty | Correct the path |
| `No media is recorded for <tag>` | The verify command ran before the media was recorded | Record the media |
| `No folder: <copy-folder>` | The path of the copy is wrong | Correct the path. The kit checks no file |
