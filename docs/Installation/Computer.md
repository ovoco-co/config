# Computer

Get a Windows computer ready for the kits and ATC. You install the programs the kits rely on, check that a terminal finds them, set up Git and PowerShell, make the folders the work goes in, and clone the kits and each repository. The configuration management lead does this once on each computer that runs the kits. On Alpha this is the first page. On Bravo it comes after the receiver copied and checked the files of the first transfer, since the installers are among them. See [Closed Network](Closed-Network.md). A developer does the programs, Git, and the repository's clone, and needs no kit. A build agent is set up on [Build Agent](../Configuration/Build-Agent.md).

## Values

Type each value in place of its placeholder, without the angle brackets.

| Placeholder | Value |
| --- | --- |
| `<name>` | Your name, as Git writes it on your commits |
| `<email-address>` | Your email address, as Git writes it on your commits |
| `<cm-kit-address>` | The address of cm-kit's repository: the address of the page you read this manual from, up to the repository's name, such as the address before `/blob/` or `/tree/`. On Bravo, the folder of the copy the transfer brought |
| `<cmdb-kit-address>` | The address of CMDB-kit's repository, beside cm-kit's under the same owner, with `cmdb-kit` in place of `cm-kit`. On Bravo, the folder of the copy the transfer brought |
| `<additions-address>` | The address of the repository of the additions to ATC, beside cm-kit's under the same owner, with `atcv1` in place of `cm-kit`. On Bravo, the folder of the copy the transfer brought |
| `<atc-mirror>` | The address of the repository with ATC's source and the tags of ATC's release and of your build. The README of your additions names it under ATC |
| `<atc-release>` | The version of ATC as its maker releases it, such as `6.13.0` |
| `<atc-build>` | The version of your build of ATC, such as `6.13.0+local.2` |
| `<collection>` | The address of the collection on Azure DevOps Server, such as `https://<server>/DefaultCollection` |
| `<project>` | The project the work items and the code are in |
| `<repository>` | Each of the team's repositories, one clone for each |

## Programs

| Program | Used for | Installer |
| --- | --- | --- |
| Python 3.12 or later | The kits and ATC run on it | The Windows installer from the Python project, a file with a name like `python-3.12.10-amd64.exe`. On a computer that runs ATC, install the Python version ATC's wheel folder was downloaded for, since some of the packages ATC needs are built for one version alone. On a network with no internet, the installer comes in. See [Closed Network](Closed-Network.md). Leave the option that installs the `py` launcher selected. The launcher is the `py` command, which starts the Python you installed. Where the kits or the build agent run under a service account, install it for all users. See Installers |
| Git | Clones and commits | The Git for Windows installer, a file with a name like `Git-2.53.0-64-bit.exe`. Accept its defaults |
| Git Bash | The `Bash:` blocks of this manual | It comes with Git for Windows |
| Git Large File Storage | Repositories that keep large files outside the history | It comes with Git for Windows. Its command is `git lfs` |
| Git Credential Manager | Signs Git in to the server with your Windows account | It comes with Git for Windows |

A page of this manual shows a command for PowerShell and then for Bash. On Windows, PowerShell is the program named Windows PowerShell on the Start menu, and Bash is the program named Git Bash there. Type `bash` in PowerShell and Windows can start another program of that name, the one that belongs to the Windows Subsystem for Linux. Open Git Bash from the Start menu.

## Folder Layout

The manuals take these folders as the default. A folder placeholder that no line of a settings file gives fills from this table, so a filled manual names these folders where you keep them. To keep another layout, use your own folders in place of these, and give each one a line in the `manual` section of each settings file. See [Filled Manuals](Filled-Manuals.md). Keep the workspace folders outside the clones, so that Git does not offer a store for a commit. Keep the folders on a disk of the computer. A folder on a network drive, or one that a file sync program copies elsewhere, slows Git down and can lock the kit's store.

