-- Keep updated_at current on changes, for watermark loading.
CREATE OR ALTER TRIGGER src.TR_PracticeArea_updated_at ON src.PracticeArea
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF UPDATE(updated_at) RETURN;  -- the caller supplied a timestamp
    UPDATE t SET updated_at = SYSUTCDATETIME()
    FROM src.PracticeArea AS t
    INNER JOIN inserted AS i ON i.practice_area = t.practice_area;
END;
GO
CREATE OR ALTER TRIGGER src.TR_Client_updated_at ON src.Client
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF UPDATE(updated_at) RETURN;  -- the caller supplied a timestamp
    UPDATE t SET updated_at = SYSUTCDATETIME()
    FROM src.Client AS t
    INNER JOIN inserted AS i ON i.client_id = t.client_id;
END;
GO
CREATE OR ALTER TRIGGER src.TR_Attorney_updated_at ON src.Attorney
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF UPDATE(updated_at) RETURN;  -- the caller supplied a timestamp
    UPDATE t SET updated_at = SYSUTCDATETIME()
    FROM src.Attorney AS t
    INNER JOIN inserted AS i ON i.attorney_id = t.attorney_id;
END;
GO
CREATE OR ALTER TRIGGER src.TR_Matter_updated_at ON src.Matter
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF UPDATE(updated_at) RETURN;  -- the caller supplied a timestamp
    UPDATE t SET updated_at = SYSUTCDATETIME()
    FROM src.Matter AS t
    INNER JOIN inserted AS i ON i.matter_id = t.matter_id;
END;
GO
CREATE OR ALTER TRIGGER src.TR_TimeEntry_updated_at ON src.TimeEntry
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF UPDATE(updated_at) RETURN;  -- the caller supplied a timestamp
    UPDATE t SET updated_at = SYSUTCDATETIME()
    FROM src.TimeEntry AS t
    INNER JOIN inserted AS i ON i.time_entry_id = t.time_entry_id;
END;
GO
CREATE OR ALTER TRIGGER src.TR_Invoice_updated_at ON src.Invoice
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF UPDATE(updated_at) RETURN;  -- the caller supplied a timestamp
    UPDATE t SET updated_at = SYSUTCDATETIME()
    FROM src.Invoice AS t
    INNER JOIN inserted AS i ON i.invoice_id = t.invoice_id;
END;
GO
CREATE OR ALTER TRIGGER src.TR_MatterActivity_updated_at ON src.MatterActivity
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF UPDATE(updated_at) RETURN;  -- the caller supplied a timestamp
    UPDATE t SET updated_at = SYSUTCDATETIME()
    FROM src.MatterActivity AS t
    INNER JOIN inserted AS i ON i.activity_id = t.activity_id;
END;
GO
