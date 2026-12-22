-- Classify staged inbound rows against DQ1 to DQ8 (docs/architecture/data_quality_rules.md).
-- A T-SQL implementation of the rules in python/validation/rules.py. Staged values
-- are never modified, so rerunning gives the same result.
-- Entities run parents first: children may reference accepted new parents.
CREATE OR ALTER PROCEDURE etl.usp_validate_inbound
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @run_id int;
    INSERT INTO etl.run_log (procedure_name, status)
    VALUES (N'etl.usp_validate_inbound', 'Running');
    SET @run_id = SCOPE_IDENTITY();

    BEGIN TRY
        BEGIN TRANSACTION;

        UPDATE stg.Client SET dq_rule = NULL, is_accepted = 0;
        UPDATE stg.Attorney SET dq_rule = NULL, is_accepted = 0;
        UPDATE stg.Matter SET dq_rule = NULL, is_accepted = 0;
        UPDATE stg.TimeEntry SET dq_rule = NULL, is_accepted = 0;
        UPDATE stg.Invoice SET dq_rule = NULL, is_accepted = 0;
        UPDATE stg.MatterActivity SET dq_rule = NULL, is_accepted = 0;

        -- Client ------------------------------------------------------------
        -- DQ1: key already in the source, or a newer inbound row has the same key.
        WITH ranked AS (
            SELECT source_row, ROW_NUMBER() OVER (
                PARTITION BY TRIM(client_id) ORDER BY updated_at DESC, source_row) AS newest_rank
            FROM stg.Client
        )
        UPDATE s SET dq_rule = 'DQ1'
        FROM stg.Client AS s
        INNER JOIN ranked AS r ON r.source_row = s.source_row
        WHERE r.newest_rank > 1
           OR EXISTS (SELECT 1 FROM src.Client AS p WHERE p.client_id = TRY_CONVERT(int, s.client_id));
        UPDATE s SET dq_rule = 'DQ2'
        FROM stg.Client AS s
        WHERE s.dq_rule IS NULL
          AND (NULLIF(TRIM(s.client_id), N'') IS NULL
               OR NULLIF(TRIM(s.client_name), N'') IS NULL
               OR NULLIF(TRIM(s.client_since), N'') IS NULL
               OR NULLIF(TRIM(s.client_status), N'') IS NULL
               OR NULLIF(TRIM(s.updated_at), N'') IS NULL
               OR NULLIF(TRIM(s.is_deleted), N'') IS NULL);
        UPDATE s SET dq_rule = 'DQ8'
        FROM stg.Client AS s
        WHERE s.dq_rule IS NULL
          AND (TRIM(s.client_status) COLLATE Latin1_General_100_CI_AS NOT IN (N'Active', N'Inactive'));
        UPDATE s SET dq_rule = 'DQ5'
        FROM stg.Client AS s
        WHERE s.dq_rule IS NULL
          AND (((TRY_CONVERT(datetime2(3), TRIM(s.client_since)) IS NULL
                 OR CAST(TRY_CONVERT(datetime2(3), TRIM(s.client_since)) AS date)
                    > CAST(TRY_CONVERT(datetime2(3), TRIM(s.updated_at)) AS date))));
        UPDATE s SET dq_rule = 'DQ3'
        FROM stg.Client AS s
        WHERE s.dq_rule IS NULL
          AND (NULLIF(TRIM(s.industry), N'') IS NULL OR NULLIF(TRIM(s.location), N'') IS NULL);
        UPDATE s SET dq_rule = 'DQ4'
        FROM stg.Client AS s
        WHERE s.dq_rule IS NULL
          AND (DATALENGTH(CONCAT(s.client_id, s.client_name, s.industry, s.location, s.client_since, s.client_status, s.updated_at, s.is_deleted))
               <> DATALENGTH(CONCAT(TRIM(s.client_id), TRIM(s.client_name), TRIM(s.industry), TRIM(s.location), TRIM(s.client_since), TRIM(s.client_status), TRIM(s.updated_at), TRIM(s.is_deleted)))
               OR TRIM(s.client_status) COLLATE Latin1_General_100_BIN2 NOT IN (N'Active', N'Inactive'));

        UPDATE stg.Client SET is_accepted = 1
        WHERE dq_rule IS NULL OR dq_rule IN ('DQ3', 'DQ4');

        INSERT INTO etl.dq_issue (run_id, entity, source_row, business_key, rule_id, action, row_data)
        SELECT @run_id, N'Client', s.source_row, TRIM(s.client_id), s.dq_rule,
               CASE s.dq_rule WHEN 'DQ3' THEN 'flag' WHEN 'DQ4' THEN 'repair' ELSE 'reject' END,
               (SELECT s.* FOR JSON PATH, WITHOUT_ARRAY_WRAPPER)
        FROM stg.Client AS s
        WHERE s.dq_rule IS NOT NULL;

        -- Attorney ------------------------------------------------------------
        -- DQ1: key already in the source, or a newer inbound row has the same key.
        WITH ranked AS (
            SELECT source_row, ROW_NUMBER() OVER (
                PARTITION BY TRIM(attorney_id) ORDER BY updated_at DESC, source_row) AS newest_rank
            FROM stg.Attorney
        )
        UPDATE s SET dq_rule = 'DQ1'
        FROM stg.Attorney AS s
        INNER JOIN ranked AS r ON r.source_row = s.source_row
        WHERE r.newest_rank > 1
           OR EXISTS (SELECT 1 FROM src.Attorney AS p WHERE p.attorney_id = TRY_CONVERT(int, s.attorney_id));
        UPDATE s SET dq_rule = 'DQ2'
        FROM stg.Attorney AS s
        WHERE s.dq_rule IS NULL
          AND (NULLIF(TRIM(s.attorney_id), N'') IS NULL
               OR NULLIF(TRIM(s.attorney_name), N'') IS NULL
               OR NULLIF(TRIM(s.practice_area), N'') IS NULL
               OR NULLIF(TRIM(s.office_location), N'') IS NULL
               OR NULLIF(TRIM(s.hourly_rate), N'') IS NULL
               OR NULLIF(TRIM(s.hire_date), N'') IS NULL
               OR NULLIF(TRIM(s.employment_status), N'') IS NULL
               OR NULLIF(TRIM(s.updated_at), N'') IS NULL
               OR NULLIF(TRIM(s.is_deleted), N'') IS NULL);
        UPDATE s SET dq_rule = 'DQ8'
        FROM stg.Attorney AS s
        WHERE s.dq_rule IS NULL
          AND (TRIM(s.employment_status) COLLATE Latin1_General_100_CI_AS NOT IN (N'Active', N'On Leave', N'Departed'));
        UPDATE s SET dq_rule = 'DQ5'
        FROM stg.Attorney AS s
        WHERE s.dq_rule IS NULL
          AND (((TRY_CONVERT(datetime2(3), TRIM(s.hire_date)) IS NULL
                 OR CAST(TRY_CONVERT(datetime2(3), TRIM(s.hire_date)) AS date)
                    > CAST(TRY_CONVERT(datetime2(3), TRIM(s.updated_at)) AS date))));
        UPDATE s SET dq_rule = 'DQ8'
        FROM stg.Attorney AS s
        WHERE s.dq_rule IS NULL
          AND (ISNULL(TRY_CONVERT(decimal(18, 2), TRIM(s.hourly_rate)), -1) <= 0);
        UPDATE s SET dq_rule = 'DQ6'
        FROM stg.Attorney AS s
        WHERE s.dq_rule IS NULL
          AND (NOT EXISTS (SELECT 1 FROM src.PracticeArea AS p WHERE p.practice_area = TRIM(s.practice_area)));
        UPDATE s SET dq_rule = 'DQ4'
        FROM stg.Attorney AS s
        WHERE s.dq_rule IS NULL
          AND (DATALENGTH(CONCAT(s.attorney_id, s.attorney_name, s.practice_area, s.office_location, s.hourly_rate, s.hire_date, s.employment_status, s.updated_at, s.is_deleted))
               <> DATALENGTH(CONCAT(TRIM(s.attorney_id), TRIM(s.attorney_name), TRIM(s.practice_area), TRIM(s.office_location), TRIM(s.hourly_rate), TRIM(s.hire_date), TRIM(s.employment_status), TRIM(s.updated_at), TRIM(s.is_deleted)))
               OR TRIM(s.employment_status) COLLATE Latin1_General_100_BIN2 NOT IN (N'Active', N'On Leave', N'Departed'));

        UPDATE stg.Attorney SET is_accepted = 1
        WHERE dq_rule IS NULL OR dq_rule IN ('DQ3', 'DQ4');

        INSERT INTO etl.dq_issue (run_id, entity, source_row, business_key, rule_id, action, row_data)
        SELECT @run_id, N'Attorney', s.source_row, TRIM(s.attorney_id), s.dq_rule,
               CASE s.dq_rule WHEN 'DQ3' THEN 'flag' WHEN 'DQ4' THEN 'repair' ELSE 'reject' END,
               (SELECT s.* FOR JSON PATH, WITHOUT_ARRAY_WRAPPER)
        FROM stg.Attorney AS s
        WHERE s.dq_rule IS NOT NULL;

        -- Matter ------------------------------------------------------------
        -- DQ1: key already in the source, or a newer inbound row has the same key.
        WITH ranked AS (
            SELECT source_row, ROW_NUMBER() OVER (
                PARTITION BY TRIM(matter_id) ORDER BY updated_at DESC, source_row) AS newest_rank
            FROM stg.Matter
        )
        UPDATE s SET dq_rule = 'DQ1'
        FROM stg.Matter AS s
        INNER JOIN ranked AS r ON r.source_row = s.source_row
        WHERE r.newest_rank > 1
           OR EXISTS (SELECT 1 FROM src.Matter AS p WHERE p.matter_id = TRY_CONVERT(int, s.matter_id));
        UPDATE s SET dq_rule = 'DQ2'
        FROM stg.Matter AS s
        WHERE s.dq_rule IS NULL
          AND (NULLIF(TRIM(s.matter_id), N'') IS NULL
               OR NULLIF(TRIM(s.client_id), N'') IS NULL
               OR NULLIF(TRIM(s.lead_attorney_id), N'') IS NULL
               OR NULLIF(TRIM(s.practice_area), N'') IS NULL
               OR NULLIF(TRIM(s.matter_type), N'') IS NULL
               OR NULLIF(TRIM(s.matter_status), N'') IS NULL
               OR NULLIF(TRIM(s.open_date), N'') IS NULL
               OR NULLIF(TRIM(s.updated_at), N'') IS NULL
               OR NULLIF(TRIM(s.is_deleted), N'') IS NULL);
        UPDATE s SET dq_rule = 'DQ8'
        FROM stg.Matter AS s
        WHERE s.dq_rule IS NULL
          AND (TRIM(s.matter_status) COLLATE Latin1_General_100_CI_AS NOT IN (N'Open', N'On Hold', N'Closed'));
        UPDATE s SET dq_rule = 'DQ5'
        FROM stg.Matter AS s
        WHERE s.dq_rule IS NULL
          AND (((TRY_CONVERT(datetime2(3), TRIM(s.open_date)) IS NULL
                 OR CAST(TRY_CONVERT(datetime2(3), TRIM(s.open_date)) AS date)
                    > CAST(TRY_CONVERT(datetime2(3), TRIM(s.updated_at)) AS date)))
               OR (NULLIF(TRIM(s.close_date), N'') IS NOT NULL AND (TRY_CONVERT(datetime2(3), TRIM(s.close_date)) IS NULL
                 OR CAST(TRY_CONVERT(datetime2(3), TRIM(s.close_date)) AS date)
                    > CAST(TRY_CONVERT(datetime2(3), TRIM(s.updated_at)) AS date)))
               OR TRY_CONVERT(date, NULLIF(TRIM(s.close_date), N'')) < TRY_CONVERT(date, TRIM(s.open_date)));
        UPDATE s SET dq_rule = 'DQ6'
        FROM stg.Matter AS s
        WHERE s.dq_rule IS NULL
          AND ((NOT EXISTS (SELECT 1 FROM src.Client AS p WHERE p.client_id = TRY_CONVERT(int, TRIM(s.client_id)))
                AND NOT EXISTS (SELECT 1 FROM stg.Client AS n
                                WHERE n.is_accepted = 1 AND TRY_CONVERT(int, TRIM(n.client_id)) = TRY_CONVERT(int, TRIM(s.client_id))))
               OR (NOT EXISTS (SELECT 1 FROM src.Attorney AS p WHERE p.attorney_id = TRY_CONVERT(int, TRIM(s.lead_attorney_id)))
                AND NOT EXISTS (SELECT 1 FROM stg.Attorney AS n
                                WHERE n.is_accepted = 1 AND TRY_CONVERT(int, TRIM(n.attorney_id)) = TRY_CONVERT(int, TRIM(s.lead_attorney_id))))
               OR NOT EXISTS (SELECT 1 FROM src.PracticeArea AS p WHERE p.practice_area = TRIM(s.practice_area)));
        UPDATE s SET dq_rule = 'DQ4'
        FROM stg.Matter AS s
        WHERE s.dq_rule IS NULL
          AND (DATALENGTH(CONCAT(s.matter_id, s.client_id, s.lead_attorney_id, s.practice_area, s.matter_type, s.matter_status, s.open_date, s.close_date, s.updated_at, s.is_deleted))
               <> DATALENGTH(CONCAT(TRIM(s.matter_id), TRIM(s.client_id), TRIM(s.lead_attorney_id), TRIM(s.practice_area), TRIM(s.matter_type), TRIM(s.matter_status), TRIM(s.open_date), TRIM(s.close_date), TRIM(s.updated_at), TRIM(s.is_deleted)))
               OR TRIM(s.matter_status) COLLATE Latin1_General_100_BIN2 NOT IN (N'Open', N'On Hold', N'Closed'));

        UPDATE stg.Matter SET is_accepted = 1
        WHERE dq_rule IS NULL OR dq_rule IN ('DQ3', 'DQ4');

        INSERT INTO etl.dq_issue (run_id, entity, source_row, business_key, rule_id, action, row_data)
        SELECT @run_id, N'Matter', s.source_row, TRIM(s.matter_id), s.dq_rule,
               CASE s.dq_rule WHEN 'DQ3' THEN 'flag' WHEN 'DQ4' THEN 'repair' ELSE 'reject' END,
               (SELECT s.* FOR JSON PATH, WITHOUT_ARRAY_WRAPPER)
        FROM stg.Matter AS s
        WHERE s.dq_rule IS NOT NULL;

        -- TimeEntry ------------------------------------------------------------
        -- DQ1: key already in the source, or a newer inbound row has the same key.
        WITH ranked AS (
            SELECT source_row, ROW_NUMBER() OVER (
                PARTITION BY TRIM(time_entry_id) ORDER BY updated_at DESC, source_row) AS newest_rank
            FROM stg.TimeEntry
        )
        UPDATE s SET dq_rule = 'DQ1'
        FROM stg.TimeEntry AS s
        INNER JOIN ranked AS r ON r.source_row = s.source_row
        WHERE r.newest_rank > 1
           OR EXISTS (SELECT 1 FROM src.TimeEntry AS p WHERE p.time_entry_id = TRY_CONVERT(int, s.time_entry_id));
        UPDATE s SET dq_rule = 'DQ2'
        FROM stg.TimeEntry AS s
        WHERE s.dq_rule IS NULL
          AND (NULLIF(TRIM(s.time_entry_id), N'') IS NULL
               OR NULLIF(TRIM(s.matter_id), N'') IS NULL
               OR NULLIF(TRIM(s.attorney_id), N'') IS NULL
               OR NULLIF(TRIM(s.entry_date), N'') IS NULL
               OR NULLIF(TRIM(s.hours_worked), N'') IS NULL
               OR NULLIF(TRIM(s.billing_rate), N'') IS NULL
               OR NULLIF(TRIM(s.billable_status), N'') IS NULL
               OR NULLIF(TRIM(s.updated_at), N'') IS NULL
               OR NULLIF(TRIM(s.is_deleted), N'') IS NULL);
        UPDATE s SET dq_rule = 'DQ8'
        FROM stg.TimeEntry AS s
        WHERE s.dq_rule IS NULL
          AND (TRIM(s.billable_status) COLLATE Latin1_General_100_CI_AS NOT IN (N'Billable', N'Non-billable'));
        UPDATE s SET dq_rule = 'DQ5'
        FROM stg.TimeEntry AS s
        WHERE s.dq_rule IS NULL
          AND (((TRY_CONVERT(datetime2(3), TRIM(s.entry_date)) IS NULL
                 OR CAST(TRY_CONVERT(datetime2(3), TRIM(s.entry_date)) AS date)
                    > CAST(TRY_CONVERT(datetime2(3), TRIM(s.updated_at)) AS date))));
        UPDATE s SET dq_rule = 'DQ8'
        FROM stg.TimeEntry AS s
        WHERE s.dq_rule IS NULL
          AND (ISNULL(TRY_CONVERT(decimal(18, 2), TRIM(s.hours_worked)), -1) <= 0 OR TRY_CONVERT(decimal(18, 2), TRIM(s.hours_worked)) > 24 OR ISNULL(TRY_CONVERT(decimal(18, 2), TRIM(s.billing_rate)), -1) <= 0);
        UPDATE s SET dq_rule = 'DQ6'
        FROM stg.TimeEntry AS s
        WHERE s.dq_rule IS NULL
          AND ((NOT EXISTS (SELECT 1 FROM src.Matter AS p WHERE p.matter_id = TRY_CONVERT(int, TRIM(s.matter_id)))
                AND NOT EXISTS (SELECT 1 FROM stg.Matter AS n
                                WHERE n.is_accepted = 1 AND TRY_CONVERT(int, TRIM(n.matter_id)) = TRY_CONVERT(int, TRIM(s.matter_id))))
               OR (NOT EXISTS (SELECT 1 FROM src.Attorney AS p WHERE p.attorney_id = TRY_CONVERT(int, TRIM(s.attorney_id)))
                AND NOT EXISTS (SELECT 1 FROM stg.Attorney AS n
                                WHERE n.is_accepted = 1 AND TRY_CONVERT(int, TRIM(n.attorney_id)) = TRY_CONVERT(int, TRIM(s.attorney_id)))));
        UPDATE s SET dq_rule = 'DQ4'
        FROM stg.TimeEntry AS s
        WHERE s.dq_rule IS NULL
          AND (DATALENGTH(CONCAT(s.time_entry_id, s.matter_id, s.attorney_id, s.entry_date, s.hours_worked, s.billing_rate, s.billable_status, s.updated_at, s.is_deleted))
               <> DATALENGTH(CONCAT(TRIM(s.time_entry_id), TRIM(s.matter_id), TRIM(s.attorney_id), TRIM(s.entry_date), TRIM(s.hours_worked), TRIM(s.billing_rate), TRIM(s.billable_status), TRIM(s.updated_at), TRIM(s.is_deleted)))
               OR TRIM(s.billable_status) COLLATE Latin1_General_100_BIN2 NOT IN (N'Billable', N'Non-billable'));

        UPDATE stg.TimeEntry SET is_accepted = 1
        WHERE dq_rule IS NULL OR dq_rule IN ('DQ3', 'DQ4');

        INSERT INTO etl.dq_issue (run_id, entity, source_row, business_key, rule_id, action, row_data)
        SELECT @run_id, N'TimeEntry', s.source_row, TRIM(s.time_entry_id), s.dq_rule,
               CASE s.dq_rule WHEN 'DQ3' THEN 'flag' WHEN 'DQ4' THEN 'repair' ELSE 'reject' END,
               (SELECT s.* FOR JSON PATH, WITHOUT_ARRAY_WRAPPER)
        FROM stg.TimeEntry AS s
        WHERE s.dq_rule IS NOT NULL;

        -- Invoice ------------------------------------------------------------
        -- DQ1: key already in the source, or a newer inbound row has the same key.
        WITH ranked AS (
            SELECT source_row, ROW_NUMBER() OVER (
                PARTITION BY TRIM(invoice_id) ORDER BY updated_at DESC, source_row) AS newest_rank
            FROM stg.Invoice
        )
        UPDATE s SET dq_rule = 'DQ1'
        FROM stg.Invoice AS s
        INNER JOIN ranked AS r ON r.source_row = s.source_row
        WHERE r.newest_rank > 1
           OR EXISTS (SELECT 1 FROM src.Invoice AS p WHERE p.invoice_id = TRY_CONVERT(int, s.invoice_id));
        UPDATE s SET dq_rule = 'DQ2'
        FROM stg.Invoice AS s
        WHERE s.dq_rule IS NULL
          AND (NULLIF(TRIM(s.invoice_id), N'') IS NULL
               OR NULLIF(TRIM(s.matter_id), N'') IS NULL
               OR NULLIF(TRIM(s.client_id), N'') IS NULL
               OR NULLIF(TRIM(s.invoice_date), N'') IS NULL
               OR NULLIF(TRIM(s.invoice_amount), N'') IS NULL
               OR NULLIF(TRIM(s.payment_status), N'') IS NULL
               OR NULLIF(TRIM(s.updated_at), N'') IS NULL
               OR NULLIF(TRIM(s.is_deleted), N'') IS NULL);
        UPDATE s SET dq_rule = 'DQ8'
        FROM stg.Invoice AS s
        WHERE s.dq_rule IS NULL
          AND (TRIM(s.payment_status) COLLATE Latin1_General_100_CI_AS NOT IN (N'Paid', N'Pending', N'Overdue'));
        UPDATE s SET dq_rule = 'DQ5'
        FROM stg.Invoice AS s
        WHERE s.dq_rule IS NULL
          AND (((TRY_CONVERT(datetime2(3), TRIM(s.invoice_date)) IS NULL
                 OR CAST(TRY_CONVERT(datetime2(3), TRIM(s.invoice_date)) AS date)
                    > CAST(TRY_CONVERT(datetime2(3), TRIM(s.updated_at)) AS date)))
               OR (NULLIF(TRIM(s.payment_date), N'') IS NOT NULL AND (TRY_CONVERT(datetime2(3), TRIM(s.payment_date)) IS NULL
                 OR CAST(TRY_CONVERT(datetime2(3), TRIM(s.payment_date)) AS date)
                    > CAST(TRY_CONVERT(datetime2(3), TRIM(s.updated_at)) AS date))));
        UPDATE s SET dq_rule = 'DQ8'
        FROM stg.Invoice AS s
        WHERE s.dq_rule IS NULL
          AND (ISNULL(TRY_CONVERT(decimal(18, 2), TRIM(s.invoice_amount)), -1) <= 0);
        UPDATE s SET dq_rule = 'DQ6'
        FROM stg.Invoice AS s
        WHERE s.dq_rule IS NULL
          AND ((NOT EXISTS (SELECT 1 FROM src.Matter AS p WHERE p.matter_id = TRY_CONVERT(int, TRIM(s.matter_id)))
                AND NOT EXISTS (SELECT 1 FROM stg.Matter AS n
                                WHERE n.is_accepted = 1 AND TRY_CONVERT(int, TRIM(n.matter_id)) = TRY_CONVERT(int, TRIM(s.matter_id))))
               OR (NOT EXISTS (SELECT 1 FROM src.Client AS p WHERE p.client_id = TRY_CONVERT(int, TRIM(s.client_id)))
                AND NOT EXISTS (SELECT 1 FROM stg.Client AS n
                                WHERE n.is_accepted = 1 AND TRY_CONVERT(int, TRIM(n.client_id)) = TRY_CONVERT(int, TRIM(s.client_id)))));
        UPDATE s SET dq_rule = 'DQ7'
        FROM stg.Invoice AS s
        WHERE s.dq_rule IS NULL
          AND (TRY_CONVERT(int, TRIM(s.client_id)) <> COALESCE(
                (SELECT m.client_id FROM src.Matter AS m
                 WHERE m.matter_id = TRY_CONVERT(int, TRIM(s.matter_id))),
                (SELECT TRY_CONVERT(int, TRIM(n.client_id)) FROM stg.Matter AS n
                 WHERE n.is_accepted = 1
                   AND TRY_CONVERT(int, TRIM(n.matter_id)) = TRY_CONVERT(int, TRIM(s.matter_id)))));
        UPDATE s SET dq_rule = 'DQ4'
        FROM stg.Invoice AS s
        WHERE s.dq_rule IS NULL
          AND (DATALENGTH(CONCAT(s.invoice_id, s.matter_id, s.client_id, s.invoice_date, s.invoice_amount, s.payment_status, s.payment_date, s.updated_at, s.is_deleted))
               <> DATALENGTH(CONCAT(TRIM(s.invoice_id), TRIM(s.matter_id), TRIM(s.client_id), TRIM(s.invoice_date), TRIM(s.invoice_amount), TRIM(s.payment_status), TRIM(s.payment_date), TRIM(s.updated_at), TRIM(s.is_deleted)))
               OR TRIM(s.payment_status) COLLATE Latin1_General_100_BIN2 NOT IN (N'Paid', N'Pending', N'Overdue'));

        UPDATE stg.Invoice SET is_accepted = 1
        WHERE dq_rule IS NULL OR dq_rule IN ('DQ3', 'DQ4');

        INSERT INTO etl.dq_issue (run_id, entity, source_row, business_key, rule_id, action, row_data)
        SELECT @run_id, N'Invoice', s.source_row, TRIM(s.invoice_id), s.dq_rule,
               CASE s.dq_rule WHEN 'DQ3' THEN 'flag' WHEN 'DQ4' THEN 'repair' ELSE 'reject' END,
               (SELECT s.* FOR JSON PATH, WITHOUT_ARRAY_WRAPPER)
        FROM stg.Invoice AS s
        WHERE s.dq_rule IS NOT NULL;

        -- MatterActivity ------------------------------------------------------------
        -- DQ1: key already in the source, or a newer inbound row has the same key.
        WITH ranked AS (
            SELECT source_row, ROW_NUMBER() OVER (
                PARTITION BY TRIM(activity_id) ORDER BY updated_at DESC, source_row) AS newest_rank
            FROM stg.MatterActivity
        )
        UPDATE s SET dq_rule = 'DQ1'
        FROM stg.MatterActivity AS s
        INNER JOIN ranked AS r ON r.source_row = s.source_row
        WHERE r.newest_rank > 1
           OR EXISTS (SELECT 1 FROM src.MatterActivity AS p WHERE p.activity_id = TRY_CONVERT(int, s.activity_id));
        UPDATE s SET dq_rule = 'DQ2'
        FROM stg.MatterActivity AS s
        WHERE s.dq_rule IS NULL
          AND (NULLIF(TRIM(s.activity_id), N'') IS NULL
               OR NULLIF(TRIM(s.matter_id), N'') IS NULL
               OR NULLIF(TRIM(s.attorney_id), N'') IS NULL
               OR NULLIF(TRIM(s.activity_type), N'') IS NULL
               OR NULLIF(TRIM(s.activity_date), N'') IS NULL
               OR NULLIF(TRIM(s.activity_description), N'') IS NULL
               OR NULLIF(TRIM(s.updated_at), N'') IS NULL
               OR NULLIF(TRIM(s.is_deleted), N'') IS NULL);
        UPDATE s SET dq_rule = 'DQ8'
        FROM stg.MatterActivity AS s
        WHERE s.dq_rule IS NULL
          AND (TRIM(s.activity_type) COLLATE Latin1_General_100_CI_AS NOT IN (N'Meeting', N'Filing', N'Research', N'Correspondence', N'Hearing', N'Review'));
        UPDATE s SET dq_rule = 'DQ5'
        FROM stg.MatterActivity AS s
        WHERE s.dq_rule IS NULL
          AND (((TRY_CONVERT(datetime2(3), TRIM(s.activity_date)) IS NULL
                 OR CAST(TRY_CONVERT(datetime2(3), TRIM(s.activity_date)) AS date)
                    > CAST(TRY_CONVERT(datetime2(3), TRIM(s.updated_at)) AS date))));
        UPDATE s SET dq_rule = 'DQ6'
        FROM stg.MatterActivity AS s
        WHERE s.dq_rule IS NULL
          AND ((NOT EXISTS (SELECT 1 FROM src.Matter AS p WHERE p.matter_id = TRY_CONVERT(int, TRIM(s.matter_id)))
                AND NOT EXISTS (SELECT 1 FROM stg.Matter AS n
                                WHERE n.is_accepted = 1 AND TRY_CONVERT(int, TRIM(n.matter_id)) = TRY_CONVERT(int, TRIM(s.matter_id))))
               OR (NOT EXISTS (SELECT 1 FROM src.Attorney AS p WHERE p.attorney_id = TRY_CONVERT(int, TRIM(s.attorney_id)))
                AND NOT EXISTS (SELECT 1 FROM stg.Attorney AS n
                                WHERE n.is_accepted = 1 AND TRY_CONVERT(int, TRIM(n.attorney_id)) = TRY_CONVERT(int, TRIM(s.attorney_id)))));
        UPDATE s SET dq_rule = 'DQ4'
        FROM stg.MatterActivity AS s
        WHERE s.dq_rule IS NULL
          AND (DATALENGTH(CONCAT(s.activity_id, s.matter_id, s.attorney_id, s.activity_type, s.activity_date, s.activity_description, s.updated_at, s.is_deleted))
               <> DATALENGTH(CONCAT(TRIM(s.activity_id), TRIM(s.matter_id), TRIM(s.attorney_id), TRIM(s.activity_type), TRIM(s.activity_date), TRIM(s.activity_description), TRIM(s.updated_at), TRIM(s.is_deleted)))
               OR TRIM(s.activity_type) COLLATE Latin1_General_100_BIN2 NOT IN (N'Meeting', N'Filing', N'Research', N'Correspondence', N'Hearing', N'Review'));

        UPDATE stg.MatterActivity SET is_accepted = 1
        WHERE dq_rule IS NULL OR dq_rule IN ('DQ3', 'DQ4');

        INSERT INTO etl.dq_issue (run_id, entity, source_row, business_key, rule_id, action, row_data)
        SELECT @run_id, N'MatterActivity', s.source_row, TRIM(s.activity_id), s.dq_rule,
               CASE s.dq_rule WHEN 'DQ3' THEN 'flag' WHEN 'DQ4' THEN 'repair' ELSE 'reject' END,
               (SELECT s.* FOR JSON PATH, WITHOUT_ARRAY_WRAPPER)
        FROM stg.MatterActivity AS s
        WHERE s.dq_rule IS NOT NULL;

        UPDATE etl.run_log
        SET status = 'Succeeded',
            finished_at = SYSUTCDATETIME(),
            rows_read = (SELECT COUNT(*) FROM stg.Client) +
            (SELECT COUNT(*) FROM stg.Attorney) +
            (SELECT COUNT(*) FROM stg.Matter) +
            (SELECT COUNT(*) FROM stg.TimeEntry) +
            (SELECT COUNT(*) FROM stg.Invoice) +
            (SELECT COUNT(*) FROM stg.MatterActivity),
            rows_accepted = (SELECT COUNT(*) FROM stg.Client WHERE is_accepted = 1) +
            (SELECT COUNT(*) FROM stg.Attorney WHERE is_accepted = 1) +
            (SELECT COUNT(*) FROM stg.Matter WHERE is_accepted = 1) +
            (SELECT COUNT(*) FROM stg.TimeEntry WHERE is_accepted = 1) +
            (SELECT COUNT(*) FROM stg.Invoice WHERE is_accepted = 1) +
            (SELECT COUNT(*) FROM stg.MatterActivity WHERE is_accepted = 1),
            rows_rejected = (SELECT COUNT(*) FROM stg.Client WHERE is_accepted = 0) +
            (SELECT COUNT(*) FROM stg.Attorney WHERE is_accepted = 0) +
            (SELECT COUNT(*) FROM stg.Matter WHERE is_accepted = 0) +
            (SELECT COUNT(*) FROM stg.TimeEntry WHERE is_accepted = 0) +
            (SELECT COUNT(*) FROM stg.Invoice WHERE is_accepted = 0) +
            (SELECT COUNT(*) FROM stg.MatterActivity WHERE is_accepted = 0)
        WHERE run_id = @run_id;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
        UPDATE etl.run_log
        SET status = 'Failed', finished_at = SYSUTCDATETIME(), error_message = ERROR_MESSAGE()
        WHERE run_id = @run_id;
        THROW;
    END CATCH;
END;
GO
