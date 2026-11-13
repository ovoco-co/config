# Server Connection

The kit, Git, or a pipeline can stop with a message when it connects to the work tracking server, which is Azure DevOps Server. Find your message in a table, read its cause, and do the fix. A fix that needs commands has a section of its own further down. The person who met the message does the fix, and the tables say where a fix belongs to the pipeline engineer or to the server's administrator. [Commands](../Reference/Commands.md) lists the kit's other messages.

## Kit

A kit command that fails to connect exits 2. `<collection>` is the address of the collection, as the `collection` line of the settings file has it.

| Message | Cause | Fix |
| --- | --- | --- |
| `Environment variable CM_TOKEN is not set` | The terminal has no personal access token | Set the variable. See [Tokens](../Installation/Tokens.md). |
| `<collection> refused the credential (401)` | The token is wrong, expired, or lacks a scope the command needs. The server answers the three the same way | Do the check under Token Check. Then look at the token's expiration and scopes on the server, and make a token where one is short |
| `<collection> refused the credential (403)` | The token lacks a scope, or its account lacks the permission for what the command does | Compare the token's scopes with the table on [Commands](../Reference/Commands.md), then ask the project administrator for the permission |
| `Could not reach <collection>`, then `[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed` | The server's certificate comes from an authority this computer does not trust | Do the fix under Trusted Certificate |
| `Could not reach <collection>`, then `[WinError 10060] A connection attempt failed` on Windows after about 20 seconds, or `timed out` | No server answers at that address, or a firewall drops the request | Open the address in a browser on the same computer. Correct the `collection` line, or ask the server's administrator |
| `Could not reach <collection>`, then `getaddrinfo failed` on Windows or `Name or service not known` on Linux | The computer cannot find the server's name | Correct the name on the `collection` line. Where the name is right, the computer is off the server's network |
| `Could not reach <collection>`, then `No connection could be made because the target machine actively refused it` on Windows or `Connection refused` on Linux | The port in the address is wrong, or a proxy setting sends the request to a proxy that does not answer | Correct the address, or do the fix under Proxy |
| `<collection> answered 404`, then an address and `TF200016: The following project does not exist` | The project name in the settings file is wrong | Correct the `project` line |
| `Project <project> has no work item type Feature`, from `cm record fields` | The project name is wrong, or the project has no such type | Correct the `project` line, or name a type the project has |
| `<collection> refused the credential (401)`, with a token that works elsewhere | The collection's name on the `collection` line is wrong, and the server answers a collection it does not have as it answers a refused token | Correct the `collection` line, such as to end in `/DefaultCollection` |

## Git

