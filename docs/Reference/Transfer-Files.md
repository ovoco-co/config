# Transfer Files

The manifest is the file that goes with a transfer's files from one network to the other. `cm transfer request` writes it, `cm transfer approve` adds the approval to it, and `cm transfer receive` reads it. Transfer on [Transfers](../User-Guide/cm-kit/Transfers.md) gives the steps.

## Manifest

The manifest is a JSON file under `output/transfers` in the sending network's workspace folder. Its name is `transfer-`, then the transfer's reference, then `.json`.

```json
{
  "reference": "office-1",
  "workspace": "Trial",
  "network": "office",
  "direction": "low to high",
  "requester": "A. Fen",
  "reviewer": "B. Shah",
  "media": "Disc-14",
  "classification": "Internal",
  "requested_at": "2026-10-11T23:59:11Z",
  "requested_account": "<requester-account>",
  "approved_by": "C. Ito",
  "approved_at": "2026-10-11T23:59:40Z",
  "approved_account": "<agent-account>",
  "items": [
    {
      "path": "notes/a.txt",
      "size": 3,
      "sha256": "98ea6e4f216f2fb4b69fff9b3a44842c38686ca685f3f55dc48c5d3fb1107be4"
    }
  ]
}
```

| In the file | Meaning |
| --- | --- |
| `reference` | The transfer's reference, which is the sending network's name, a dash, and a number |
| `workspace`, `network` | The names on the `workspace` section of the sending network's settings file |
| `direction`, `requester`, `reviewer`, `media`, `classification` | The values the request gave |
| `requested_at` | The time of the request |
| `requested_account` | The account signed in to the computer that ran the request, as the domain, a backslash, and the user |
| `approved_by`, `approved_at` | The data transfer agent and the time of the approval. Both are `null` until the approval |
| `approved_account` | The account that ran the approval, in the same form. It is `null` until the approval |
| `items` | One entry for a file, with its path under the items folder, its size in bytes, and its SHA-256 hash |

## Arrival

Copy the manifest to the media after the approval, since the receive command refuses a manifest whose `approved_by` is `null`. On the receiving network the manifest can be in the arrival folder with the files. The kit leaves the manifest itself out of the comparison.

Leave the manifest as the kit wrote it. The receive command compares the arrived files with the hashes in the file it is given, so an edited manifest gives a false result.

## Folders

`cm transfer request` and `cm transfer receipt` each read a folder. The kit reads each file under the folder, in its subfolders too, and names a file by its path under the folder with forward slashes.
