-- src: transactional source. stg: raw inbound rows. etl: run logs. dw: warehouse.
IF SCHEMA_ID(N'src') IS NULL EXEC (N'CREATE SCHEMA src');
GO
IF SCHEMA_ID(N'stg') IS NULL EXEC (N'CREATE SCHEMA stg');
GO
IF SCHEMA_ID(N'etl') IS NULL EXEC (N'CREATE SCHEMA etl');
GO
IF SCHEMA_ID(N'dw') IS NULL EXEC (N'CREATE SCHEMA dw');
GO
