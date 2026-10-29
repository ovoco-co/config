# Build The Delivery Bundle

Build one file with the source and its history as of a release tag, to deliver with the release. Where a release is delivered with its source, the configuration management lead does this after the release's media is recorded, as [Record And Verify Media](Record-And-Verify-Media.md) gives. The file is a Git bundle, which Git can clone from like a repository. It goes beside the media folder, and `cm document bundles` lists it with its checksum. [Document](../Overviews/Document.md) describes the module.

## Prerequisites

- The workspace folder with its settings file and store, and the terminal in that folder. [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) says under Later Terminals what a terminal you open later needs. The `cm` commands need no token.
- Git on the computer.
- A clone of the repository on the computer. Where you have none, make one with `git clone <collection>/<project>/_git/<repository> <clone-folder>`. Those three values are the `collection`, `project`, and `repository` lines of your settings file, and `<clone-folder>` is a folder that does not exist yet. The branch the clone is on does not matter, since the bundle is made from the tag.
- A personal access token with the scope Code (Read), for the fetch and the clone, where Git does not sign in with your Windows account, as on a Linux computer. Where Git signs in with your Windows account, you need no token. The token is in the variable the settings file's `token_variable` line names, `CM_TOKEN` unless it names another. [Server Connection Faults](../Reference/Server-Connection-Faults.md) says under Token For Git how Git sends it.

## Steps

1. Fetch the tags into the clone, so it has the release's tag. `<clone-folder>` is the folder of the clone, and `<token-variable>` is the variable your token is in. The first line turns the token into the header Git sends. Where Git signs in with your Windows account, leave out the first line and the `-c` option.

   PowerShell:

   ```powershell
   $pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
   git -c http.extraHeader="Authorization: Basic $pair" -C <clone-folder> fetch --tags origin
   ```

   Bash:

   ```bash
   pair=$(printf ':%s' "$<token-variable>" | base64 -w0)
   git -c http.extraHeader="Authorization: Basic $pair" -C <clone-folder> fetch --tags origin
   ```

   Git prints the tags it brought, or no line where the clone had them, and asks for no password.

2. See where the bundle would go. `<tag>` is the release's tag.

   PowerShell:

   ```powershell
   cm document bundle <tag> --repository <clone-folder> --dry-run
   ```

   Bash:

   ```bash
   cm document bundle <tag> --repository <clone-folder> --dry-run
   ```

   The kit prints `Bundle of`, the tag, and `to build`, then `Dry run: nothing written`, then the path of the file under `output/bundles` in the workspace folder. Where the tag has files kept with Git Large File Storage, it prints the `Outside the bundle:` lines as well.

3. Build the bundle.

   PowerShell:

   ```powershell
   cm document bundle <tag> --repository <clone-folder>
   ```

   Bash:

   ```bash
   cm document bundle <tag> --repository <clone-folder>
   ```

   The kit has Git write the bundle and verify it. It prints `Bundle of`, the tag, and `built`, then the file's path and its SHA-256 checksum. Where the tag has files kept with Git Large File Storage, the kit prints `Outside the bundle:` and their paths. The Large Files section gives the steps for them.

4. Copy the bundle file to the folder or the disc you hand over. Put it beside the media folder, not inside it. The media record lists the media's files alone, so a copy of the media with the bundle in it reads `not listed` in the check of [Record And Verify Media](Record-And-Verify-Media.md). Give the bundle's checksum, which the build printed, to the person who receives it. That person works out the checksum of the file they received and compares the two. In PowerShell `Get-FileHash <bundle-file>` prints it, and in Bash `sha256sum <bundle-file>` does. Capital and small letters do not matter in the comparison.

## Check

List the bundles.

PowerShell:

```powershell
cm document bundles
```

Bash:

```bash
cm document bundles
```

The kit prints one row for a bundle, with the tag, the commit the tag marks, and `intact` in the `Result` column. The command exits 1 when a bundle file reads `altered` or `missing`.

To try the bundle, clone from it into a new folder. `<bundle-file>` is the path of the bundle, and `<new-folder>` is a folder that does not exist yet. The `--branch` option names the tag, since the bundle has the tag and no branch.

PowerShell:

```powershell
git clone --branch <tag> <bundle-file> <new-folder>
```

Bash:

```bash
git clone --branch <tag> <bundle-file> <new-folder>
```

Git prints `Cloning into`, then a note that the folder is at the tag and on no branch. The new folder has the source as of the tag.

