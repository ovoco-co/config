# Networks

The kit can keep records on more than one network, each with its own server. This page says how the kit keeps the record of one network apart from the record of another, and how the record of a transfer gets across. The commands for a transfer are on [Transfer](../Overviews/Transfer.md).

## Workspace Folder

A network gets its own workspace folder. That folder has its own settings file, its own store, and its own output folder. The settings file's `collection` line gives the address of the server on that network, so a run in that folder reads that server and writes under that folder.

The `network` line in the settings file names the network the folder belongs to. Choose the name the team already uses for it. Where a network has a workspace folder for each project and two of them record installs, each takes a network name of its own, such as the network's name followed by the project's, as [Load The Warehouse](../Tasks/Load-The-Warehouse.md) says under Workspace Folder For Each Project. The gate writes that name in an evidence file, and a transfer's reference starts with it.

[Set Up The Settings File](../Tasks/Set-Up-The-Settings-File.md) gives the steps, which you repeat on a computer on the other network. A network with no server of your team's, which only receives transfers and receipts, still gets a folder. You make it with `--name` and `--network` alone, so its settings file names the workspace and the network and no server. Where that network has no configuration management lead, the person who receives the media makes the folder.

## Transfers

The two stores have no connection, so the record of a transfer travels with the files. The request on the sending network writes a manifest, a file that names the transfer and lists each item with its hash. The manifest goes on the media. On the receiving network the kit reads it, checks the files that arrived, and records the same transfer under the same reference.

After a transfer, each network's store has it. The sending store shows it as approved, or as received where the files were checked back there. The receiving store shows it as received, with the hash of each item before and after the move.
