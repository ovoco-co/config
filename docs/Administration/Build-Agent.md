# Build Agent

Give the pipelines a computer to run on. The pipeline engineer does this once for each agent.

## Steps

### Check The Agents That Exist (A/B)

Read whether the pool already has an agent online, and use it where it has. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Agents That Exist.

### Make The Pool (A/B)

Make the agent pool on the server. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Make The Pool.

### Get The Agent Package (A/B)

Get the agent's package for the computer. Bravo takes the package Closed Network Files brought in, since the server's Download button reaches the internet. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Get The Agent Package.

### Extract The Package (A/B)

Extract the package into the agent's folder. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Extract The Package.

### Configure The Agent (A/B)

Register the agent with the pool. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Configure The Agent.

### Put The SBOM Tool In The Agent's Tools Folder (B)

Put Microsoft's `sbom-tool`, which Closed Network Files brought in, in the agent's tools folder, so the media build writes its bill of materials with no internet connection. For the commands, see [Record The Software Bill Of Materials](../Tasks/Record-The-Software-Bill-Of-Materials.md), under Place The SBOM Tool On The Agent.

### Run The Agent (A/B)

Start the agent, and check that it reads Online in the pool. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Run The Agent.

### Run The Agent As A Service (A/B)

Run the agent as a service where it has to run without a person signed in. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Agent As A Service.

### Retire An Agent It Replaces (A/B)

Remove an agent the new one replaces. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Retire An Agent It Replaces.
