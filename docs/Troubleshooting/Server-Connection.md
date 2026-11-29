# Server Connection

The kit, Git, or a pipeline can stop with a message when it connects to the work tracking server, which is Azure DevOps Server. Find your message in a table, read its cause, and do the fix. A fix that needs commands has a section of its own further down. The person who met the message does the fix, and the tables say where a fix belongs to the pipeline engineer or to the server's administrator. [Commands](../Reference/Commands.md) lists the kit's other messages.

## Kit

A kit command that fails to connect exits 2. `<collection>` is the address of the collection, as the `collection` line of the settings file has it.

| Message | Cause | Fix |
| --- | --- | --- |
| `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN` | Credential Manager has no token for your account, and the terminal has no variable | Store the token. See Stored Token on [Tokens](../Installation/Tokens.md). |
| `<collection> refused the credential (401)` | The token is wrong, expired, or lacks a scope the command needs. The server answers the three the same way | Do the check under Token Check. Then look at the token's expiration and scopes on the server, and make a token where one is short |
| `<collection> refused the credential (403)` | The token's account lacks the permission for what the command does, such as a write to a project where the account is not a project administrator. A token that lacks a scope gets `(401)` instead | Ask the project administrator for the permission |
| `Could not reach <collection>`, then `[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed` | The server's certificate comes from an authority this computer does not trust | Do the fix under Trusted Certificate |
| `Could not reach <collection>`, then `[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate`, with exit code 2 | The server signed its own certificate, and the certificate is in neither of the computer's stores that Python trusts | Set `SSL_CERT_FILE` to the certificate's file, or have the certificate added to the computer's trusted roots. See Trusted Certificate |
| `Could not reach <collection>`, then `[WinError 10060] A connection attempt failed` on Windows after about 20 seconds, or `timed out` | The request times out at that address, because the address is wrong or a firewall drops the request | Open the address in a browser on the same computer. Correct the `collection` line, or ask the server's administrator |
| `Could not reach <collection>`, then `getaddrinfo failed` on Windows or `Name or service not known` on Linux | The computer cannot find the server's name | Correct the name on the `collection` line. Where the name is right, the computer is off the server's network |
| `Could not reach <collection>`, then `No connection could be made because the target machine actively refused it` on Windows or `Connection refused` on Linux | The port in the address is wrong, or a proxy setting sends the request to a proxy that does not answer | Correct the address, or do the fix under Proxy |
| `<collection> answered 404`, then an address and `TF200016: The following project does not exist` | The project name in the settings file is wrong | Correct the `project` line |
| `Project <project> has no work item type Feature`, from `cm record fields` | The project name is wrong, or the project's process uses other types, such as Issue in the Basic process | Correct the `project` line, or name a type the project has |
| `<collection> refused the credential (401)`, with a token that works elsewhere | The collection's name on the `collection` line is wrong, and the server answers a collection it does not have as it answers a refused token | Correct the `collection` line, such as to end in `/DefaultCollection` |

## Git

