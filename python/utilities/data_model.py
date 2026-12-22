"""Single definition of the source and warehouse models.

build_model_docs.py generates the ERDs, data dictionary and mappings from this,
so those documents cannot drift apart.

Column = (name, sql_type, key, source, rule)
  key:    "PK", "FK:Table.column" or ""
  source: "Table.column" in SOURCE for warehouse columns, "" if derived/generated
"""

TRACKING = [
    ("updated_at", "datetime2(3)", "", "", "Set on every insert or change; watermark"),
    ("is_deleted", "bit", "", "", "Soft delete flag, default 0"),
]

SOURCE = {
    "PracticeArea": [
        ("practice_area", "nvarchar(60)", "PK", "", "Practice area name"),
        ("practice_group", "nvarchar(40)", "", "", "Roll-up, e.g. Corporate or Disputes"),
    ],
    "Client": [
        ("client_id", "int", "PK", "", "Business key"),
        ("client_name", "nvarchar(200)", "", "", "Fictional"),
        ("industry", "nvarchar(60)", "", "", ""),
        ("location", "nvarchar(100)", "", "", "City and state"),
        ("client_since", "date", "", "", "Not in the future"),
        ("client_status", "varchar(10)", "", "", "Active, Inactive"),
    ],
    "Attorney": [
        ("attorney_id", "int", "PK", "", "Business key"),
        ("attorney_name", "nvarchar(120)", "", "", "Fictional"),
        ("practice_area", "nvarchar(60)", "FK:PracticeArea.practice_area", "", ""),
        ("office_location", "nvarchar(60)", "", "", ""),
        ("hourly_rate", "decimal(9,2)", "", "", "Greater than 0"),
        ("hire_date", "date", "", "", ""),
        ("employment_status", "varchar(10)", "", "", "Active, On Leave, Departed"),
    ],
    "Matter": [
        ("matter_id", "int", "PK", "", "Business key"),
        ("client_id", "int", "FK:Client.client_id", "", ""),
        ("lead_attorney_id", "int", "FK:Attorney.attorney_id", "", ""),
        ("practice_area", "nvarchar(60)", "FK:PracticeArea.practice_area", "", ""),
        ("matter_type", "nvarchar(60)", "", "", ""),
        ("matter_status", "varchar(10)", "", "", "Open, On Hold, Closed"),
        ("open_date", "date", "", "", ""),
        ("close_date", "date", "", "", "Null unless Closed; on or after open_date"),
    ],
    "TimeEntry": [
        ("time_entry_id", "int", "PK", "", "Business key"),
        ("matter_id", "int", "FK:Matter.matter_id", "", ""),
        ("attorney_id", "int", "FK:Attorney.attorney_id", "", ""),
        ("entry_date", "date", "", "", "Within the matter's open period"),
        ("hours_worked", "decimal(5,2)", "", "", "Over 0, at most 24"),
        ("billing_rate", "decimal(9,2)", "", "", "Rate at the time of work"),
        ("billable_status", "varchar(12)", "", "", "Billable, Non-billable"),
    ],
    "Invoice": [
        ("invoice_id", "int", "PK", "", "Business key"),
        ("matter_id", "int", "FK:Matter.matter_id", "", ""),
        ("client_id", "int", "FK:Client.client_id", "", "Must equal the matter's client"),
        ("invoice_date", "date", "", "", ""),
        ("invoice_amount", "decimal(12,2)", "", "", "Greater than 0"),
        ("payment_status", "varchar(10)", "", "", "Paid, Pending, Overdue"),
        ("payment_date", "date", "", "", "Present only when Paid; on or after invoice_date"),
    ],
    "MatterActivity": [
        ("activity_id", "int", "PK", "", "Business key"),
        ("matter_id", "int", "FK:Matter.matter_id", "", ""),
        ("attorney_id", "int", "FK:Attorney.attorney_id", "", ""),
        ("activity_type", "nvarchar(40)", "", "", ""),
        ("activity_date", "datetime2(0)", "", "", ""),
        ("activity_description", "nvarchar(500)", "", "", "Synthetic text"),
    ],
}
for _columns in SOURCE.values():
    _columns.extend(TRACKING)


def _key(name, rule="Surrogate key"):
    return (name, "int", "PK", "", rule)


def _fk(name, target, source="", rule="Lookup on business key"):
    return (name, "int", f"FK:{target}", source, rule)


def _copy(table, column, rule="Copied", name=None):
    sql_type = next(c[1] for c in SOURCE[table] if c[0] == column)
    return (name or column, sql_type, "", f"{table}.{column}", rule)


SCD2 = [
    ("valid_from", "date", "", "", "1900-01-01 for the first version, then date of the source updated_at"),
    ("valid_to", "date", "", "", "Exclusive; 9999-12-31 while current"),
    ("is_current", "bit", "", "", "1 for the latest version"),
]

