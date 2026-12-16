-- Migration 10: a facts table for each fact type left in record.db after the work item,
-- code and tag facts moved (Phase 9, step 4d onward). Written once by
-- tools/fact_tables.py from the record types. Each table has the type's fields, the
-- workspace whose fact it is, and a unique key of the workspace and the type's key.
-- Values are kept as the kit writes them, text for text: the warehouse types them.

CREATE TABLE [facts].[pi_objective] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_pi_objective] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [id] bigint NOT NULL,
    [increment] nvarchar(max) NULL,
    [area_path] nvarchar(max) NULL,
    [objective] nvarchar(max) NULL,
    [committed] bigint NULL,
    [planned] bigint NULL,
    [achieved] bigint NULL,
    [loaded_at] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_pi_objective__key] ON [facts].[pi_objective] ([workspace], [id]);
GO

CREATE TABLE [facts].[account] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_account] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [unique_name] nvarchar(400) NOT NULL,
    [display_name] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_account__key] ON [facts].[account] ([workspace], [unique_name]);
GO

CREATE TABLE [facts].[group_member] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_group_member] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [group_name] nvarchar(320) NOT NULL,
    [unique_name] nvarchar(320) NOT NULL
);
GO

CREATE UNIQUE INDEX [ux_group_member__key] ON [facts].[group_member] ([workspace], [group_name], [unique_name]);
GO

CREATE TABLE [facts].[change_request] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_change_request] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [number] nvarchar(400) NOT NULL,
    [title] nvarchar(max) NULL,
    [type] nvarchar(max) NULL,
    [reference] nvarchar(max) NULL,
    [source_key] nvarchar(max) NULL,
    [feature_id] bigint NULL,
    [converted] nvarchar(max) NULL,
    [fields] nvarchar(max) NULL,
    [category] nvarchar(max) NULL,
    [description] nvarchar(max) NULL,
    [requirement_id] nvarchar(max) NULL,
    [repository] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_change_request__key] ON [facts].[change_request] ([workspace], [number]);
GO

CREATE TABLE [facts].[gate_run] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_gate_run] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [id] bigint NOT NULL,
    [commit_id] nvarchar(max) NULL,
    [status] nvarchar(max) NULL,
    [pull_request_id] bigint NULL,
    [change_id] bigint NULL,
    [ran_at] nvarchar(max) NULL,
    [evidence] nvarchar(max) NULL,
    [repository] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_gate_run__key] ON [facts].[gate_run] ([workspace], [id]);
GO

CREATE TABLE [facts].[gate_step] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_gate_step] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [repository] nvarchar(400) NOT NULL,
    [reading] nvarchar(max) NULL,
    [detail] nvarchar(max) NULL,
    [read_at] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_gate_step__key] ON [facts].[gate_step] ([workspace], [repository]);
GO

CREATE TABLE [facts].[atc_run] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_atc_run] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [folder] nvarchar(400) NOT NULL,
    [repository] nvarchar(max) NULL,
    [project] nvarchar(max) NULL,
    [definition_id] nvarchar(max) NULL,
    [build_id] nvarchar(max) NULL,
    [job_attempt] bigint NULL,
    [branch] nvarchar(max) NULL,
    [commit_hash] nvarchar(max) NULL,
    [job_status] nvarchar(max) NULL,
    [atc_version] nvarchar(max) NULL,
    [stored_at] nvarchar(max) NULL,
    [files] bigint NULL,
    [collected_at] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_atc_run__key] ON [facts].[atc_run] ([workspace], [folder]);
GO

CREATE TABLE [facts].[atc_evidence] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_atc_evidence] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [folder] nvarchar(400) NOT NULL,
    [loaded_at] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_atc_evidence__key] ON [facts].[atc_evidence] ([workspace], [folder]);
GO

CREATE TABLE [facts].[atc_verification] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_atc_verification] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [folder] nvarchar(400) NOT NULL,
    [position] bigint NOT NULL,
    [requirement] nvarchar(max) NULL,
    [test_case] nvarchar(max) NULL,
    [procedure] nvarchar(max) NULL,
    [sub_case] nvarchar(max) NULL,
    [by_hand] bigint NULL,
    [result] nvarchar(max) NULL,
    [status] nvarchar(max) NULL,
    [test_type] nvarchar(max) NULL,
    [environment] nvarchar(max) NULL,
    [result_time] nvarchar(max) NULL,
    [requirement_type] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_atc_verification__key] ON [facts].[atc_verification] ([workspace], [folder], [position]);
GO

CREATE TABLE [facts].[atc_design] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_atc_design] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [folder] nvarchar(400) NOT NULL,
    [position] bigint NOT NULL,
    [requirement] nvarchar(max) NULL,
    [design_element] nvarchar(max) NULL,
    [relation] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_atc_design__key] ON [facts].[atc_design] ([workspace], [folder], [position]);
GO