| Message | Cause | Fix |
| --- | --- | --- |
| Git asks for `Username for`, then the server's address, and then for a password | Git signs in through a credential helper or a token. On Windows the credential helper is missing, or the server does not know your Windows account. On Linux, Git has a user name and a password alone to offer | On Windows, run `git config --global credential.helper manager`. Elsewhere, do the fix under Token For Git |
| `fatal: could not read Username for`, then the address, then `terminal prompts disabled` | The same cause, in a script or a build, where Git cannot ask a person | The same fix |
| `fatal: Authentication failed for`, then the address | You typed a user name and a token or password, and the server refused them. A token typed as the password fails on a server that offers Windows sign-in, since Git tries that sign-in with what you typed | Do the fix under Token For Git |
| `warning: use of unencrypted HTTP remote URLs is not recommended`, on each clone, fetch, pull, and push | The server's address starts with `http`, and Git Credential Manager warns about it. The command still does its work | Do the fix under Plain HTTP Warning |
| `SSL certificate`, then `self-signed certificate` or `unable to get local issuer certificate`, such as `SSL certificate OpenSSL verify result: self-signed certificate (18)`. On Linux, `server certificate verification failed` | Git does not trust the authority that signed the server's certificate | Do the fix under Trusted Certificate |
| `Failed to connect to`, then the server's address and port, `via`, and another address | A proxy setting sends Git to a proxy that does not answer, or that cannot reach the server | Do the fix under Proxy |
| `HTTP_1_1_REQUIRED` on a clone, a push, or a Git Large File Storage call | The server refuses HTTP/2, the version of the protocol that Git tries first | In the clone, run `git config http.version HTTP/1.1`. For a clone, add `-c http.version=HTTP/1.1` after `git clone` |
| `TF200016: The following project does not exist` | The project's name in the clone's address is wrong, as it is after a project is renamed | Run `git remote set-url origin <collection>/<project>/_git/<repository>` in the clone |
| A clone or a pull stops at `Filtering content` and does not end, or fails with a message about `smudge` | The repository keeps large files in Git Large File Storage, and the server does not have them | Do the fix under Large Files. A switch of branches that stopped on the filter leaves the clone half switched. `git checkout -- .` and then `git clean -fd` put it back, and `GIT_LFS_SKIP_SMUDGE=1` before the switch command lets it through |
| A clone, a merge, a checkout, or a pull shows `Updating files: 100%` and waits there until you press Ctrl+C | The repository keeps large files in Git Large File Storage, which waits to sign in to the server for them, with a sign-in prompt the terminal cannot show | Press Ctrl+C in the terminal, then do the fix under Stopped Merge |
| A switch of branches or a checkout shows `warning: use of unencrypted HTTP remote URLs is not recommended` again and again, and does not end | Git Large File Storage asks Git Credential Manager to sign in for each large file over plain HTTP, and the manager's sign-in window cannot open, as in a terminal a script started | Press Ctrl+C in the terminal, and put the clone back. See Stopped Merge. Then run the command again with the token, with `-c http.extraHeader` after `git`. See Token For Git. |
| `error: The following untracked working tree files would be overwritten by merge:`, then a file's name, such as `.gitattributes` | A merge you stopped had written that file to your folder before it stopped | Delete the file and merge again. See Stopped Merge under Large Files. |
| `Unable to create`, then a path that ends in `index.lock`, then `File exists` | A Git command in the clone was stopped before it ended, such as a merge that waited on a large file, and its lock file is still there | Close each window that runs a Git command in the clone, then delete the file `index.lock` in the clone's `.git` folder. Stopped Merge has the command |
| A push ends with `Locking support detected on remote "origin". Consider enabling it with:` and a `git config` command | The server has file locking for large files, and the clone leaves `lfs.locksverify` unset. The line is advice, and the push went through | In the clone, run `git config lfs.locksverify true` to have Git Large File Storage check the locks on each push, or `git config lfs.locksverify false` to leave the check out. Either setting stops the line |

## Pipeline

The pipeline engineer does these fixes. [Pipelines](../Configuration/Pipelines.md) lists the messages of the kit's own steps.

| Message in the build | Cause | Fix |
| --- | --- | --- |
| `This pipeline needs permission to access a resource before this run can continue` | A pipeline's first build asks to use the agent pool | Open the build, select View, select Permit, and select Permit again to confirm |
| The build stays queued, and its request in the pool waits for an agent | Each agent of the pool is offline | Start the agent. See [Build Agent](../Configuration/Build-Agent.md). |
| `No agent found in pool <agent-pool> which satisfies the specified demands`, then the agent version the build asks for, and the build fails | The pool the pipeline file names has zero agents | Name the pool that has the agent on the file's `pool` line, by a pull request. See [Build Agent](../Configuration/Build-Agent.md). |
| `refused the credential (401)` from a step of the kit | The pipeline's `cm-token` variable is absent, or its token expired or lacks a scope | Make a token and put it in the variable |
| `certificate verify failed` from a step of the kit | The agent's account does not trust the authority that signed the server's certificate | Do the fix under Trusted Certificate, for the account the agent runs as, and start the agent again |
| The checkout step fails on the server's certificate | The agent's own Git does not trust that authority | On Windows, configure the agent with `--gitUseSChannel`. On Linux, configure it with `--sslcacert` and the certificate file, and set `SSL_CERT_FILE` to a file of the system's certificates with that one added, when you configure the agent and each time it starts. `--sslcacert` alone leaves the agent refusing the certificate. See [Build Agent](../Configuration/Build-Agent.md). |
| A step that runs Git by itself fails on the certificate, after the checkout step passed | Git in a step does not read the agent's certificate setting | Set `GIT_SSL_CAINFO` to the certificate file in that step's `env` lines |

