# TODO: Bewerberpipeline

Diese Checkliste dokumentiert die offenen Arbeiten bis zu einer vollständig nutzbaren, allgemeinen Bewerbungspipeline.

## Aktueller Stand

- [x] Grundstruktur der sechs Bewerbungsphasen definieren
- [x] Prozessvertrag und Human-in-the-Loop-Prinzip dokumentieren
- [x] lokalen Python-Server bereitstellen
- [x] Dashboard für Phase 1 erstellen
- [x] Stellencheckliste im Dashboard bearbeitbar machen
- [x] Suchergebnisse lokal speichern
- [x] Stellen bewerten, filtern und auf einer Karte anzeigen
- [x] engere Wahl und dauerhafte Ausschlüsse speichern
- [x] wiederholbaren Suchlauf über das Dashboard ermöglichen
- [x] README als allgemeine Projektdokumentation erstellen

## Priorität 1: Gemeinsames Dashboard

- [ ] sechs Hauptreiter für alle Phasen anlegen
- [ ] aktuelle Phase und Bearbeitungsstatus sichtbar anzeigen
- [ ] zentrale Navigation zwischen den Phasen implementieren
- [ ] gemeinsame Statusmeldungen, Ladeanzeigen und Fehlerdarstellung ergänzen
- [ ] Fortschrittsanzeige für die gesamte Bewerbungspipeline erstellen
- [ ] pro Phase einen eigenen Arbeitsbereich und HITL-Loop bereitstellen
- [ ] Phasen erst nach ausdrücklicher Freigabe entsperren
- [ ] Datenübergabe zwischen den Phasen definieren
- [ ] Dashboard für Desktop, Tablet und Smartphone prüfen
- [ ] veraltete Phase-1-Prototypen nach erfolgreicher Migration archivieren

## Priorität 2: Allgemeine Konfiguration

- [ ] persönliche Demo-Daten von öffentlichen Beispieldaten trennen
- [ ] `profile/candidate-profile.md` über das Dashboard bearbeitbar machen
- [ ] `config/search-criteria.yaml` mit der Stellencheckliste synchronisieren
- [ ] Muss-, Wunsch- und Ausschlusskriterien strukturiert erfassen
- [ ] mehrere Berufsprofile oder Suchprofile unterstützen
- [ ] Branchen, Rollen, Erfahrungsstufen und Regionen frei konfigurierbar machen
- [ ] Sprachkenntnisse, Arbeitserlaubnis und Verfügbarkeit ergänzen
- [ ] Gehaltswunsch und Beschäftigungsart optional erfassen
- [ ] Import und Export eines Suchprofils ermöglichen
- [ ] neutrale Beispielprofile für das Repository bereitstellen

## Phase 1: Stellen finden

- [ ] Suchbegriffe automatisch aus dem aktuellen Profil ableiten
- [ ] Quellenkonfiguration im Dashboard bearbeitbar machen
- [ ] weitere Karriere- und ATS-Systeme unterstützen
- [ ] allgemeine Stellenportale ergänzen
- [ ] branchenspezifische Quellen ermöglichen
- [ ] gezielte Suche nach Wunscharbeitgebern ergänzen
- [ ] Suchdatum und Aktualität jeder Anzeige zuverlässiger prüfen
- [ ] abgelaufene oder entfernte Stellen automatisch kennzeichnen
- [ ] Detailseiten neu gefundener Treffer vollständig prüfen
- [ ] vorläufige Treffer in verifizierte Treffer überführen
- [ ] Duplikaterkennung über Titel, Unternehmen, Standort und URL verbessern
- [ ] mehrere Standorte einer Anzeige vollständig auf der Karte darstellen
- [ ] Bewertung vollständig aus konfigurierbaren Kriterien berechnen
- [ ] Gewichtung des Scorings im Dashboard anpassbar machen
- [ ] Begründung jeder Teilbewertung anzeigen
- [ ] Suchlaufprotokoll und Quellenfehler im Dashboard darstellen
- [ ] regelmäßige oder geplante Suchläufe ermöglichen
- [ ] Benachrichtigung bei neuen besonders passenden Stellen ergänzen

## Phase 2: Stellen auswählen

