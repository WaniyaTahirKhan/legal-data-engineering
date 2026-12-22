-- Warehouse tables. Created now so keys can be checked; loads come in a later phase.
CREATE TABLE dw.DimDate (
    date_key int NOT NULL CONSTRAINT PK_DimDate PRIMARY KEY,
    full_date date NOT NULL,
    calendar_year smallint NOT NULL,
    calendar_quarter tinyint NOT NULL,
    month_number tinyint NOT NULL,
    month_name varchar(10) NOT NULL,
    is_weekday bit NOT NULL
);
GO
CREATE TABLE dw.DimPracticeArea (
    practice_area_key int IDENTITY(1, 1) NOT NULL CONSTRAINT PK_DimPracticeArea PRIMARY KEY,
    practice_area nvarchar(60) NOT NULL,
    practice_group nvarchar(40) NOT NULL
);
GO
CREATE TABLE dw.DimClient (
    client_key int IDENTITY(1, 1) NOT NULL CONSTRAINT PK_DimClient PRIMARY KEY,
    client_id int NOT NULL,
    client_name nvarchar(200) NOT NULL,
    industry nvarchar(60) NOT NULL,
    location nvarchar(100) NOT NULL,
    client_since date NOT NULL,
    client_status varchar(10) NOT NULL,
    valid_from date NOT NULL,
    valid_to date NOT NULL,
    is_current bit NOT NULL
);
GO
CREATE TABLE dw.DimAttorney (
    attorney_key int IDENTITY(1, 1) NOT NULL CONSTRAINT PK_DimAttorney PRIMARY KEY,
    attorney_id int NOT NULL,
    attorney_name nvarchar(120) NOT NULL,
    practice_area_key int NOT NULL
        CONSTRAINT FK_DimAttorney_practice_area_key REFERENCES dw.DimPracticeArea (practice_area_key),
    office_location nvarchar(60) NOT NULL,
    hourly_rate decimal(9, 2) NOT NULL,
    hire_date date NOT NULL,
    employment_status varchar(10) NOT NULL,
    valid_from date NOT NULL,
    valid_to date NOT NULL,
    is_current bit NOT NULL
);
GO
CREATE TABLE dw.DimMatter (
    matter_key int IDENTITY(1, 1) NOT NULL CONSTRAINT PK_DimMatter PRIMARY KEY,
    matter_id int NOT NULL,
    practice_area_key int NOT NULL
        CONSTRAINT FK_DimMatter_practice_area_key REFERENCES dw.DimPracticeArea (practice_area_key),
    client_key int NOT NULL
        CONSTRAINT FK_DimMatter_client_key REFERENCES dw.DimClient (client_key),
    lead_attorney_key int NOT NULL
        CONSTRAINT FK_DimMatter_lead_attorney_key REFERENCES dw.DimAttorney (attorney_key),
    matter_type nvarchar(60) NOT NULL,
    matter_status varchar(10) NOT NULL,
    open_date date NOT NULL,
    close_date date NULL
);
GO
CREATE TABLE dw.FactTimeEntries (
    time_entry_id int NOT NULL CONSTRAINT PK_FactTimeEntries PRIMARY KEY,
    date_key int NOT NULL
        CONSTRAINT FK_FactTimeEntries_date_key REFERENCES dw.DimDate (date_key),
    matter_key int NOT NULL
        CONSTRAINT FK_FactTimeEntries_matter_key REFERENCES dw.DimMatter (matter_key),
    client_key int NOT NULL
        CONSTRAINT FK_FactTimeEntries_client_key REFERENCES dw.DimClient (client_key),
    attorney_key int NOT NULL
        CONSTRAINT FK_FactTimeEntries_attorney_key REFERENCES dw.DimAttorney (attorney_key),
    hours_worked decimal(5, 2) NOT NULL,
    billing_rate decimal(9, 2) NOT NULL,
    billable_status varchar(12) NOT NULL,
    billable_amount decimal(12, 2) NOT NULL
);
GO
CREATE TABLE dw.FactBilling (
    invoice_id int NOT NULL CONSTRAINT PK_FactBilling PRIMARY KEY,
    invoice_date_key int NOT NULL
        CONSTRAINT FK_FactBilling_invoice_date_key REFERENCES dw.DimDate (date_key),
    payment_date_key int NOT NULL
        CONSTRAINT FK_FactBilling_payment_date_key REFERENCES dw.DimDate (date_key),
    matter_key int NOT NULL
        CONSTRAINT FK_FactBilling_matter_key REFERENCES dw.DimMatter (matter_key),
    client_key int NOT NULL
        CONSTRAINT FK_FactBilling_client_key REFERENCES dw.DimClient (client_key),
    invoice_amount decimal(12, 2) NOT NULL,
    payment_status varchar(10) NOT NULL,
    outstanding_amount decimal(12, 2) NOT NULL,
    CONSTRAINT CK_FactBilling_outstanding CHECK (
        outstanding_amount = CASE WHEN payment_status = 'Paid' THEN 0 ELSE invoice_amount END)
);
GO
CREATE TABLE dw.FactMatterActivity (
    activity_id int NOT NULL CONSTRAINT PK_FactMatterActivity PRIMARY KEY,
    date_key int NOT NULL
        CONSTRAINT FK_FactMatterActivity_date_key REFERENCES dw.DimDate (date_key),
    matter_key int NOT NULL
        CONSTRAINT FK_FactMatterActivity_matter_key REFERENCES dw.DimMatter (matter_key),
    client_key int NOT NULL
        CONSTRAINT FK_FactMatterActivity_client_key REFERENCES dw.DimClient (client_key),
    attorney_key int NOT NULL
        CONSTRAINT FK_FactMatterActivity_attorney_key REFERENCES dw.DimAttorney (attorney_key),
    activity_type nvarchar(40) NOT NULL,
    activity_description nvarchar(500) NOT NULL,
    activity_count tinyint NOT NULL
);
GO
CREATE UNIQUE INDEX UX_DimClient_current ON dw.DimClient (client_id) WHERE is_current = 1;
CREATE UNIQUE INDEX UX_DimAttorney_current ON dw.DimAttorney (attorney_id) WHERE is_current = 1;
CREATE UNIQUE INDEX UX_DimMatter_matter ON dw.DimMatter (matter_id);
GO
