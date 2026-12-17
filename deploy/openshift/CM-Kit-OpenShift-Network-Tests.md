# OpenShift Network Tests For cm-kit

These tests check whether a cm-kit Pod can resolve and reach Azure DevOps. They do not authenticate to Azure DevOps or SQL Server.

The cm-kit image has this entrypoint:

```text
ENTRYPOINT ["cm"]
```

Use `--command --` for diagnostic commands that must bypass that entrypoint. Without it, OpenShift passes `python3.13` to cm-kit as though it were a cm module.

## Project And Image

```powershell
oc project mission-planing
$image = "image-registry.openshift-image-registry.svc:5000/mission-planing/cm-kit:0.25.21"
```

Check that the image tag exists:

```powershell
oc describe istag cm-kit:0.25.21
```

## DNS Test

Run Python directly in the image:

```powershell
oc run ado-network-test `
  --rm `
  -it `
  --restart=Never `
  --image=$image `
  --command -- `
  python3.13 -c "import socket; print(socket.gethostbyname('mpdv-ado-01.nos.boeing.com'))"
```

The command prints an IP address, such as:

```text
10.239.0.218
```

The Pod is deleted after the test.

## TCP Test

Check access to Azure DevOps on HTTPS port 443:

```powershell
oc run ado-network-test `
  --rm `
  -it `
  --restart=Never `
  --image=$image `
  --command -- `
  python3.13 -c "import socket; print(socket.create_connection(('mpdv-ado-01.nos.boeing.com', 443), 10))"
```

A successful command prints a connected socket or its remote endpoint. A timeout or connection error means the Pod cannot reach Azure DevOps on port 443.

## HTTPS Test

Check HTTPS and certificate validation:

```powershell
oc run ado-tls-test `
  --rm `
  -it `
  --restart=Never `
  --image=$image `
  --command -- `
  python3.13 -c "import urllib.request; print(urllib.request.urlopen('https://mpdv-ado-01.nos.boeing.com/Tomahawk', timeout=10).status)"
```

A status such as `200`, `401`, or `403` proves that the Pod reached the server and completed TLS. A `401` or `403` is an authentication or permission result, not a network failure.

A certificate verification error means the image does not trust the Boeing CA. Mount the approved CA bundle and set:

```text
SSL_CERT_FILE=/etc/ssl/certs/boeing-ca-bundle.pem
```

Do not disable certificate verification.

## Results

| Result | Meaning | Next step |
| --- | --- | --- |
| DNS prints an IP address | The Pod resolves the Azure DevOps host | Run the TCP test |
| DNS fails | The Pod cannot resolve the host | Ask the cluster or network team to check DNS access |
| TCP connects | The Pod reaches Azure DevOps on port 443 | Run the HTTPS test |
| TCP times out | The network blocks the connection or the server does not answer | Ask the network team to check the route and firewall |
| HTTPS returns `200` | The server answered the request | Run a cm-kit command with the PAT |
| HTTPS returns `401` or `403` | The network and TLS work, but access is refused | Check the PAT and its Azure DevOps permissions |
| HTTPS fails certificate verification | The Pod lacks the Boeing CA bundle | Mount the CA ConfigMap and set `SSL_CERT_FILE` |

## cm-kit Help Test

Run a cm-kit command through its existing entrypoint. Do not use `--command` here:

```powershell
oc run cm-kit-help `
  --rm `
  -it `
  --restart=Never `
  --image=$image `
  -- --help
```

The command shows the cm-kit module list and then deletes the Pod.

## SQL Server Test

This test is separate from the Azure DevOps tests. It checks DNS and TCP access to the SQL Server only:

```powershell
oc run sql-network-test `
  --rm `
  -it `
  --restart=Never `
  --image=$image `
  --command -- `
  python3.13 -c "import socket; print(socket.gethostbyname('SQL-S-22D501S.nos.boeing.com')); print(socket.create_connection(('SQL-S-22D501S.nos.boeing.com', 1433), 10))"
```

A successful result does not prove that the SQL login, database permissions, or certificate work. Test those with a cm-kit Job after the settings, Secret, and CA bundle are mounted.

## Cleanup

The `--rm` option deletes each test Pod after it ends. If a test stops before cleanup:

```powershell
oc delete pod ado-network-test ado-tls-test sql-network-test --ignore-not-found
```