- [ ] eigenen Reiter für die Stellenauswahl erstellen
- [ ] engere Wahl aus Phase 1 übernehmen
- [ ] Vergleichsansicht für mehrere Stellen entwickeln
- [ ] Muss-Kriterien und Lücken nebeneinander darstellen
- [ ] persönliche Priorität pro Stelle speichern
- [ ] Entscheidung als annehmen, zurückstellen oder verwerfen ermöglichen
- [ ] Entscheidungsgrund optional dokumentieren
- [ ] fehlende Informationen als Prüfaufgaben markieren
- [ ] endgültige Bewerbungsliste erzeugen
- [ ] ausdrückliche Freigabe für Phase 3 verlangen

## Phase 3: Unterlagen erstellen

- [ ] Kandidatenprofil und belegbare Erfahrungen strukturieren
- [ ] vorhandene Lebensläufe und Dokumente verwalten
- [ ] Stellenanforderungen aus Anzeigen extrahieren
- [ ] Anforderungs-zu-Nachweis-Matrix erstellen
- [ ] individuelles Anschreiben generieren
- [ ] Lebenslauf für die jeweilige Stelle anpassen
- [ ] Kurzprofil und Motivationsabschnitte erzeugen
- [ ] keine unbelegten Fähigkeiten oder Erfahrungen zulassen
- [ ] Quellen jeder persönlichen Aussage nachvollziehbar machen
- [ ] Dokumentversionen speichern und vergleichen
- [ ] Vorschau für Anschreiben und Lebenslauf ergänzen
- [ ] Export als PDF und DOCX ermöglichen
- [ ] Vollständigkeitsprüfung für jedes Bewerbungspaket durchführen
- [ ] jedes Bewerbungspaket einzeln durch den Menschen freigeben lassen

## Phase 4: Bewerbungen versenden

- [ ] eigenen Versand-Reiter erstellen
- [ ] Ansprechpartner und Kontaktweg erfassen
- [ ] Empfängeradresse verifizieren
- [ ] Betreff und Begleitnachricht erzeugen
- [ ] Anhänge automatisch zusammenstellen
- [ ] vollständige Versandvorschau anzeigen
- [ ] ausdrückliche Einzelbestätigung vor jedem Versand verlangen
- [ ] E-Mail-Integration anbinden
- [ ] Bewerbungsportal-Übergabe vorbereiten
- [ ] keine CAPTCHAs oder Plattformbeschränkungen umgehen
- [ ] Versanddatum und verwendete Dokumentversionen protokollieren
- [ ] Versandnachweis lokal speichern
- [ ] versehentlichen Doppelversand verhindern

## Phase 5: Eingang prüfen

- [ ] Bewerbungsstatus pro Unternehmen speichern
- [ ] Eingangsbestätigungen erfassen
- [ ] Posteingangs- oder E-Mail-Integration anbinden
- [ ] fehlende Unterlagen erkennen
- [ ] Rückfragen und Fristen extrahieren
- [ ] unbeantwortete Bewerbungen kennzeichnen
- [ ] Follow-up-Zeitpunkte vorschlagen
- [ ] Follow-up-Nachrichten vorbereiten
- [ ] Follow-ups nur nach ausdrücklicher Freigabe versenden
- [ ] Absagen, Einladungen und offene Verfahren unterscheiden
- [ ] Statusübersicht und Zeitstrahl pro Bewerbung anzeigen

## Phase 6: Bewerbungsgespräch simulieren

- [ ] eigenen Interview-Reiter erstellen
- [ ] Stellenanzeige und Unternehmenskontext als Grundlage verwenden
- [ ] unterschiedliche Interviewrollen unterstützen
- [ ] fachliche, persönliche und situative Fragen generieren
- [ ] textbasierten Gesprächsmodus implementieren
- [ ] optionalen Sprachmodus vorbereiten
- [ ] Antworten nach Inhalt, Struktur und Wirkung bewerten
- [ ] STAR-Methode und konkrete Beispiele prüfen
- [ ] Rückfragen des Bewerbers trainieren
- [ ] kritische Nachfragen und Stresssituationen simulieren
- [ ] Verbesserungsvorschläge nach jeder Antwort anzeigen
- [ ] Wiederholungsloop für schwache Antworten anbieten
- [ ] Fortschritt über mehrere Trainingsrunden speichern

## Agenten und Modellanbindung

