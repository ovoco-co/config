"""Sample settings files the tests read."""

SINGLE = """[workspace]
name = "CM System"
network = "office"

[work_tracking]
collection = "http://server/DefaultCollection"
project = "CM-System"
approvers = ["Product Owners"]

[code]
default = "Data-Viewer"

[code.repositories."Data-Viewer"]
integration_branch = "Data-Viewer-Dev"
release_branches = ["release/*"]
protected_branches = ["test"]
build = "Data-Viewer build"
clone = "C:/cm/projects/Data-Viewer"

[code.repositories."Route-Planner"]
integration_branch = "Route-Planner-Dev"
release_branch = "main"
approvers = ["Route Leads"]
atc = false

[atc]
requirements = "requirements"
evidence_store = "C:/cm/evidence"

[branching]
work_item_in_branch = "(\\\\d+)"

[svd]
title = "Software Version Description"

[warehouse]
server = "sql"
cm_database = "CM"
certificate = "C:/cm/certs/server.cer"

[[policies.required_reviewers]]
group = "Configuration Management"

[manual]
kit-env = "C:/cm/env/kit-env"
"""
