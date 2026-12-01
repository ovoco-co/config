# Cheat Sheet

The commands of the kit pin and the settings branch, in the order of the work, for the configuration management lead. The full steps, what each command shows, and the check at the end are on the page named under each heading. Use this page once you have done each task from its page.

## Kit Pin

### Workspace Upgrade

Each workspace on this computer. Full steps: Workspace Upgrade on [Upgrades](../Maintenance/Upgrades.md).

PowerShell:

```powershell
cm --workspace <workspace-folder> workspace upgrade --kit <target-version> --dry-run
cm --workspace <workspace-folder> workspace upgrade --kit <target-version>
cm --workspace <workspace-folder> record status
cm --workspace <other-workspace-folder> workspace upgrade --kit <target-version> --dry-run
cm --workspace <other-workspace-folder> workspace upgrade --kit <target-version>
cm --workspace <other-workspace-folder> record status
cm --workspace <workspace-folder> workspace environment
cm --workspace <other-workspace-folder> workspace environment
```

Git Bash:

```bash
cm --workspace <workspace-folder> workspace upgrade --kit <target-version> --dry-run
cm --workspace <workspace-folder> workspace upgrade --kit <target-version>
cm --workspace <workspace-folder> record status
cm --workspace <other-workspace-folder> workspace upgrade --kit <target-version> --dry-run
cm --workspace <other-workspace-folder> workspace upgrade --kit <target-version>
cm --workspace <other-workspace-folder> record status
cm --workspace <workspace-folder> workspace environment
cm --workspace <other-workspace-folder> workspace environment
```

### Pin Commit

The pin in `workspace.toml` to `<settings-branch>`, by a pull request. You need the Feature's id, `<work-item-id>`, and a second member of the configuration management group to approve. Full steps: Pin Commit on [Upgrades](../Maintenance/Upgrades.md).

![The New Feature form of the CM-System project, with the title cm-kit 0.24.1 typed and Save not yet selected](../../src/setup/examples/screenshots/new-feature-form.png)

PowerShell:

```powershell
cd <workspace-folder>
git status --short
git fetch origin
git checkout --no-track -b <work-item-id> origin/<settings-branch>
if (-not (Select-String -Path .gitignore -Pattern '^!/workspace\.toml$' -Quiet)) { Add-Content .gitignore "!/workspace.toml" }
cm pipeline template --compliance | Out-File -Encoding ascii compliance\pipeline.yml
git diff compliance/pipeline.yml
```

Git Bash:

```bash
cd <workspace-folder>
git status --short
git fetch origin
git checkout --no-track -b <work-item-id> origin/<settings-branch>
grep -qx '!/workspace.toml' .gitignore || printf '!/workspace.toml\n' >> .gitignore
cm pipeline template --compliance > compliance/pipeline.yml
git diff compliance/pipeline.yml
```

In `compliance\pipeline.yml`, set the `default` of `atcAdditions` back to the version the diff removed, such as `'0.2.14'`, and save. Then commit and push.

PowerShell:

```powershell
git add .gitignore workspace.toml compliance
git commit -m "The kit pinned at <target-version> (<work-item-id>)"
git fetch origin
git merge origin/<settings-branch>
cm --workspace <workspace-folder> settings check
git push -u origin <work-item-id>
```

Git Bash:

```bash
git add .gitignore workspace.toml compliance
git commit -m "The kit pinned at <target-version> (<work-item-id>)"
git fetch origin
git merge origin/<settings-branch>
cm --workspace <workspace-folder> settings check
git push -u origin <work-item-id>
```