CREATE TABLE [facts].[atc_test_total] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_atc_test_total] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [folder] nvarchar(213) NOT NULL,
    [test_type] nvarchar(213) NOT NULL,
    [name] nvarchar(213) NOT NULL,
    [tests] bigint NULL,
    [passes] bigint NULL,
    [failures] bigint NULL,
    [disabled] bigint NULL,
    [seconds] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_atc_test_total__key] ON [facts].[atc_test_total] ([workspace], [folder], [test_type], [name]);
GO

CREATE TABLE [facts].[atc_source_trace] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_atc_source_trace] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [folder] nvarchar(400) NOT NULL,
    [position] bigint NOT NULL,
    [requirement] nvarchar(max) NULL,
    [design_element] nvarchar(max) NULL,
    [file] nvarchar(max) NULL,
    [function] nvarchar(max) NULL,
    [start_line] bigint NULL,
    [stop_line] bigint NULL,
    [status] nvarchar(max) NULL,
    [commit_hash] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_atc_source_trace__key] ON [facts].[atc_source_trace] ([workspace], [folder], [position]);
GO

CREATE TABLE [facts].[atc_implementation] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_atc_implementation] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [folder] nvarchar(320) NOT NULL,
    [requirement] nvarchar(320) NOT NULL,
    [state] nvarchar(max) NULL,
    [reason] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_atc_implementation__key] ON [facts].[atc_implementation] ([workspace], [folder], [requirement]);
GO

CREATE TABLE [facts].[atc_authorship] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_atc_authorship] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [folder] nvarchar(400) NOT NULL,
    [position] bigint NOT NULL,
    [artifact] nvarchar(max) NULL,
    [kind] nvarchar(max) NULL,
    [author] nvarchar(max) NULL,
    [authored_at] nvarchar(max) NULL,
    [commit_hash] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_atc_authorship__key] ON [facts].[atc_authorship] ([workspace], [folder], [position]);
GO

CREATE TABLE [facts].[atc_requirement_parent] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_atc_requirement_parent] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [folder] nvarchar(213) NOT NULL,
    [requirement] nvarchar(213) NOT NULL,
    [parent] nvarchar(213) NOT NULL,
    [level] nvarchar(max) NULL,
    [verification_method] nvarchar(max) NULL,
    [specification] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_atc_requirement_parent__key] ON [facts].[atc_requirement_parent] ([workspace], [folder], [requirement], [parent]);
GO

CREATE TABLE [facts].[atc_measure] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_atc_measure] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [folder] nvarchar(160) NOT NULL,
    [kind] nvarchar(160) NOT NULL,
    [part] nvarchar(160) NOT NULL,
    [measure] nvarchar(160) NOT NULL,
    [value] float NULL
);
GO

CREATE UNIQUE INDEX [ux_atc_measure__key] ON [facts].[atc_measure] ([workspace], [folder], [kind], [part], [measure]);
GO

CREATE TABLE [facts].[release_audit] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_release_audit] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [id] bigint NOT NULL,
    [tag] nvarchar(max) NULL,
    [since_tag] nvarchar(max) NULL,
    [ran_at] nvarchar(max) NULL,
    [commits] bigint NULL,
    [flagged] bigint NULL,
    [off_branch] bigint NULL,
    [result] nvarchar(max) NULL,
    [evidence] nvarchar(max) NULL,
    [repository] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_release_audit__key] ON [facts].[release_audit] ([workspace], [id]);
GO

CREATE TABLE [facts].[release_media] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_release_media] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [tag] nvarchar(320) NOT NULL,
    [path] nvarchar(320) NOT NULL,
    [size] bigint NULL,
    [sha256] nvarchar(max) NULL,
    [recorded_at] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_release_media__key] ON [facts].[release_media] ([workspace], [tag], [path]);
GO

CREATE TABLE [facts].[release_scan] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_release_scan] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [tag] nvarchar(213) NOT NULL,
    [tool] nvarchar(213) NOT NULL,
    [category] nvarchar(213) NOT NULL,
    [findings] bigint NULL,
    [scanned_on] nvarchar(max) NULL,
    [source] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_release_scan__key] ON [facts].[release_scan] ([workspace], [tag], [tool], [category]);
GO

CREATE TABLE [facts].[design_object] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_design_object] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [database] nvarchar(106) NOT NULL,
    [side] nvarchar(106) NOT NULL,
    [release] nvarchar(106) NOT NULL,
    [object_type] nvarchar(106) NOT NULL,
    [parent_object] nvarchar(106) NULL,
    [object_name] nvarchar(106) NOT NULL,
    [data_type] nvarchar(max) NULL,
    [read_at] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_design_object__key] ON [facts].[design_object] ([workspace], [database], [side], [release], [object_type], [parent_object], [object_name]);
GO

CREATE TABLE [facts].[design_finding] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_design_finding] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [tag] nvarchar(320) NOT NULL,
    [database] nvarchar(max) NULL,
    [source] nvarchar(max) NULL,
    [finding] nvarchar(320) NOT NULL,
    [detail] nvarchar(max) NULL,
    [change] nvarchar(max) NULL,
    [found_at] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_design_finding__key] ON [facts].[design_finding] ([workspace], [tag], [finding]);
