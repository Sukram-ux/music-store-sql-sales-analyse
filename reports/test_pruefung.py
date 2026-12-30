"""Die Testdaten sind erfunden und bleiben im Arbeitsspeicher."""
import json
import sqlite3
import unittest
from unittest.mock import patch

from pruefung import auswerten, waehle


class Pruefung(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE invoices (InvoiceId INTEGER PRIMARY KEY, Total NUMERIC);
            CREATE TABLE invoice_items (InvoiceId INTEGER, UnitPrice NUMERIC, Quantity INTEGER);
        """)

    def test_leere_daten_sind_keine_freigabe(self):
        with self.assertRaises(ValueError):
            auswerten(self.db, "abgleich")

    def test_rundung_mengen_und_fehler(self):
        self.db.executescript("""
            INSERT INTO invoices VALUES (1, 0.30), (2, 1.99), (3, 0), (4, 1.98);
            INSERT INTO invoice_items VALUES
                (1, 0.10, 1), (1, 0.10, 2), (2, 0.99, 2), (4, 1.99, 1), (5, 1.00, 1);
        """)
        bericht = auswerten(self.db, "abgleich")
        self.assertEqual((bericht["rechnungen"], bericht["positionen"]), (4, 5))
        self.assertEqual([(z["InvoiceId"], z["differenz_cent"], z["status"])
                          for z in bericht["auffaelligkeiten"]],
                         [(2, -1, "Betrag abweichend"), (3, None, "Positionen fehlen"),
                          (4, 1, "Betrag abweichend"), (5, None, "Rechnung fehlt")])

    @patch("pruefung.urllib.request.urlopen")
    def test_nur_feste_berichte(self, aufruf):
        for name in ("bestellwert", "laender", "abgleich", "unklar", "fremd.sql"):
            text = json.dumps({"bericht": name})
            aufruf.return_value.__enter__.return_value.read.return_value = json.dumps(
                {"message": {"content": text}})
            if name in ("unklar", "fremd.sql"):
                with self.assertRaises(ValueError):
                    waehle("Test", "lokal")
            else:
                self.assertEqual(waehle("Test", "lokal"), name)