- [ ] Agent für Phase 2 definieren
- [ ] Agent für Phase 3 definieren
- [ ] Agent für Phase 4 definieren
- [ ] Agent für Phase 5 definieren
- [ ] Agent für Phase 6 definieren
- [ ] einheitliche Ein- und Ausgabeformate für Agenten festlegen
- [ ] geschützten Backend-Adapter für ein KI-Modell implementieren
- [ ] Modellaufrufe aus dem Dashboard starten können
- [ ] API-Schlüssel ausschließlich serverseitig speichern
- [ ] Abbruch, Zeitlimit und Fehlerbehandlung für Modellaufrufe ergänzen
- [ ] Kosten- und Nutzungslimits konfigurierbar machen
- [ ] Agentenergebnisse vor dem Speichern validieren
- [ ] Prompt- und Agentenversionen nachvollziehbar protokollieren
- [ ] Feedback aus `state/feedback.md` in weitere Runden einbeziehen

## Datenmodell und Speicherung

- [ ] gemeinsames Datenmodell für Stellen und Bewerbungen definieren
- [ ] eindeutige Bewerbungs-IDs einführen
- [ ] Statusübergänge serverseitig validieren
- [ ] Historie jeder menschlichen Entscheidung speichern
- [ ] Änderungszeitpunkte und verantwortliche Aktion protokollieren
- [ ] Datenmigrationen versionieren
- [ ] automatische Sicherung der lokalen Daten ergänzen
- [ ] Export und Wiederherstellung eines Projekts ermöglichen
- [ ] Parallelzugriffe und beschädigte Dateien sicher behandeln
- [ ] optional von JSON/YAML auf SQLite migrieren

## Sicherheit und Datenschutz

- [ ] `.gitignore` für persönliche Daten und Geheimnisse ergänzen
- [ ] neutrale `.example`-Dateien für öffentliche Repositories erstellen
- [ ] API-Schlüssel und Zugangsdaten aus Projektdateien ausschließen
- [ ] personenbezogene Daten im Dashboard klar kennzeichnen
- [ ] sensible Dateien nur nach ausdrücklicher Freigabe übertragen
- [ ] lokale Dateipfade und API-Eingaben validieren
- [ ] Schutz gegen unerlaubte Pfadaufrufe ergänzen
- [ ] Versandaktionen mit zusätzlicher Bestätigung absichern
- [ ] Protokollierung ohne unnötige personenbezogene Daten gestalten
- [ ] Lösch- und Archivierungsfunktion für Bewerbungsdaten ergänzen
- [ ] Datenschutz- und Sicherheitshinweise dokumentieren

## Qualitätssicherung

- [ ] automatisierte Tests für den lokalen Server schreiben
- [ ] Tests für Speichern und Laden der Checkliste ergänzen
- [ ] Tests für Auswahl- und Verwerfungsstatus ergänzen
- [ ] Tests für Duplikaterkennung schreiben
- [ ] Parser mit gespeicherten Beispieldaten testen
- [ ] Fehler einzelner Quellen simulieren
- [ ] Suchlauf ohne Netzwerkverbindung testen
- [ ] HTML und Barrierefreiheit prüfen
- [ ] Tastaturbedienung des Dashboards testen
- [ ] mobile Darstellung an mehreren Größen prüfen
- [ ] Browser-Kompatibilität dokumentieren
- [ ] Testdaten strikt von persönlichen Daten trennen
- [ ] End-to-End-Test für jede fertige Phase erstellen

## GitHub-Projekt vorbereiten

- [ ] `.gitignore` hinzufügen
- [ ] Lizenz auswählen und `LICENSE` ergänzen
- [ ] Beispielkonfiguration bereitstellen
- [ ] persönliche Demo-Daten vor Veröffentlichung prüfen
- [ ] Screenshots oder eine Demo-Grafik in die README aufnehmen
- [ ] Installations- und Konfigurationsbeispiele ergänzen
- [ ] Beitragsrichtlinien in `CONTRIBUTING.md` dokumentieren
- [ ] Sicherheitsmeldungen in `SECURITY.md` beschreiben
- [ ] Changelog einführen
- [ ] Versionsnummern und Releases definieren
- [ ] Continuous-Integration-Prüfungen einrichten

## Später prüfen

- [ ] Mehrbenutzerbetrieb
- [ ] verschlüsselte lokale Speicherung
- [ ] Cloud-Synchronisation
- [ ] Kalenderintegration für Gespräche und Fristen
- [ ] Erinnerungen und Benachrichtigungen
- [ ] Analyse von Erfolgsquoten und Durchlaufzeiten
- [ ] Vorlagenbibliothek für unterschiedliche Bewerbungsarten
- [ ] Mehrsprachigkeit
- [ ] barrierearme Sprachsteuerung
- [ ] paketierte Desktop-Anwendung
