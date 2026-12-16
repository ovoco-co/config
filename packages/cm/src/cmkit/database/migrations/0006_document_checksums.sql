-- Migration 6: the document module's record of each approved revision's file as registered.
-- The revision itself (its title, its approval, where the library keeps it) is the CMDB's,
-- read when asked. What cm-kit adds is the checksum taken when the revision was registered,
-- so that `cm document verify` can say whether the file has changed since. A document's key is
-- unique in the CM database, so no repository is needed.

CREATE TABLE [records].[document_checksum] (
    [id] bigint IDENTITY(1,1) NOT NULL CONSTRAINT [pk_document_checksum] PRIMARY KEY,
    [document_key] nvarchar(200) NOT NULL,
    [revision] nvarchar(50) NOT NULL,
    [document] nvarchar(400) NULL,
    [file] nvarchar(max) NULL,
    [sha256] varchar(64) NOT NULL,
    [registered_at] datetime2(0) NULL,
    [valid_from] datetime2(0) GENERATED ALWAYS AS ROW START HIDDEN NOT NULL CONSTRAINT [df_document_checksum__valid_from] DEFAULT SYSUTCDATETIME(),
    [valid_to] datetime2(0) GENERATED ALWAYS AS ROW END HIDDEN NOT NULL CONSTRAINT [df_document_checksum__valid_to] DEFAULT CONVERT(datetime2(0), '9999-12-31 23:59:59'),
    PERIOD FOR SYSTEM_TIME ([valid_from], [valid_to])
)
WITH (SYSTEM_VERSIONING = ON (HISTORY_TABLE = [records_history].[document_checksum]));
GO

CREATE UNIQUE INDEX [ux_document_checksum__key] ON [records].[document_checksum] ([document_key], [revision]);
GO