| Message | Cause | Fix |
| --- | --- | --- |
| Git asks for `Username for`, then the server's address, and then for a password | Git has no way to sign in by itself. On Windows the credential helper is missing, or the server does not know your Windows account. On Linux, Git has no Windows account to offer | On Windows, run `git config --global credential.helper manager`. Elsewhere, do the fix under Token For Git |
| `fatal: could not read Username for`, then the address, then `terminal prompts disabled` | The same cause, in a script or a build, where Git cannot ask a person | The same fix |
| `fatal: Authentication failed for`, then the address | You typed a user name and a token or password, and the server refused them. A token typed as the password fails on a server that offers Windows sign-in, since Git tries that sign-in with what you typed | Do the fix under Token For Git |
| `warning: use of unencrypted HTTP remote URLs is not recommended`, on each clone, fetch, pull, and push | The server's address starts with `http`, and Git Credential Manager warns about it. The command still does its work | Do the fix under Plain HTTP Warning |
| `SSL certificate`, then `self-signed certificate` or `unable to get local issuer certificate`, such as `SSL certificate OpenSSL verify result: self-signed certificate (18)`. On Linux, `server certificate verification failed` | Git does not trust the authority that signed the server's certificate | Do the fix under Trusted Certificate |
| `Failed to connect to`, then the server's address and port, `via`, and another address | A proxy setting sends Git to a proxy that does not answer, or that cannot reach the server | Do the fix under Proxy |
| `HTTP_1_1_REQUIRED` on a clone, a push, or a Git Large File Storage call | The server refuses the later version of the protocol that Git tries first | In the clone, run `git config http.version HTTP/1.1`. For a clone, add `-c http.version=HTTP/1.1` after `git clone` |
| `TF200016: The following project does not exist` | The project's name in the clone's address is wrong, as it is after a project is renamed | Run `git remote set-url origin <collection>/<project>/_git/<repository>` in the clone |
| A clone or a pull stops at `Filtering content` and does not end, or fails with a message about `smudge` | The repository keeps large files in Git Large File Storage, and the server does not have them | Do the fix under Large Files. A switch of branches that stopped on the filter leaves the clone half switched. `git checkout -- .` and then `git clean -fd` put it back, and `GIT_LFS_SKIP_SMUDGE=1` before the switch command lets it through |
| A clone, a merge, a checkout, or a pull prints `Updating files: 100%` and does not end, with no prompt | The repository keeps large files in Git Large File Storage, which is waiting to sign in to the server for them, and the terminal shows no prompt | Press Ctrl+C in the terminal, then do the fix under Stopped Merge |
| A switch of branches or a checkout prints `warning: use of unencrypted HTTP remote URLs is not recommended` again and again, and does not end | Git Large File Storage asks Git Credential Manager to sign in for each large file over plain HTTP, and the manager has no way to show its sign-in window, as in a terminal a script started | Press Ctrl+C in the terminal, and put the clone back. See Stopped Merge. Then run the command again with the token, with `-c http.extraHeader` after `git`. See Token For Git. |
| `error: The following untracked working tree files would be overwritten by merge:`, then a file's name, such as `.gitattributes` | A merge you stopped had written that file to your folder before it stopped | Delete the file and merge again. See Stopped Merge under Large Files. |
| `Unable to create`, then a path that ends in `index.lock`, then `File exists` | A Git command in the clone was stopped before it ended, such as a merge that waited on a large file, and its lock file is still there | See that no Git command is running in the clone, then delete the file `index.lock` in the clone's `.git` folder. Stopped Merge has the command |
| A push ends with a line that the remote does not support the Git Large File Storage locking API | The server has no file locking for large files | In the clone, run `git config lfs.locksverify false` |
| A push ends with `Locking support detected on remote "origin". Consider enabling it with:` and a `git config` command | The server has file locking for large files, and the clone has no `lfs.locksverify` setting. The line is advice, and the push went through | In the clone, run `git config lfs.locksverify true` to have Git Large File Storage check the locks on each push, or `git config lfs.locksverify false` to leave the check out. Either setting stops the line |

## Pipeline

The pipeline engineer does these fixes. [Pipelines](../Configuration/Pipelines.md) lists the messages of the kit's own steps.

| Message in the build | Cause | Fix |
| --- | --- | --- |
| `This pipeline needs permission to access a resource before this run can continue` | A pipeline's first build asks to use the agent pool | Open the build, select View, select Permit, and select Permit again to confirm |
| The build stays queued and names no agent | The pool has no agent that is online | Start the agent. See [Build Agent](../Configuration/Build-Agent.md). |
| `refused the credential (401)` from a step of the kit | The pipeline's `cm-token` variable is absent, or its token expired or lacks a scope | Make a token and put it in the variable |
| `certificate verify failed` from a step of the kit | The agent's account does not trust the authority that signed the server's certificate | Do the fix under Trusted Certificate, for the account the agent runs as, and start the agent again |
| The checkout step fails on the server's certificate | The agent's own Git does not trust that authority | On Windows, configure the agent with `--gitUseSChannel`. On Linux, configure it with `--sslcacert` and the certificate file, and set `SSL_CERT_FILE` to a file of the system's certificates with that one added, when you configure the agent and each time it starts. `--sslcacert` alone leaves the agent refusing the certificate. See [Build Agent](../Configuration/Build-Agent.md). |
| A step that runs Git by itself fails on the certificate, after the checkout step passed | Git in a step does not read the agent's certificate setting | Set `GIT_SSL_CAINFO` to the certificate file in that step's `env` lines |

