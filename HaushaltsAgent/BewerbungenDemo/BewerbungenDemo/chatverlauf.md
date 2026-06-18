Ich möchte in diesem Projekt meine vollständige Bewerbungspipeline abdecken. Dafür benötige ich wohl verschiedene Agenten für die einzelnen Phasen.
Phasen wären wie folgt:
1. Stellen finden
2. Stellen auswählen in einer Checkliste
3. Anschreiben und Bewerbungsunterlagen je Stelle zusammenschreiben
4. Ausgewählte Bewerbungen an die Ansprechpartner der Unternehmen versenden
5. Prüfen ob alles geklappt hat
6. Bewerbungsgespräch mit KI (als Unternehmenspartner) führen und somit optimieren

Für die einzelnen Phasen benötigen wir evtl. verschiedene Loops je Phase, bis die Phase vollständig. In diesem Loop entscheide ich als HITL was gut ist und was nicht. Du darfst Vorschläge machen!

Die Agenten sollen optimierfähig sein. Und das Ganze wird so ablaufen, dass wir zunächst die Agenten je Phase erstellen. Dann die Phase ausführen (Loop) und dann erst in die nächste Phase gehen.



10:41






2m 35s lang gearbeitet



Die Pipeline-Grundstruktur und der validierte Agent für Phase 1: Stellen finden sind angelegt.
Enthalten sind:
HITL-Statusmodell und Freigaberegeln
optimierbares Feedbackprotokoll
Kandidatenprofil und Suchkriterien
Stellen-Datenbank
Bewertungsmodell
Sicherheitsregel: kein Versand ohne Einzelvorschau und Freigabe
klare Definitionen für alle sechs Phasen
Zentrale Dateien: README.md, PIPELINE.md und Phase-1-Agent.
Für die erste Suchrunde brauche ich nun dein Kandidatenprofil, insbesondere:
gewünschte Rollen
Orte und Remote-Präferenz
beruflicher Hintergrund
wichtigste Fähigkeiten
Beschäftigungsart
Gehaltsuntergrenze
Ausschlusskriterien

PIPELINE.mdDokument · MDVorschau öffnenÖffnen in
README.mdDokument · MDVorschau öffnenÖffnen in
SKILL.mdDokument · MDVorschau öffnenÖffnen in
4 weitere anzeigen


10:43






Für Phase 1 benötigst Du von mir erstmal ein paar Rahmenbedingungen. Also sowas Anforderungen, die ich erfülle und Wünsche die ich in der jeweiligen Stelle gerne hätte. Kannst Du so eine Art Checkliste kurz ausgeben, damit ich diese mit meinen Daten befülle




10:47






Checkliste für Phase 1
1. Zielrollen
Gewünschte Stellenbezeichnungen:
Alternative Stellenbezeichnungen:
Senioritätslevel:
Fachbereiche/Branchen:
2. Qualifikationen
Ausbildung/Studium:
Berufserfahrung:
Fachkenntnisse:
Tools/Technologien:
Sprachkenntnisse:
Zertifikate:
Besondere Erfolge:
3. Arbeitsort
Wunschorte:
Maximaler Arbeitsweg:
Remote/Hybrid/Präsenz:
Umzugsbereitschaft:
Reisebereitschaft:
4. Rahmenbedingungen
Vollzeit/Teilzeit:
Frühester Start:
Gehaltsvorstellung:
Befristung akzeptabel:
Arbeitserlaubnis:
5. Wünsche
Bevorzugte Aufgaben:
Entwicklungsmöglichkeiten:
Führungsverantwortung:
Unternehmensgröße/-art:
Unternehmenskultur:
Benefits:
6. Ausschlusskriterien
Unerwünschte Aufgaben/Rollen:
Ausgeschlossene Branchen:
Ausgeschlossene Unternehmen:
Nicht akzeptable Technologien:
Sonstige No-Gos:
7. Priorisierung
Markiere Kriterien jeweils als:
Muss
Wunsch
Bonus
Ausschlusskriterium
Unbekannte oder flexible Punkte kannst du einfach mit „offen“ kennzeichnen.