| Folder | Contents | Placeholder |
| --- | --- | --- |
| `C:\cm\kits\cm-kit` | cm-kit's clone, with its manual in `docs` | `<kit-repository>` |
| `C:\cm\kits\cmdb-kit` | CMDB-kit's clone, where you build its wheel | `<cmdb-kit-folder>` |
| `C:\cm\kits\atcv1` | The clone of the additions to ATC | `<additions-clone>` |
| `C:\cm\kits\atc` | ATC's source, where you build ATC | `<atc-source>` |
| `C:\cm\kits\cm-wheels` | cm-kit's wheel and the wheels it needs | `<wheel-folder>` |
| `C:\cm\kits\atc-wheels` | ATC's wheels and the additions' wheel | `<atc-wheel-folder>` |
| `C:\cm\kits\cmdb-wheels` | CMDB-kit's wheel and the wheels of the packages it installs with | `<cmdb-wheel-folder>` |
| `C:\cm\env\kit-env` | The Python environment cm-kit runs in | `<kit-env>` |
| `C:\cm\env\atc-env` | The Python environment ATC runs in | `<atc-env>` |
| `C:\cm\env\cmdb-env` | The Python environment CMDB-kit runs in | `<cmdb-env>` |
| `C:\cm\projects` | Each repository's clone and the two workspaces | `<projects-folder>` |
| `C:\cm\projects\cm-workspace` | cm-kit's workspace | `<workspace-folder>` |
| `C:\cm\projects\cmdb-workspace` | CMDB-kit's workspace | `<cmdb-workspace-folder>` |
| `C:\cm\agent` | The build agent, on the computer that runs one. A short path, since a build makes deep folders under it | `<agent-folder>` |
| `C:\cm\evidence` | The evidence store ATC's pipeline keeps its runs in | `<evidence-store>`, which the settings file's `atc` section names |
| `C:\cm\dml` | The definitive media library, as Release Kinds on [Releases](../User-Guide/Releases.md) lays it out. CMDB-kit's settings file names it in its `library` section | `<dml-folder>` |

## Program Install

### Installers

Run the Python installer, then the Git for Windows installer. On Bravo, the installers are in the arrival folder of the first transfer. Close the terminals that were open and open a PowerShell window or a Git Bash window. A terminal that was open during an install does not find the programs.

The Python installer installs for your account alone unless you choose Install for all users, and it needs no administrator for that. Its install shows in the list `py -0p` prints, with the folder it went to.

An install for your account alone registers Python for your account alone. Another account, such as a service account, then finds no Python with `py`. Where the kits or the build agent run under a service account, install Python for all users. Select Customize installation, then select Install Python for all users under Advanced Options. The installer then asks for an administrator's approval. See Service Account on [Accounts](Accounts.md).

Where the computer has an all-users Python of the same version, such as in `C:\Python314`, the installer for your account alone updates that install too. Run it as administrator, or it stops with exit code 1603 and `Error 1310`. Close each program that runs from an environment made from that Python first, since a running program stops the install as well. Environments made from your account's copy keep working after the install.

The Git for Windows installer installs for the whole computer, so Windows asks for an administrator's approval. Where Git for Windows is on the computer already, the installer takes the earlier install away and installs in the folder you choose. It keeps the options the earlier install was given, such as the editor and the line endings. It refuses a version earlier than the one installed, and a silent run then ends with no change. To go back to an earlier version, uninstall the later one from Settings, then Apps, first.

### Python

PowerShell:

```powershell
py --version
```

Git Bash:

```bash
py --version
```

The command prints `Python`, then the version, which has to be 3.12 or later.

### Git

PowerShell:

```powershell
git --version
```

Git Bash:

```bash
git --version
```

The command prints `git version`, then the version, which ends in `.windows.` and a number.

### Git Large File Storage

PowerShell:

```powershell
git lfs version
```

Git Bash:

```bash
git lfs version
```

The command prints a line that starts `git-lfs/`, then the version.

## Sign-In

Check that Git signs in through Git Credential Manager.

PowerShell:

```powershell
git config --get credential.helper
```

Git Bash:

```bash
git config --get credential.helper
```

The command prints `manager`.

## Git Identity

Git writes this name and address on your commits.

PowerShell:

```powershell
git config --global user.name "<name>"
git config --global user.email "<email-address>"
```

