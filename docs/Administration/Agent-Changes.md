# Agent Changes

Keep a build agent running after a change on its computer. The pipeline engineer does this.

## Schedule

Do this after a program is installed or updated on the agent's computer, or when the agent moves to another pool.

## Steps

### Restart The Agent After An Install (A/B)

Stop the agent and start it again, so it finds the program. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Later Changes.

### Move The Agent To Another Pool (A/B)

Remove the agent from its pool and configure it again. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Later Changes.

### Replace The Kit's Wheel On The Agent (A/B)

Put a later kit wheel in the agent's kit folder. Bravo takes the wheel Kit Upgrades brought in. For the commands, see [Set Up A Build Agent](../Tasks/Set-Up-A-Build-Agent.md), under Later Changes.
