# Token Renewal

Replace a personal access token before it expires. Each person whose token it is does this, and the pipeline engineer replaces a pipeline's token.

## Schedule

Renew before the token's expiry day.

## Steps

### Make A Token With The Same Scopes (A/B)

Make a new token with the scopes of the one it replaces. For the commands, see [Make A Personal Access Token](../Tasks/Make-A-Personal-Access-Token.md), under Renewal.

### Set It In Each Place (A/B)

Set the new token in each place the old one was set. For the commands, see [Make A Personal Access Token](../Tasks/Make-A-Personal-Access-Token.md), under Renewal.

### Revoke The Old Token (A/B)

Revoke the old token on the server. For the commands, see [Make A Personal Access Token](../Tasks/Make-A-Personal-Access-Token.md), under Renewal.
