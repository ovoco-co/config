# Set Up A Windows Computer

Get a Windows computer ready for the kit. You install the programs the kit and its pages rely on, check that a terminal finds them, make the folder your work goes in, and let PowerShell run the kit's activate script. A person who is to run the kit does this once on a computer, before [Install The Kit From A Folder](Install-The-Kit-From-A-Folder.md). A developer does it once too, for Python, Git, and the clone, before [Set Up ATC On Your Workstation](Set-Up-ATC-On-Your-Workstation.md), and needs no install of the kit. The steps about the execution policy serve the kit's activate script, which the ATC setup does not use. A build agent has a page of its own, [Set Up A Build Agent](Set-Up-A-Build-Agent.md).

## Prerequisites

- A Windows account on the computer. Installing a program for the whole computer needs an administrator, and the installers below also offer an install for your account alone.
- The installers under Programs, in a folder on the computer.
- An account on the work tracking server, which is Azure DevOps Server, with permission to read the repository. This is for the clone in the last step, which a person who only runs loads and reports can skip.

## Programs

| Program | Used for | Installer |
| --- | --- | --- |
| Python 3.12 or later | The kit runs on it | The Windows installer from the Python project, a file with a name like `python-3.12.10-amd64.exe`. Leave the option that installs the `py` launcher selected. The launcher is the `py` command, which starts the Python you installed |
| Git | Clones and commits | The Git for Windows installer, a file with a name like `Git-2.53.0-64-bit.exe`. Accept its defaults |
| Git Bash | The `Bash:` blocks of this manual | It comes with Git for Windows |
| Git Large File Storage | Repositories that keep large files outside the history | It comes with Git for Windows. Its command is `git lfs` |
| Git Credential Manager | Signs Git in to the server with your Windows account | It comes with Git for Windows |

A page of this manual shows a command for PowerShell and then for Bash. On Windows, PowerShell is the program named Windows PowerShell on the Start menu, and Bash is the program named Git Bash there. Type `bash` in PowerShell and Windows can start another program of that name, the one that belongs to the Windows Subsystem for Linux. Open Git Bash from the Start menu.

## Steps

1. Run the Python installer, then the Git for Windows installer. Close the terminals that were open and open a PowerShell window or a Git Bash window. A terminal that was open during an install does not find the programs.

2. Check Python.

   PowerShell:

   ```powershell
   py --version
   ```

   Bash:

   ```bash
   py --version
   ```

   The command prints `Python`, then the version, which has to be 3.12 or later.

3. Check Git.

   PowerShell:

   ```powershell
   git --version
   ```

   Bash:

   ```bash
   git --version
   ```

   The command prints `git version`, then the version, which ends in `.windows.` and a number.

4. Check Git Large File Storage.

   PowerShell:

   ```powershell
   git lfs version
   ```

   Bash:

   ```bash
   git lfs version
   ```

   The command prints a line that starts `git-lfs/`, then the version.

5. Check that Git signs in through Git Credential Manager.

   PowerShell:

   ```powershell
   git config --get credential.helper
   ```

   Bash:

   ```bash
   git config --get credential.helper
   ```

   The command prints `manager`.

6. Tell Git who you are. Git writes this name and address on your commits. `<name>` is your name, and `<email-address>` is your email address.

   PowerShell:

   ```powershell
   git config --global user.name "<name>"
   git config --global user.email "<email-address>"
   ```

   Bash:

   ```bash
   git config --global user.name "<name>"
   git config --global user.email "<email-address>"
   ```

   The commands print no line.

7. Read the execution policy. The policy decides whether PowerShell runs a script file, and the kit's environment is activated by a script. Git Bash has no such policy, and it can ask PowerShell for the value.

   PowerShell:

   ```powershell
   Get-ExecutionPolicy
   ```

   Bash:

   ```bash
   powershell.exe -NoProfile -Command "Get-ExecutionPolicy"
   ```

   The command prints the policy's name. With `RemoteSigned`, `Unrestricted`, or `Bypass`, PowerShell runs the activate script, and you go on to the folder. With `Restricted` or `AllSigned` it refuses the script, and you do the next step.

8. Where the policy refuses scripts, allow them for your own account. `RemoteSigned` runs a script made on this computer and asks for a signature on a script downloaded from elsewhere.

   PowerShell:

   ```powershell
   Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
   ```

   Bash:

   ```bash
   powershell.exe -NoProfile -Command "Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned"
   ```

   The command prints no line, and `Get-ExecutionPolicy` then prints `RemoteSigned`. Where a policy for the whole computer is set, the command is refused. Execution Policy By Window, below, says what to do then.

9. Make the folder your work goes in, and go into it. `<projects-folder>` is that folder, such as `projects` in your home folder. Keep it on a disk of the computer. A folder on a network drive, or one that a file sync program copies elsewhere, slows Git down and can lock the kit's store.

   PowerShell:

   ```powershell
   mkdir <projects-folder>; cd <projects-folder>
   ```

   Bash:

   ```bash
   mkdir <projects-folder> && cd <projects-folder>
   ```

   PowerShell prints the folder it made, and Bash prints no line.

