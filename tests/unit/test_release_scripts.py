"""What a commit's database script diff asks for. The scripts here are invented."""

from cmkit.release import scripts


def read(diff: str) -> list[str]:
    return sorted(
        f"{r.action} {r.object_type} {r.parent_object + '.' if r.parent_object else ''}"
        f"{r.object_name}"
        for r in scripts.requests(diff)
    )


def test_a_name_is_read_without_brackets_and_without_the_dbo_schema() -> None:
    assert scripts.object_name("[dbo].[Route]") == "Route"
    assert scripts.object_name("ops.[Route]") == "ops.Route"


def test_a_migration_script_adding_a_table_reads_the_table_and_each_of_its_columns() -> None:
    diff = """diff --git a/db/020_route.sql b/db/020_route.sql
new file mode 100644
--- /dev/null
+++ b/db/020_route.sql
@@ -0,0 +1,6 @@
+CREATE TABLE [dbo].[Route] (
+  [RouteId] int NOT NULL,
+  [Name] nvarchar(64) NULL,
+  CONSTRAINT [PK_Route] PRIMARY KEY ([RouteId])
+);
"""
    assert read(diff) == [
        "add column Route.Name",
        "add column Route.RouteId",
        "add key Route.PK_Route",
        "add table Route",
    ]


def test_alter_drop_and_routine_statements_read_as_the_change_each_asks_for() -> None:
    diff = (
        """diff --git a/db/021.sql b/db/021.sql
new file mode 100644
--- /dev/null
+++ b/db/021.sql
@@ -0,0 +1,8 @@
+ALTER TABLE dbo.Route ADD Leg int NULL, Notes nvarchar(max) NULL;
+ALTER TABLE dbo.Route ALTER COLUMN Name nvarchar(128) NULL;
+ALTER TABLE dbo.Route DROP COLUMN Legacy;
+ALTER TABLE dbo.Route ADD CONSTRAINT FK_Route_Plan FOREIGN KEY (PlanId)"""
        """ REFERENCES dbo.[Plan](PlanId);
+DROP TABLE IF EXISTS dbo.OldRoute;
+CREATE PROCEDURE dbo.GetRoute @id int AS SELECT 1;
+DROP PROCEDURE dbo.GetOldRoute;
+CREATE FUNCTION dbo.LegCount() RETURNS int AS BEGIN RETURN 1 END;
"""
    )
    assert read(diff) == [
        "add column Route.Leg",
        "add column Route.Notes",
        "add function LegCount",
        "add key Route.FK_Route_Plan",
        "add stored procedure GetRoute",
        "delete column Route.Legacy",
        "delete stored procedure GetOldRoute",
        "delete table OldRoute",
        "update column Route.Name",
    ]


def test_a_definition_script_edited_in_place_reads_the_columns_changed_inside_its_table() -> None:
    diff = """diff --git a/db/tables/Route.sql b/db/tables/Route.sql
--- a/db/tables/Route.sql
+++ b/db/tables/Route.sql
@@ -1,6 +1,7 @@
 CREATE TABLE [dbo].[Route]
 (
   [RouteId] int NOT NULL,
-  [Name] nvarchar(64) NULL,
+  [Name] nvarchar(128) NULL,
+  [Leg] int NULL,
-  [Legacy] bit NULL
+  [Region] varchar(8) NULL
 );
"""
    assert read(diff) == [
        "add column Route.Leg",
        "add column Route.Region",
        "delete column Route.Legacy",
        "update column Route.Name",
    ]


def test_a_line_edited_without_changing_its_object_asks_for_nothing() -> None:
    diff = """diff --git a/db/tables/Route.sql b/db/tables/Route.sql
--- a/db/tables/Route.sql
+++ b/db/tables/Route.sql
@@ -1,4 +1,4 @@
 CREATE TABLE Route (
-  RouteId int NOT NULL
+  RouteId int NOT NULL,
 );
diff --git a/db/procs/GetRoute.sql b/db/procs/GetRoute.sql
--- a/db/procs/GetRoute.sql
+++ b/db/procs/GetRoute.sql
@@ -1,2 +1,2 @@
-CREATE PROCEDURE dbo.GetRoute @id int
+CREATE PROCEDURE dbo.GetRoute @id int, @leg int
 AS SELECT 1;
"""
    assert read(diff) == []


