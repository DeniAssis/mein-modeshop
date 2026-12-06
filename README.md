# Mode-Webshop: Übungsdaten für Power BI und Fabric

Alle Daten sind **synthetisch (erfunden)** und gehören zu keiner echten Firma.
Zeitraum: 01.01.2025 bis 30.11.2026. Erzeugt mit `modeshop_daten_generieren.py` (Seed 42, immer gleiches Ergebnis).

## Was in den Daten steckt

- **Saisonalität:** Herbst/Winter-Artikel verkaufen sich bei Kälte, Frühjahr/Sommer-Artikel bei Wärme (Spalte `Temp_Mittel_C` in `fakt_wetter`). Das ist dein „Thermometer".
- Kollektionen mit Launch, Sale-Start und Auslauf (HW24, FS25, HW25, FS26, HW26, Basics).
- Aktionen: Black-Friday-Woche, Weihnachtsgeschäft, Winter-Sale, Sommer-Sale.
- Funnel pro Tag und Kanal: Sessions → Produktansichten → Warenkörbe → Checkouts → Bestellungen.
- Kanäle wie in der FALKE-Anzeige: Organische Suche, Direkt, Newsletter, Google Ads, Meta Ads, Criteo.
- Retouren, Neu- und Bestandskunden, Rabatte, Gutscheine.

## Die Tabellen (Star-Schema)

| Tabelle | Inhalt | Zeilen |
|---|---|---|
| `dim_datum` | Kalender, Jahreszeit, Aktion | 699 |
| `dim_kanal` | Marketingkanäle | 6 |
| `dim_kunde` | Kunden, Land, Erstbestellung | 29.408 |
| `dim_produkt` | Artikel, Kollektion, Saison, Preis, Einkaufsmenge | 230 |
| `fakt_bestellungen` | Bestellkopf | 43.053 |
| `fakt_bestellpositionen` | Bestellzeilen (Menge, Preis, Rabatt, Retoure) | 76.528 |
| `fakt_traffic` | Funnel und Werbekosten pro Tag und Kanal | 4.194 |
| `fakt_wetter` | Temperatur und Niederschlag pro Tag (erfunden) | 699 |

**Beziehungen (alle 1:n, Filterrichtung einfach):**
- `dim_datum[Datum]` → `fakt_bestellungen[Datum]`, `fakt_traffic[Datum]`, `fakt_wetter[Datum]`
- `dim_kanal[KanalID]` → `fakt_bestellungen[KanalID]`, `fakt_traffic[KanalID]`
- `dim_kunde[KundeID]` → `fakt_bestellungen[KundeID]`
- `fakt_bestellungen[BestellID]` → `fakt_bestellpositionen[BestellID]`
- `dim_produkt[ProduktID]` → `fakt_bestellpositionen[ProduktID]`

CSV-Format: UTF-8, Komma als Trennzeichen, Punkt als Dezimaltrennzeichen, Datum als JJJJ-MM-TT.

## Kennzahlen (DAX-Vorschläge)

```dax
Umsatz = SUMX(fakt_bestellpositionen,
    fakt_bestellpositionen[Menge] * fakt_bestellpositionen[Listenpreis]
    * (1 - fakt_bestellpositionen[Rabatt_Prozent] / 100))

Bestellungen = DISTINCTCOUNT(fakt_bestellungen[BestellID])

AOV = DIVIDE([Umsatz], [Bestellungen])

Conversion Rate = DIVIDE(SUM(fakt_traffic[Bestellungen]), SUM(fakt_traffic[Sessions]))

Cost-Revenue-Ratio = DIVIDE(SUM(fakt_traffic[Werbekosten_EUR]), [Umsatz])

Retourenquote = DIVIDE(SUM(fakt_bestellpositionen[Retourmenge]),
                       SUM(fakt_bestellpositionen[Menge]))

Umsatz Vorjahr = CALCULATE([Umsatz], SAMEPERIODLASTYEAR(dim_datum[Datum]))

Umsatz YoY % = DIVIDE([Umsatz] - [Umsatz Vorjahr], [Umsatz Vorjahr])

Sell-Through % =
DIVIDE(SUM(fakt_bestellpositionen[Menge]) - SUM(fakt_bestellpositionen[Retourmenge]),
       SUM(dim_produkt[Einkaufsmenge]))
```

Hinweis zur Sell-Through-Rate: Sie ist nur sinnvoll **pro Kollektion oder Artikel**, nicht pro Monat, weil die Einkaufsmenge nicht zeitabhängig ist. Für `Basics` ist es die gesamte Laufzeit.

## Vorschlag für das Dashboard (4 Seiten)

1. **Überblick:** Umsatz, Bestellungen, AOV, Retourenquote, Umsatz nach Monat mit Vorjahr.
2. **Saisonalität:** Umsatz oder Stück nach Monat, aufgeteilt nach Saison (Herbst/Winter, Frühjahr/Sommer). Dazu die Temperatur als Linie. Frage: Wann beginnt der Winter-Umsatz zu steigen?
3. **Funnel und Marketing:** Funnel nach Kanal, Conversion Rate, Werbekosten, Cost-Revenue-Ratio. Frage: Welcher Kanal lohnt sich am meisten?
4. **Sortiment:** Sell-Through pro Kollektion, Retourenquote pro Kategorie, Sale-Anteil. Frage: Welche Kollektion muss reduziert werden?

## Screenshots

<table>
  <tr>
    <td><img src="bilder/1-Ueberblick.png"></td>
    <td><img src="bilder/2-Saisonalitaet-und-Wetter.png"></td>
  </tr>
  <tr>
    <td><img src="bilder/3-Funnel-und-Marketing.png"></td>
    <td><img src="bilder/4-Sortiment-und-Retouren.png"></td>
  </tr>
</table>

## Übung in Fabric (Medaillon-Architektur)

1. **Bronze:** CSV-Dateien in ein Lakehouse hochladen (Files) und unverändert als Tabellen laden.
2. **Silver:** Datentypen prüfen, Datum als Date, Spaltennamen vereinheitlichen, Dubletten prüfen. Optional mit einem Notebook (PySpark) oder Dataflow Gen2.
3. **Gold:** Star-Schema für das Reporting, zum Beispiel eine Tabelle `gold_umsatz_pro_tag` mit Umsatz, Bestellungen, Retouren.
4. **Semantisches Modell** (Direct Lake) mit den Beziehungen oben und den Kennzahlen.
5. **Bericht** mit den 4 Seiten.

Wenn du in Power BI Desktop arbeitest, kannst du die CSVs direkt importieren und Schritt 1 bis 3 in Power Query ausführen.

## Was du im Gespräch sagen darfst

„Ich habe mir zur Übung einen Beispieldatensatz für einen Mode-Webshop mit erfundenen Daten erzeugt und daraus ein Dashboard zu Saisonalität, Funnel und Sell-Through gebaut."

Sag nicht, dass es echte Kundendaten sind. Es ist eine Übung, und das reicht, um zu zeigen, dass du dich mit den Kennzahlen beschäftigt hast.
# mein-modeshop
Standortanalyse für Mode Abteilung in Power BI und Fabric
