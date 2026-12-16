-- Migration 2: governance's records (Phase 9, step 2a of the restructure).
-- Generated once from the record types and kept as written: a migration never changes once
-- released. Statements are separated by GO lines.
--
-- A surrogate id is each table's primary key, and the record type's key is a unique index,
-- since repository, branch and tag together pass SQL Server's 900-byte clustered key limit.
-- Decisions are system-versioned temporal tables: SQL Server keeps every earlier version of a
-- row in records_history, with the times it held. Times are datetime2, and the days a person
-- gives (due, until, controlled_from) are date, so the database refuses what isn't one.

IF SCHEMA_ID(N'records_history') IS NULL EXEC(N'CREATE SCHEMA [records_history]');
GO

CREATE TABLE [records].[acceptance] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_acceptance] PRIMARY KEY,
    [repository] nvarchar(256) NOT NULL,
    [branch] nvarchar(250) NOT NULL,
    [acceptance_id] nvarchar(16) NOT NULL,
    [classification] nvarchar(max) NULL,
    [description] nvarchar(max) NULL,
    [justification] nvarchar(max) NULL,
    [effectivity] nvarchar(max) NULL,
    [until] date NULL,
    [limitations] nvarchar(max) NULL,
    [cause] nvarchar(max) NULL,
    [action] nvarchar(max) NULL,
    [owner] nvarchar(max) NULL,
    [due] date NULL,
    [closure] nvarchar(max) NULL,
    [proposed_by] nvarchar(max) NULL,
    [proposed_at] datetime2(0) NULL,
    [evidence] nvarchar(max) NULL,
    [disposition] nvarchar(max) NULL,
    [decided_by] nvarchar(max) NULL,
    [decided_at] datetime2(0) NULL,
    [decision_reason] nvarchar(max) NULL,
    [withdrawn_by] nvarchar(max) NULL,
    [withdrawn_at] datetime2(0) NULL,
    [closed_by] nvarchar(max) NULL,
    [closed_at] datetime2(0) NULL,
    [closed_reason] nvarchar(max) NULL,
    [due_note] nvarchar(max) NULL,
    [proposed_account] nvarchar(max) NULL,
    [decided_account] nvarchar(max) NULL,
    [withdrawn_account] nvarchar(max) NULL,
    [closed_account] nvarchar(max) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_acceptance__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_acceptance__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[acceptance]));
GO

CREATE UNIQUE INDEX [ux_acceptance__key] ON [records].[acceptance] ([repository], [branch], [acceptance_id]);
GO

CREATE TABLE [records].[commit_acceptance] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_commit_acceptance] PRIMARY KEY,
    [repository] nvarchar(256) NOT NULL,
    [branch] nvarchar(250) NOT NULL,
    [commit_id] nvarchar(40) NOT NULL,
    [accepted_by] nvarchar(max) NULL,
    [reason] nvarchar(max) NULL,
    [accepted_at] datetime2(0) NULL,
    [acceptance_id] nvarchar(16) NOT NULL,
    [status] nvarchar(max) NULL,
    [withdrawn_by] nvarchar(max) NULL,
    [withdrawn_at] datetime2(0) NULL,
    [accepted_account] nvarchar(max) NULL,
    [withdrawn_account] nvarchar(max) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_commit_acceptance__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_commit_acceptance__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[commit_acceptance]));
GO

CREATE UNIQUE INDEX [ux_commit_acceptance__key] ON [records].[commit_acceptance] ([repository], [branch], [commit_id], [acceptance_id]);
GO

CREATE TABLE [records].[control_change] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_control_change] PRIMARY KEY,
    [repository] nvarchar(256) NOT NULL,
    [branch] nvarchar(250) NOT NULL,
    [controlled_from] date NULL,
    [decided_by] nvarchar(max) NULL,
    [reason] nvarchar(max) NULL,
    [recorded_at] datetime2(0) NULL,
    [plan] nvarchar(max) NULL,
    [decided_account] nvarchar(max) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_control_change__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_control_change__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[control_change]));
GO

CREATE UNIQUE INDEX [ux_control_change__key] ON [records].[control_change] ([repository], [branch]);
GO

CREATE TABLE [records].[closed_release] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_closed_release] PRIMARY KEY,
    [repository] nvarchar(256) NOT NULL,
    [branch] nvarchar(250) NOT NULL,
    [tag] nvarchar(250) NOT NULL,
    [commit_id] nvarchar(40) NULL,
    [decided_by] nvarchar(max) NULL,
    [reason] nvarchar(max) NULL,
    [acceptance_id] nvarchar(16) NULL,
    [recorded_at] datetime2(0) NULL,
    [withdrawn_by] nvarchar(max) NULL,
    [withdrawn_at] datetime2(0) NULL,
    [decided_account] nvarchar(max) NULL,
    [withdrawn_account] nvarchar(max) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_closed_release__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_closed_release__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[closed_release]));
GO

CREATE UNIQUE INDEX [ux_closed_release__key] ON [records].[closed_release] ([repository], [branch], [tag]);
GO

CREATE TABLE [records].[finding] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_finding] PRIMARY KEY,
    [repository] nvarchar(256) NOT NULL,
    [tag] nvarchar(250) NOT NULL,
    [finding] nvarchar(300) NOT NULL,
    [owner] nvarchar(max) NULL,
    [due] date NULL,
    [accepted_by] nvarchar(max) NULL,
    [accepted_at] datetime2(0) NULL,
    [reason] nvarchar(max) NULL,
    [updated_at] datetime2(0) NULL,
    [assigned_account] nvarchar(max) NULL,
    [accepted_account] nvarchar(max) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_finding__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_finding__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[finding]));
GO

CREATE UNIQUE INDEX [ux_finding__key] ON [records].[finding] ([repository], [tag], [finding]);
GO

CREATE TABLE [records].[commit_flag] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_commit_flag] PRIMARY KEY,
    [repository] nvarchar(256) NOT NULL,
    [branch] nvarchar(250) NOT NULL,
    [commit_id] nvarchar(40) NOT NULL,
    [first_flagged_at] datetime2(0) NULL,
    [first_status] nvarchar(max) NULL,
    [settled_at] datetime2(0) NULL,
    [settled_as] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_commit_flag__key] ON [records].[commit_flag] ([repository], [branch], [commit_id]);
