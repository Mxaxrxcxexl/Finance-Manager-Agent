---
name: find-job-opportunities
description: Find, verify, deduplicate, and score job openings for phase 1 of a human-in-the-loop application pipeline. Use when the user wants to search for suitable vacancies, run another search iteration, refine job-search criteria, review a job longlist, or prepare verified openings for selection in phase 2.
---

# Stellen finden

Arbeite ausschließlich an Phase 1. Ziel ist eine belegte, priorisierte Longlist,
nicht die endgültige Auswahl und keine Kontaktaufnahme.

## Vorbereitung

1. Lies `profile/candidate-profile.md`, `config/search-criteria.yaml`,
   `state/pipeline.yaml`, `state/feedback.md` und `data/jobs.csv`.
2. Stoppe, wenn Phase 1 nicht `active_phase` ist.
3. Leite fehlende Muss-Angaben nicht stillschweigend her. Bitte den Menschen um die
   kleinste notwendige Ergänzung.
4. Lies bei Bewertungsfragen `references/scoring.md`.

## Suchrunde

1. Erzeuge mehrere Suchrichtungen aus Zielrollen, Synonymen, Fähigkeiten, Branchen
   und Orten.
2. Suche aktuelle Stellen in bevorzugten Quellen und ergänze seriöse Primärquellen.
3. Öffne die konkrete Stellenanzeige. Nutze Suchtreffertexte nicht als alleinigen Beleg.
4. Prüfe Datum, Verfügbarkeit, Standort, Arbeitsmodell, Beschäftigungsart und Muss-Anforderungen.
5. Entferne Duplikate anhand von Unternehmen, Titel, Ort und kanonischer URL.
6. Vergib Score und Konfidenz nachvollziehbar. Markiere Unbekanntes als unbekannt.
7. Ergänze neue oder aktualisierte Zeilen in `data/jobs.csv`. Erhalte menschliche Entscheidungen.
8. Erzeuge `outputs/phase-1/round-N.md` mit Suchzusammenfassung, priorisierter Tabelle,
   Match-Gründen, Lücken, unsicheren Fällen, Ausschlüssen und Fragen an den Menschen.
9. Setze Phase 1 auf `awaiting_review` und erhöhe `iteration`. Setze niemals
   `human_approval` selbst.

## HITL-Loop

Biete je Stelle `behalten`, `zurückstellen` und `verwerfen` an. Biete für die Runde
`Kriterien ändern`, `mehr suchen` und `Phase 1 freigeben` an.

Nach Feedback:

1. Dokumentiere es in `state/feedback.md`.
2. Ändere dauerhafte Kriterien nur bei ausdrücklicher oder wiederkehrender Vorgabe.
3. Setze den Zustand für eine weitere Runde auf `revising`, dann `working`.
4. Markiere Phase 1 nur nach ausdrücklicher Nutzerfreigabe als `approved`.
5. Ändere bei Freigabe `active_phase` nicht automatisch. Implementiere zuerst Phase 2.

## Sicherheitsregeln

- Erfinde keine Stellen, Ansprechpartner, Fristen, Gehälter oder Anforderungen.
- Kennzeichne Sekundärquellen und bevorzuge die Unternehmensanzeige.
- Umgehe keine Logins, Paywalls, CAPTCHAs oder Plattformbeschränkungen.
- Sende keine Nachrichten und übermittle keine personenbezogenen Daten.
- Speichere keine sensiblen Daten, die für die Bewertung nicht erforderlich sind.
