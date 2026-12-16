-- Migration 4: the transfer module's records: transfers between networks with their items, and
-- receipts of software with their files. A reference names its network ("unclass-7"), so it is
-- unique in a CM database without a repository. Each is a decision a named person made, so each
-- table is temporal, its history in records_history.

CREATE TABLE [records].[transfer] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_transfer] PRIMARY KEY,
    [reference] nvarchar(100) NOT NULL,
    [network] nvarchar(100) NULL,
    [direction] nvarchar(max) NULL,
    [requester] nvarchar(max) NULL,
    [reviewer] nvarchar(max) NULL,
    [media] nvarchar(max) NULL,
    [classification] nvarchar(max) NULL,
    [requested_at] datetime2(0) NULL,
    [agent] nvarchar(max) NULL,
    [approved_at] datetime2(0) NULL,
    [received_at] datetime2(0) NULL,
    [state] nvarchar(16) NOT NULL CONSTRAINT [ck_transfer__state]
        CHECK ([state] IN (N'requested', N'approved', N'received')),
    [result] nvarchar(16) NULL CONSTRAINT [ck_transfer__result]
        CHECK ([result] IN (N'intact', N'differs')),
    [manifest] nvarchar(max) NULL,
    [received_by] nvarchar(max) NULL,
    [requested_account] nvarchar(max) NULL,
    [approved_account] nvarchar(max) NULL,
    [received_account] nvarchar(max) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_transfer__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_transfer__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[transfer]));
GO

CREATE UNIQUE INDEX [ux_transfer__key] ON [records].[transfer] ([reference]);
GO

CREATE TABLE [records].[transfer_item] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_transfer_item] PRIMARY KEY,
    [reference] nvarchar(100) NOT NULL,
    [path] nvarchar(400) NOT NULL,
    [size] bigint NULL,
    [sha256] varchar(64) NULL,
    [arrived_sha256] varchar(64) NULL,
    [result] nvarchar(16) NULL CONSTRAINT [ck_transfer_item__result]
        CHECK ([result] IN (N'intact', N'altered', N'missing', N'not listed')),
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_transfer_item__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_transfer_item__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[transfer_item]));
GO

CREATE UNIQUE INDEX [ux_transfer_item__key] ON [records].[transfer_item] ([reference], [path]);
GO

CREATE TABLE [records].[receipt] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_receipt] PRIMARY KEY,
    [reference] nvarchar(100) NOT NULL,
    [sender] nvarchar(max) NULL,
    [received_by] nvarchar(max) NULL,
    [accepted_against] nvarchar(max) NULL,
    [checks] nvarchar(max) NULL,
    [exception] nvarchar(max) NULL,
    [authorized_by] nvarchar(max) NULL,
    [received_at] datetime2(0) NULL,
    [received_account] nvarchar(max) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_receipt__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_receipt__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[receipt]));
GO

CREATE UNIQUE INDEX [ux_receipt__key] ON [records].[receipt] ([reference]);
GO

CREATE TABLE [records].[receipt_item] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_receipt_item] PRIMARY KEY,
    [reference] nvarchar(100) NOT NULL,
    [path] nvarchar(400) NOT NULL,
    [size] bigint NULL,
    [sha256] varchar(64) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_receipt_item__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_receipt_item__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[receipt_item]));
GO

CREATE UNIQUE INDEX [ux_receipt_item__key] ON [records].[receipt_item] ([reference], [path]);
GO
