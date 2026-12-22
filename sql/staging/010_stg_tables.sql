-- Inbound rows exactly as received: all text, no keys on business columns.
CREATE TABLE stg.Client (
    source_row int NOT NULL CONSTRAINT PK_stg_Client PRIMARY KEY,
    client_id nvarchar(500) NULL,
    client_name nvarchar(500) NULL,
    industry nvarchar(500) NULL,
    location nvarchar(500) NULL,
    client_since nvarchar(500) NULL,
    client_status nvarchar(500) NULL,
    updated_at nvarchar(500) NULL,
    is_deleted nvarchar(500) NULL,
    dq_rule varchar(4) NULL,
    is_accepted bit NOT NULL CONSTRAINT DF_stg_Client_accepted DEFAULT 0
);
GO
CREATE TABLE stg.Attorney (
    source_row int NOT NULL CONSTRAINT PK_stg_Attorney PRIMARY KEY,
    attorney_id nvarchar(500) NULL,
    attorney_name nvarchar(500) NULL,
    practice_area nvarchar(500) NULL,
    office_location nvarchar(500) NULL,
    hourly_rate nvarchar(500) NULL,
    hire_date nvarchar(500) NULL,
    employment_status nvarchar(500) NULL,
    updated_at nvarchar(500) NULL,
    is_deleted nvarchar(500) NULL,
    dq_rule varchar(4) NULL,
    is_accepted bit NOT NULL CONSTRAINT DF_stg_Attorney_accepted DEFAULT 0
);
GO
CREATE TABLE stg.Matter (
    source_row int NOT NULL CONSTRAINT PK_stg_Matter PRIMARY KEY,
    matter_id nvarchar(500) NULL,
    client_id nvarchar(500) NULL,
    lead_attorney_id nvarchar(500) NULL,
    practice_area nvarchar(500) NULL,
    matter_type nvarchar(500) NULL,
    matter_status nvarchar(500) NULL,
    open_date nvarchar(500) NULL,
    close_date nvarchar(500) NULL,
    updated_at nvarchar(500) NULL,
    is_deleted nvarchar(500) NULL,
    dq_rule varchar(4) NULL,
    is_accepted bit NOT NULL CONSTRAINT DF_stg_Matter_accepted DEFAULT 0
);
GO
CREATE TABLE stg.TimeEntry (
    source_row int NOT NULL CONSTRAINT PK_stg_TimeEntry PRIMARY KEY,
    time_entry_id nvarchar(500) NULL,
    matter_id nvarchar(500) NULL,
    attorney_id nvarchar(500) NULL,
    entry_date nvarchar(500) NULL,
    hours_worked nvarchar(500) NULL,
    billing_rate nvarchar(500) NULL,
    billable_status nvarchar(500) NULL,
    updated_at nvarchar(500) NULL,
    is_deleted nvarchar(500) NULL,
    dq_rule varchar(4) NULL,
    is_accepted bit NOT NULL CONSTRAINT DF_stg_TimeEntry_accepted DEFAULT 0
);
GO
CREATE TABLE stg.Invoice (
    source_row int NOT NULL CONSTRAINT PK_stg_Invoice PRIMARY KEY,
    invoice_id nvarchar(500) NULL,
    matter_id nvarchar(500) NULL,
    client_id nvarchar(500) NULL,
    invoice_date nvarchar(500) NULL,
    invoice_amount nvarchar(500) NULL,
    payment_status nvarchar(500) NULL,
    payment_date nvarchar(500) NULL,
    updated_at nvarchar(500) NULL,
    is_deleted nvarchar(500) NULL,
    dq_rule varchar(4) NULL,
    is_accepted bit NOT NULL CONSTRAINT DF_stg_Invoice_accepted DEFAULT 0
);
GO
CREATE TABLE stg.MatterActivity (
    source_row int NOT NULL CONSTRAINT PK_stg_MatterActivity PRIMARY KEY,
    activity_id nvarchar(500) NULL,
    matter_id nvarchar(500) NULL,
    attorney_id nvarchar(500) NULL,
    activity_type nvarchar(500) NULL,
    activity_date nvarchar(500) NULL,
    activity_description nvarchar(500) NULL,
    updated_at nvarchar(500) NULL,
    is_deleted nvarchar(500) NULL,
    dq_rule varchar(4) NULL,
    is_accepted bit NOT NULL CONSTRAINT DF_stg_MatterActivity_accepted DEFAULT 0
);
GO