Git Bash:

```bash
git config --global user.name "<name>"
git config --global user.email "<email-address>"
```

The commands print no line.

## Execution Policy

### Policy In Force

The execution policy decides whether PowerShell runs a script file, and each kit's environment is activated by a script. Git Bash has no such policy, and it can ask PowerShell for the value.

PowerShell:

```powershell
Get-ExecutionPolicy
```

Git Bash:

```bash
powershell.exe -NoProfile -Command "Get-ExecutionPolicy"
```

The command prints the policy's name. With `RemoteSigned`, `Unrestricted`, or `Bypass`, PowerShell runs the activate script, and you go on to Folders. With `Restricted` or `AllSigned` it refuses the script, and you allow your own scripts, as the rest of this section gives.

The policy in force comes from the first of five scopes that sets one. `Get-ExecutionPolicy -List` prints each scope with its policy. `MachinePolicy` and `UserPolicy` come from the company's group policy, `Process` lasts for one window, `CurrentUser` is your account's, and `LocalMachine` is the computer's. A scope higher in the list wins over a lower one.

### Your Own Scripts

Where the policy refuses scripts, allow them for your own account. `RemoteSigned` runs a script made on this computer and asks for a signature on a script downloaded from elsewhere.

PowerShell:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Git Bash:

```bash
powershell.exe -NoProfile -Command "Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned"
```

The command prints no line, and `Get-ExecutionPolicy` then prints `RemoteSigned`. Where a scope above `CurrentUser` sets a policy, Windows saves your account's policy and still keeps the one above. It answers that your shell keeps its current effective execution policy, and names it. Then work in one of the ways under Execution Policy By Window.

## Folders

Make the folders of the layout. `<dml-folder>` is the folder of the definitive media library, `C:\cm\dml` in the default layout. Where you keep another layout, type your own folders in place of the four under `C:\cm`. On Bravo, the folders under `C:\cm\kits` take the wheel folders that [Closed Network](Closed-Network.md) brings in, and no clone.

PowerShell:

```powershell
New-Item -ItemType Directory -Force C:\cm\kits, C:\cm\env, C:\cm\projects, C:\cm\evidence, <dml-folder>
```

Git Bash:

```bash
mkdir -p /c/cm/kits /c/cm/env /c/cm/projects /c/cm/evidence <dml-folder>
```

PowerShell lists the folders. Bash prints no line.

## Clones

### Kits

Do this on Alpha.

Clone cm-kit, CMDB-kit, and the additions to ATC into the folders of the layout. Where you keep the clones in other folders, give each a line in the `manual` section of cm-kit's settings file, so each later page names the folder you cloned into. See [Filled Manuals](Filled-Manuals.md). Where a kit is cloned already, skip its line. Bravo has no clone of the kits, since it installs them from wheel folders.

PowerShell:

```powershell
git clone <cm-kit-address> <kit-repository>
git clone <cmdb-kit-address> <cmdb-kit-folder>
git clone <additions-address> <additions-clone>
```

Git Bash:

```bash
git clone <cm-kit-address> <kit-repository>
git clone <cmdb-kit-address> <cmdb-kit-folder>
git clone <additions-address> <additions-clone>
```

Git prints `Cloning into` and the folder for each.

### ATC Source

Clone ATC's source code, which [Kits](Kits.md) builds ATC's wheels from. The clone needs the tags of ATC's release and of your build. Both are in the repository at `<atc-mirror>`, whose address the README of your additions gives under ATC. Bravo has no clone of ATC, since it installs ATC from the wheel folder the transfer brings.

PowerShell:

```powershell
git clone <atc-mirror> <atc-source>
git -C <atc-source> tag -l "v<atc-release>*"
```

Git Bash:

```bash
git clone <atc-mirror> <atc-source>
git -C <atc-source> tag -l "v<atc-release>*"
```

Git prints `Cloning into` and the folder, then the tag list names `v<atc-release>` and `v<atc-build>`. Where `v<atc-build>` is missing from the list, the address is not the one the README of your additions gives.