## Token Check

This check tells a token fault from a fault of the settings file. It asks the server for its list of projects with the token in `CM_TOKEN`, and reaches the server directly, outside the kit.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
(Invoke-RestMethod -Headers @{ Authorization = "Basic $pair" } "<collection>/_apis/projects?api-version=7.0").value.name
```

Git Bash:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -u ":$<token-variable>" "<collection>/_apis/projects?api-version=7.0"
```

With a good token, PowerShell shows the names of the collection's projects and Bash shows `200`. With a token the server refuses, PowerShell shows an error with the line `TF400813: Resource not available for anonymous access. Client authentication required.` and Bash shows `401`. A token that passes here and fails in a kit command lacks the scope that command needs.

On a Windows computer whose account the server knows, you can also ask with your Windows account alone. This tells you whether the server knows your account.

PowerShell:

```powershell
(Invoke-RestMethod -UseDefaultCredentials -Uri "<collection>/_apis/projects?api-version=7.0").value.name
```

Git Bash:

```bash
curl -s -o /dev/null -w '%{http_code}\n' --ntlm -u : "<collection>/_apis/projects?api-version=7.0"
```

PowerShell shows the project names, and Git Bash shows `200`. An answer of `401` means the server refuses your Windows account, and the server's administrator has to add you to the project.

## Token For Git