## Token Check

This check tells a token fault from a fault of the settings file. It asks the server for its list of projects with the token in `CM_TOKEN`, and uses no part of the kit.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
(Invoke-RestMethod -Headers @{ Authorization = "Basic $pair" } "<collection>/_apis/projects?api-version=7.0").value.name
```

Bash:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -u ":$<token-variable>" "<collection>/_apis/projects?api-version=7.0"
```

With a good token, PowerShell prints the names of the collection's projects and Bash prints `200`. With a token the server refuses, PowerShell prints an error with the line `TF400813: Resource not available for anonymous access. Client authentication required.` and Bash prints `401`. A token that passes here and fails in a kit command lacks the scope that command needs.

On a Windows computer whose account the server knows, you can also ask with your Windows account and no token. This tells you whether the server knows your account.

PowerShell:

```powershell
(Invoke-RestMethod -UseDefaultCredentials -Uri "<collection>/_apis/projects?api-version=7.0").value.name
```

Bash:

```bash
curl -s -o /dev/null -w '%{http_code}\n' --ntlm -u : "<collection>/_apis/projects?api-version=7.0"
```

PowerShell prints the project names, and Git Bash prints `200`. An answer of `401` means the server refuses your Windows account, and the server's administrator has to add you to the project.

## Token For Git

