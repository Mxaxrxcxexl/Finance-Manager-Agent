# Prozessvertrag

## Zustände

Jede Phase durchläuft:

`not_started -> collecting_input -> working -> awaiting_review -> revising -> approved`

`approved` darf ausschließlich durch eine dokumentierte Entscheidung des Menschen
gesetzt werden. Ein Agent darf eine Phase selbst als `awaiting_review`, aber niemals
als `approved` markieren.

## Definition of Done

### Phase 1: Stellen finden

- Alle Muss-Kriterien sind geprüft.
- Jede Stelle besitzt eine direkte Quelle und ein Prüfdatum.
- Duplikate und offensichtlich abgelaufene Stellen sind entfernt.
- Passung, Unsicherheiten und Ausschlussgründe sind sichtbar.
- Der Mensch bestätigt, dass die Longlist für Phase 2 bereit ist.

### Phase 2: Stellen auswählen

- Jede Stelle ist angenommen, zurückgestellt oder verworfen.
- Die Entscheidung ist mit kurzen Gründen dokumentiert.
- Der Mensch gibt die endgültige Bewerbungsliste frei.

### Phase 3: Unterlagen erstellen

- Anforderungen der Anzeige sind nachvollziehbar abgedeckt.
- Aussagen sind durch Kandidatenprofil oder Belege gedeckt.
- Keine erfundenen Erfahrungen, Zahlen oder Qualifikationen.
- Der Mensch gibt jedes Bewerbungspaket einzeln frei.

### Phase 4: Bewerbungen versenden

- Empfänger, Betreff, Nachricht und Anhänge wurden unmittelbar vor Versand gezeigt.
- Der Mensch gibt jeden Versand einzeln frei.
- Versandzeitpunkt und Nachweis werden protokolliert.

### Phase 5: Eingang prüfen

- Zustellung, Eingangsbestätigung und fehlende Unterlagen sind geprüft.
- Unklare Fälle werden dem Menschen vorgelegt.
- Follow-ups werden nur nach Freigabe versendet.

### Phase 6: Gespräch simulieren

- Rolle, Unternehmen und Stellenanforderungen bilden das Szenario.
- Antworten werden anhand klarer Kriterien bewertet.
- Verbesserungen werden erneut geübt, bis der Mensch die Runde beendet.

## Optimierungsregel

Ein einzelnes Feedback verändert zunächst die laufende Runde. Wiederkehrendes oder
ausdrücklich als dauerhaft markiertes Feedback verändert Kriterien, Vorlagen oder
Agentenanweisungen. Jede dauerhafte Änderung wird in `state/feedback.md` begründet.