Where Git cannot sign in with a Windows account, send a personal access token with the scope Code (Read), or Code (Read and write) to push. Git takes the token in a header that you add to the command. The first line below makes the header's value from the token in `CM_TOKEN`, so the token's text stays out of the command. Where your settings file's `token_variable` line names another variable, write that one in the first line.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
git -c http.extraHeader="Authorization: Basic $pair" clone <collection>/<project>/_git/<repository>
```

Git Bash:

```bash
pair=$(printf ':%s' "$<token-variable>" | base64 -w0)
git -c http.extraHeader="Authorization: Basic $pair" clone <collection>/<project>/_git/<repository>
```

Git shows `Cloning into '<repository>'...`, then its progress, and the clone completes with the token in the header. The header belongs to the one command, and the clone does not keep it. Put the same `-c` option after `git` on each fetch, pull, or push after that in the clone.

## Plain HTTP Warning

Tell Git Credential Manager that the plain `http` address is expected. Run this in the clone.

PowerShell:

```powershell
git config credential.allowUnsafeRemotes true
```

Git Bash:

```bash
git config credential.allowUnsafeRemotes true
```

The next prompt appears when the command ends, and a fetch in that clone then shows its usual lines and ends, with the warning gone. With `--global` after `git config`, the setting covers your clones on the computer. The setting hides the warning, and the connection stays as it was. A server reached over plain `http` sends your work unencrypted, and moving it to `https` is the server administrator's decision.

## Trusted Certificate

A server with an `https` address proves who it is with a certificate, and an authority signs that certificate. An organization often runs an authority of its own, which a computer does not trust until it has that authority's certificate. Ask the server's administrator for the certificate as a file in PEM form, which is text that starts with `-----BEGIN CERTIFICATE-----`. `<certificate-file>` is that file's path.

On Windows, the lasting fix is to have the certificate added to the computer's trusted root certificates, which an administrator does. The kit on Windows reads them from that store. Git for Windows reads them once you tell it to. On Linux, name the file to Git.

PowerShell:

```powershell
git config --global http.sslBackend schannel
```

Git Bash:

```bash
git config --global http.sslCAInfo <certificate-file>
```

The next prompt appears when each command ends. Git then accepts the server's certificate.

The kit on Windows trusts two of the computer's stores, Trusted Root Certification Authorities, `Root`, and Intermediate Certification Authorities, `CA`. A certificate in either store lets the kit reach the server, so to take a certificate away, take it out of both. List the copies of the server's certificate in the two stores.

PowerShell:

```powershell
Get-ChildItem Cert:\LocalMachine\Root, Cert:\LocalMachine\CA | Where-Object Subject -like '*<server-address>*' | Select-Object PSParentPath, Thumbprint, Subject
```

Git Bash:

```bash
powershell.exe -NoProfile -Command "Get-ChildItem Cert:\LocalMachine\Root, Cert:\LocalMachine\CA | Where-Object Subject -like '*<server-address>*' | Select-Object PSParentPath, Thumbprint, Subject"
```

The command lists each copy, with its store at the end of `PSParentPath`, its thumbprint, and `CN=` and the server's name. When the command lists zero copies, on a server that signed its own certificate, the kit stops with `CERTIFICATE_VERIFY_FAILED` and `self-signed certificate`, and exits 2.

The kit reads the file from the `SSL_CERT_FILE` environment variable, on Windows and on Linux.

PowerShell:

```powershell
$env:SSL_CERT_FILE = "<certificate-file>"
```

Git Bash:

```bash
export SSL_CERT_FILE=<certificate-file>
```

The next prompt appears when the command ends, and the kit's command then reaches the server. The variable lasts until you close the terminal. Use it on Windows where the authority is not among the trusted roots yet, or where the certificate is in neither store. Git does not read `SSL_CERT_FILE`, so Git needs its own setting above. In a build step, Git reads the file from the `GIT_SSL_CAINFO` environment variable.

To try the file with Git on Windows before the authority is among the trusted roots, name the file and Git's other way of checking certificates in the one command. `git -c http.sslBackend=openssl -c http.sslCAInfo=<certificate-file> ls-remote <collection>/<project>/_git/<repository>` lists the repository's branches.

## Proxy

A proxy is a computer that passes requests on to the internet. The kit and Git reach a server inside your network directly. The kit and Git both send a request through the proxy that the `HTTP_PROXY` or `HTTPS_PROXY` environment variable names, and both leave the proxy out for a server that the `NO_PROXY` variable names. On Windows the kit also follows the proxy in the Windows settings where those variables are unset, the one under Settings, then Network and internet, then Proxy. `<server>` is the name of the computer that runs the server, as the collection's address has it.

PowerShell:

```powershell
$env:NO_PROXY = "<server>"
```

Git Bash:

```bash
export NO_PROXY=<server>
```

The next prompt appears when the command ends, and the kit and Git then reach the server. The variable lasts until you close the terminal. Where Git alone is sent to a proxy, by an `http.proxy` line in its settings, `git config --global --get http.proxy` shows that line's value, and `git config --global --unset http.proxy` removes it.

## Large Files

Git Large File Storage keeps a large file outside the repository's history and leaves a small pointer file in its place. A clone fetches the large files after the history. Where the server you clone from has the pointers and not the files, as it does when the files stayed on another network, that fetch cannot finish. Tell Git to keep the pointer files in place of the large files.

For a clone, set the variable first.

PowerShell:

```powershell
$env:GIT_LFS_SKIP_SMUDGE = "1"
git clone <collection>/<project>/_git/<repository>
```

Git Bash:

```bash
export GIT_LFS_SKIP_SMUDGE=1
git clone <collection>/<project>/_git/<repository>
```

The clone ends with `Updating files: 100%` and `done.`, and skips the step named `Filtering content`.

In a clone you have, set the same thing for good. Run these in the clone.

PowerShell:

```powershell
git config lfs.fetchexclude "*"
git lfs install --skip-smudge --local
```

Git Bash:

```bash
git config lfs.fetchexclude "*"
git lfs install --skip-smudge --local
```

The next prompt appears when the first command ends. The second shows `Updated Git hooks.` and `Git LFS initialized.` A pull in that clone then leaves the pointer files as they are. The kit reads commits and file names from the server, so it works the same with pointer files.

### Real Files

The setting above leaves each large file as a pointer file. Where your work needs the files themselves and the server has them, fetch them with a personal access token that has the scope Code (Read). Git Large File Storage takes the token in the same header as Token For Git above, and the first line makes the header's value from the token in `CM_TOKEN`. The option `lfs.fetchexclude` set to a blank value lifts the setting for this one command. Run these in the clone.

PowerShell:

```powershell
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes(":$env:<token-variable>"))
git -c lfs.fetchexclude="" -c http.extraHeader="Authorization: Basic $pair" lfs pull
```

Git Bash:

```bash
pair=$(printf ':%s' "$<token-variable>" | base64 -w0)
git -c lfs.fetchexclude= -c http.extraHeader="Authorization: Basic $pair" lfs pull
```

The command exits 0, and each large file in your folder is then the file itself. To check, run `git lfs ls-files` in the clone. It shows a line for each large file, with `*` before the name of a file your folder has and `-` before the name of one that is still a pointer file.

### Stopped Merge

A merge, a checkout, or a pull in a clone you have can stop on the same files. Git shows `Updating files: 100%` and waits there while Git Large File Storage tries to sign in to the server. Press Ctrl+C in the terminal to end the command.

The stopped command can leave its lock file in the clone's `.git` folder. The next Git command in the clone then shows these lines and exits 1. `<clone-folder>` is the clone's folder.

```text
error: Unable to create '<clone-folder>/.git/index.lock': File exists.

