-- Sind die Rechnungsbeträge durch die Positionen gedeckt?
-- Chinook speichert Stückpreise mit zwei Nachkommastellen. Vor dem
-- Multiplizieren in Cent umrechnen, damit SQLite exakt addiert.
WITH positionen AS (
    SELECT InvoiceId,
           COUNT(*) AS anzahl,
           SUM(CAST(ROUND(UnitPrice * 100) AS INTEGER) * Quantity) AS posten_cent
    FROM invoice_items
    GROUP BY InvoiceId
),
belege AS (
    SELECT InvoiceId, CAST(ROUND(Total * 100) AS INTEGER) AS soll_cent
    FROM invoices
),
abgleich AS (
    SELECT b.InvoiceId, b.soll_cent, p.posten_cent, COALESCE(p.anzahl, 0) AS anzahl
    FROM belege b LEFT JOIN positionen p ON p.InvoiceId = b.InvoiceId
    UNION ALL
    -- Auch Positionen ohne Rechnung würden bei einem einfachen JOIN fehlen.
    SELECT p.InvoiceId, NULL, p.posten_cent, p.anzahl
    FROM positionen p LEFT JOIN belege b ON b.InvoiceId = p.InvoiceId
    WHERE b.InvoiceId IS NULL
)
SELECT InvoiceId, anzahl, soll_cent, posten_cent, posten_cent - soll_cent AS differenz_cent,
       CASE
         WHEN soll_cent IS NULL THEN 'Rechnung fehlt'
         WHEN anzahl = 0 THEN 'Positionen fehlen'
         WHEN posten_cent <> soll_cent THEN 'Betrag abweichend'
         ELSE 'OK'
       END AS status
FROM abgleich
ORDER BY InvoiceId;
-- Im Beispieldatensatz stimmen alle 412 Rechnungen centgenau überein.