ATC keeps its pictures in Git Large File Storage, and a mirror can lack one. The clone then ends with `smudge filter lfs failed` and `Clone succeeded, but checkout failed`, and the folder has no files. The build needs no picture. Keep the pointer files and check the files out again.

PowerShell:

```powershell
git -C <atc-source> config lfs.fetchexclude "*"
git -C <atc-source> lfs install --skip-smudge --local
git -C <atc-source> checkout -f HEAD
git -C <atc-source> status
```

Git Bash:

```bash
git -C <atc-source> config lfs.fetchexclude "*"
git -C <atc-source> lfs install --skip-smudge --local
git -C <atc-source> checkout -f HEAD
git -C <atc-source> status
```

The second command prints `Updated Git hooks.` and `Git LFS initialized.` The last prints `nothing to commit, working tree clean`.

Where you have a copy of ATC's source already, fetch the tags into it in place of the clone, then list them.

PowerShell:

```powershell
git -C <atc-source> fetch <atc-mirror> --tags
git -C <atc-source> tag -l "v<atc-release>*"
```

Git Bash:

```bash
git -C <atc-source> fetch <atc-mirror> --tags
git -C <atc-source> tag -l "v<atc-release>*"
```

The fetch prints `[new tag]` and the tag for each tag your copy lacked, and the list names `v<atc-release>` and `v<atc-build>`.

### Repositories

Do this on both networks.

Clone each of the team's repositories, once for each, with its name in place of `<repository>`. `<projects-folder>` is the folder of the clones and the workspaces, `C:\cm\projects` in the default layout. The kit reads each, and the builds check each out. A clone is for the tasks that work in the repository's files on this computer: the delivery bundle is made from it, the decisions file is committed in it, and the developer's and the pipeline engineer's work is committed in it. The loads and the reports read the server and the workspace folder, and no clone.

PowerShell:

```powershell
git clone <collection>/<project>/_git/<repository> <projects-folder>\<repository>
```

Git Bash:

```bash
git clone <collection>/<project>/_git/<repository> <projects-folder>/<repository>
```

Git prints `Cloning into`, then the clone's folder, then its progress. It asks for no password, since Git Credential Manager signs in with your Windows account. Where the server's address starts with `http`, Git also prints a warning line about it and goes on. On a computer without Git Credential Manager, pass a token in the command's header, and the clone keeps no token. See Token For Git on [Server Connection](../Troubleshooting/Server-Connection.md).

Git leaves the clone on the repository's default branch. A task that commits starts a branch of its own first. A developer checks out the branch the work goes on before changing a file. See Branch Checkout under Developer Work on [Development](../User-Guide/Development.md).

## Execution Policy By Window

Where the computer's policy stays at `Restricted`, you have two ways to work.

Allow scripts in the one PowerShell window you have open. The setting ends when you close the window. In Git Bash, activate an environment with its own script, which no policy stops.

PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Git Bash:

```bash
source <kit-env>/Scripts/activate
```

The PowerShell command prints no line, and `<kit-env>\Scripts\Activate.ps1` then runs in that window. In Git Bash the prompt gains the environment's name in brackets.

The other way needs no script. Run a kit by its full path, such as `<kit-env>\Scripts\cm` in place of `cm`, or `<cmdb-env>\Scripts\cmdb` in place of `cmdb`. That file is a program, and the policy governs scripts alone. `<kit-env>\Scripts\cm --version` prints the kit's version in a window whose policy is `Restricted`.

## Examples

On the development computer, the Python and Git for Windows installers ran on a computer that had both. The computer had an all-users Python 3.14 in `C:\Python314`. The Python installer for one account, run without administrator rights, stopped with exit code 1603 and this error from Windows Installer.

```text
Error 1310. Error writing to file: C:\Python314\python314.dll
```

Run as administrator, the same installer exited 0. `py -0p` then listed the all-users install as the 3.14 default, and the environments made from the account's own copy kept working.

```text
 -V:3.14 *        C:\Python314\python.exe
```

The Git for Windows installer, run as administrator, exited 0. The folders and the clones were there already. The checks of each section then ran in a PowerShell window and in Git Bash, and the two windows printed the same lines.