10. Clone the repository into the folder. `<collection>` is the address of the collection on the server, `<project>` is the project's name, and `<repository>` is the repository's name.

    The clone is for the tasks that work in the repository's files on your computer. [Build The Delivery Bundle](Build-The-Delivery-Bundle.md) makes the bundle from the clone. [Accept A Commit On The Branch](Accept-A-Commit-On-The-Branch.md) commits the decisions file in it. The developer's and the pipeline engineer's pages commit their work in it. The loads and the reports read the server and the workspace folder, and they read no clone. Where you run those alone, skip this step.

    Git leaves the clone on the repository's default branch. For the bundle and for the decisions file you can leave it there. The bundle is made from a release's tag, and a task that commits starts a branch of its own first, so the branch the clone is on makes no difference to them. A developer checks out the branch the work goes on before changing a file. [Developer Guide](../Overviews/Developer-Guide.md) says under Branch Checkout how you learn that branch's name, and gives the commands.

    PowerShell:

    ```powershell
    git clone <collection>/<project>/_git/<repository>
    ```

    Bash:

    ```bash
    git clone <collection>/<project>/_git/<repository>
    ```

    Git prints `Cloning into '<repository>'...`, then its progress. It asks for no password, since Git Credential Manager signs in with your Windows account. On a computer without Git Credential Manager, pass a token in the command's header, as [Server Connection Faults](../Reference/Server-Connection-Faults.md) gives under Token For Git, and the clone keeps no token. Where the server's address starts with `http`, Git also prints a warning line about it and goes on. [Server Connection Faults](../Reference/Server-Connection-Faults.md) covers that warning, and a clone that asks for a password or stops with a message.

## Folder Layout

The checkouts and the workspace folder go side by side in `<projects-folder>`. A checkout is a clone of a repository. The workspace folder is the folder with the settings file and the kit's store, and [Set Up The Settings File](Set-Up-The-Settings-File.md) makes it. Keep it outside the checkouts, so that Git does not offer the store for a commit.

| Folder | Contents |
| --- | --- |
| `<projects-folder>\<repository>` | The clone of the repository the kit reads |
| `<projects-folder>\<kit-repository>` | Your copy of the kit's repository, where you have one |
| `<projects-folder>\<workspace-folder>` | The settings file, the store, and the output folder |

The kit's virtual environment, `<kit-env>`, and the folder with the wheel, `<wheel-folder>`, can go anywhere on a disk of the computer. The install page suggests your home folder for the environment.

## Execution Policy By Window

Where the computer's policy stays at `Restricted`, you have two ways to work.

Allow scripts in the one PowerShell window you have open. The setting ends when you close the window. In Git Bash, activate the environment with its own script, which no policy stops.

PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Bash:

```bash
source <kit-env>/Scripts/activate
```

The PowerShell command prints no line, and `<kit-env>\Scripts\Activate.ps1` then runs in that window. In Git Bash the prompt gains the environment's name in brackets.

The other way needs no script. Run the kit by its full path, `<kit-env>\Scripts\cm`, in place of `cm`. That file is a program, and the policy governs scripts alone.

## Check

Open a PowerShell window you have not used, and a Git Bash window. In each, `py --version`, `git --version`, and `git lfs version` print a version. Where you made the clone, `<projects-folder>` has it, and this command in the clone prints the branch you are on.

PowerShell:

```powershell
git status
```

Bash:

```bash
git status
```

Git prints `On branch`, then the branch's name, then whether the clone is up to date with the server.

## Untested

The installs of Python and Git have not been run from this page, and the command that sets the policy for an account has not run. An install of both programs, followed by this page from its first step on an account whose policy is `Restricted`, proves them.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `py is not recognized`, or `py: command not found` in Git Bash | Python is absent, was installed without the launcher, or the terminal was open during the install | Open a terminal after the install. Run the installer again and select the `py` launcher |
| `py --version` prints a version before 3.12 | An earlier Python is the one the launcher starts | Install Python 3.12 or later. `py -0p` lists the versions the launcher finds |
| `git is not recognized` | Git is absent, or the terminal was open during the install | Open a terminal after the install |
| `git: 'lfs' is not a git command` | Git Large File Storage is absent | Run the Git for Windows installer again with Git LFS selected |
| `git config --get credential.helper` prints no line | Git has no credential helper, so it asks for a user name and password | Run `git config --global credential.helper manager` |
| `Activate.ps1 cannot be loaded because running scripts is disabled on this system` | The execution policy is `Restricted` | Set the policy for your account, as in the steps, or use a way under Execution Policy By Window |
| `Set-ExecutionPolicy` answers that the setting is overridden by a policy defined at a more specific scope, or that access is denied | A policy for the whole computer is set | Use a way under Execution Policy By Window |
| The Bash blocks of a page fail in a window that `bash` opened from PowerShell | That `bash` is the Windows Subsystem for Linux, which is another computer as far as paths and programs go | Open Git Bash from the Start menu |
| The clone stops with a message, or asks for a password | The sign-in, a certificate, or a proxy | Find the message on [Server Connection Faults](../Reference/Server-Connection-Faults.md) |
