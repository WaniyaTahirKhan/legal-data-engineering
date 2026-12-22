-- Run against master.
IF DB_ID(N'LegalOperations') IS NULL
    CREATE DATABASE LegalOperations;
GO
ALTER DATABASE LegalOperations SET RECOVERY SIMPLE;
GO
