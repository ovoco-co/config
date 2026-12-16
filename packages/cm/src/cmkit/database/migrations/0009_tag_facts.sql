-- Migration 9: the tag facts: each release tag with the commit it marks, and the commits each
-- tag reaches. A tag is kept for its collection and repository, since two repositories may tag
-- the same name; a workspace reads them for its own repositories, where a name is one tag.
-- The work items each release delivers are in facts.work_item_release, made by migration 7.

CREATE TABLE [facts].[tag] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_tag] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [repository] nvarchar(256) NOT NULL,
    [name] nvarchar(250) NOT NULL,
    [commit_id] varchar(40) NULL,
    [annotated] bit NULL,
    [tagged_by] nvarchar(max) NULL,
    [tagged_at] datetime2(3) NULL,
    [message] nvarchar(max) NULL,
    [first_loaded_at] datetime2(3) NULL
);
GO

CREATE UNIQUE INDEX [ux_tag__key] ON [facts].[tag] ([collection], [repository], [name]);
GO

CREATE TABLE [facts].[tag_commit] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_tag_commit] PRIMARY KEY,
    [collection] nvarchar(300) NOT NULL,
    [repository] nvarchar(256) NOT NULL,
    [tag] nvarchar(250) NOT NULL,
    [commit_id] varchar(40) NOT NULL
);
GO

CREATE UNIQUE INDEX [ux_tag_commit__key] ON [facts].[tag_commit] ([collection], [repository], [tag], [commit_id]);
GO
