# Transfer

Transfer records a move of files from one network to another. It lists the files with a hash of each before the move, records the approval, and checks the files on arrival against those hashes. The requester, the data transfer agent, and the person who receives the media run it. A hash here is a SHA-256 checksum, a short value worked out from a file's contents. [Networks](../Concepts/Networks.md) explains why each network has a workspace folder of its own.

## Behavior

The request command takes a folder with the files to move. It lists each file with its size and its hash, and records a transfer. The record names the requester and the reviewer who read the material. It also states the direction of the move, the media, and the classification. The kit refuses a request whose reviewer is the requester. The transfer gets a reference, which is the name of the sending network, a dash, and a number.

The request also writes a manifest, a file with the transfer's facts and its items. The manifest travels on the media with the files, since the two networks share no store.

The approve command records the data transfer agent's approval. One approval covers the items of the transfer, and the kit writes it into the manifest.

On the receiving network, the receive command reads the manifest and the folder the files arrived in. It works out the hash of each file on arrival and compares it with the manifest. It records the transfer in that network's store with the hash before and the hash after of each item. It exits 1 when a file is altered or missing, or when a file arrived that the manifest does not list. It refuses a manifest with no approval.

The receipt command records software that another organization sent. It lists each received file with its hash, and records the sender, the intake checks made, and what the software was accepted against. An exception to the checks is recorded with the person who authorized it.

## Commands

| Command | Result |
| --- | --- |
| `cm transfer request <items-folder>` | Lists the folder's files with their hashes, records the request, and writes the manifest |
| `cm transfer approve <reference>` | Records the agent's approval of the batch |
| `cm transfer receive <manifest-file> <arrival-folder> --received-by <name>` | Checks the arrived files against the manifest and records the transfer with the name of the person who checked them |
| `cm transfer receipt <items-folder>` | Records software received from another organization |
| `cm transfer receipts` | Lists the receipts |
| `cm transfer list` | Lists the transfers this store has, sent and received |
| `cm transfer show <reference>` | Prints one transfer with the hashes of its items |

The steps are on [Request And Record A Transfer](../Tasks/Request-And-Record-A-Transfer.md) and [Record A Library Receipt](../Tasks/Record-A-Library-Receipt.md). [Transfer Files](../Reference/Transfer-Files.md) shows the layout of the manifest.

## Records

Transfer owns the transfer, transfer item, receipt, and receipt item records, and the manifest files under `output/transfers`. [Records](../Reference/Records.md) lists the fields. [Exchanges](../Reference/Exchanges.md) says who asks for a transfer and who approves it.
