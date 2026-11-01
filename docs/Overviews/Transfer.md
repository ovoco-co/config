# Transfer

Transfer records a move of files from one network to another. It lists the files with a hash of each before the move, records the approval, and checks the files on arrival against those hashes. The requester, the data transfer agent, and the person who receives the media run it. A hash here is a SHA-256 checksum, a short value worked out from a file's contents.

## Behavior

The sending network runs the request and approve commands, and the receiving network runs the receive command.

### Request Command

The request command takes a folder with the files to move. It lists each file with its size and its hash, records a transfer, and writes the manifest, as Manifest gives. The record names the requester and the reviewer who read the material. It also names the direction of the move, the media, and the classification. The kit refuses a request whose reviewer is the requester. The transfer gets a reference, which is the name of the sending network, a dash, and a number.

### Approve Command

The approve command records the data transfer agent's approval. One approval covers the items of the transfer, and the kit writes it into the manifest.

### Receive Command

On the receiving network, the receive command reads the manifest and the folder the files arrived in. It works out the hash of each file on arrival and compares it with the manifest. It records the transfer in that network's store under the same reference, with the hash before and the hash after of each item. It exits 1 when a file is altered or missing, or when a file arrived that the manifest does not list. It refuses a manifest with no approval.

### Receipt Command

The receipt command records software that another organization sent. It lists each received file with its hash, and records the sender, the intake checks made, and what the software was accepted against. An exception to the checks is recorded with the person who authorized it.

### Receipts Command

The receipts command lists the receipts.

### List Command

The list command lists the transfers the store has, both sent and received.

### Show Command

The show command prints one transfer with the hashes of its items.

## Manifest

The stores of the two networks have no connection, so the manifest goes on the media with the files. The manifest is a file that names the transfer and lists each item with its hash.

After a transfer, each network's store has it. The receiving store shows it as received. The sending store shows it as approved. It shows it as received where the receive command was also run on the sending network.

## Network Workspace Folder

A network gets its own workspace folder. That folder has its own settings file, its own store, and its own output folder. The settings file's `collection` line gives the address of the server on that network, so a run in that folder reads that server and writes under that folder. [Set Up The Settings File](../Tasks/Set-Up-The-Settings-File.md) gives the steps, which you repeat on a computer on the other network.

### Network Name

The `network` line in the settings file names the network the folder belongs to. Choose the name the team already uses for it. The gate writes that name in an evidence file, and a transfer's reference starts with it. Where a network has a workspace folder for each project and two of them record installs, each takes a network name of its own, such as the network's name followed by the project's, as [Load The Warehouse](../Tasks/Load-The-Warehouse.md) says under Workspace Folder For Each Project.

### Receiving Network

A network with no server of your team's, which only receives transfers and receipts, still gets a folder. You make it with `cm record start` and its `--name` and `--network` alone, so its settings file names the workspace and the network and no server. Where that network has no configuration management lead, the person who receives the media makes the folder.

## Commands

| Command | Result |
| --- | --- |
| `cm transfer request <items-folder>` | Lists the folder's files with their hashes, records the request, and writes the manifest |
| `cm transfer approve <reference>` | Records the agent's approval of the transfer |
| `cm transfer receive <manifest-file> <arrival-folder> --received-by <name>` | Checks the arrived files against the manifest and records the transfer with the name of the person who checked them |
| `cm transfer receipt <items-folder>` | Records software received from another organization |
| `cm transfer receipts` | Lists the receipts |
| `cm transfer list` | Lists the transfers this store has, sent and received |
| `cm transfer show <reference>` | Prints one transfer with the hashes of its items |

The steps are on [Request And Record A Transfer](../Tasks/Request-And-Record-A-Transfer.md) and [Record A Library Receipt](../Tasks/Record-A-Library-Receipt.md). [Transfer Files](../Reference/Transfer-Files.md) shows the layout of the manifest.

## Records

Transfer owns the transfer, transfer item, receipt, and receipt item records, and the manifest files under `output/transfers`. [Records](../Reference/Records.md) lists the fields. [Exchanges](../Reference/Exchanges.md) says who asks for a transfer and who approves it.
