# Find The Next Step

See which pages of this manual the workspace folder shows done, and which page to open next. The configuration management lead does this on coming back to a workspace folder, and after each page done for the first time, from the First Use section of [Tasks](../Tasks.md) to the release pages. The command checks the pages in the order Tasks gives, which this page calls the walk. It reads the workspace folder and the terminal's environment, and without `--run` it changes no file. [Begin Again In The Same Folder](Begin-Again-In-The-Same-Folder.md) covers emptying the folder to start over.

## Prerequisites

- The kit installed, and its environment active in the terminal, as [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md) gives. Without a workspace folder, the command names Set Up The Settings File as the next page.
- For the next page to be one that reads the server, the token set in the terminal, as [Make A Personal Access Token](Make-A-Personal-Access-Token.md) gives.

## Steps

1. Go to the workspace folder. `<workspace-folder>` is the folder Set Up The Settings File made.

   PowerShell:

   ```powershell
   cd <workspace-folder>
   ```

   Bash:

   ```bash
   cd <workspace-folder>
   ```

2. List the pages done and the next page.

   PowerShell:

   ```powershell
   cm record resume
   ```

   Bash:

   ```bash
   cm record resume
   ```

   The kit prints a table with a row for each page the folder shows done, in the order of [Tasks](../Tasks.md). The `Shown by` column says what in the folder shows it, such as the time of the latest load. A row whose `State` is `findings` is a page whose check found rows for you to act on, such as a commit with no approved change. The walk goes on past it, and the row names the page to read. Under the table the kit prints `Next:` with the title of the first page not done, `Page:` with the title again and, where you have made the filled copy of the manual as [Fill The Manual With Your Values](Fill-The-Manual-With-Your-Values.md) gives, the page's path in that copy, and `Run:` with its command where the kit has one. A release page's command has the newest tag in place of `<tag>`.

   The walk has the release pages of every kind of release. Where the settings file's `release.leave_out` section names pages for the newest tag's type, the walk shows each of them with the state `left out` and `not taken by <type> releases`, and `Next:` names the page after it. [Releases](../Concepts/Releases.md) says under Order Of Work which pages each kind usually takes, and [Settings File](../Reference/Settings-File.md) gives the section under Release Pages Left Out. Without the section, `Next:` can name a page the release in hand does not take, such as Record Scan Results And The Promotion Decision for an engineering release.

   A row for one of the pipeline engineer's pages reads `build <number>, read from the evidence store`. The build is the newest pull request build whose ATC run the folder collected, which can be a build from work done before you set up the folder.

3. Open the page the `Next:` line names and do it. Where the `Run:` line has a command that needs no value of yours, you can have the kit run it.

   PowerShell:

   ```powershell
   cm record resume --run
   ```

   Bash:

   ```bash
   cm record resume --run
   ```

   The kit prints `Running:` and the command, then what that command prints. Where the next page needs a value from you, or is done on the server's web pages or in a repository, the kit prints the page and runs no command.

4. Run the listing again after each page, until the next page is one you are not ready for.

   PowerShell:

   ```powershell
   cm record resume
   ```

   Bash:

   ```bash
   cm record resume
   ```

   The table gains a row for the page you did, and `Next:` names the page after it.

## Check

Where the next page reads the server and the terminal has no token, the kit adds the line `Set <token-variable> first, as Make A Personal Access Token shows`. Set the token, then run the command again.

The command exits 0 when each page it checks is done or left out, and 1 while a page is not done or has findings. The last line reads `Each step of the walk is done` once no page is left, and `Each step of the walk is done, with findings open` where a row reads `findings`.

The line `Not seen from this folder` names pages done on the server or in a build, whose result the folder cannot show, such as the deployment gate. Check those on their own pages.

The line `Other work in the store` comes after the walk. It names the work of [Tasks](../Tasks.md) that you take up when you need it, such as transfers, each with the count of records the store has for it. Warehouse is named without a count, where the settings file has its section. The next page is always a page of the walk. The table says what each count takes in, and `cm record status` gives the count of each record type.

| Name | Count |
| --- | --- |
| `Site expectations` | The site systems of the expected sheet |
| `Installs` | The installs the sites reported |
| `Documents` | The document revisions, reviews, submissions, and contract deliverables together |
| `Transfers` | The transfers requested |
| `Receipts` | The library receipts recorded |
| `Shared Services` | The services in the register |
| `Map rows` | The rows of the file to component map, which [Fix The File To Component Map](Fix-The-File-To-Component-Map.md) loads. The interfaces are not counted |
| `Component lists` | The component lists produced, and after `marks` the components marked as not affected |

A folder set up with `--name` and `--network` alone, such as the folder of a network that only receives transfers, has no server, and its walk has one page, Set Up The Settings File. The kit prints that row and `This folder has no server; the walk is for a folder with one`, then the other work in its store, and exits 0.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `Settings file <workspace-folder>/settings.toml is not valid TOML` | The settings file has a fault | Correct the line the message names, as [Set Up The Settings File](Set-Up-The-Settings-File.md) gives under Failures |
| `is not a record store`, or `is a folder` | The file named `record.db` is not a store the kit made | Move it away, then run `cm record create` |
| `Run: cm record create` on Set Up The Settings File | The folder has no store, or the store was made by an earlier version of the kit and lacks a table or a column | Run `cm record create`, as [Apply A Model Change](Apply-A-Model-Change.md) gives |
