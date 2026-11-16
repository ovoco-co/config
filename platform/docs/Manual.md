# cm-kit-platform

cm-kit-platform adds the module `platform` to `cm`. It keeps the platform team's baselines: the image, the software, and the firmware the team installs on the hosts it builds. The configuration management lead installs it on the network where the platform team works, beside cm-kit, and on no other.

A platform baseline is one of two kinds. A fielded baseline is the equipment configured for the Navy's sites, and the program office approves its changes by engineering change proposal. A lab baseline is the development lab's equipment, and the program's own change board approves its changes.

| Part | What it covers |
| --- | --- |
| [Installation](Installation.md) | Installing the package beside cm-kit |
| [Configuration](Configuration.md) | The platform sections of the settings files |
| [Platform Baselines](User-Guide/Platform-Baselines.md) | Listing and showing the platform baselines |
| [Commands](Reference/Commands.md) | Each command with its options and exit codes |