GO

CREATE TABLE [facts].[release_sbom] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_release_sbom] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [tag] nvarchar(400) NOT NULL,
    [source] nvarchar(max) NULL,
    [sha256] nvarchar(max) NULL,
    [form] nvarchar(max) NULL,
    [version] nvarchar(max) NULL,
    [created] nvarchar(max) NULL,
    [creators] nvarchar(max) NULL,
    [recorded_at] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_release_sbom__key] ON [facts].[release_sbom] ([workspace], [tag]);
GO

CREATE TABLE [facts].[release_package] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_release_package] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [tag] nvarchar(213) NOT NULL,
    [name] nvarchar(213) NOT NULL,
    [version] nvarchar(213) NOT NULL,
    [supplier] nvarchar(max) NULL,
    [license] nvarchar(max) NULL,
    [purl] nvarchar(max) NULL,
    [described] bigint NULL
);
GO

CREATE UNIQUE INDEX [ux_release_package__key] ON [facts].[release_package] ([workspace], [tag], [name], [version]);
GO

CREATE TABLE [facts].[release_sbom_file] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_release_sbom_file] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [tag] nvarchar(320) NOT NULL,
    [path] nvarchar(320) NOT NULL,
    [sha256] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_release_sbom_file__key] ON [facts].[release_sbom_file] ([workspace], [tag], [path]);
GO

CREATE TABLE [facts].[release_advisory] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_release_advisory] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [tag] nvarchar(160) NOT NULL,
    [package] nvarchar(160) NOT NULL,
    [version] nvarchar(160) NOT NULL,
    [identifier] nvarchar(160) NOT NULL,
    [severity] nvarchar(max) NULL,
    [summary] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_release_advisory__key] ON [facts].[release_advisory] ([workspace], [tag], [package], [version], [identifier]);
GO

CREATE TABLE [facts].[install] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_install] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [id] bigint NOT NULL,
    [site_key] nvarchar(max) NULL,
    [system_key] nvarchar(max) NULL,
    [site] nvarchar(max) NULL,
    [system] nvarchar(max) NULL,
    [release] nvarchar(max) NULL,
    [updates] nvarchar(max) NULL,
    [media] nvarchar(max) NULL,
    [date] nvarchar(max) NULL,
    [installed_by] nvarchar(max) NULL,
    [case_name] nvarchar(max) NULL,
    [loaded_at] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_install__key] ON [facts].[install] ([workspace], [id]);
GO

CREATE TABLE [facts].[document_review] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_document_review] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [id] bigint NOT NULL,
    [document_key] nvarchar(max) NULL,
    [document] nvarchar(max) NULL,
    [revision] nvarchar(max) NULL,
    [reviewer] nvarchar(max) NULL,
    [reviewed_on] nvarchar(max) NULL,
    [comments] bigint NULL,
    [open] bigint NULL,
    [loaded_at] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_document_review__key] ON [facts].[document_review] ([workspace], [id]);
GO

CREATE TABLE [facts].[submission] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_submission] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [deliverable_key] nvarchar(160) NOT NULL,
    [deliverable] nvarchar(max) NULL,
    [document_key] nvarchar(max) NULL,
    [document] nvarchar(max) NULL,
    [revision] nvarchar(max) NULL,
    [due] nvarchar(160) NOT NULL,
    [submitted] nvarchar(max) NULL,
    [letter] nvarchar(max) NULL,
    [tracking] nvarchar(max) NULL,
    [decision_letter] nvarchar(max) NULL,
    [loaded_at] nvarchar(max) NULL,
    [decision] nvarchar(max) NULL,
    [decided] nvarchar(max) NULL,
    [contract_key] nvarchar(160) NOT NULL,
    [contract] nvarchar(max) NULL,
    [delivery_order_key] nvarchar(160) NOT NULL,
    [delivery_order] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_submission__key] ON [facts].[submission] ([workspace], [contract_key], [delivery_order_key], [deliverable_key], [due]);
GO

CREATE TABLE [facts].[delivery_bundle] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_delivery_bundle] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [tag] nvarchar(400) NOT NULL,
    [commit_id] nvarchar(max) NULL,
    [file] nvarchar(max) NULL,
    [sha256] nvarchar(max) NULL,
    [built_at] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_delivery_bundle__key] ON [facts].[delivery_bundle] ([workspace], [tag]);
GO

CREATE TABLE [facts].[component_map] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_component_map] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [position] bigint NOT NULL,
    [pattern] nvarchar(max) NULL,
    [component] nvarchar(max) NULL,
    [repository] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_component_map__key] ON [facts].[component_map] ([workspace], [position]);
GO

CREATE TABLE [facts].[excerpt] (
    [row_id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_excerpt] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [id] bigint NOT NULL,
    [change_id] bigint NULL,
    [produced_at] nvarchar(max) NULL,
    [components] bigint NULL,
    [interfaces] bigint NULL,
    [unmapped] bigint NULL,
    [file] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_excerpt__key] ON [facts].[excerpt] ([workspace], [id]);
GO
