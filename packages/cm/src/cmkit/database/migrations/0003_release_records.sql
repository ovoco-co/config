-- Migration 3: the release module's records. Each is kept for a repository and its tag, so two
-- repositories' releases with the same tag name don't meet in a CM database teams share.
-- Decisions are temporal tables, their history in records_history.

CREATE TABLE [records].[release_decision] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_release_decision] PRIMARY KEY,
    [repository] nvarchar(256) NOT NULL,
    [tag] nvarchar(250) NOT NULL,
    [kind] nvarchar(32) NOT NULL CONSTRAINT [ck_release_decision__kind]
        CHECK ([kind] IN (N'promotion', N'scan exception', N'baseline confirmed')),
    [decided_by] nvarchar(max) NULL,
    [text] nvarchar(max) NULL,
    [decided_at] datetime2(0) NULL,
    [commit_id] nvarchar(40) NULL,
    [decided_account] nvarchar(max) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_release_decision__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_release_decision__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[release_decision]));
GO

CREATE UNIQUE INDEX [ux_release_decision__key] ON [records].[release_decision] ([repository], [tag], [kind]);
GO

CREATE TABLE [records].[problem_declaration] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_problem_declaration] PRIMARY KEY,
    [repository] nvarchar(256) NOT NULL,
    [tag] nvarchar(250) NOT NULL,
    [number] int NOT NULL CONSTRAINT [ck_problem_declaration__number] CHECK ([number] >= 1),
    [declared_on] date NULL,
    [source] nvarchar(32) NULL,
    [recorded_at] datetime2(0) NULL,
    [problems] int NULL,
    [area] nvarchar(max) NULL,
    [withdrawn_by] nvarchar(max) NULL,
    [withdrawn_at] datetime2(0) NULL,
    [withdrawn_reason] nvarchar(max) NULL,
    [withdrawn_account] nvarchar(max) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_problem_declaration__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_problem_declaration__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[problem_declaration]));
GO

CREATE UNIQUE INDEX [ux_problem_declaration__key] ON [records].[problem_declaration] ([repository], [tag], [number]);
GO

CREATE TABLE [records].[declared_problem] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_declared_problem] PRIMARY KEY,
    [repository] nvarchar(256) NOT NULL,
    [tag] nvarchar(250) NOT NULL,
    [declaration] int NOT NULL,
    [work_item_id] int NOT NULL,
    [type] nvarchar(max) NULL,
    [title] nvarchar(max) NULL,
    [state] nvarchar(max) NULL,
    [category] nvarchar(16) NULL
);
GO

CREATE UNIQUE INDEX [ux_declared_problem__key] ON [records].[declared_problem] ([repository], [tag], [declaration], [work_item_id]);
GO