Where Git cannot sign in with a Windows account, send a personal access token with the scope Code (Read), or Code (Read and write) to push. Git takes the token in a header that you add to the command. The first line below makes the header's value from the token in `CM_TOKEN`, so the token's text stays out of the command. Where your settings file's `token_variable` line names another variable, write that one in the first line.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
git -c http.extraHeader="Authorization: Basic $pair" clone <collection>/<project>/_git/<repository>
```

Bash:

```bash
pair=$(printf ':%s' "$<token-variable>" | base64 -w0)
git -c http.extraHeader="Authorization: Basic $pair" clone <collection>/<project>/_git/<repository>
```

Git prints `Cloning into '<repository>'...`, then its progress, and asks for no password. The header belongs to the one command, and the clone does not keep it. Put the same `-c` option after `git` on a later fetch, pull, or push in that clone.

## Plain HTTP Warning

Tell Git Credential Manager that the plain `http` address is expected. Run this in the clone.

PowerShell:

```powershell
git config credential.allowUnsafeRemotes true
```

Bash:

```bash
git config credential.allowUnsafeRemotes true
```

The command prints no line, and a fetch in that clone then prints no warning. With `--global` after `git config`, the setting covers your clones on the computer. The setting hides the warning, and the connection stays as it was. A server reached over plain `http` sends your work unencrypted, and moving it to `https` is the server administrator's decision.

## Trusted Certificate

A server with an `https` address proves who it is with a certificate, and an authority signs that certificate. An organization often runs an authority of its own, which a computer does not trust until it has that authority's certificate. Ask the server's administrator for the certificate as a file in PEM form, which is text that starts with `-----BEGIN CERTIFICATE-----`. `<certificate-file>` is that file's path.

On Windows, the lasting fix is to have the certificate added to the computer's trusted root certificates, which an administrator does. The kit on Windows reads those, and needs no file. Git for Windows reads them once you tell it to. On Linux, name the file to Git.

PowerShell:

```powershell
git config --global http.sslBackend schannel
```

Bash:

```bash
git config --global http.sslCAInfo <certificate-file>
```

The commands print no line. Git then accepts the server's certificate.

The kit reads the file from the `SSL_CERT_FILE` environment variable, on Windows and on Linux.

PowerShell:

```powershell
$env:SSL_CERT_FILE = "<certificate-file>"
```

Bash:

```bash
export SSL_CERT_FILE=<certificate-file>
```

The command prints no line, and the kit's command then reaches the server. The variable lasts until you close the terminal. Use it on Windows where the authority is not among the trusted roots yet. Git does not read `SSL_CERT_FILE`, so Git needs its own setting above. In a build step, Git reads the file from the `GIT_SSL_CAINFO` environment variable.

To try the file with Git on Windows before the authority is among the trusted roots, name the file and Git's other way of checking certificates in the one command. `git -c http.sslBackend=openssl -c http.sslCAInfo=<certificate-file> ls-remote <collection>/<project>/_git/<repository>` lists the repository's branches.

## Proxy

A proxy is a computer that passes requests on to the internet. A server inside your network is reached without it. The kit and Git both send a request through the proxy that the `HTTP_PROXY` or `HTTPS_PROXY` environment variable names, and both leave the proxy out for a server that the `NO_PROXY` variable names. On Windows the kit also follows the proxy in the Windows settings where those variables are unset, the one under Settings, then Network and internet, then Proxy. `<server>` is the name of the computer that runs the server, as the collection's address has it.

PowerShell:

```powershell
$env:NO_PROXY = "<server>"
```

Bash:

```bash
export NO_PROXY=<server>
```

The command prints no line, and the kit and Git then reach the server. The variable lasts until you close the terminal. Where Git alone is sent to a proxy, by an `http.proxy` line in its settings, `git config --global --get http.proxy` prints that line's value, and `git config --global --unset http.proxy` removes it.

## Large Files

Git Large File Storage keeps a large file outside the repository's history and leaves a small pointer file in its place. A clone fetches the large files after the history. Where the server you clone from has the pointers and not the files, as it does when the files stayed on another network, that fetch cannot finish. Tell Git to keep the pointer files and to fetch no large file.

For a clone, set the variable first.

PowerShell:

```powershell
$env:GIT_LFS_SKIP_SMUDGE = "1"
git clone <collection>/<project>/_git/<repository>
```

Bash:

```bash
export GIT_LFS_SKIP_SMUDGE=1
git clone <collection>/<project>/_git/<repository>
```

The clone ends without the step named `Filtering content`.

In a clone you have, set the same thing for good. Run these in the clone.

PowerShell:

```powershell
git config lfs.fetchexclude "*"
git lfs install --skip-smudge --local
```

Bash:

```bash
git config lfs.fetchexclude "*"
git lfs install --skip-smudge --local
```

The first command prints no line. The second prints `Updated Git hooks.` and `Git LFS initialized.` A pull in that clone then leaves the pointer files as they are. The kit reads commits and file names from the server, so it works the same with pointer files.

### Real Files

The setting above leaves each large file as a pointer file. Where your work needs the files themselves and the server has them, fetch them with a personal access token that has the scope Code (Read). Git Large File Storage takes the token in the same header as Token For Git above, and the first line makes the header's value from the token in `CM_TOKEN`. The option `lfs.fetchexclude` with no value lifts the setting for this one command. Run these in the clone.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
git -c lfs.fetchexclude="" -c http.extraHeader="Authorization: Basic $pair" lfs pull
```

Bash:

```bash
pair=$(printf ':%s' "$<token-variable>" | base64 -w0)
git -c lfs.fetchexclude= -c http.extraHeader="Authorization: Basic $pair" lfs pull
```

The command exits 0, and each large file in your folder is then the file itself. To check, run `git lfs ls-files` in the clone. It prints a line for each large file, with `*` before the name of a file your folder has and `-` before the name of one that is still a pointer file.

### Stopped Merge

A merge, a checkout, or a pull in a clone you have can stop on the same files. Git prints `Updating files: 100%` and then waits, with no prompt, while Git Large File Storage tries to sign in to the server. Press Ctrl+C in the terminal to end the command.

The stopped command can leave its lock file in the clone's `.git` folder. The next Git command in the clone then prints these lines and exits 1. `<clone-folder>` is the clone's folder.

```text
error: Unable to create '<clone-folder>/.git/index.lock': File exists.

Another git process seems to be running in this repository, e.g.
an editor opened by 'git commit'. Please make sure all processes
are terminated then try again. If it still fails, a git process
may have crashed in this repository earlier:
remove the file manually to continue.
```

See that no Git command is still running in the clone, then delete the lock file.

PowerShell:

```powershell
Remove-Item .git\index.lock
```

Bash:

```bash
rm .git/index.lock
```