def test_a_procedure_whose_body_changed_asks_for_nothing() -> None:
    diff = """diff --git a/db/procs/GetRoute.sql b/db/procs/GetRoute.sql
--- a/db/procs/GetRoute.sql
+++ b/db/procs/GetRoute.sql
@@ -1,3 +1,3 @@
 CREATE OR ALTER PROCEDURE dbo.GetRoute @id int
 AS
-SELECT 1;
+SELECT 2;
"""
    assert read(diff) == []


def test_a_constraint_added_with_check_or_with_nocheck_is_the_key_it_adds() -> None:
    diff = (
        """diff --git a/db/040.sql b/db/040.sql
new file mode 100644
--- /dev/null
+++ b/db/040.sql
@@ -0,0 +1,3 @@
+ALTER TABLE [dbo].[Leg] WITH CHECK ADD CONSTRAINT [FK_Leg_Route] FOREIGN KEY([RouteId])"""
        """ REFERENCES [dbo].[Route] ([RouteId])
+ALTER TABLE [dbo].[Leg] WITH NOCHECK ADD CONSTRAINT [FK_Leg_Plan] FOREIGN KEY([PlanId])"""
        """ REFERENCES [dbo].[Plan] ([PlanId])
+ALTER TABLE [dbo].[Leg] CHECK CONSTRAINT [FK_Leg_Route]
"""
    )
    assert read(diff) == ["add key Leg.FK_Leg_Plan", "add key Leg.FK_Leg_Route"]


def test_a_default_or_a_check_constraint_is_no_key() -> None:
    diff = """diff --git a/db/041.sql b/db/041.sql
new file mode 100644
--- /dev/null
+++ b/db/041.sql
@@ -0,0 +1,6 @@
+ALTER TABLE Leg ADD CONSTRAINT DF_Leg_X DEFAULT 0 FOR X;
+CREATE TABLE T (
+  A int NOT NULL CONSTRAINT PK_T PRIMARY KEY,
+  B int NULL,
+  CONSTRAINT CK_T CHECK (B > 0)
+);
"""
    assert read(diff) == ["add column T.A", "add column T.B", "add key T.PK_T", "add table T"]


def test_an_alter_table_with_its_clause_on_the_next_line_is_read() -> None:
    diff = """diff --git a/db/042.sql b/db/042.sql
new file mode 100644
--- /dev/null
+++ b/db/042.sql
@@ -0,0 +1,2 @@
+ALTER TABLE Leg
+  ADD Region varchar(8) NULL;
"""
    assert read(diff) == ["add column Leg.Region"]


def test_a_temporary_table_in_a_procedure_body_is_no_change() -> None:
    diff = """diff --git a/db/procs/Plan.sql b/db/procs/Plan.sql
--- a/db/procs/Plan.sql
+++ b/db/procs/Plan.sql
@@ -1,3 +1,5 @@
 CREATE OR ALTER PROCEDURE dbo.PlanRoute AS
 BEGIN
+  CREATE TABLE #work (id int, name varchar(10));
+  DROP TABLE #work;
 END
"""
    assert read(diff) == []


def test_a_parenthesis_in_a_comment_or_a_string_holds_no_table_block_open() -> None:
    diff = """diff --git a/db/043.sql b/db/043.sql
--- a/db/043.sql
+++ b/db/043.sql
@@ -1,4 +1,5 @@
 CREATE TABLE T (
   Id int NOT NULL, -- the key (primary
   Note varchar(10) DEFAULT ':(' NULL
 );
+CREATE TABLE U (A int);
"""
    assert read(diff) == ["add column U.A", "add table U"]


def test_deleting_a_script_file_asks_for_nothing() -> None:
    diff = """diff --git a/db/010_route.sql b/db/010_route.sql
deleted file mode 100644
--- a/db/010_route.sql
+++ /dev/null
@@ -1,3 +0,0 @@
-CREATE TABLE Route (
-  RouteId int NOT NULL
-);
"""
    assert read(diff) == []


DATA = """diff --git a/db/data/defaults.sql b/db/data/defaults.sql
--- a/db/data/defaults.sql
+++ b/db/data/defaults.sql
@@ -1,2 +1,3 @@
 INSERT INTO Region VALUES ('N');
+INSERT INTO Region VALUES ('S');
 -- UPDATE in a comment is no statement
diff --git a/db/044.sql b/db/044.sql
new file mode 100644
--- /dev/null
+++ b/db/044.sql
@@ -0,0 +1,2 @@
+ALTER TABLE Leg ADD Region varchar(8) NULL;
+UPDATE Leg SET Region = 'N';
"""