WAREHOUSE = {
    "DimDate": [
        _key("date_key", "yyyymmdd; -1 means no date"),
        ("full_date", "date", "", "", "Generated calendar"),
        ("calendar_year", "smallint", "", "", "Derived"),
        ("calendar_quarter", "tinyint", "", "", "Derived"),
        ("month_number", "tinyint", "", "", "Derived"),
        ("month_name", "varchar(10)", "", "", "Derived"),
        ("is_weekday", "bit", "", "", "Derived"),
    ],
    "DimPracticeArea": [
        _key("practice_area_key"),
        _copy("PracticeArea", "practice_area", "Trimmed, standard casing"),
        _copy("PracticeArea", "practice_group"),
    ],
    "DimClient": [
        _key("client_key"),
        _copy("Client", "client_id", "Business key"),
        _copy("Client", "client_name", "Type 1: overwrite"),
        _copy("Client", "industry", "Type 2"),
        _copy("Client", "location", "Type 2"),
        _copy("Client", "client_since", "Type 1"),
        _copy("Client", "client_status", "Type 2"),
        *SCD2,
    ],
    "DimAttorney": [
        _key("attorney_key"),
        _copy("Attorney", "attorney_id", "Business key"),
        _copy("Attorney", "attorney_name", "Type 1: overwrite"),
        _fk("practice_area_key", "DimPracticeArea.practice_area_key",
            "Attorney.practice_area", "Lookup on name; Type 2"),
        _copy("Attorney", "office_location", "Type 2"),
        _copy("Attorney", "hourly_rate", "Type 2"),
        _copy("Attorney", "hire_date", "Type 1"),
        _copy("Attorney", "employment_status", "Type 2"),
        *SCD2,
    ],
    "DimMatter": [
        _key("matter_key"),
        _copy("Matter", "matter_id", "Business key"),
        _fk("practice_area_key", "DimPracticeArea.practice_area_key",
            "Matter.practice_area", "Lookup on name (snowflake)"),
        _fk("client_key", "DimClient.client_key", "Matter.client_id",
            "Current client version; Type 1"),
        _fk("lead_attorney_key", "DimAttorney.attorney_key",
            "Matter.lead_attorney_id", "Current attorney version; Type 1"),
        _copy("Matter", "matter_type"),
        _copy("Matter", "matter_status", "Type 1"),
        _copy("Matter", "open_date"),
        _copy("Matter", "close_date"),
    ],
    "FactTimeEntries": [
        _copy("TimeEntry", "time_entry_id", "Degenerate key, unique"),
        _fk("date_key", "DimDate.date_key", "TimeEntry.entry_date", "yyyymmdd"),
        _fk("matter_key", "DimMatter.matter_key", "TimeEntry.matter_id"),
        _fk("client_key", "DimClient.client_key", "Matter.client_id",
            "Client version valid on entry_date"),
        _fk("attorney_key", "DimAttorney.attorney_key", "TimeEntry.attorney_id",
            "Attorney version valid on entry_date"),
        _copy("TimeEntry", "hours_worked"),
        _copy("TimeEntry", "billing_rate", "Not additive"),
        _copy("TimeEntry", "billable_status"),
        ("billable_amount", "decimal(12,2)", "", "",
         "hours_worked x billing_rate if Billable, else 0"),
    ],
    "FactBilling": [
        _copy("Invoice", "invoice_id", "Degenerate key, unique"),
        _fk("invoice_date_key", "DimDate.date_key", "Invoice.invoice_date", "yyyymmdd"),
        _fk("payment_date_key", "DimDate.date_key", "Invoice.payment_date",
            "yyyymmdd; -1 while unpaid"),
        _fk("matter_key", "DimMatter.matter_key", "Invoice.matter_id"),
        _fk("client_key", "DimClient.client_key", "Invoice.client_id",
            "Client version valid on invoice_date"),
        _copy("Invoice", "invoice_amount"),
        _copy("Invoice", "payment_status"),
        ("outstanding_amount", "decimal(12,2)", "", "",
         "0 if Paid, else invoice_amount"),
    ],
    "FactMatterActivity": [
        _copy("MatterActivity", "activity_id", "Degenerate key, unique"),
        _fk("date_key", "DimDate.date_key", "MatterActivity.activity_date", "yyyymmdd"),
        _fk("matter_key", "DimMatter.matter_key", "MatterActivity.matter_id"),
        _fk("client_key", "DimClient.client_key", "Matter.client_id",
            "Client version valid on activity_date"),
        _fk("attorney_key", "DimAttorney.attorney_key", "MatterActivity.attorney_id",
            "Attorney version valid on activity_date"),
        _copy("MatterActivity", "activity_type"),
        _copy("MatterActivity", "activity_description"),
        ("activity_count", "tinyint", "", "", "Always 1"),
    ],
}

# Slowly changing dimension type per dimension. Type 2 dimensions may still
# overwrite individual columns (see the column rules).
SCD_STRATEGY = {
    "DimDate": 0,
    "DimPracticeArea": 1,
    "DimClient": 2,
    "DimAttorney": 2,
    "DimMatter": 1,
}

# Foreign keys that are inactive in the Power BI model. All others are active.
INACTIVE_RELATIONSHIPS = {
    ("FactBilling", "payment_date_key"),
    ("DimMatter", "client_key"),
    ("DimMatter", "lead_attorney_key"),
    ("DimAttorney", "practice_area_key"),
}