The command prints no line. Then run the two commands under Large Files that keep the pointer files, and run your command again.

A merge you stopped can leave a file in your folder that it started to write. The next merge then prints these lines and exits 1.

```text
error: The following untracked working tree files would be overwritten by merge:
	.gitattributes
Please move or remove them before you merge.
Aborting
```

`git status` lists the file under `Untracked files`. Where the file is one the stopped merge left, and not one you wrote, delete it and merge again. This example deletes `.gitattributes`, and `<integration-branch>` is the branch you were merging.

PowerShell:

```powershell
Remove-Item .gitattributes
git merge origin/<integration-branch>
```

Bash:

```bash
rm .gitattributes
git merge origin/<integration-branch>
```

The merge prints the files it changed and exits 0. A large file it brought in is a pointer file in your folder, which is a few lines of text that start with `version https://git-lfs.github.com/spec/v1`.

## Examples

On the development computer, the messages of the Kit table were produced on purpose with `cm record fields Feature` in a copy of a workspace, each with another `collection` line.

| Collection line | Message |
| --- | --- |
| The server's address with port 9, where no program listens | `Could not reach ...: [WinError 10061] No connection could be made because the target machine actively refused it` |
| A name no server has | `Could not reach ...: [Errno 11001] getaddrinfo failed` |
| An address where no computer answers | `Could not reach ...: [WinError 10060] A connection attempt failed because the connected party did not properly respond after a period of time`, after 23 seconds |
| A collection the server does not have | `... refused the credential (401)` |

With a wrong `project` line, `cm record fields Feature` printed `Project NoProject has no work item type Feature`, and `cm record load work-items --dry-run` printed `answered 404` with `TF200016: The following project does not exist: NoProject`.

A proxy ran on that computer at `127.0.0.1:8899`. With `HTTP_PROXY` naming it, the kit's command worked, and the proxy's log had the request to the server. With `HTTP_PROXY` naming `127.0.0.1:9`, where no program listens, the command printed `actively refused it`. With `NO_PROXY` naming the server, it worked again without the proxy. Git through the dead proxy printed `Failed to connect to <server> port 80 via 127.0.0.1 after 2095 ms: Could not connect to server`. With the variables unset and the proxy named in the Windows settings, the kit went through it, and failed the same way when the settings named the dead one. The Windows settings were then set back.

The server also answers at an `https` address, with a certificate it signed itself. That certificate was among the computer's trusted roots, so the kit and Git with `schannel` both reached the server with no file. Git with its other way of checking printed `SSL certificate OpenSSL verify result: self-signed certificate (18)`, and reached it once `http.sslCAInfo` named the certificate. A server on that computer with a certificate from an authority Windows lacked gave the kit `[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate`, and the kit reached it once `SSL_CERT_FILE` named that authority's file.

A repository was made whose large file the server lacked. Its clone printed `Updating files: 100% (3/3), done.` and did not end. The clone with `GIT_LFS_SKIP_SMUDGE` set ended, and left the pointer file in place of the file.

```text
version https://git-lfs.github.com/spec/v1
oid sha256:a48742653620d8aeee06f9aef53889980ead41a44aeb11c5b0996dfc4fbc127b
size 200
```

After the two commands of Large Files, a pull printed `Already up to date.`, and `git lfs ls-files` printed `a487426536 - map.bin`.

## Untested

No token with one scope alone or past its day was tried, since making a token is the CM Lead's alone. So the page cannot say which cause the server reports as `(401)` and which as `(403)`. `HTTP_1_1_REQUIRED` has not been reproduced, since the server answered the later protocol, and making it refuse needs its administrator. The clone that stops at `Filtering content` has not been seen. The clone of a repository whose large file was absent stopped at `Updating files: 100%` in its place. The locking line has not been reproduced. The sign-in that Git Large File Storage waits for has not been completed, so the page fetches the large files with a token and gives no way to fetch them with a Windows account. A stopped checkout and a stopped pull have not been run. The pipeline rows have not been reproduced. The run that proves them is a pipeline of a test project for each row, set up to fail that way.
