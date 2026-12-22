"""Dashboard SQL. $area is a practice area name, or NULL for all of them."""
AREA = """matter_key IN (SELECT m.matter_key FROM DimMatter m
          JOIN DimPracticeArea p USING (practice_area_key)
          WHERE $area IS NULL OR p.practice_area = $area)"""

QUERIES = {
    "kpis": f"""
        SELECT (SELECT sum(invoice_amount) FROM FactBilling WHERE {AREA}) AS invoiced,
               (SELECT sum(outstanding_amount) FROM FactBilling WHERE {AREA}) AS outstanding,
               (SELECT count(*) FROM DimMatter WHERE matter_status = 'Open' AND {AREA}) AS open_matters,
               (SELECT sum(hours_worked) FROM FactTimeEntries
                WHERE billable_status = 'Billable' AND {AREA}) AS billable_hours""",
    "billing_by_month": f"""
        SELECT date_trunc('month', d.full_date)::DATE AS month,
               sum(f.invoice_amount - f.outstanding_amount)::DOUBLE AS "Paid",
               sum(f.outstanding_amount)::DOUBLE AS "Outstanding"
        FROM FactBilling f JOIN DimDate d ON d.date_key = f.invoice_date_key
        WHERE {AREA} GROUP BY 1 ORDER BY 1""",
    "matters_by_status": f"""
        SELECT matter_status AS "Status", count(*) AS "Matters"
        FROM DimMatter WHERE {AREA} GROUP BY 1 ORDER BY 2 DESC""",
    "matters_by_area": f"""
        SELECT p.practice_area AS "Practice area", count(*) AS "Matters"
        FROM DimMatter JOIN DimPracticeArea p USING (practice_area_key)
        WHERE {AREA} GROUP BY 1 ORDER BY 2 DESC""",
    "top_clients": f"""
        SELECT c.client_name AS "Client", c.industry AS "Industry",
               sum(f.invoice_amount)::DOUBLE AS "Invoiced",
               sum(f.outstanding_amount)::DOUBLE AS "Outstanding"
        FROM FactBilling f JOIN DimClient c USING (client_key)
        WHERE {AREA} GROUP BY c.client_key, 1, 2 ORDER BY 3 DESC LIMIT 10""",
    "activity_by_type": f"""
        SELECT activity_type AS "Activity", sum(activity_count) AS "Count"
        FROM FactMatterActivity WHERE {AREA} GROUP BY 1 ORDER BY 2 DESC""",
    "top_attorneys": f"""
        SELECT a.attorney_name AS "Attorney",
               sum(f.hours_worked)::DOUBLE AS "Billable hours",
               sum(f.billable_amount)::DOUBLE AS "Billable value"
        FROM FactTimeEntries f JOIN DimAttorney a USING (attorney_key)
        WHERE f.billable_status = 'Billable' AND {AREA}
        GROUP BY a.attorney_key, 1 ORDER BY 2 DESC LIMIT 10""",
}