def test_a_file_with_no_structural_request_and_an_added_data_statement_is_a_data_change() -> None:
    assert scripts.data_files(DATA) == ["db/data/defaults.sql"]


def test_a_file_whose_only_added_data_statement_is_in_a_comment_is_no_data_change() -> None:
    diff = """diff --git a/db/data/notes.sql b/db/data/notes.sql
--- a/db/data/notes.sql
+++ b/db/data/notes.sql
@@ -1 +1,2 @@
 INSERT INTO Region VALUES ('N');
+-- MERGE the regions later
"""
    assert scripts.data_files(diff) == []


def test_a_bracketed_type_reads_as_the_column_with_the_brackets_off() -> None:
    diff = """diff --git a/db/050.sql b/db/050.sql
new file mode 100644
--- /dev/null
+++ b/db/050.sql
@@ -0,0 +1,6 @@
+CREATE TABLE [dbo].[Orders] (
+  [Id] [int] NOT NULL,
+  [Name] [nvarchar](64) NULL,
+  CONSTRAINT [PK_Orders] PRIMARY KEY CLUSTERED ([Id] ASC)
+);
+ALTER TABLE [dbo].[Orders] ADD [Region] [varchar](8) NULL;
"""
    assert read(diff) == [
        "add column Orders.Id",
        "add column Orders.Name",
        "add column Orders.Region",
        "add key Orders.PK_Orders",
        "add table Orders",
    ]
    edited = """diff --git a/db/Orders.sql b/db/Orders.sql
--- a/db/Orders.sql
+++ b/db/Orders.sql
@@ -1,4 +1,4 @@
 CREATE TABLE [dbo].[Orders] (
   [Id] [int] NOT NULL,
-  [Name] [nvarchar](64) NULL
+  [Name] nvarchar(64) NULL
 );
"""
    assert read(edited) == []


def test_a_drop_then_a_create_of_one_object_in_a_new_script_is_the_create() -> None:
    diff = """diff --git a/db/051.sql b/db/051.sql
new file mode 100644
--- /dev/null
+++ b/db/051.sql
@@ -0,0 +1,6 @@
+DROP PROCEDURE IF EXISTS dbo.P;
+GO
+CREATE PROCEDURE dbo.P AS SELECT 1;
+GO
+DROP TABLE IF EXISTS dbo.T;
+CREATE TABLE dbo.T (A int, B int);
"""
    assert read(diff) == [
        "add column T.A",
        "add column T.B",
        "add stored procedure P",
        "add table T",
    ]


def test_an_add_clause_with_columns_and_constraints_together_reads_each_part() -> None:
    diff = """diff --git a/db/052.sql b/db/052.sql
new file mode 100644
--- /dev/null
+++ b/db/052.sql
@@ -0,0 +1,2 @@
+ALTER TABLE T ADD Leg int NULL, CONSTRAINT PK_T PRIMARY KEY (Id), Notes nvarchar(max) NULL;
+ALTER TABLE U ADD A int NOT NULL CONSTRAINT PK_U PRIMARY KEY, CONSTRAINT DF_U_A DEFAULT 1 FOR A;
"""
    assert read(diff) == [
        "add column T.Leg",
        "add column T.Notes",
        "add column U.A",
        "add key T.PK_T",
        "add key U.PK_U",
    ]


def test_a_constraint_whose_kind_is_on_the_next_line_is_read_by_its_kind() -> None:
    diff = """diff --git a/db/053.sql b/db/053.sql
new file mode 100644
--- /dev/null
+++ b/db/053.sql
@@ -0,0 +1,4 @@
+ALTER TABLE dbo.Leg ADD CONSTRAINT FK_Leg_Route
+  FOREIGN KEY (RouteId) REFERENCES dbo.Route (RouteId);
+ALTER TABLE dbo.Leg ADD CONSTRAINT DF_Leg_Kind
+  DEFAULT 0 FOR Kind;
"""
    assert read(diff) == ["add key Leg.FK_Leg_Route"]


def test_a_block_comment_across_lines_asks_for_nothing() -> None:
    diff = """diff --git a/db/054.sql b/db/054.sql
new file mode 100644
--- /dev/null
+++ b/db/054.sql
@@ -0,0 +1,8 @@
+/*
+CREATE TABLE Old (
+  A int
+);
+*/
+CREATE TABLE New (B int);
+CREATE TABLE W (D int); /* an old
+  remark, CREATE TABLE Older (E int) */
"""
    assert read(diff) == ["add column New.B", "add column W.D", "add table New", "add table W"]


