# Tokens

Give the kits the credentials they sign in with. cm-kit signs in to the server with a personal access token, and each kit signs in to SQL Server with a password where it uses a SQL login. Each person who runs a command that reaches the server or the database does this.

## Steps

### Make A Personal Access Token (A/B)

Make a token on the server with the scopes your work needs. Server Project needs more scopes than the loads. For the scopes of each kind of work, see the token page, under Scopes. For the commands, see [Make A Personal Access Token](../Tasks/Make-A-Personal-Access-Token.md).

### Set The Token (A/B)

Put the token in the `CM_TOKEN` variable of the terminal you work in. For the commands, see [Make A Personal Access Token](../Tasks/Make-A-Personal-Access-Token.md).

### Set CMDB-kit's Password (A/B)

Put the SQL login's password in the variable CMDB-kit reads. For the commands, see CMDB-kit's manual, page Open A Terminal For The Kit, under Set The Password.

### Check The Variables (A/B)

Check that the terminal has the token and each password, without showing their values. For the commands, see [Make A Personal Access Token](../Tasks/Make-A-Personal-Access-Token.md).