![The New pull request form of CM-Settings, from a work item's branch into release/1, ready for its title and the work item to link](../../src/setup/examples/screenshots/new-pull-request-form.png)

On the server, open the pull request from `<work-item-id>` into `<settings-branch>`, with `<work-item-id>` linked. After the other member's approval, complete it as Squash commit, with Delete `<work-item-id>` after merging checked and Complete associated work items after merging cleared.

### Settings Tag

A build of each product repository's integration branch first, from Pipelines on the server, then the tag on the pin's commit. Full steps: Build Check on [Upgrades](../Maintenance/Upgrades.md).

![The Run pipeline panel of Mission-Planning pull request build, with DevMaster, the integration branch, in Branch/tag, and Run at the bottom](../../src/setup/examples/screenshots/run-pipeline-panel.png)

PowerShell:

```powershell
cm --workspace <workspace-folder> settings check
cd <workspace-folder>
git checkout <settings-branch>
git pull --ff-only
git log -1 --oneline -- workspace.toml
git tag --list "Release-CM-Settings-<target-version>-*"
git tag -a Release-CM-Settings-<target-version>-ER-B<settings-build> <pin-commit> -m "The kit pinned at <target-version>"
git push origin Release-CM-Settings-<target-version>-ER-B<settings-build>
git ls-remote --tags origin "Release-CM-Settings-<target-version>-*"
```

Git Bash:

```bash
cm --workspace <workspace-folder> settings check
cd <workspace-folder>
git checkout <settings-branch>
git pull --ff-only
git log -1 --oneline -- workspace.toml
git tag --list "Release-CM-Settings-<target-version>-*"
git tag -a Release-CM-Settings-<target-version>-ER-B<settings-build> <pin-commit> -m "The kit pinned at <target-version>"
git push origin Release-CM-Settings-<target-version>-ER-B<settings-build>
git ls-remote --tags origin "Release-CM-Settings-<target-version>-*"
```

`<pin-commit>` is the id the `git log` line shows, with `The kit pinned at <target-version>`. `<settings-build>` is `1` where the tag list is empty, and otherwise one more than the highest build it lists. The settings repository's Tags page on the server lists the tag after the push.

![The Tags page of CM-Settings, listing the settings tags with the commit each one marks](../../src/setup/examples/screenshots/settings-repository-tags.png)

## Settings Branch

### Settings Change

Any change to the settings repository, by a pull request into `<settings-branch>`. Full steps: Configuration Change on [Workspaces](../Installation/Workspaces.md).

PowerShell:

```powershell
cd <workspace-folder>
git fetch origin
git checkout --no-track -b <work-item-id> origin/<settings-branch>
```

Git Bash:

```bash
cd <workspace-folder>
git fetch origin
git checkout --no-track -b <work-item-id> origin/<settings-branch>
```

Make the change, then commit and push it.

PowerShell:

```powershell
git add <files>
git commit -m "<message> (<work-item-id>)"
git fetch origin
git merge origin/<settings-branch>
cm --workspace <workspace-folder> settings check
git push -u origin <work-item-id>
```

Git Bash:

```bash
git add <files>
git commit -m "<message> (<work-item-id>)"
git fetch origin
git merge origin/<settings-branch>
cm --workspace <workspace-folder> settings check
git push -u origin <work-item-id>
```

Open the pull request into `<settings-branch>` with `<work-item-id>` linked, and complete it as Squash commit after a second member of the configuration management group approves.

### Current Clone

After each pull request into the settings repository completes. Full steps: Current Clone on [Workspaces](../Installation/Workspaces.md).

PowerShell:

```powershell
cd <workspace-folder>
git checkout <settings-branch>
git pull --ff-only
```

Git Bash:

```bash
cd <workspace-folder>
git checkout <settings-branch>
git pull --ff-only
```

### Branch Setup

A settings branch made, or renamed from `<branch-to-retire>` to `<branch-to-make>`. Merge no other change into the settings repository until the last product's pipeline file reads `<branch-to-make>`. Full steps: Settings Branch Setup on [Workspaces](../Installation/Workspaces.md).

PowerShell:

```powershell
cd <workspace-folder>
git fetch origin
git checkout --no-track -b <branch-to-make> origin/<settings-branch>
git push -u origin <branch-to-make>
```

Git Bash:

```bash
cd <workspace-folder>
git fetch origin
git checkout --no-track -b <branch-to-make> origin/<settings-branch>
git push -u origin <branch-to-make>
```

By a Settings Change into `<branch-to-make>`, set `branch = "<branch-to-make>"` under `[settings]` in `settings.toml`, and the settings repository's `integration_branch` to `"<branch-to-make>"`. Then protect the branch.

PowerShell:

```powershell
cm --workspace <workspace-folder> pipeline policies --write
```

Git Bash:

```bash
cm --workspace <workspace-folder> pipeline policies --write
```

By a Configuration Change in each product repository, set the ref after `ref:` in the pipeline file's `resources` section to `refs/heads/<branch-to-make>`. `cm settings check` shows `Other settings ref` for each one left. Once it shows none, check that `<branch-to-retire>` has no commit `<branch-to-make>` lacks, before you delete it on the server.

PowerShell:

```powershell
git fetch origin
git log --oneline origin/<branch-to-make>..origin/<branch-to-retire>
```

Git Bash:

```bash
git fetch origin
git log --oneline origin/<branch-to-make>..origin/<branch-to-retire>
```

The next prompt follows at once when every commit of `<branch-to-retire>` is in `<branch-to-make>`.

### Settings Releases Setup

The settings repository listed in `settings.toml`, and its tags given the `Settings` release type, by a Settings Change made once. Full steps: Settings Releases Setup on [Workspaces](../Installation/Workspaces.md).

```toml
[release.types]
"Settings" = "Release-<settings-repository>-.*|settings-[0-9]+"

[repositories."<settings-repository>"]
project = "<settings-project>"
integration_branch = "<settings-branch>"
```

The `Settings` line goes above the `Engineering` line.
