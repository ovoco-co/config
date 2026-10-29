-- Written by CMDB-kit 8ce30d3e4, cmdb warehouse tables script --empty, from a model folder of its types with no records; each description is replaced by the names of the table and column it describes.
SET ANSI_NULLS, QUOTED_IDENTIFIER, ANSI_PADDING, ANSI_WARNINGS, ARITHABORT, CONCAT_NULL_YIELDS_NULL ON;
SET NUMERIC_ROUNDABORT OFF;
GO
CREATE SCHEMA [wh];
GO
CREATE TABLE [wh].[dim_system] (
  [dim_system_key] int IDENTITY(1,1) NOT NULL,
  [natural_key] nvarchar(255) NOT NULL,
  [name] nvarchar(255) NOT NULL,
  [description] nvarchar(max) NULL,
  [purpose] nvarchar(max) NULL,
  [product_type] nvarchar(max) NULL,
  [technology] nvarchar(max) NULL,
  [status] nvarchar(255) NULL,
  [companion_products] nvarchar(max) NULL,
  [developed_by] nvarchar(255) NULL,
  [criticality] nvarchar(255) NULL,
  [support_ends_on] date NULL,
  [effective_from] datetime2 NOT NULL,
  [effective_to] datetime2 NULL,
  [is_current] bit NOT NULL,
  [row_status] nvarchar(16) NOT NULL,
  CONSTRAINT [pk_dim_system] PRIMARY KEY ([dim_system_key]),
  CONSTRAINT [ck_dim_system__row_status] CHECK ([row_status] IN ('current', 'retired', 'unknown'))
);
GO
CREATE TABLE [wh].[dim_software] (
  [dim_software_key] int IDENTITY(1,1) NOT NULL,
  [natural_key] nvarchar(255) NOT NULL,
  [name] nvarchar(255) NOT NULL,
  [description] nvarchar(max) NULL,
  [software_kind] nvarchar(255) NULL,
  [vendor] nvarchar(255) NULL,
  [technology] nvarchar(255) NULL,
  [component_identifier] nvarchar(max) NULL,
  [readiness] nvarchar(255) NULL,
  [repository] nvarchar(max) NULL,
  [build_output_name] nvarchar(max) NULL,
  [retired_date] date NULL,
  [replaced_by] nvarchar(255) NULL,
  [assessed_with] nvarchar(max) NULL,
  [developed_by] nvarchar(255) NULL,
  [criticality] nvarchar(255) NULL,
  [depends_on] nvarchar(max) NULL,
  [effective_from] datetime2 NOT NULL,
  [effective_to] datetime2 NULL,
  [is_current] bit NOT NULL,
  [row_status] nvarchar(16) NOT NULL,
  CONSTRAINT [pk_dim_software] PRIMARY KEY ([dim_software_key]),
  CONSTRAINT [ck_dim_software__row_status] CHECK ([row_status] IN ('current', 'retired', 'unknown'))
);
GO
CREATE TABLE [wh].[dim_product_version] (
  [dim_product_version_key] int IDENTITY(1,1) NOT NULL,
  [natural_key] nvarchar(255) NOT NULL,
  [name] nvarchar(255) NOT NULL,
  [description] nvarchar(max) NULL,
  [of] nvarchar(255) NULL,
  [version_number] nvarchar(max) NULL,
  [previous_version] nvarchar(255) NULL,
  [released_at] nvarchar(255) NULL,
  [withdrawn_at] nvarchar(255) NULL,
  [release_date] date NULL,
  [support_ends_on] date NULL,
  [in_version] nvarchar(255) NULL,
  [build_number] nvarchar(max) NULL,
  [checksum] nvarchar(max) NULL,
  [dml_path] nvarchar(max) NULL,
  [origin] nvarchar(255) NULL,
  [supplier] nvarchar(255) NULL,
  [received_in] nvarchar(max) NULL,
  [increment] int NULL,
  [version_status] nvarchar(255) NULL,
  [sponsor_version] nvarchar(255) NULL,
  [companion_versions] nvarchar(max) NULL,
  [release_notes] nvarchar(max) NULL,
  [components] nvarchar(max) NULL,
  [effective_from] datetime2 NOT NULL,
  [effective_to] datetime2 NULL,
  [is_current] bit NOT NULL,
  [row_status] nvarchar(16) NOT NULL,
  CONSTRAINT [pk_dim_product_version] PRIMARY KEY ([dim_product_version_key]),
  CONSTRAINT [ck_dim_product_version__row_status] CHECK ([row_status] IN ('current', 'retired', 'unknown'))
);
GO
CREATE TABLE [wh].[dim_site] (
  [dim_site_key] int IDENTITY(1,1) NOT NULL,
  [natural_key] nvarchar(255) NOT NULL,
  [name] nvarchar(255) NOT NULL,
  [description] nvarchar(max) NULL,
  [location_kind] nvarchar(255) NULL,
  [parent] nvarchar(255) NULL,
  [address] nvarchar(max) NULL,
  [city] nvarchar(max) NULL,
  [state] nvarchar(max) NULL,
  [country] nvarchar(max) NULL,
  [security_level] nvarchar(255) NULL,
  [start_date] date NULL,
  [end_date] date NULL,
  [organization] nvarchar(255) NULL,
  [environment] nvarchar(255) NULL,
  [readiness] nvarchar(255) NULL,
  [capacity] nvarchar(max) NULL,
  [effective_from] datetime2 NOT NULL,
  [effective_to] datetime2 NULL,
  [is_current] bit NOT NULL,
  [row_status] nvarchar(16) NOT NULL,
  CONSTRAINT [pk_dim_site] PRIMARY KEY ([dim_site_key]),
  CONSTRAINT [ck_dim_site__row_status] CHECK ([row_status] IN ('current', 'retired', 'unknown'))
);
GO
CREATE TABLE [wh].[dim_site_system] (
  [dim_site_system_key] int IDENTITY(1,1) NOT NULL,
  [natural_key] nvarchar(255) NOT NULL,
  [name] nvarchar(255) NOT NULL,
  [description] nvarchar(max) NULL,
  [location] nvarchar(255) NULL,
  [system_code] nvarchar(max) NULL,
  [environment] nvarchar(255) NULL,
  [readiness] nvarchar(255) NULL,
  [resource_type] nvarchar(255) NULL,
  [enclave] nvarchar(255) NULL,
  [start_date] date NULL,
  [end_date] date NULL,
  [effective_from] datetime2 NOT NULL,
  [effective_to] datetime2 NULL,
  [is_current] bit NOT NULL,
  [row_status] nvarchar(16) NOT NULL,
  CONSTRAINT [pk_dim_site_system] PRIMARY KEY ([dim_site_system_key]),
  CONSTRAINT [ck_dim_site_system__row_status] CHECK ([row_status] IN ('current', 'retired', 'unknown'))
);
GO
CREATE TABLE [wh].[dim_capability_configuration] (
  [dim_capability_configuration_key] int IDENTITY(1,1) NOT NULL,
  [natural_key] nvarchar(255) NOT NULL,
  [name] nvarchar(255) NOT NULL,
  [description] nvarchar(max) NULL,
  [location] nvarchar(255) NULL,
  [platform_role] nvarchar(255) NULL,
  [version] nvarchar(255) NULL,
  [install_media] nvarchar(255) NULL,
  [expected_components] nvarchar(max) NULL,
  [deployment_status] nvarchar(255) NULL,
  [authorizing_decision] nvarchar(255) NULL,
  [replaced_by] nvarchar(255) NULL,
  [partner_configuration] nvarchar(255) NULL,
  [effective_from] datetime2 NOT NULL,
  [effective_to] datetime2 NULL,
  [is_current] bit NOT NULL,
  [row_status] nvarchar(16) NOT NULL,
  CONSTRAINT [pk_dim_capability_configuration] PRIMARY KEY ([dim_capability_configuration_key]),
  CONSTRAINT [ck_dim_capability_configuration__row_status] CHECK ([row_status] IN ('current', 'retired', 'unknown'))
);
GO
CREATE TABLE [wh].[dim_information] (
  [dim_information_key] int IDENTITY(1,1) NOT NULL,
  [natural_key] nvarchar(255) NOT NULL,
  [name] nvarchar(255) NOT NULL,
  [description] nvarchar(max) NULL,
  [document_type] nvarchar(255) NULL,
  [document_state] nvarchar(255) NULL,
  [product] nvarchar(255) NULL,
  [version] nvarchar(255) NULL,
  [publish_date] date NULL,
  [url] nvarchar(max) NULL,
  [document_number] nvarchar(max) NULL,
  [delivered_under] nvarchar(255) NULL,
  [title] nvarchar(max) NULL,
  [defines_item] nvarchar(255) NULL,
  [filename] nvarchar(max) NULL,
  [dml_path] nvarchar(max) NULL,
  [classification] nvarchar(255) NULL,
  [classified_by] nvarchar(max) NULL,
  [derived_from] nvarchar(max) NULL,
  [declass_date] date NULL,
  [releasable_to] nvarchar(max) NULL,
  [dissemination_controls] nvarchar(max) NULL,
  [governs] nvarchar(max) NULL,
  [revision] nvarchar(max) NULL,
  [format] nvarchar(max) NULL,
  [effective_from] datetime2 NOT NULL,
  [effective_to] datetime2 NULL,
  [is_current] bit NOT NULL,
  [row_status] nvarchar(16) NOT NULL,
  CONSTRAINT [pk_dim_information] PRIMARY KEY ([dim_information_key]),
  CONSTRAINT [ck_dim_information__row_status] CHECK ([row_status] IN ('current', 'retired', 'unknown'))
);
GO
CREATE TABLE [wh].[dim_service] (
  [dim_service_key] int IDENTITY(1,1) NOT NULL,
  [natural_key] nvarchar(255) NOT NULL,
  [name] nvarchar(255) NOT NULL,
  [description] nvarchar(max) NULL,
  [service_family] nvarchar(255) NULL,
  [exhibits] nvarchar(max) NULL,
  [policies] nvarchar(max) NULL,
  [supports] nvarchar(max) NULL,
  [criticality] nvarchar(255) NULL,
  [readiness] nvarchar(255) NULL,
  [start_date] date NULL,
  [end_date] date NULL,
  [effective_from] datetime2 NOT NULL,
  [effective_to] datetime2 NULL,
  [is_current] bit NOT NULL,
  [row_status] nvarchar(16) NOT NULL,
  CONSTRAINT [pk_dim_service] PRIMARY KEY ([dim_service_key]),
  CONSTRAINT [ck_dim_service__row_status] CHECK ([row_status] IN ('current', 'retired', 'unknown'))
);
GO
CREATE TABLE [wh].[fact_work_item_transition] (
  [fact_work_item_transition_key] int IDENTITY(1,1) NOT NULL,
  [work_item_number] int NOT NULL,
  [revision] int NOT NULL,
  [work_item_type] nvarchar(128) NULL,
  [from_state] nvarchar(128) NULL,
  [to_state] nvarchar(128) NULL,
  [changed_at] datetime2 NULL,
  [changed_by] nvarchar(255) NULL,
  [evidence_origin] nvarchar(16) NOT NULL,
  [observed_in_run] nvarchar(255) NULL,
  CONSTRAINT [pk_fact_work_item_transition] PRIMARY KEY ([fact_work_item_transition_key])
);
GO
CREATE TABLE [wh].[fact_install] (
  [fact_install_key] int IDENTITY(1,1) NOT NULL,
  [install_number] int NOT NULL,
  [dim_site_key] int NOT NULL,
  [dim_site_system_key] int NOT NULL,
  [dim_product_version_key] int NOT NULL,
  [site] nvarchar(255) NULL,
  [site_system] nvarchar(255) NULL,
  [release] nvarchar(255) NULL,
  [updates] nvarchar(max) NULL,
  [media] nvarchar(255) NULL,
  [installed_on] date NULL,
  [installed_by] nvarchar(255) NULL,
  [case_name] nvarchar(255) NULL,
  [evidence_origin] nvarchar(16) NOT NULL,
  [observed_in_run] nvarchar(255) NULL,
  CONSTRAINT [pk_fact_install] PRIMARY KEY ([fact_install_key])
);
GO
CREATE TABLE [wh].[load_control] (
  [load_control_key] int IDENTITY(1,1) NOT NULL,
  [loader] nvarchar(64) NOT NULL,
  [last_run] datetime2 NULL,
  [watermark] nvarchar(255) NULL,
  [message] nvarchar(max) NULL,
  CONSTRAINT [pk_load_control] PRIMARY KEY ([load_control_key])
);
GO
CREATE UNIQUE INDEX [ux_dim_system__current] ON [wh].[dim_system] ([natural_key]) WHERE [is_current] = 1;
GO
CREATE INDEX [ix_dim_system__natural_key] ON [wh].[dim_system] ([natural_key], [effective_from]);
GO
CREATE UNIQUE INDEX [ux_dim_software__current] ON [wh].[dim_software] ([natural_key]) WHERE [is_current] = 1;
GO
CREATE INDEX [ix_dim_software__natural_key] ON [wh].[dim_software] ([natural_key], [effective_from]);
GO
CREATE UNIQUE INDEX [ux_dim_product_version__current] ON [wh].[dim_product_version] ([natural_key]) WHERE [is_current] = 1;
GO
CREATE INDEX [ix_dim_product_version__natural_key] ON [wh].[dim_product_version] ([natural_key], [effective_from]);
GO
CREATE UNIQUE INDEX [ux_dim_site__current] ON [wh].[dim_site] ([natural_key]) WHERE [is_current] = 1;
GO
CREATE INDEX [ix_dim_site__natural_key] ON [wh].[dim_site] ([natural_key], [effective_from]);
GO
CREATE UNIQUE INDEX [ux_dim_site_system__current] ON [wh].[dim_site_system] ([natural_key]) WHERE [is_current] = 1;
GO
CREATE INDEX [ix_dim_site_system__natural_key] ON [wh].[dim_site_system] ([natural_key], [effective_from]);
GO
CREATE UNIQUE INDEX [ux_dim_capability_configuration__current] ON [wh].[dim_capability_configuration] ([natural_key]) WHERE [is_current] = 1;
GO
CREATE INDEX [ix_dim_capability_configuration__natural_key] ON [wh].[dim_capability_configuration] ([natural_key], [effective_from]);
GO
CREATE UNIQUE INDEX [ux_dim_information__current] ON [wh].[dim_information] ([natural_key]) WHERE [is_current] = 1;
GO
CREATE INDEX [ix_dim_information__natural_key] ON [wh].[dim_information] ([natural_key], [effective_from]);
GO
CREATE UNIQUE INDEX [ux_dim_service__current] ON [wh].[dim_service] ([natural_key]) WHERE [is_current] = 1;
GO
CREATE INDEX [ix_dim_service__natural_key] ON [wh].[dim_service] ([natural_key], [effective_from]);
GO
CREATE UNIQUE INDEX [ux_fact_work_item_transition__identity] ON [wh].[fact_work_item_transition] ([work_item_number], [revision]);
GO
CREATE UNIQUE INDEX [ux_fact_install__identity] ON [wh].[fact_install] ([install_number]);
GO
CREATE INDEX [ix_fact_install__dim_site] ON [wh].[fact_install] ([dim_site_key]);
GO
CREATE INDEX [ix_fact_install__dim_site_system] ON [wh].[fact_install] ([dim_site_system_key]);
GO
CREATE INDEX [ix_fact_install__dim_product_version] ON [wh].[fact_install] ([dim_product_version_key]);
GO
CREATE UNIQUE INDEX [ux_load_control__loader] ON [wh].[load_control] ([loader]);
GO
ALTER TABLE [wh].[fact_install] ADD CONSTRAINT [fk_fact_install__dim_site] FOREIGN KEY ([dim_site_key]) REFERENCES [wh].[dim_site] ([dim_site_key]);
GO
ALTER TABLE [wh].[fact_install] ADD CONSTRAINT [fk_fact_install__dim_site_system] FOREIGN KEY ([dim_site_system_key]) REFERENCES [wh].[dim_site_system] ([dim_site_system_key]);
GO
ALTER TABLE [wh].[fact_install] ADD CONSTRAINT [fk_fact_install__dim_product_version] FOREIGN KEY ([dim_product_version_key]) REFERENCES [wh].[dim_product_version] ([dim_product_version_key]);
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_system table.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_system_key column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'dim_system_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The natural_key column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'natural_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The name column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'name';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The description column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'description';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The purpose column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'purpose';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The product_type column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'product_type';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The technology column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'technology';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The status column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'status';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The companion_products column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'companion_products';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The developed_by column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'developed_by';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The criticality column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'criticality';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The support_ends_on column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'support_ends_on';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_from column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'effective_from';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_to column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'effective_to';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The is_current column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'is_current';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The row_status column of dim_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_system', @level2type = N'COLUMN', @level2name = N'row_status';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_software table.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_software_key column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'dim_software_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The natural_key column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'natural_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The name column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'name';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The description column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'description';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The software_kind column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'software_kind';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The vendor column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'vendor';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The technology column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'technology';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The component_identifier column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'component_identifier';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The readiness column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'readiness';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The repository column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'repository';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The build_output_name column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'build_output_name';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The retired_date column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'retired_date';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The replaced_by column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'replaced_by';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The assessed_with column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'assessed_with';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The developed_by column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'developed_by';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The criticality column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'criticality';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The depends_on column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'depends_on';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_from column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'effective_from';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_to column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'effective_to';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The is_current column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'is_current';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The row_status column of dim_software.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_software', @level2type = N'COLUMN', @level2name = N'row_status';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_product_version table.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_product_version_key column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'dim_product_version_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The natural_key column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'natural_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The name column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'name';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The description column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'description';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The of column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'of';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The version_number column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'version_number';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The previous_version column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'previous_version';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The released_at column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'released_at';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The withdrawn_at column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'withdrawn_at';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The release_date column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'release_date';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The support_ends_on column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'support_ends_on';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The in_version column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'in_version';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The build_number column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'build_number';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The checksum column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'checksum';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dml_path column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'dml_path';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The origin column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'origin';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The supplier column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'supplier';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The received_in column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'received_in';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The increment column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'increment';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The version_status column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'version_status';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The sponsor_version column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'sponsor_version';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The companion_versions column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'companion_versions';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The release_notes column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'release_notes';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The components column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'components';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_from column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'effective_from';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_to column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'effective_to';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The is_current column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'is_current';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The row_status column of dim_product_version.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_product_version', @level2type = N'COLUMN', @level2name = N'row_status';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_site table.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_site_key column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'dim_site_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The natural_key column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'natural_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The name column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'name';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The description column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'description';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The location_kind column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'location_kind';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The parent column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'parent';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The address column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'address';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The city column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'city';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The state column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'state';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The country column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'country';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The security_level column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'security_level';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The start_date column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'start_date';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The end_date column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'end_date';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The organization column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'organization';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The environment column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'environment';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The readiness column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'readiness';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The capacity column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'capacity';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_from column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'effective_from';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_to column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'effective_to';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The is_current column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'is_current';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The row_status column of dim_site.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site', @level2type = N'COLUMN', @level2name = N'row_status';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_site_system table.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_site_system_key column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'dim_site_system_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The natural_key column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'natural_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The name column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'name';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The description column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'description';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The location column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'location';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The system_code column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'system_code';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The environment column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'environment';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The readiness column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'readiness';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The resource_type column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'resource_type';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The enclave column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'enclave';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The start_date column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'start_date';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The end_date column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'end_date';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_from column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'effective_from';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_to column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'effective_to';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The is_current column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'is_current';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The row_status column of dim_site_system.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_site_system', @level2type = N'COLUMN', @level2name = N'row_status';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_capability_configuration table.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_capability_configuration_key column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'dim_capability_configuration_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The natural_key column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'natural_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The name column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'name';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The description column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'description';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The location column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'location';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The platform_role column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'platform_role';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The version column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'version';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The install_media column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'install_media';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The expected_components column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'expected_components';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The deployment_status column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'deployment_status';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The authorizing_decision column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'authorizing_decision';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The replaced_by column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'replaced_by';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The partner_configuration column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'partner_configuration';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_from column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'effective_from';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_to column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'effective_to';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The is_current column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'is_current';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The row_status column of dim_capability_configuration.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_capability_configuration', @level2type = N'COLUMN', @level2name = N'row_status';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_information table.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_information_key column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'dim_information_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The natural_key column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'natural_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The name column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'name';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The description column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'description';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The document_type column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'document_type';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The document_state column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'document_state';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The product column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'product';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The version column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'version';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The publish_date column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'publish_date';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The url column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'url';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The document_number column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'document_number';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The delivered_under column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'delivered_under';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The title column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'title';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The defines_item column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'defines_item';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The filename column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'filename';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dml_path column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'dml_path';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The classification column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'classification';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The classified_by column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'classified_by';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The derived_from column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'derived_from';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The declass_date column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'declass_date';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The releasable_to column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'releasable_to';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dissemination_controls column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'dissemination_controls';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The governs column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'governs';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The revision column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'revision';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The format column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'format';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_from column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'effective_from';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_to column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'effective_to';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The is_current column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'is_current';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The row_status column of dim_information.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_information', @level2type = N'COLUMN', @level2name = N'row_status';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_service table.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_service_key column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'dim_service_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The natural_key column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'natural_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The name column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'name';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The description column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'description';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The service_family column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'service_family';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The exhibits column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'exhibits';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The policies column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'policies';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The supports column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'supports';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The criticality column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'criticality';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The readiness column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'readiness';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The start_date column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'start_date';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The end_date column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'end_date';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_from column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'effective_from';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The effective_to column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'effective_to';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The is_current column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'is_current';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The row_status column of dim_service.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'dim_service', @level2type = N'COLUMN', @level2name = N'row_status';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The fact_work_item_transition table.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_work_item_transition';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The fact_work_item_transition_key column of fact_work_item_transition.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_work_item_transition', @level2type = N'COLUMN', @level2name = N'fact_work_item_transition_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The work_item_number column of fact_work_item_transition.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_work_item_transition', @level2type = N'COLUMN', @level2name = N'work_item_number';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The revision column of fact_work_item_transition.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_work_item_transition', @level2type = N'COLUMN', @level2name = N'revision';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The work_item_type column of fact_work_item_transition.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_work_item_transition', @level2type = N'COLUMN', @level2name = N'work_item_type';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The from_state column of fact_work_item_transition.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_work_item_transition', @level2type = N'COLUMN', @level2name = N'from_state';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The to_state column of fact_work_item_transition.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_work_item_transition', @level2type = N'COLUMN', @level2name = N'to_state';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The changed_at column of fact_work_item_transition.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_work_item_transition', @level2type = N'COLUMN', @level2name = N'changed_at';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The changed_by column of fact_work_item_transition.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_work_item_transition', @level2type = N'COLUMN', @level2name = N'changed_by';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The evidence_origin column of fact_work_item_transition.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_work_item_transition', @level2type = N'COLUMN', @level2name = N'evidence_origin';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The observed_in_run column of fact_work_item_transition.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_work_item_transition', @level2type = N'COLUMN', @level2name = N'observed_in_run';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The fact_install table.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The fact_install_key column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'fact_install_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The install_number column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'install_number';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_site_key column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'dim_site_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_site_system_key column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'dim_site_system_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The dim_product_version_key column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'dim_product_version_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The site column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'site';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The site_system column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'site_system';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The release column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'release';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The updates column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'updates';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The media column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'media';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The installed_on column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'installed_on';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The installed_by column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'installed_by';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The case_name column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'case_name';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The evidence_origin column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'evidence_origin';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The observed_in_run column of fact_install.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'fact_install', @level2type = N'COLUMN', @level2name = N'observed_in_run';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The load_control table.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'load_control';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The load_control_key column of load_control.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'load_control', @level2type = N'COLUMN', @level2name = N'load_control_key';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The loader column of load_control.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'load_control', @level2type = N'COLUMN', @level2name = N'loader';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The last_run column of load_control.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'load_control', @level2type = N'COLUMN', @level2name = N'last_run';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The watermark column of load_control.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'load_control', @level2type = N'COLUMN', @level2name = N'watermark';
GO
EXEC sp_addextendedproperty @name = N'MS_Description', @value = N'The message column of load_control.', @level0type = N'SCHEMA', @level0name = N'wh', @level1type = N'TABLE', @level1name = N'load_control', @level2type = N'COLUMN', @level2name = N'message';
GO
