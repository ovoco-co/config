# Administration

Set up the whole system, the two kits and ATC together, in each domain, and do its upkeep. Setup, installs, upgrades, and the pipelines are here and nowhere else. The daily work, once the system is set up, is on [Tasks](Tasks.md). The configuration management lead does most of the work, and each page names who else takes part. Follow the steps marked for your domain, `(A)` for Alpha, `(B)` for Bravo, and `(A/B)` for both. Each page has the commands of its steps, cm-kit's, CMDB-kit's, and ATC's, so a page is followed from its top with no other page open.

Alpha does Setup in the order of the list. Bravo has no internet, so it starts once Alpha has done its part of Closed Network Files. On Bravo, start at that page's Copy The Files On Bravo, which sends you to Computer, Kit Installs, and Workspace Start with the files the transfer brought, and back to record the transfer. Then do Filled Manuals, and go on from Tokens.

## Setup

| Page | Task |
| --- | --- |
| [Computer](Administration/Computer.md) | Get a computer ready for the kits and ATC |
| [Kit Installs](Administration/Kit-Installs.md) | Install cm-kit, CMDB-kit, and ATC with its additions |
| [Workspace Start](Administration/Workspace-Start.md) | Make each kit's workspace folder and write its settings file |
| [Filled Manuals](Administration/Filled-Manuals.md) | Write a copy of each kit's manual with your values in place of each placeholder, so every later command is copied and pasted as it stands |
| [Closed Network Files](Administration/Closed-Network-Files.md) | Gather in Alpha the installers, the wheel folders, and the tools Bravo installs, and bring them into Bravo, where no computer reaches the internet |
| [Tokens](Administration/Tokens.md) | Give the kits the credentials they sign in with |
| [Workspaces](Administration/Workspaces.md) | Go into cm-kit's workspace and read its state |
| [Server Project](Administration/Server-Project.md) | Set up the project on Azure DevOps Server for the kits, its groups and permissions first and its branch policies after |
| [Build Agent](Administration/Build-Agent.md) | Give the pipelines a computer to run on |
| [CM Database](Administration/CM-Database.md) | Build the CM database's tables and the warehouse's tables, and give the lead access to the design databases |
| [Pipelines](Administration/Pipelines.md) | Make the pipelines each domain runs |
| [Pull Request Templates](Administration/Pull-Request-Templates.md) | Put the definition of done, with its unit test evidence item, in each new pull request |
| [Deployment Gate](Administration/Deployment-Gate.md) | Stop a deploying build whose commit has no approved change behind it |
| [Media Build](Administration/Media-Build.md) | Set up the build a release tag starts, so it stops while the release may not ship and writes the software bill of materials |
| [ATC](Administration/ATC.md) | Set ATC up in each domain |
| [Developer Workstation](Administration/Developer-Workstation.md) | Install ATC in a developer's clone, with the check that runs before each commit |
| [Test Area](Administration/Test-Area.md) | Set up a test area beside Alpha's system, with its own folders, database, and project, and try each new wheel there before the system gets it |
| [Scheduled Checks](Administration/Scheduled-Checks.md) | Have the computer run the loads and the branch check each day, and report a failed run |

## Upkeep

| Page | Task |
| --- | --- |
| [Backups](Administration/Backups.md) | Copy the system's records to a safe place, so a lost or damaged record can be put back |
| [Restores](Administration/Restores.md) | Put a copy back where a record is lost or damaged |
| [Kit Upgrades](Administration/Kit-Upgrades.md) | Bring the kits and ATC up to a later version |
| [Warehouse Rebuild](Administration/Warehouse-Rebuild.md) | Drop the warehouse's tables, build them again, and load them |
| [Rehearsals](Administration/Rehearsals.md) | Empty both workspaces and rebuild the rehearsal database, so the setup pages start again from the top |
| [Token Renewal](Administration/Token-Renewal.md) | Replace a personal access token before it expires |
| [Agent Changes](Administration/Agent-Changes.md) | Keep a build agent running after a change on its computer |
| [Pipeline Changes](Administration/Pipeline-Changes.md) | Change a pipeline after its settings or its agent change |
| [Return To The Work](Administration/Return-To-The-Work.md) | Find the next page in a workspace you started before |
| [Model Migration](Administration/Model-Migration.md) | Move the records onto the model built on the UAF 1.3 domain metamodel, rebuild the CM database from them, and bring the warehouse to the new tables |

## Pages To Come

| Page | Task |
| --- | --- |
| Values | Set the values the first tasks need as shell variables, so their commands are copied and pasted as written. A variable lasts only as long as its terminal, so set the values again in a new terminal. |
| Accounts | Request the kits' service account, its database login, and the groups people sign in through. |
| Monitoring | Watch the loads, the agent, and the evidence store's disk. |
