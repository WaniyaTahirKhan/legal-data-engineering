-- DQ11. Returns failing invoices; no rows means pass.
-- Tested on SQLite only; not yet run on SQL Server.
SELECT invoice_id
FROM dw.FactBilling
WHERE outstanding_amount <> CASE WHEN payment_status = 'Paid' THEN 0 ELSE invoice_amount END
   OR (payment_status = 'Paid' AND payment_date_key = -1)
   OR (payment_status <> 'Paid' AND payment_date_key <> -1);
