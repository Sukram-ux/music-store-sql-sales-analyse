# Vertriebsanalyse Musik-Online-Shop (Chinook)

SQL-basierte Vertriebsanalyse eines fiktiven digitalen Musik-Online-Shops: Umsatztreiber nach Genre, Mitarbeiter-Performance, Zeitverlauf und wertvollste Kunden – mit datenbasierten Handlungsempfehlungen für das Sales-Management.

**Stimmen die Umsätze bis auf den Cent?** Alle **412 Rechnungen** stimmen mit ihren **2.240 Positionen** überein. Beide Summen ergeben **2.328,60 USD**. Der Abgleich erfasst auch fehlende Gegenbuchungen und gegenläufige Differenzen.

[Rechnungsabgleich](#rechnungsabgleich) · [SQL-Prüfung](sql/10_rechnungsabgleich.sql) · [Dashboard](#dashboard)

## Business-Kontext

Das Sales-Management möchte verstehen, welche Produkte, Mitarbeiter und Kunden den Vertriebserfolg treiben, um Ressourcen und Sortimentsentscheidungen datenbasiert zu steuern. Leitfragen:

1. Welche Genres und Künstler erzielen den meisten Umsatz?
2. Welche Mitarbeiter (Sales Support Agents) haben die beste Verkaufsperformance?
3. Wie entwickelt sich der Umsatz über Zeit und nach Land?
4. Wer sind die umsatzstärksten Kunden?

Details siehe [`docs/PROBLEM_STATEMENT.md`](docs/PROBLEM_STATEMENT.md).

## Daten

- **Quelle:** [Chinook-Datenbank](https://www.sqlitetutorial.net/sqlite-sample-database/) – eine frei verfügbare Beispieldatenbank eines digitalen Musikvertriebs, als SQLite-Datei (`data/chinook.db`)
- **Struktur:** 11 relational verknüpfte Tabellen (u. a. `customers`, `invoices`, `invoice_items`, `tracks`, `albums`, `artists`, `genres`, `employees`)
- **Umfang:** 59 Kunden, 412 Rechnungen, 2.240 Rechnungspositionen, 3.503 Titel
- **Zeitraum:** Januar 2009 – Dezember 2013

## Methodik

Alle Analysen wurden als dokumentierte SQL-Abfragen umgesetzt (Tool: [DB Browser for SQLite](https://sqlitebrowser.org/)), jede mit einem kurzen Erkenntnis-Kommentar versehen:

| Datei | Inhalt |
|---|---|
| [`sql/01_data_understanding.sql`](sql/01_data_understanding.sql) | Zeilenanzahlen und Stichproben der Kerntabellen |
| [`sql/02_umsatz_je_genre.sql`](sql/02_umsatz_je_genre.sql) | Umsatz je Genre (JOIN über 3 Tabellen) |
| [`sql/03_umsatzanteil_genre.sql`](sql/03_umsatzanteil_genre.sql) | Umsatzanteil je Genre in % (CTE + Window Function) |
| [`sql/04_umsatz_je_mitarbeiter.sql`](sql/04_umsatz_je_mitarbeiter.sql) | Umsatz je Vertriebsmitarbeiter (JOIN über 4 Tabellen) |
| [`sql/05_umsatz_zeitverlauf.sql`](sql/05_umsatz_zeitverlauf.sql) | Monatlicher Umsatzverlauf |
| [`sql/06_umsatz_je_land.sql`](sql/06_umsatz_je_land.sql) | Top 10 Länder nach Umsatz |
| [`sql/07_top_kunden.sql`](sql/07_top_kunden.sql) | Top 10 Kunden mit Rangfolge (Window Function `RANK()`) |
| [`sql/08_kumulierter_umsatz_genre.sql`](sql/08_kumulierter_umsatz_genre.sql) | Kumulierter Umsatzanteil je Genre (laufende Summe) |
| [`sql/09_durchschnittlicher_bestellwert.sql`](sql/09_durchschnittlicher_bestellwert.sql) | Durchschnittlicher Bestellwert (Subquery) |
| [`sql/10_rechnungsabgleich.sql`](sql/10_rechnungsabgleich.sql) | Rechnungen und Positionen einzeln abstimmen |

## Rechnungsabgleich

Eine Abweichung von +1 Cent auf einer Rechnung und −1 Cent auf einer anderen verschwindet in der Gesamtsumme. Deshalb gruppiert die [SQL-Abfrage](sql/10_rechnungsabgleich.sql) die Positionen nach Belegnummer und gleicht jeden Betrag einzeln ab. Sie rechnet die zweistelligen Stückpreise vor der Multiplikation in ganze US-Cent um.

| Kontrolle | Ergebnis für Chinook |
|---|---:|
| Rechnungen ohne Positionen | 0 |
| Belegnummern ohne Rechnungskopf | 0 |
| Abweichende Beträge | 0 |
| Summe der Rechnungsköpfe | 232.860 Cent |
| Summe der Positionen | 232.860 Cent |

Der Abgleich bestätigt die interne Konsistenz. Ob die ursprünglich erfassten Preise richtig waren, lässt sich ohne unabhängige Preisliste nicht prüfen.

```bash
# Im Projektordner, nur Python-Standardbibliothek
python reports/pruefung.py
python -B -m unittest discover -s reports
```

Das [Skript](reports/pruefung.py) öffnet die Datenbank schreibgeschützt. Die JSON-Ausgabe enthält alle auffälligen Belege mit Status und Differenz in Cent (Positionen minus Rechnung). Rückgabecode 0 bedeutet Erfolg, 1 signalisiert Abweichungen und 2 einen Aufruf- oder Verarbeitungsfehler. [Testfälle](reports/test_pruefung.py) simulieren fehlende Belege und Positionen, Rundung und gegenläufige Differenzen im Arbeitsspeicher.

### Optionaler Prototyp zur Berichtsauswahl mit KI

Neben dem Abgleich stehen die vorhandenen Berichte für Länder und den durchschnittlichen Bestellwert zur Auswahl. Eine Frage kann über [Ollama](https://docs.ollama.com/capabilities/structured-outputs) einem dieser drei Berichte zugeordnet werden. Dafür muss ein lokales Modell mit strukturierten Ausgaben auf Port 11434 bereitstehen. Im Beispiel ist `qwen3:8b` durch den eigenen Modellnamen ersetzbar.

```bash
python reports/pruefung.py --bericht bestellwert
python reports/pruefung.py --frage "Wie hoch ist der durchschnittliche Bestellwert?" --modell qwen3:8b
```

Nur die Frage und die Auswahlvorgaben gehen an den lokalen Dienst. Der Modellvorschlag bestimmt höchstens, welche hinterlegte SQL-Datei ausgeführt wird. Unbekannte Antworten führen zum Abbruch. Eine falsche Zuordnung zu einem gültigen Bericht bleibt möglich, daher zeigt die Ausgabe den gewählten Bericht an. Die Tests simulieren die Modellschnittstelle und bewerten keine Modellqualität.

## Dashboard

![Vertriebsdashboard](reports/dashboard.png)

**[Dashboard live ansehen](https://sukram-ux.github.io/music-store-sql-sales-analyse/reports/dashboard.html)** (GitHub Pages). Datei im Repo: [`reports/dashboard.html`](reports/dashboard.html). Das Dashboard fasst Kennzahlen, Genre-Pareto, Umsatzverlauf, Top-Länder, Top-Kunden und Mitarbeiter-Performance zusammen und wird per `python reports/build_dashboard.py` direkt aus `data/chinook.db` erzeugt (nur Python-Standardbibliothek).

## Wichtigste Erkenntnisse

- **Starkes Pareto-Muster bei Genres:** Nur 6 von ca. 25 Genres (Rock, Latin, Metal, Alternative & Punk, TV Shows, Jazz) erwirtschaften **80,9 %** des Gesamtumsatzes. Rock allein macht 35,5 % aus.
- **Ausgeglichene Mitarbeiter-Performance:** Die drei Sales Support Agents erzielen ähnliche Umsätze (833 $ / 775 $ / 720 $), ungefähr proportional zu ihrer Bestellanzahl – kein auffälliger Leistungsunterschied. Bei nur ~140 Bestellungen pro Person ist der Unterschied statistisch nicht belastbar genug für eine Handlungsempfehlung.
- **Länder-Dominanz durch Volumen, nicht durch Großkunden:** Die USA führen das Länderranking klar an, aber die umsatzstärksten *Einzelkunden* kommen aus unterschiedlichen Ländern (Tschechien, USA, Chile) – die USA-Führung entsteht durch viele Kunden, nicht durch wenige Großabnehmer.
- **Niedriger durchschnittlicher Bestellwert:** $5,65 pro Bestellung – Kunden kaufen im Schnitt nur wenige Einzeltitel pro Kauf.

## Handlungsempfehlungen

| # | Befund | Empfehlung | Messbares Ziel |
|---|---|---|---|
| 1 | 6 von ~25 Genres erwirtschaften 80,9 % des Umsatzes | Marketing-/Einkaufsbudget stärker auf Top-6-Genres fokussieren, Nischen-Genres aber beibehalten (digitale Lagerkosten ~0) | Umsatzanteil der Top-6-Genres um 3–5 Prozentpunkte in 2 Quartalen steigern |
| 2 | Durchschnittlicher Bestellwert nur $5,65 | Cross-Selling/Bundle-Angebote einführen (z. B. Rabatt ab 3 Titeln aus demselben Album/Genre) | Durchschnittlichen Bestellwert um ≥10 % (auf ca. $6,20) in 6 Monaten steigern |
| 3 | Umsatzstärkste Einzelkunden kommen aus kleineren Märkten (Tschechien, Chile) | Gezielte Testkampagne in 3–5 Märkten mit auffällig hohem Einzelkundenwert | Neukundenzahl in Testmärkten um definierten Zielwert (z. B. +20 %) in 6 Monaten steigern |

**Bewusst keine Empfehlung zu den Mitarbeitern:** Der kleine Unterschied zwischen den drei Sales-Support-Agents ist bei der geringen Fallzahl (~140 Bestellungen je Person) statistisch nicht von Zufallsstreuung zu unterscheiden – eine Empfehlung wäre hier nicht durch die Daten gedeckt.

## Projektstruktur

```
├── data/
│   └── chinook.db             # SQLite-Datenbank (11 verknüpfte Tabellen)
├── docs/
│   └── PROBLEM_STATEMENT.md   # Business-Kontext, Leitfragen, Scope
├── sql/                       # Dokumentierte SQL-Abfragen (01-10)
├── reports/
│   ├── pruefung.py            # Rechnungsabgleich und Berichtsauswahl
│   ├── test_pruefung.py       # Tests mit synthetischen Daten
│   ├── build_dashboard.py     # erzeugt das Dashboard aus der SQLite-DB
│   ├── dashboard.html         # Dashboard (eine Datei, ohne externe Abhängigkeiten)
│   └── dashboard.png          # Vorschau für das README
└── README.md
```

## Setup & Reproduzierbarkeit

1. [DB Browser for SQLite](https://sqlitebrowser.org/) installieren (kostenlos)
2. `data/chinook.db` in DB Browser öffnen
3. Die Abfragen aus `sql/` im Tab "SQL ausführen" nacheinander (01 bis 10) ausführen
4. Optional: Dashboard neu erzeugen mit `python reports/build_dashboard.py`

## Einschränkungen (Limitations)

- Die Mitarbeiter-Analyse basiert auf einer sehr kleinen Stichprobe (nur 3 Mitarbeiter) – Aussagen zur Performance sind entsprechend vorsichtig zu interpretieren.
- Der Abgleich gilt für das Chinook-Schema mit zweistelligen Preisen ohne separate Versand- oder Steuerpositionen.
- Keine Kundensegmentierung (RFM) wie in meinem anderen Portfolio-Projekt (Kundenanalyse Online-Retail) – bewusst außerhalb des Scopes, Fokus liegt auf SQL-Technik und klassischen Vertriebskennzahlen.
- Keine Vorhersagemodelle/Machine Learning – bewusst außerhalb des Scopes.

## Tools

SQLite, DB Browser for SQLite, Python, Git/GitHub und optional Ollama.

## Autor

Markus Landwehr
