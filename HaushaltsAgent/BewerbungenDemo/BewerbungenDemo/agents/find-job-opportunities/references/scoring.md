# Bewertungsmodell

Die Gewichte stehen in `config/search-criteria.yaml` und summieren sich auf 100.

Für jede Dimension:

- `1.0`: vollständig und konkret belegt
- `0.75`: weitgehend erfüllt
- `0.5`: teilweise erfüllt oder relevante Information fehlt
- `0.25`: schwache Passung
- `0.0`: nicht erfüllt

`fit_score` ist die gewichtete Summe, auf ganze Punkte gerundet.

Konfidenz:

- `hoch`: Primärquelle, Anzeige aktiv, Kriterien überwiegend explizit
- `mittel`: Primärquelle, aber wichtige Angaben fehlen
- `niedrig`: Sekundärquelle, unklare Aktualität oder mehrere Annahmen

Ein verletztes Muss-Kriterium führt unabhängig vom Score zu `status=excluded`.
Fehlende Information ist kein erfülltes Kriterium und wird unter `gaps` notiert.
