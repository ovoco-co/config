-- Migration 7: the facts schema, and the work item facts with the record of each load.
-- Facts are copies of what Azure DevOps holds and can be loaded again, so they live apart from
-- the records people decide (Phase 9, step 4's design). Work item numbers are unique only
-- within a collection, and teams work in several, so every work item fact carries its
-- collection. Times Azure DevOps gives keep their milliseconds: datetime2(3).

CREATE SCHEMA [facts];
GO

CREATE TABLE [facts].[work_item] (
    [id_row] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_work_item] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [id] int NOT NULL,
    [rev] int NOT NULL,
    [type] nvarchar(128) NULL,
    [title] nvarchar(max) NULL,
    [state] nvarchar(128) NULL,
    [parent_id] int NULL,
    [created] datetime2(3) NULL,
    [changed] datetime2(3) NULL,
    [iteration_path] nvarchar(max) NULL,
    [area_path] nvarchar(max) NULL,
    [story_points] float NULL,
    [severity] nvarchar(128) NULL,
    [state_category] nvarchar(64) NULL,
    [planned_increment] nvarchar(max) NULL,
    [change_type] nvarchar(128) NULL,
    [cause] nvarchar(max) NULL,
    [board_priority] nvarchar(128) NULL,
    [found_in_release] nvarchar(max) NULL,
    [duplicate_of] int NULL
);
GO

CREATE UNIQUE INDEX [ux_work_item__key] ON [facts].[work_item] ([collection], [id], [rev]);
GO

CREATE TABLE [facts].[work_item_state] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_work_item_state] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [work_item_id] int NOT NULL,
    [rev] int NOT NULL,
    [state] nvarchar(128) NULL,
    [changed_by] nvarchar(max) NULL,
    [changed_at] datetime2(3) NULL,
    [changed_account] nvarchar(max) NULL
);
GO

CREATE UNIQUE INDEX [ux_work_item_state__key] ON [facts].[work_item_state] ([collection], [work_item_id], [rev]);
GO

CREATE TABLE [facts].[work_item_field] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_work_item_field] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [work_item_id] int NOT NULL,
    [field] nvarchar(256) NOT NULL,
    [value] nvarchar(max) NULL,
    [rev] int NULL
);
GO

CREATE UNIQUE INDEX [ux_work_item_field__key] ON [facts].[work_item_field] ([collection], [work_item_id], [field]);
GO

CREATE TABLE [facts].[work_item_state_category] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_work_item_state_category] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [type] nvarchar(128) NOT NULL,
    [state] nvarchar(128) NOT NULL,
    [category] nvarchar(64) NULL
);
GO

CREATE UNIQUE INDEX [ux_work_item_state_category__key] ON [facts].[work_item_state_category] ([collection], [type], [state]);
GO

CREATE TABLE [facts].[iteration] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_iteration] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [path] nvarchar(400) NOT NULL,
    [start] datetime2(3) NULL,
    [finish] datetime2(3) NULL
);
GO

CREATE UNIQUE INDEX [ux_iteration__key] ON [facts].[iteration] ([collection], [path]);
GO

CREATE TABLE [facts].[work_item_release] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_work_item_release] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [repository] nvarchar(256) NOT NULL,
    [work_item_id] int NOT NULL,
    [tag] nvarchar(250) NULL,
    [tagged_at] datetime2(3) NULL
);
GO

CREATE UNIQUE INDEX [ux_work_item_release__key] ON [facts].[work_item_release] ([collection], [repository], [work_item_id]);
GO

CREATE TABLE [facts].[load_run] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_load_run] PRIMARY KEY,
    [workspace] nvarchar(200) NOT NULL,
    [loader] nvarchar(64) NOT NULL,
    [started] datetime2(3) NOT NULL,
    [finished] datetime2(3) NULL,
    [counts] nvarchar(max) NULL,
    [dry_run] bit NOT NULL CONSTRAINT [df_load_run__dry_run] DEFAULT 0
);
GO

CREATE INDEX [ix_load_run__latest] ON [facts].[load_run] ([workspace], [loader], [finished]);
GO