Another git process seems to be running in this repository, e.g.
an editor opened by 'git commit'. Please make sure all processes
are terminated then try again. If it still fails, a git process
may have crashed in this repository earlier:
remove the file manually to continue.
```

Close each window that runs a Git command in the clone, then delete the lock file.

PowerShell:

```powershell
Remove-Item .git\index.lock
```

Git Bash:

```bash
rm .git/index.lock
```

The next prompt appears when the command ends. Then run the two commands under Large Files that keep the pointer files, and run your command again.

A merge you stopped can leave a file in your folder that it started to write. The next merge then shows these lines and exits 1.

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

Git Bash:

```bash
rm .gitattributes
git merge origin/<integration-branch>
```

The merge shows the files it changed and exits 0. A large file it brought in is a pointer file in your folder, which is a few lines of text that start with `version https://git-lfs.github.com/spec/v1`.

## Examples

On the development computer, the messages were produced with `cm record fields Feature` in the system's workspace, `C:\cm\projects\cm-workspace`, in Windows PowerShell. The settings file stayed as it was, and each message came from the terminal's variables.

| Terminal | Message | Exit code |
| --- | --- | --- |
| `CM_TOKEN` unset | `CM_TOKEN is not set, and Credential Manager has no cm-kit/CM_TOKEN` | 2 |
| `CM_TOKEN` set to a made-up value | `http://<server>/DefaultCollection refused the credential (401)` | 2 |
| `HTTP_PROXY` naming `http://127.0.0.1:9`, a port that refuses each connection | `Could not reach http://<server>/DefaultCollection: [WinError 10061] No connection could be made because the target machine actively refused it` | 2 |
| The same, with `NO_PROXY` naming `<server>` | The fields of the Feature type, in PowerShell and in Git Bash | 0 |

Git through the dead proxy refused the same way, with the proxy's address after `via`.

```text
fatal: unable to access 'http://<server>/DefaultCollection/CM-System/_git/Data-Viewer/': Failed to connect to <server> port 80 via 127.0.0.1 after 2076 ms: Could not connect to server
```

The commands of Token Check showed the collection's projects in PowerShell and `200` in Git Bash with the token. With a made-up token, PowerShell showed `TF400813: Resource not available for anonymous access. Client authentication required.` and Git Bash showed `401`. The check with the Windows account showed the same projects in PowerShell, and `200` in Git Bash.

The server also answers at an `https` address, with a certificate it signed itself, which is among the computer's trusted roots. `git ls-remote` with `http.sslBackend=schannel` listed the branches of `Data-Viewer`, with `http.sslCAInfo` unset. With `http.sslBackend=openssl` it showed `SSL certificate OpenSSL verify result: self-signed certificate (18)`.

The messages of a wrong line came from the same workspace, with one line of its settings file changed for each run and set back after it. Each command exited 2.

| Line of the settings file | Message |
| --- | --- |
| `collection` with port 8081, which refuses each connection | `Could not reach http://<server>:8081/DefaultCollection: [WinError 10061] No connection could be made because the target machine actively refused it` |
| `collection` with a name DNS cannot resolve | `Could not reach http://adoserver.invalid/DefaultCollection: [Errno 11001] getaddrinfo failed` |
| `collection` with an address that drops each request | `[WinError 10060] A connection attempt failed`, after 22 seconds |
| `collection` with a collection the server lacks | `http://<server>/OtherCollection refused the credential (401)` |
| `project` with a project the server lacks, from `cm record fields Feature` | `Project CM-Systems has no work item type Feature` |
| The same, from `cm record load work-items --dry-run` | `answered 404`, then the address and `TF200016: The following project does not exist: CM-Systems` |

With the proxy `127.0.0.1:9` set in the Windows settings and the proxy variables unset, the kit showed the same `[WinError 10061]` message as with `HTTP_PROXY`. With `NO_PROXY` naming the server, it showed the fields. The Windows setting was then put back.

