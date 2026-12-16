-- Migration 8: the code facts: commits, the repositories the kit manages, pull requests with
-- their work items, votes and commits, the files each commit changed and how they were read,
-- and the commits a closed release reaches. Pull request numbers and repository names are
-- unique only within a collection, so every code fact carries its collection, as the work
-- item facts do. Times keep their milliseconds.

CREATE TABLE [facts].[commit] (
    [id_row] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_commit] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [repository] nvarchar(256) NOT NULL,
    [id] varchar(40) NOT NULL,
    [branch] nvarchar(250) NULL,
    [author] nvarchar(max) NULL,
    [author_date] datetime2(3) NULL,
    [committer] nvarchar(max) NULL,
    [committer_date] datetime2(3) NULL,
    [parents] varchar(max) NULL,
    [message] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_commit__key] ON [facts].[commit] ([collection], [repository], [id]);
GO

CREATE TABLE [facts].[managed_repository] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_managed_repository] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [name] nvarchar(256) NOT NULL,
    [project] nvarchar(256) NULL,
    [integration_branch] nvarchar(250) NULL,
    [loaded_at] datetime2(3) NULL
);
GO

CREATE UNIQUE INDEX [ux_managed_repository__key] ON [facts].[managed_repository] ([collection], [name]);
GO

CREATE TABLE [facts].[pull_request] (
    [id_row] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_pull_request] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [id] int NOT NULL,
    [repository] nvarchar(256) NULL,
    [status] nvarchar(32) NULL,
    [title] nvarchar(max) NULL,
    [source_branch] nvarchar(400) NULL,
    [target_branch] nvarchar(400) NULL,
    [created_by] nvarchar(max) NULL,
    [created_at] datetime2(3) NULL,
    [closed_by] nvarchar(max) NULL,
    [closed_at] datetime2(3) NULL,
    [merge_commit] varchar(40) NULL,
    [source_commit] varchar(40) NULL,
    [bypass_policy] bit NULL,
    [merge_strategy] nvarchar(64) NULL,
    [last_push_at] datetime2(3) NULL,
    [dod_checked] int NULL,
    [dod_open] int NULL,
    [dod_unit_test] int NULL
);
GO

CREATE UNIQUE INDEX [ux_pull_request__key] ON [facts].[pull_request] ([collection], [id]);
GO

CREATE TABLE [facts].[pull_request_work_item] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_pull_request_work_item] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [pull_request_id] int NOT NULL,
    [work_item_id] int NOT NULL
);
GO

CREATE UNIQUE INDEX [ux_pull_request_work_item__key] ON [facts].[pull_request_work_item] ([collection], [pull_request_id], [work_item_id]);
GO

CREATE TABLE [facts].[pull_request_vote] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_pull_request_vote] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [pull_request_id] int NOT NULL,
    [reviewer] nvarchar(400) NOT NULL,
    [vote] int NULL,
    [required] bit NULL,
    [voted_at] datetime2(3) NULL,
    [voted_for] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_pull_request_vote__key] ON [facts].[pull_request_vote] ([collection], [pull_request_id], [reviewer]);
GO

CREATE TABLE [facts].[pull_request_commit] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_pull_request_commit] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [pull_request_id] int NOT NULL,
    [commit_id] varchar(40) NOT NULL
);
GO

CREATE UNIQUE INDEX [ux_pull_request_commit__key] ON [facts].[pull_request_commit] ([collection], [pull_request_id], [commit_id]);
GO

CREATE TABLE [facts].[commit_file] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_commit_file] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [commit_id] varchar(40) NOT NULL,
    [path] nvarchar(800) NOT NULL,
    [change] nvarchar(32) NULL,
    [lines_added] int NULL,
    [lines_removed] int NULL
);
GO

CREATE UNIQUE INDEX [ux_commit_file__key] ON [facts].[commit_file] ([collection], [commit_id], [path]);
GO

CREATE TABLE [facts].[commit_scan] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_commit_scan] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [commit_id] varchar(40) NOT NULL,
    [files] int NULL,
    [scanned_at] datetime2(3) NULL,
    [counted] bit NULL
);
GO

CREATE UNIQUE INDEX [ux_commit_scan__key] ON [facts].[commit_scan] ([collection], [commit_id]);
GO

CREATE TABLE [facts].[closed_commit] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_closed_commit] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [repository] nvarchar(256) NOT NULL,
    [branch] nvarchar(250) NOT NULL,
    [commit_id] varchar(40) NOT NULL
);
GO

CREATE UNIQUE INDEX [ux_closed_commit__key] ON [facts].[closed_commit] ([collection], [repository], [branch], [commit_id]);
GO
