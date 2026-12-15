# Installation

This part takes a Windows account from its first sign-in to working kits. It covers cm-kit, the CMDB module, ATC with your additions, and the platform module, with their workspace folders, on Alpha and on Bravo. The configuration management lead does this work, or the person who sets the system up for the lead. After it, each kit runs from a terminal, each workspace folder has its settings file, and the kits can sign in to the server and the CM database.

The table lists the pages. Paths, below it, gives the order for your network, with the sections to read on each page. Configuration then sets up the server, the builds, and the databases.

| Page | What it covers |
| --- | --- |
| [Values](Installation/Values.md) | The values the setup asks for, gathered from the people who give them before you start |
| [Computer](Installation/Computer.md) | The programs, the folders, and the clones a Windows computer needs for the kits |
| [Package Source](Installation/Package-Source.md) | The wheel folders the kits install from, and the check that a folder is complete |
| [Kits](Installation/Kits.md) | The wheel folders built, and each kit installed from its folder |
| [Workspaces](Installation/Workspaces.md) | Each kit's workspace folder and settings file, and a terminal set up to work in them |
| [Filled Manuals](Installation/Filled-Manuals.md) | A copy of the manual with your values in each command |
| [Accounts](Installation/Accounts.md) | The service account, and the two ways a kit signs in to SQL Server |
| [Tokens](Installation/Tokens.md) | The personal access token and the password the kits sign in with |
| [Closed Network](Installation/Closed-Network.md) | The files Bravo installs from, gathered on Alpha and moved by a transfer |

## Paths

Follow the path for your network. Each step names a page, then the sections to read on it, in order. Read the page's Before You Begin or Values first where it has one.

### Alpha

Alpha is the network that reaches the internet.

1. [Values](Installation/Values.md). Do Repository List, then gather the rest.

2. [Computer](Installation/Computer.md). Do the whole page.

3. [Package Source](Installation/Package-Source.md). Do the whole page.

4. [Kits](Installation/Kits.md). Do cm-kit Wheel Folder, then cm-kit, then Kit Commands, then Check. Pass over Wheel Folders On Bravo. Do ATC Wheel Folder and ATC only on a computer that runs ATC.

5. [Workspaces](Installation/Workspaces.md). Do New Terminal, Values, and cm-kit Workspace. Do CMDB Section only if you keep a CM database. Do Settings Repository only if your settings are in a repository of their own.

6. [Filled Manuals](Installation/Filled-Manuals.md). Do Missing Values, cm-kit Manual, and Filled Copies. Read each later page in your filled copy.

7. [Accounts](Installation/Accounts.md). Do it only if a service account runs the kits or the CMDB module signs in to SQL Server.

8. [Tokens](Installation/Tokens.md). Do Scopes, Token, and Token Check.

Next, set up the project on the server. See [Server Project](Configuration/Server-Project.md), then [First Change](Introduction/First-Change.md).

To send the kits to Bravo, do [Closed Network](Installation/Closed-Network.md) from its top to Media Copy.

### Bravo

Bravo is the network cut off from the internet. The kits arrive on media.

1. [Closed Network](Installation/Closed-Network.md). Do Bravo Copy, then Manifest Hash Check. Pass over each section above Media, which the sender does on Alpha.

2. [Values](Installation/Values.md). Do Repository List.

3. [Computer](Installation/Computer.md). Do the whole page, with the installers from the arrival folder. Under Clones, do Repositories and pass over Kits.

4. [Kits](Installation/Kits.md). Start at Wheel Folders On Bravo. Then do Environment And Install and First Filled Manual under cm-kit, then Kit Commands, then Check. Pass over cm-kit Wheel Folder and ATC Wheel Folder, which the sender does on Alpha.

5. [Workspaces](Installation/Workspaces.md). Do New Terminal, Values, and cm-kit Workspace. Pass over Settings Repository, Configuration Change, and Several Projects, unless your settings are in a repository of their own.

6. [Closed Network](Installation/Closed-Network.md) again. Do Transfer Record, with the kit the transfer brought.

7. [Filled Manuals](Installation/Filled-Manuals.md). Do Missing Values, cm-kit Manual, and Filled Copies. Read each later page in your filled copy.

8. [Tokens](Installation/Tokens.md). Do Scopes, Token, and Token Check.

Next, set up the project on the server. See [Server Project](Configuration/Server-Project.md), then [First Change](Introduction/First-Change.md).

When a later release of the kit arrives, see Bravo on [Upgrades](Maintenance/Upgrades.md).