Tokens made on the server's Tokens page told the two answers apart. A token that lacked a scope, a token whose day was past, and a made-up token each gave `(401)`. The token of the project lead's account, which is not in Project Administrators, gave `(403)` on `cm project setup --write`.

With `http.sslBackend=openssl` and `http.sslCAInfo` unset, `git ls-remote` over `https` showed `self-signed certificate (18)`. After `git config --global http.sslCAInfo` named the server's certificate in Git Bash, the same command listed the branches. The setting was then removed. The kit, with `SSL_CERT_FILE` naming a file that leaves that certificate out, still reached the `https` address, since Windows trusts it.

The server's certificate, `CN=` and the server's name, was in `Root` and in `CA` of the computer. With it taken out of `Root` alone, the kit still reached `https://<server-address>/DefaultCollection`. With it taken out of both, the kit stopped and exited 2.

```text
Could not reach https://<server-address>/DefaultCollection: [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: self-signed certificate (_ssl.c:1081)
```

With `$env:SSL_CERT_FILE = 'C:\cm\transfer\server-cert.pem'`, the kit reached the server again and listed the fields. The certificate was then put back in both stores, and the `https` address answered `200`.

Two branches with a large file were made on `Workflow-Control` for Large Files. The server lacked the file of one of them. A clone of that branch with the token header failed after the history.

```text
error: external filter 'git-lfs filter-process' failed
fatal: sample.bin: smudge filter lfs failed
warning: Clone succeeded, but checkout failed.
```

`git lfs logs last` in that clone named `LFS object not found: [404]`. The clone with `GIT_LFS_SKIP_SMUDGE` set ended with `Updating files: 100% (23/23), done.`, and `sample.bin` was a pointer file. A merge of that branch, in a clone with `http.extraHeader` unset, showed the plain HTTP warning again and again and did not end. Git opened a prompt for `Username for 'http://<server>'`. The merge was ended after two minutes, and it left `.git/index.lock` and an untracked `.gitattributes`. The next merge stopped on the lock file with the lines under Stopped Merge. After `rm .git/index.lock`, a merge with the untracked file showed the `untracked working tree files would be overwritten by merge` lines. Deleting the file let the merge through, with `sample.bin` as a pointer file.

The first command of Large Files ended at the next prompt, and the second showed `Updated Git hooks.` and `Git LFS initialized.`, in PowerShell and in Git Bash. In the clone with both branches merged, the command of Real Files fetched the one file the server had, and exited 2 for the other.

```text
[6010b6ccc0578e98fbb25f834eb3849be4c795ae1b5ec78ddb5a6893dbf5bfaa] LFS object not found: [404] LFS object not found
1c867a5bd2 * present.bin
6010b6ccc0 - sample.bin
```

A push from a clone with `lfs.locksverify` unset ended with the locking line. After `git config lfs.locksverify true`, the next push ended with the line that names the branch, and the locking line was gone. The branches were deleted after the run.

```text
Locking support detected on remote "origin". Consider enabling it with:
  $ git config lfs.http://<server>/DefaultCollection/CM-System/_git/Workflow-Control.git/info/lfs.locksverify true
```

For the Pipeline table, a branch of `Data-Viewer` named the pool `Default`, which has zero agents, and a build of it was queued. The build waited with `This pipeline needs permission to access a resource before this run can continue`.

![A build of Data-Viewer waiting, with the message that the pipeline needs permission to access a resource, and a View button](../../src/setup/examples/screenshots/build-waiting-for-permission-to-a-pool.png)

View, then Permit, asked `Permit access?` for the queue `Default`. After Permit, the build failed with `No agent found in pool Default which satisfies the specified demands: Agent.Version -gtVersion 2.213.2`. The permission was taken back and the branch deleted.

A branch of `Data-Viewer` whose gate step set `CM_TOKEN` to a made-up value was built, 2174. The gate step failed, and its log ended with these lines.

```text
http://<server>/DefaultCollection refused the credential (401)
##[error]Cmd.exe exited with code '2'.
```

The branch was then deleted. With the one agent of pool `Windows` turned off in its pool, a build of `Data-Viewer`'s integration branch, 2175, stayed `notStarted` for a minute. Its job read `pending`, and its request in the pool waited for an agent. Once the agent was turned on again, the build started and passed.
