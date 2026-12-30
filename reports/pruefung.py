"""Rechnungsabgleich und optionale Auswahl vordefinierter Berichte per Ollama."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BERICHTE = {
    "abgleich": "10_rechnungsabgleich.sql",
    "laender": "06_umsatz_je_land.sql",
    "bestellwert": "09_durchschnittlicher_bestellwert.sql",
}


def waehle(frage, modell):
    """An das lokale Modell gehen nur die Frage und die erlaubten Kategorien."""
    optionen = [*BERICHTE, "unklar"]
    daten = {
        "model": modell, "stream": False, "options": {"temperature": 0},
        "format": {"type": "object", "properties": {
            "bericht": {"type": "string", "enum": optionen}}, "required": ["bericht"]},
        "messages": [
            {"role": "system", "content": (
                "Ordne die Frage einem Bericht zu. abgleich = Rechnungsdifferenzen, "
                "laender = zehn umsatzstärkste Länder, bestellwert = durchschnittlicher "
                "Bestellwert. Für alles andere oder mehrere Themen wähle unklar.")},
            {"role": "user", "content": frage},
        ],
    }
    anfrage = urllib.request.Request(
        "http://127.0.0.1:11434/api/chat", data=json.dumps(daten).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(anfrage, timeout=60) as antwort:
        inhalt = json.loads(antwort.read())["message"]["content"]
    name = json.loads(inhalt)["bericht"]
    if not isinstance(name, str) or name not in BERICHTE:
        raise ValueError("Keine eindeutige Auswahl. Bitte --bericht verwenden.")
    return name


def auswerten(db, name):
    sql = (ROOT / "sql" / BERICHTE[name]).read_text(encoding="utf-8")
    cursor = db.execute(sql)
    spalten = [feld[0] for feld in cursor.description]
    zeilen = [dict(zip(spalten, z)) for z in cursor]
    if not zeilen:
        raise ValueError("Keine Daten für die Prüfung vorhanden.")
    if name != "abgleich":
        return {"bericht": name, "waehrung": "USD", "ergebnis": zeilen}
    return {
        "bericht": name,
        "rechnungen": sum(z["soll_cent"] is not None for z in zeilen),
        "positionen": sum(z["anzahl"] for z in zeilen),
        "rechnungssumme_cent": sum(z["soll_cent"] or 0 for z in zeilen),
        "positionssumme_cent": sum(z["posten_cent"] or 0 for z in zeilen),
        "auffaelligkeiten": [z for z in zeilen if z["status"] != "OK"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    gruppe = parser.add_mutually_exclusive_group()
    gruppe.add_argument("--bericht", choices=BERICHTE, default="abgleich")
    gruppe.add_argument("--frage", help="Frage für ein lokal installiertes Ollama-Modell")
    parser.add_argument("--modell", help="Name des lokalen Modells")
    args = parser.parse_args()
    if args.frage is not None and not (args.frage.strip() and args.modell):
        parser.error("--frage benötigt eine Frage und --modell")
    try:
        name = waehle(args.frage, args.modell) if args.frage else args.bericht
        uri = (ROOT / "data/chinook.db").as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            ergebnis = auswerten(db, name)
    except (OSError, sqlite3.Error, KeyError, ValueError, TypeError) as fehler:
        parser.exit(2, f"Auswertung abgebrochen. {fehler}\n")
    print(json.dumps(ergebnis, indent=2, ensure_ascii=False))
    return int(bool(ergebnis.get("auffaelligkeiten")))


if __name__ == "__main__":
    raise SystemExit(main())