```text
PS C:\cm> py --version
Python 3.14.3
PS C:\cm> git --version
git version 2.53.0.windows.1
PS C:\cm> git lfs version
git-lfs/3.7.1 (GitHub; windows amd64; go 1.25.1; git b84b3384)
PS C:\cm> git config --get credential.helper
manager
PS C:\cm> Get-ExecutionPolicy
RemoteSigned
```

`Get-ExecutionPolicy -List` showed `RemoteSigned` for `CurrentUser` and `Undefined` for the four other scopes. The command of Folders listed the five folders, which were there already, and changed none. Bash's `mkdir -p` printed no line. `git -C <atc-source> tag -l "v6.13.0*"` listed `v6.13.0`, `v6.13.0+local.1`, and `v6.13.0+local.2`.

The steps of Execution Policy By Window ran in a window started with `powershell.exe -ExecutionPolicy Restricted`, which sets the `Process` scope.

```text
Get-ExecutionPolicy: Restricted
File C:\cm\env\kit-env\Scripts\Activate.ps1 cannot be loaded because running scripts is disabled on this system.
PS> C:\cm\env\kit-env\Scripts\cm --version
cm 0.4.0
PS> Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
PS> Get-ExecutionPolicy
RemoteSigned
```

`Activate.ps1` then ran, and `Get-Command cm` named `C:\cm\env\kit-env\Scripts\cm.exe`. In Git Bash, `source /c/cm/env/kit-env/Scripts/activate` set `VIRTUAL_ENV` to `/c/cm/env/kit-env`.

The check of the repository's clone, in `C:\cm\projects\CM-System`, printed `On branch DevMaster` and `Your branch is behind 'origin/DevMaster' by 1 commit, and can be fast-forwarded.` In `C:\cm\projects\Route-Planner`, whose branch `Route-Planner-Dev` was checked out without a branch on the server to follow, it printed the branch and `nothing to commit, working tree clean`, with no line about the server. `git branch -u origin/Route-Planner-Dev` printed `branch 'Route-Planner-Dev' set up to track 'origin/Route-Planner-Dev'.`, and the check then printed `Your branch is behind 'origin/Route-Planner-Dev' by 1 commit, and can be fast-forwarded.`

Your Own Scripts ran from an account policy set to `Restricted`, in windows with no `Process` policy. The command printed no line and exited 0, and a window opened afterward printed `RemoteSigned`. The Bash block did the same in Git Bash. Run from a window whose `Process` scope was `Bypass`, the command saved the account's policy and exited 1 with the override message.

```text
Set-ExecutionPolicy : Windows PowerShell updated your execution policy successfully, but the setting is overridden by
a policy defined at a more specific scope.  Due to the override, your shell will retain its current effective
execution policy of Bypass. Type "Get-ExecutionPolicy -List" to view your execution policy settings.
```

The two commands of Git Identity, given the name and address the account had, printed no line in PowerShell and in Git Bash. `git config --global --get user.name` and `git config --global --get user.email` then printed them, one line each.

The clone commands of Kits, run where the clones were already, each stopped with `fatal: destination path` and the folder, then `already exists and is not an empty directory.` The fetch of ATC Source's tags from `<atc-mirror>` stopped in a window with no sign-in to that server. With `GCM_INTERACTIVE=never` set, Git printed `Cannot prompt because user interactivity has been disabled.` and `could not read Username`, and exited 128. The tag list of the copy then named `v6.13.0`, `v6.13.0+local.1`, and `v6.13.0+local.2`.

The clone of Repositories ran for a repository the computer had no clone of, in PowerShell.

```text
PS C:\cm\projects> git clone <collection>/Mission-Planning/_git/Mission-Planning C:\cm\projects\Mission-Planning
Cloning into 'C:\cm\projects\Mission-Planning'...
warning: use of unencrypted HTTP remote URLs is not recommended; see https://aka.ms/gcm/unsaferemotes for more information.
PS C:\cm\projects> git -C C:\cm\projects\Mission-Planning status
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean
```