10:47






Bitte die Checkliste als DAtei zum Ausfüllen hier ausgeben




10:48






16s lang gearbeitet



Die ausfüllbare Datei ist erstellt:
Checkliste Phase 1 öffnen

CHECKLISTE_PHASE_1.mdDokument · MDVorschau öffnenÖffnen in



10:48






Erstelle die Checkliste als HTML zum Ausfüllen und speichern.




10:49






1m 36s lang gearbeitet



Die ausfüllbare HTML-Checkliste ist fertig:
HTML-Checkliste öffnen
Sie speichert automatisch im Browser und unterstützt Export, Import sowie PDF-Druck.

Checkliste Phase 1: StellensucheWebsiteIm Codex-Browser öffnenÖffnen in



10:51






Wo ist es gespeichert? Kannst Du es als Stellencheckliste speichern (also als md im Projektordner)



10:55






Die HTML-Datei liegt im Projektordner. Eine Markdown-Version existiert bereits hier:
Stellencheckliste als Markdown öffnen
Hinweis: Im Browser gespeicherte Eingaben liegen zunächst nur im Browser-Speicher. Der JSON-Export wird normalerweise im Downloads-Ordner gespeichert.

CHECKLISTE_PHASE_1.mdDokument · MDVorschau öffnenÖffnen in



10:55






er speichert aber nicht, wenn ich auf speichern klicke




10:55






44s lang gearbeitet



Der bisherige Download wurde vom In-App-Browser blockiert. Ich habe den Button auf „Als Markdown speichern“ umgestellt.
Bitte die Seite neu laden. Falls direkte Dateispeicherung weiterhin gesperrt ist, wird die ausgefüllte Checkliste automatisch in die Zwischenablage kopiert. Die Formulareingaben bleiben zusätzlich im Browser gespeichert.

Checkliste Phase 1: StellensucheWebsiteIm Codex-Browser öffnenÖffnen in



10:56






Ok. Stellencheckliste ist erfolgt. Kannst Du das nun zusammenstellen? Und dann die Bitte. Erstelle eine vollumfängliche Websuche (nicht nur Indeed oder andere Plattformen), gehe auf Webseiten von Unternehmen und scrape die passenden Stellen. Zeige alles dann in einer Tabelle, Landkarte etc. an. Gerne mit Treffergenauigkeit (in % und dabei farblich hervorgehoben). Das Ganze in einem Dashboard-HTML mit der Möglichkeit per Button den Suchagenten neu zu triggern, bzw. die Checkliste zu ergänzen. Also eine Webseite mit zwei Reitern. Eine für die Checkliste, eine für die Ergebnisse. Bei den Ergebnissen möchte ich, die Stellen per Checkbox in die engere Wahl übernehmen können und andere Stellen auch verwerfen können, so dass in einem weiteren Loop nicht nochmal diese agenzeigt werden und neue ergänzt werden können. Die Stellencheckliste in direkt im Projektordner als md aktuell und soll dort auch aktualisiert werden können.



11:07






27m 58s lang gearbeitet



Das Stellenradar läuft und ist im Browser geöffnet.
Enthalten sind:
15 geprüfte Stellen mit Treffergenauigkeit
Tabelle, Filter und Standortkarte
Engere Wahl und dauerhaftes Verwerfen
Bearbeitung von Stellencheckliste.md
Neuer Suchlauf über offizielle Karriereportale
Einfacher Neustart über STELLENRADAR_STARTEN.command
Die Quellenbasis umfasst unter anderem Deloitte, EY, adesso, Bosch und appliedAI. Neue automatische Treffer werden zunächst als „vorläufig“ markiert.
Data Analytics Setup Required
This is required before Data Analytics can reliably use your configured sources and any authoritative semantic-layer context you choose to set up. It also gives you a useful overview of the plugin's key functionality.
Reply start to continue.

Stellencheckliste.mdDokument · MDVorschau öffnenÖffnen in



11:35