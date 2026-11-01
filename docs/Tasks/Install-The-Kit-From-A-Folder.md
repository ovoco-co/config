# Install The Kit From A Folder

Install the kit from the wheel folder, with no package index, so that a terminal finds the `cm` command. The configuration management lead or the pipeline engineer does this once on a computer. A build agent installs the kit in its own pipeline step, which [Set Up The Pull Request Build](Set-Up-The-Pull-Request-Build.md) covers.

## Prerequisites

- Python 3.12 or later on the computer.
- The wheel folder on the computer. It has the kit's wheel, a file named `cm_kit-<version>-py3-none-any.whl`, and the wheel of `python-tds`, the one package the kit installs with. Both install on Windows and on Linux. [Build The Kit Wheel Folder](Build-The-Kit-Wheel-Folder.md) says how to make it.

## Steps

1. Make a virtual environment for the kit. A virtual environment is a folder with its own copy of Python, so the kit's install stays apart from other Python programs. `<kit-env>` is the folder to create, such as `kit-env` in your home folder.

   PowerShell:

   ```powershell
   py -m venv <kit-env>
   ```

   Bash:

   ```bash
   python3 -m venv <kit-env>
   ```

   The command prints no line, and the folder `<kit-env>` exists afterward.

2. Install the kit from the wheel folder. `<wheel-folder>` is that folder. The `--no-index` option tells `pip` to look in that folder and to leave the network alone. `pip` installs the kit and, from the same folder, `python-tds`.

   PowerShell:

   ```powershell
   <kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> cm-kit
   ```

   Bash:

   ```bash
   <kit-env>/bin/pip install --no-index --find-links <wheel-folder> cm-kit
   ```

   The output ends with a line that starts with `Successfully installed` and names `cm-kit-<version>` and `python-tds`, each with its version.

3. Activate the environment in the terminal you work in.

   PowerShell:

   ```powershell
   <kit-env>\Scripts\Activate.ps1
   ```

   Bash:

   ```bash
   source <kit-env>/bin/activate
   ```

   The prompt gains the environment's name in brackets. From here on, this terminal finds `cm`. A terminal you open later needs the same command again, as Later Terminals says.

4. Check the install.

   PowerShell:

   ```powershell
   cm --version
   ```

   Bash:

   ```bash
   cm --version
   ```

   The kit prints `cm <version>`.

## Check

Run the help.

PowerShell:

```powershell
cm --help
```

Bash:

```bash
cm --help
```

The kit prints a usage line, then one line that says what it is, then its modules and options, then each command under the heading `commands:`.

## Later Terminals

The activation lasts as long as the terminal window, and so does the token a task sets. A terminal you open later finds no `cm` command and has no token. Do these in each terminal you open, before a task. Where the settings file's `token_variable` line names another variable, set that one in place of `CM_TOKEN`.

Activate the environment.

PowerShell:

```powershell
<kit-env>\Scripts\Activate.ps1
```

Bash:

```bash
source <kit-env>/bin/activate
```

The prompt gains the environment's name in brackets.

Set the token, for a task whose prerequisites name one. `<token>` is the token's text. [Load The Work Items](Load-The-Work-Items.md) says more about the variable, and [Make A Personal Access Token](Make-A-Personal-Access-Token.md) says how to get a token.

PowerShell:

```powershell
$env:<token-variable> = "<token>"
```

Bash:

```bash
export <token-variable>=<token>
```

The command prints no line.

Go to the workspace folder. `<workspace-folder>` is that folder.

PowerShell:

```powershell
cd <workspace-folder>
```

Bash:

```bash
cd <workspace-folder>
```

The prompt shows the folder. `cm record status` then prints the store's row counts, which shows the terminal is ready.

## Update The Kit

Install a later version of the kit over the one you have, such as one with a command your copy lacks. The version number can stay the same between two builds, so the install forces the new wheel in place of the earlier one. `<kit-repository>` is the folder of your copy of the kit's repository.

Where you keep a test area, follow [Try A Change In The Test Area](Try-A-Change-In-The-Test-Area.md) in place of this section. It builds the wheel, tries it in the test project's builds, and then gives it to the system's wheel folder and to your environment.