Git asked for no password. The folder was deleted and the Bash block cloned it again, with `Cloning into 'C:/cm/projects/Mission-Planning'...` and the same status. A second clone into the folder stopped with `already exists and is not an empty directory.`

## Check

Open a PowerShell window you have not used, and a Git Bash window. In each, `py --version`, `git --version`, and `git lfs version` print a version. `C:\cm` has the folders `kits`, `env`, `projects`, and `evidence`. On Alpha, `C:\cm\kits` has the clones of cm-kit, CMDB-kit, the additions, and ATC's source. This command in the repository's clone prints the branch you are on.

PowerShell:

```powershell
git -C <projects-folder>\<repository> status
```

Git Bash:

```bash
git -C <projects-folder>/<repository> status
```

Git prints `On branch`, then the branch's name, then whether the clone is up to date with the server. A branch that follows no branch on the server gets no line about the server. Run `git branch -u origin/<branch>` in the clone, with the branch's name in place of `<branch>`, to make it follow the server's branch. Git prints `set up to track` and the server's branch.

## Troubleshooting

| Message | Cause | Fix |
| --- | --- | --- |
| `py is not recognized`, or `py: command not found` in Git Bash | Python is absent, was installed without the launcher, or the terminal was open during the install | Open a terminal after the install. Run the installer again and select the `py` launcher |
| `py --version` prints a version before 3.12 | An earlier Python is the one the launcher starts | Install Python 3.12 or later. `py -0p` lists the versions the launcher finds |
| `Error 1310. Error writing to file:`, then `python314.dll` in the all-users Python's folder, and exit code 1603 | The computer has an all-users Python of that version, and the installer, run without administrator rights, updates it too. A program that runs from one of its environments also stops the install | Close the programs that run from that Python's environments, and run the installer as administrator |
| `No installed Python found!`, from `py` run as another account, such as the build agent's service account | Python was installed for one account alone, so it is registered for that account alone | Install Python for all users. See Installers. On a build agent, see Python Registration on [Build Agent](../Configuration/Build-Agent.md) |
| `git is not recognized` | Git is absent, or the terminal was open during the install | Open a terminal after the install |
| The Git for Windows installer asks `Do you really want to downgrade`, or a silent run leaves the installed Git as it was | A later Git for Windows is installed | Keep the later version, or uninstall it from Settings, then Apps, and run the earlier installer |
| `git: 'lfs' is not a git command` | Git Large File Storage is absent | Run the Git for Windows installer again with Git LFS selected |
| `git config --get credential.helper` prints no line | Git has no credential helper, so it asks for a user name and password | Run `git config --global credential.helper manager` |
| `Activate.ps1 cannot be loaded because running scripts is disabled on this system` | The execution policy is `Restricted` | Set the policy for your account under Execution Policy, or use a way under Execution Policy By Window |
| `Set-ExecutionPolicy` answers that the setting is overridden by a policy defined at a more specific scope, or that access is denied | A policy for the whole computer is set | Use a way under Execution Policy By Window |
| The Bash blocks of a page fail in a window that `bash` opened from PowerShell | That `bash` is the Windows Subsystem for Linux, which is another computer as far as paths and programs go | Open Git Bash from the Start menu |
| `smudge filter lfs failed`, then `Clone succeeded, but checkout failed` | The server you cloned from lacks a file that Git Large File Storage keeps | For ATC's source, run the commands under ATC Source. For another repository, see Large Files on [Server Connection](../Troubleshooting/Server-Connection.md) |
| `could not read Username`, after `Cannot prompt because user interactivity has been disabled` | The server asks for a sign-in, and the window lets Git Credential Manager show no sign-in window | Unset `GCM_INTERACTIVE` and `GIT_TERMINAL_PROMPT`, run the command again, and sign in to the server in the window it opens |
| The clone stops with a message, or asks for a password | The sign-in, a certificate, or a proxy | Find the message on [Server Connection](../Troubleshooting/Server-Connection.md) |
| `destination path ... already exists and is not an empty directory` | The clone was made before | Pull in the clone, or remove the folder and clone again |
