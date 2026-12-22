-- DQ9 and DQ10. Returns one row per failing fact row; no rows means pass.
-- Tested on SQLite only; not yet run on SQL Server.
SELECT 'FactTimeEntries' AS fact_table, f.time_entry_id AS row_id,
       CASE WHEN fc.client_id <> mc.client_id THEN 'DQ9' ELSE 'DQ10' END AS rule_id
FROM dw.FactTimeEntries AS f
JOIN dw.DimClient AS fc ON fc.client_key = f.client_key
JOIN dw.DimMatter AS m ON m.matter_key = f.matter_key
JOIN dw.DimClient AS mc ON mc.client_key = m.client_key
JOIN dw.DimDate AS d ON d.date_key = f.date_key
WHERE fc.client_id <> mc.client_id
   OR d.full_date < fc.valid_from
   OR d.full_date >= fc.valid_to
UNION ALL
SELECT 'FactBilling' AS fact_table, f.invoice_id AS row_id,
       CASE WHEN fc.client_id <> mc.client_id THEN 'DQ9' ELSE 'DQ10' END AS rule_id
FROM dw.FactBilling AS f
JOIN dw.DimClient AS fc ON fc.client_key = f.client_key
JOIN dw.DimMatter AS m ON m.matter_key = f.matter_key
JOIN dw.DimClient AS mc ON mc.client_key = m.client_key
JOIN dw.DimDate AS d ON d.date_key = f.invoice_date_key
WHERE fc.client_id <> mc.client_id
   OR d.full_date < fc.valid_from
   OR d.full_date >= fc.valid_to
UNION ALL
SELECT 'FactMatterActivity' AS fact_table, f.activity_id AS row_id,
       CASE WHEN fc.client_id <> mc.client_id THEN 'DQ9' ELSE 'DQ10' END AS rule_id
FROM dw.FactMatterActivity AS f
JOIN dw.DimClient AS fc ON fc.client_key = f.client_key
JOIN dw.DimMatter AS m ON m.matter_key = f.matter_key
JOIN dw.DimClient AS mc ON mc.client_key = m.client_key
JOIN dw.DimDate AS d ON d.date_key = f.date_key
WHERE fc.client_id <> mc.client_id
   OR d.full_date < fc.valid_from
   OR d.full_date >= fc.valid_to
;
