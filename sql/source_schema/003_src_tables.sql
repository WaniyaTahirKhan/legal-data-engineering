-- Transactional source tables. Run once on an empty database.
CREATE TABLE src.PracticeArea (
    practice_area nvarchar(60) NOT NULL CONSTRAINT PK_PracticeArea PRIMARY KEY,
    practice_group nvarchar(40) NOT NULL,
    updated_at datetime2(3) NOT NULL CONSTRAINT DF_PracticeArea_updated_at DEFAULT SYSUTCDATETIME(),
    is_deleted bit NOT NULL CONSTRAINT DF_PracticeArea_is_deleted DEFAULT 0
);
GO
CREATE TABLE src.Client (
    client_id int NOT NULL CONSTRAINT PK_Client PRIMARY KEY,
    client_name nvarchar(200) NOT NULL,
    industry nvarchar(60) NOT NULL,
    location nvarchar(100) NOT NULL,
    client_since date NOT NULL,
    client_status varchar(10) NOT NULL
        CONSTRAINT CK_Client_status CHECK (client_status IN ('Active', 'Inactive')),
    updated_at datetime2(3) NOT NULL CONSTRAINT DF_Client_updated_at DEFAULT SYSUTCDATETIME(),
    is_deleted bit NOT NULL CONSTRAINT DF_Client_is_deleted DEFAULT 0
);
GO
CREATE TABLE src.Attorney (
    attorney_id int NOT NULL CONSTRAINT PK_Attorney PRIMARY KEY,
    attorney_name nvarchar(120) NOT NULL,
    practice_area nvarchar(60) NOT NULL
        CONSTRAINT FK_Attorney_PracticeArea REFERENCES src.PracticeArea (practice_area),
    office_location nvarchar(60) NOT NULL,
    hourly_rate decimal(9, 2) NOT NULL CONSTRAINT CK_Attorney_rate CHECK (hourly_rate > 0),
    hire_date date NOT NULL,
    employment_status varchar(10) NOT NULL
        CONSTRAINT CK_Attorney_status CHECK (employment_status IN ('Active', 'On Leave', 'Departed')),
    updated_at datetime2(3) NOT NULL CONSTRAINT DF_Attorney_updated_at DEFAULT SYSUTCDATETIME(),
    is_deleted bit NOT NULL CONSTRAINT DF_Attorney_is_deleted DEFAULT 0
);
GO
CREATE TABLE src.Matter (
    matter_id int NOT NULL CONSTRAINT PK_Matter PRIMARY KEY,
    client_id int NOT NULL
        CONSTRAINT FK_Matter_Client REFERENCES src.Client (client_id),
    lead_attorney_id int NOT NULL
        CONSTRAINT FK_Matter_Attorney REFERENCES src.Attorney (attorney_id),
    practice_area nvarchar(60) NOT NULL
        CONSTRAINT FK_Matter_PracticeArea REFERENCES src.PracticeArea (practice_area),
    matter_type nvarchar(60) NOT NULL,
    matter_status varchar(10) NOT NULL
        CONSTRAINT CK_Matter_status CHECK (matter_status IN ('Open', 'On Hold', 'Closed')),
    open_date date NOT NULL,
    close_date date NULL,
    -- Target for the invoice composite key below.
    CONSTRAINT UQ_Matter_client UNIQUE (matter_id, client_id),
    CONSTRAINT CK_Matter_close CHECK (
        (matter_status = 'Closed' AND close_date IS NOT NULL AND close_date >= open_date)
        OR (matter_status <> 'Closed' AND close_date IS NULL)),
    updated_at datetime2(3) NOT NULL CONSTRAINT DF_Matter_updated_at DEFAULT SYSUTCDATETIME(),
    is_deleted bit NOT NULL CONSTRAINT DF_Matter_is_deleted DEFAULT 0
);
GO
CREATE TABLE src.TimeEntry (
    time_entry_id int NOT NULL CONSTRAINT PK_TimeEntry PRIMARY KEY,
    matter_id int NOT NULL
        CONSTRAINT FK_TimeEntry_Matter REFERENCES src.Matter (matter_id),
    attorney_id int NOT NULL
        CONSTRAINT FK_TimeEntry_Attorney REFERENCES src.Attorney (attorney_id),
    entry_date date NOT NULL,
    hours_worked decimal(5, 2) NOT NULL
        CONSTRAINT CK_TimeEntry_hours CHECK (hours_worked > 0 AND hours_worked <= 24),
    billing_rate decimal(9, 2) NOT NULL CONSTRAINT CK_TimeEntry_rate CHECK (billing_rate > 0),
    billable_status varchar(12) NOT NULL
        CONSTRAINT CK_TimeEntry_status CHECK (billable_status IN ('Billable', 'Non-billable')),
    updated_at datetime2(3) NOT NULL CONSTRAINT DF_TimeEntry_updated_at DEFAULT SYSUTCDATETIME(),
    is_deleted bit NOT NULL CONSTRAINT DF_TimeEntry_is_deleted DEFAULT 0
);
GO
CREATE TABLE src.Invoice (
    invoice_id int NOT NULL CONSTRAINT PK_Invoice PRIMARY KEY,
    matter_id int NOT NULL
        CONSTRAINT FK_Invoice_Matter REFERENCES src.Matter (matter_id),
    client_id int NOT NULL
        CONSTRAINT FK_Invoice_Client REFERENCES src.Client (client_id),
    invoice_date date NOT NULL,
    invoice_amount decimal(12, 2) NOT NULL
        CONSTRAINT CK_Invoice_amount CHECK (invoice_amount > 0),
    payment_status varchar(10) NOT NULL
        CONSTRAINT CK_Invoice_status CHECK (payment_status IN ('Paid', 'Pending', 'Overdue')),
    payment_date date NULL,
    -- The invoice's client must be the matter's client (DQ7).
    CONSTRAINT FK_Invoice_MatterClient FOREIGN KEY (matter_id, client_id)
        REFERENCES src.Matter (matter_id, client_id),
    CONSTRAINT CK_Invoice_payment CHECK (
        (payment_status = 'Paid' AND payment_date IS NOT NULL AND payment_date >= invoice_date)
        OR (payment_status <> 'Paid' AND payment_date IS NULL)),
    updated_at datetime2(3) NOT NULL CONSTRAINT DF_Invoice_updated_at DEFAULT SYSUTCDATETIME(),
    is_deleted bit NOT NULL CONSTRAINT DF_Invoice_is_deleted DEFAULT 0
);
GO
CREATE TABLE src.MatterActivity (
    activity_id int NOT NULL CONSTRAINT PK_MatterActivity PRIMARY KEY,
    matter_id int NOT NULL
        CONSTRAINT FK_MatterActivity_Matter REFERENCES src.Matter (matter_id),
    attorney_id int NOT NULL
        CONSTRAINT FK_MatterActivity_Attorney REFERENCES src.Attorney (attorney_id),
    activity_type nvarchar(40) NOT NULL
        CONSTRAINT CK_MatterActivity_type CHECK (activity_type IN
            (N'Meeting', N'Filing', N'Research', N'Correspondence', N'Hearing', N'Review')),
    activity_date datetime2(0) NOT NULL,
    activity_description nvarchar(500) NOT NULL,
    updated_at datetime2(3) NOT NULL CONSTRAINT DF_MatterActivity_updated_at DEFAULT SYSUTCDATETIME(),
    is_deleted bit NOT NULL CONSTRAINT DF_MatterActivity_is_deleted DEFAULT 0
);
GO
CREATE INDEX IX_PracticeArea_updated_at ON src.PracticeArea (updated_at);
CREATE INDEX IX_Client_updated_at ON src.Client (updated_at);
CREATE INDEX IX_Attorney_updated_at ON src.Attorney (updated_at);
CREATE INDEX IX_Matter_updated_at ON src.Matter (updated_at);
CREATE INDEX IX_TimeEntry_updated_at ON src.TimeEntry (updated_at);
CREATE INDEX IX_Invoice_updated_at ON src.Invoice (updated_at);
CREATE INDEX IX_MatterActivity_updated_at ON src.MatterActivity (updated_at);
CREATE INDEX IX_Matter_client_id ON src.Matter (client_id);
CREATE INDEX IX_Matter_lead_attorney_id ON src.Matter (lead_attorney_id);
CREATE INDEX IX_TimeEntry_matter_id ON src.TimeEntry (matter_id);
CREATE INDEX IX_TimeEntry_attorney_id ON src.TimeEntry (attorney_id);
CREATE INDEX IX_Invoice_matter_id ON src.Invoice (matter_id);
CREATE INDEX IX_Invoice_client_id ON src.Invoice (client_id);
CREATE INDEX IX_MatterActivity_matter_id ON src.MatterActivity (matter_id);
CREATE INDEX IX_MatterActivity_attorney_id ON src.MatterActivity (attorney_id);
GO
