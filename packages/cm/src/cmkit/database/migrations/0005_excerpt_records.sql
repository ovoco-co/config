-- Migration 5: the excerpt module's record: a component or interface marked as not affected
-- by a change. Work item numbers are unique only within an Azure DevOps collection, and teams
-- may work in several, so a mark is kept for the collection, the change and the component.
-- A cleared mark is deleted; the temporal table keeps it in records_history.

CREATE TABLE [records].[excerpt_mark] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_excerpt_mark] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [change_id] int NOT NULL,
    [component] nvarchar(200) NOT NULL,
    [reason] nvarchar(max) NULL,
    [marked_by] nvarchar(max) NULL,
    [marked_at] datetime2(0) NULL,
    [marked_account] nvarchar(max) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_excerpt_mark__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_excerpt_mark__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[excerpt_mark]));
GO

CREATE UNIQUE INDEX [ux_excerpt_mark__key] ON [records].[excerpt_mark] ([collection], [change_id], [component]);
GO