def test_sp_rename_reads_as_the_old_name_deleted_and_the_new_one_added() -> None:
    diff = """diff --git a/db/055.sql b/db/055.sql
new file mode 100644
--- /dev/null
+++ b/db/055.sql
@@ -0,0 +1,3 @@
+EXEC sp_rename 'dbo.T.A', 'B', 'COLUMN';
+EXEC sp_rename N'[dbo].[Old]', N'Fresh';
+EXECUTE sys.sp_rename @objname = 'U.C', @newname = 'D', @objtype = 'COLUMN';
"""
    assert read(diff) == [
        "add column T.B",
        "add column U.D",
        "add table Fresh",
        "delete column T.A",
        "delete column U.C",
        "delete table Old",
    ]


def test_a_data_file_whose_path_git_quotes_is_named_unquoted() -> None:
    diff = """diff --git "a/db/data/caf\\303\\251.sql" "b/db/data/caf\\303\\251.sql"
new file mode 100644
--- /dev/null
+++ "b/db/data/caf\\303\\251.sql"
@@ -0,0 +1 @@
+INSERT INTO T VALUES (1);
"""
    assert scripts.data_files(diff) == ["db/data/café.sql"]


def test_the_lesser_readings_each_ask_for_what_the_statement_says() -> None:
    diff = """diff --git a/db/056.sql b/db/056.sql
new file mode 100644
--- /dev/null
+++ b/db/056.sql
@@ -0,0 +1,5 @@
+DROP TABLE dbo.A, dbo.B;
+CREATE TABLE P (Period int NOT NULL, S datetime2 NOT NULL, E datetime2 NOT NULL,
+  PERIOD FOR SYSTEM_TIME (S, E));
+ALTER TABLE T DROP COLUMN A;
+ALTER TABLE T ADD A bigint NULL;
diff --git a/db/procs/Routes.sql b/db/procs/Routes.sql
--- a/db/procs/Routes.sql
+++ b/db/procs/Routes.sql
@@ -1,2 +1,4 @@
 CREATE OR ALTER PROCEDURE dbo.GetRoute @id int AS SELECT 1;
 GO
+CREATE OR ALTER PROCEDURE dbo.Q AS SELECT 1;
+GO
"""
    assert read(diff) == [
        "add column P.E",
        "add column P.Period",
        "add column P.S",
        "add stored procedure Q",
        "add table P",
        "delete table A",
        "delete table B",
        "update column T.A",
    ]


def test_a_routine_file_that_gains_an_insert_is_no_data_change() -> None:
    diff = """diff --git a/db/procs/Log.sql b/db/procs/Log.sql
--- a/db/procs/Log.sql
+++ b/db/procs/Log.sql
@@ -1,3 +1,4 @@
 CREATE OR ALTER PROCEDURE dbo.Log AS
 BEGIN
+  INSERT INTO Entries VALUES (1);
 END
"""
    assert scripts.data_files(diff) == []


def test_a_script_as_management_studio_generates_it_reads_the_table_its_columns_and_its_key() -> (
    None
):
    diff = """diff --git a/db/tables/Route.sql b/db/tables/Route.sql
new file mode 100644
--- /dev/null
+++ b/db/tables/Route.sql
@@ -0,0 +1,19 @@
+/****** Object:  Table [dbo].[Route]    Script Date: 10/25/2026 ******/
+SET ANSI_NULLS ON
+GO
+SET QUOTED_IDENTIFIER ON
+GO
+DROP TABLE IF EXISTS [dbo].[Route]
+GO
+CREATE TABLE [dbo].[Route](
+\t[RouteId] [int] IDENTITY(1,1) NOT NULL,
+\t[Name] [nvarchar](64) NULL,
+\t[Created] [datetime2](7) NOT NULL,
+ CONSTRAINT [PK_Route] PRIMARY KEY CLUSTERED
+(
+\t[RouteId] ASC
+)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF) ON [PRIMARY]
+) ON [PRIMARY]
+GO
+ALTER TABLE [dbo].[Route] ADD  CONSTRAINT [DF_Route_Created]  DEFAULT (getdate()) FOR [Created]
+GO
"""
    assert read(diff) == [
        "add column Route.Created",
        "add column Route.Name",
        "add column Route.RouteId",
        "add key Route.PK_Route",
        "add table Route",
    ]
