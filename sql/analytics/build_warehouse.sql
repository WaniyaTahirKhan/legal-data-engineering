-- DuckDB star schema (initial full load). Input: views raw_<Entity> over the ETL
-- output, all text. SCD2 columns are present but each key has one version only.
CREATE TABLE DimPracticeArea AS
SELECT row_number() OVER (ORDER BY practice_area)::INT AS practice_area_key,
       practice_area, practice_group
FROM raw_PracticeArea;

CREATE TABLE DimDate AS
WITH days AS (
    SELECT unnest(generate_series(DATE '2000-01-01', DATE '2030-12-31', INTERVAL 1 DAY))::DATE AS d
)
SELECT strftime(d, '%Y%m%d')::INT AS date_key, d AS full_date,
       year(d) AS calendar_year, quarter(d) AS calendar_quarter,
       month(d) AS month_number, monthname(d) AS month_name,
       isodow(d) <= 5 AS is_weekday
FROM days;

CREATE TABLE DimClient AS
SELECT row_number() OVER (ORDER BY client_id::INT)::INT AS client_key,
       client_id::INT AS client_id, client_name, industry, location,
       client_since::DATE AS client_since, client_status,
       updated_at::TIMESTAMP AS valid_from, NULL::TIMESTAMP AS valid_to, TRUE AS is_current
FROM raw_Client;

CREATE TABLE DimAttorney AS
SELECT row_number() OVER (ORDER BY a.attorney_id::INT)::INT AS attorney_key,
       a.attorney_id::INT AS attorney_id, a.attorney_name, p.practice_area_key,
       a.office_location, a.hourly_rate::DECIMAL(9,2) AS hourly_rate,
       a.hire_date::DATE AS hire_date, a.employment_status,
       a.updated_at::TIMESTAMP AS valid_from, NULL::TIMESTAMP AS valid_to, TRUE AS is_current
FROM raw_Attorney a JOIN DimPracticeArea p USING (practice_area);

CREATE TABLE DimMatter AS
SELECT row_number() OVER (ORDER BY m.matter_id::INT)::INT AS matter_key,
       m.matter_id::INT AS matter_id, p.practice_area_key, c.client_key,
       a.attorney_key AS lead_attorney_key, m.matter_type, m.matter_status,
       m.open_date::DATE AS open_date, nullif(m.close_date, '')::DATE AS close_date
FROM raw_Matter m
JOIN DimPracticeArea p USING (practice_area)
JOIN DimClient c ON c.client_id = m.client_id::INT
JOIN DimAttorney a ON a.attorney_id = m.lead_attorney_id::INT;

CREATE TABLE FactTimeEntries AS
SELECT t.time_entry_id::INT AS time_entry_id,
       strftime(t.entry_date::TIMESTAMP, '%Y%m%d')::INT AS date_key,
       m.matter_key, m.client_key, a.attorney_key,
       t.hours_worked::DECIMAL(5,2) AS hours_worked,
       t.billing_rate::DECIMAL(9,2) AS billing_rate, t.billable_status,
       CASE WHEN t.billable_status = 'Billable'
            THEN round(t.hours_worked::DECIMAL(5,2) * t.billing_rate::DECIMAL(9,2), 2)
            ELSE 0 END::DECIMAL(12,2) AS billable_amount
FROM raw_TimeEntry t
JOIN DimMatter m ON m.matter_id = t.matter_id::INT
JOIN DimAttorney a ON a.attorney_id = t.attorney_id::INT;

CREATE TABLE FactBilling AS
SELECT i.invoice_id::INT AS invoice_id,
       strftime(i.invoice_date::TIMESTAMP, '%Y%m%d')::INT AS invoice_date_key,
       coalesce(strftime(nullif(i.payment_date, '')::TIMESTAMP, '%Y%m%d')::INT, -1) AS payment_date_key,
       m.matter_key, c.client_key,
       i.invoice_amount::DECIMAL(12,2) AS invoice_amount, i.payment_status,
       CASE WHEN i.payment_status = 'Paid' THEN 0
            ELSE i.invoice_amount::DECIMAL(12,2) END::DECIMAL(12,2) AS outstanding_amount
FROM raw_Invoice i
JOIN DimMatter m ON m.matter_id = i.matter_id::INT
JOIN DimClient c ON c.client_id = i.client_id::INT;

CREATE TABLE FactMatterActivity AS
SELECT v.activity_id::INT AS activity_id,
       strftime(v.activity_date::TIMESTAMP, '%Y%m%d')::INT AS date_key,
       m.matter_key, m.client_key, a.attorney_key, v.activity_type,
       v.activity_description, 1 AS activity_count
FROM raw_MatterActivity v
JOIN DimMatter m ON m.matter_id = v.matter_id::INT
JOIN DimAttorney a ON a.attorney_id = v.attorney_id::INT;
