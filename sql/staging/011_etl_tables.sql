CREATE TABLE etl.run_log (
    run_id int IDENTITY(1, 1) NOT NULL CONSTRAINT PK_run_log PRIMARY KEY,
    procedure_name nvarchar(128) NOT NULL,
    started_at datetime2(3) NOT NULL CONSTRAINT DF_run_log_started DEFAULT SYSUTCDATETIME(),
    finished_at datetime2(3) NULL,
    rows_read int NULL,
    rows_accepted int NULL,
    rows_rejected int NULL,
    status varchar(10) NOT NULL
        CONSTRAINT CK_run_log_status CHECK (status IN ('Running', 'Succeeded', 'Failed')),
    error_message nvarchar(4000) NULL
);
GO
CREATE TABLE etl.dq_issue (
    issue_id int IDENTITY(1, 1) NOT NULL CONSTRAINT PK_dq_issue PRIMARY KEY,
    run_id int NOT NULL CONSTRAINT FK_dq_issue_run REFERENCES etl.run_log (run_id),
    entity nvarchar(40) NOT NULL,
    source_row int NOT NULL,
    business_key nvarchar(500) NULL,
    rule_id varchar(4) NOT NULL,
    action varchar(6) NOT NULL
        CONSTRAINT CK_dq_issue_action CHECK (action IN ('reject', 'flag', 'repair')),
    row_data nvarchar(max) NOT NULL
);
GO