Building the bundle of a tag again replaces the file and the record. The kit names the file by the tag, with a dash in place of a slash. Where that gives the filename of another tag's bundle, the kit refuses and names the other tag.

## Large Files

A repository can keep some files, such as images, with Git Large File Storage. A bundle has a short pointer for such a file and leaves the file itself out. The bundle command names those files under the line `Outside the bundle:`. Deliver them beside the bundle with these steps. Both computers need Git Large File Storage installed.

1. On your computer, fetch the tag's large files into the clone and pack them into one archive. `<tag>` is the release's tag. `<objects-file>` is the path of the archive, which ends in `.tar`. Put it beside the bundle in the folder you hand over, under a name such as the tag followed by `-lfs.tar`.

   PowerShell:

   ```powershell
   git -C <clone-folder> lfs fetch origin <tag>
   tar -cf <objects-file> -C <clone-folder>\.git\lfs objects
   ```

   Bash:

   ```bash
   git -C <clone-folder> lfs fetch origin <tag>
   tar -cf <objects-file> -C <clone-folder>/.git/lfs objects
   ```

   The fetch prints `Fetching reference`, then the tag, and ends. The `tar` command prints no line.

   Where the fetch repeats a warning about sign-in and does not end, stop it with Ctrl+C. Git Large File Storage has found no sign-in for the server, as happens with a server reached over `http`. Run the fetch again with your token in a header, as the step that fetches the tags does. `<token-variable>` is the variable your token is in.

   PowerShell:

   ```powershell
   $basic = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":" + $env:<token-variable>))
   git -c http.extraHeader="Authorization: Basic $basic" -C <clone-folder> lfs fetch origin <tag>
   ```

   Bash:

   ```bash
   basic=$(printf ':%s' "$<token-variable>" | base64 -w0)
   git -c http.extraHeader="Authorization: Basic $basic" -C <clone-folder> lfs fetch origin <tag>
   ```

2. Copy the archive to the folder or the disc you hand over, beside the bundle and outside the media folder. The kit keeps no record of the archive, so work out its checksum as the step above does for the bundle, and give both checksums to the person who receives them. Where the files cross between networks, the transfer's manifest lists the archive with its hash, as [Request And Record A Transfer](Request-And-Record-A-Transfer.md) gives.

3. On the receiving computer, clone from the bundle with the large files left as pointers, unpack the archive into the new clone, and have Git put the files in place.

   PowerShell:

   ```powershell
   $env:GIT_LFS_SKIP_SMUDGE = "1"
   git clone --branch <tag> <bundle-file> <new-folder>
   New-Item -ItemType Directory -Force <new-folder>\.git\lfs
   tar -xf <objects-file> -C <new-folder>\.git\lfs
   git -C <new-folder> lfs checkout
   ```

   Bash:

   ```bash
   export GIT_LFS_SKIP_SMUDGE=1
   git clone --branch <tag> <bundle-file> <new-folder>
   mkdir -p <new-folder>/.git/lfs
   tar -xf <objects-file> -C <new-folder>/.git/lfs
   git -C <new-folder> lfs checkout
   ```

   Git prints `Checking out LFS objects`, and each large file in the new folder has its full contents. `git -C <new-folder> status` then reports no change.

Without these steps, the clone in the Check section stops with `smudge filter lfs failed` on a computer that has Git Large File Storage, and leaves pointer files on one that lacks it.

The archive has each large file the clone has fetched, which includes the files as of the tag. A version of a file that the clone has not fetched is outside it.

These steps ran with a repository on a server, and the bundle and the archive copied to a folder with no connection to that server, in both shells.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `<clone-folder> is not a Git repository` | The path is wrong, or the folder is no clone | Give the folder of a clone |
| `Tag <tag> is not in the repository at <clone-folder>` | The clone has not fetched the tag, or the tag is misspelled | Fetch the tags into the clone, as the step that fetches them shows |
| `git is not on the path` | Git is missing from the computer, or from this terminal's path | Install Git, or open a terminal that finds it |
| `smudge filter lfs failed`, from the clone | The repository keeps files with Git Large File Storage, and the bundle has only their pointers | Follow the Large Files section |
| `Tag <tag> marks`, then two commits, one `in the record` and one `in the clone` | The tag was moved on the server after the clone fetched it or after the tag load read it | Run the fetch in the first step again, then the tag load, and build again |