1. Bring your copy of the repository up to date.

   PowerShell:

   ```powershell
   cd <kit-repository>
   git pull --ff-only
   ```

   Bash:

   ```bash
   cd <kit-repository>
   git pull --ff-only
   ```

   Git prints the files the pull changed, or `Already up to date.` Where your copy names its remote another way, such as `github-source`, name it and its branch after `git pull`, as `git pull --ff-only github-source main`.

2. Build the new wheel and put it in the wheel folder in place of the earlier one. The first command deletes the folders an earlier build left in the repository, which Windows refuses to let a new build write over.

   PowerShell:

   ```powershell
   Remove-Item -Recurse -Force build, cm_kit.egg-info -ErrorAction SilentlyContinue
   Remove-Item dist\cm_kit-*.whl -ErrorAction SilentlyContinue
   py -m pip wheel . --no-deps --wheel-dir dist
   Copy-Item dist\cm_kit-*.whl <wheel-folder> -Force
   ```

   Bash:

   ```bash
   rm -rf build cm_kit.egg-info
   rm -f dist/cm_kit-*.whl
   python3 -m pip wheel . --no-deps --wheel-dir dist
   cp -f dist/cm_kit-*.whl <wheel-folder>/
   ```

   The third command, which builds the wheel, ends with `Successfully built cm-kit`.

3. Install it over the earlier one.

   PowerShell:

   ```powershell
   <kit-env>\Scripts\pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
   ```

   Bash:

   ```bash
   <kit-env>/bin/pip install --no-index --find-links <wheel-folder> --force-reinstall --no-deps cm-kit
   ```

   It ends with `Successfully installed cm-kit-<version>`.

4. Check that the kit has the command you were after, such as `cm project setup`.

   PowerShell:

   ```powershell
   <kit-env>\Scripts\cm project setup --help
   ```

   Bash:

   ```bash
   <kit-env>/bin/cm project setup --help
   ```

   It prints `usage: cm project setup` and the command's options. A kit that lacks the command prints `invalid choice` and the commands it has.

5. Give the new kit to the builds, where a pipeline runs the kit. A build installs the kit from a folder on the build agent, and it runs the wheel in that folder whatever your own environment has, so the builds keep the earlier kit until you copy the new wheel there. `<agent-kit-folder>` is that folder as you reach it: the folder after `--find-links` in the pipeline file's step `Install the kit from the wheel folder`, or for an agent on another computer its share, such as `\\<agent-computer>\<folder>`. Where the agent reads the same folder as `<wheel-folder>`, the step that builds the wheel has done this, and you skip it.

   PowerShell:

   ```powershell
   Copy-Item dist\cm_kit-*.whl <agent-kit-folder> -Force
   ```

   Bash:

   ```bash
   cp -f dist/cm_kit-*.whl <agent-kit-folder>/
   ```

   The next build installs the new kit. Its log of the step `Install the kit from the wheel folder` names the wheel it installed. In the Windows form of the pull request build, that step installs the wheel again only when its file changed, and prints `installed already` otherwise.

## Untested

- The install with the internet connection turned off. On Windows the kit installed from a folder the steps of Build The Kit Wheel Folder made, with `pip` told to read that folder alone, and `cm --version` printed the kit's version. The computer could reach the internet. To prove it, turn the connection off, install from the same folder, and run `cm --version`.

## Failures

| Message | Cause | Fix |
| --- | --- | --- |
| `[WinError 5] Access is denied`, naming `cm_kit.egg-info`, when you build the wheel | An earlier build left the folder in the repository, and Windows refuses to let the new build write over a file in it | Delete the `build` and `cm_kit.egg-info` folders, as the first command of the build in Update The Kit gives, and build again. Where the delete says a file is in use, close the terminal or editor that has the repository open, and delete again |
| `cm: command not found`, or `cm is not recognized` in PowerShell | The environment is inactive in this terminal, as in a terminal opened after the install | Activate the environment, as Later Terminals says |
| `Could not find a version that satisfies the requirement cm-kit` | The kit's wheel is missing from `<wheel-folder>` | Copy the wheel there, or correct the folder in the command |
| `No matching distribution found for python-tds` | The wheel folder lacks the wheel of `python-tds` | Download the wheel again, as [Build The Kit Wheel Folder](Build-The-Kit-Wheel-Folder.md) says, and copy it to the folder |
| PowerShell refuses to run `Activate.ps1` | The computer's execution policy blocks scripts | Run the kit by its full path, `<kit-env>\Scripts\cm`, in place of `cm` |
