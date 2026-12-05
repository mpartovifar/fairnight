# Mögliche Fragen mit kurzen Antworten

[English](qa-en.md) | [Español](qa-es.md) | **Deutsch**

Lernnotizen für die Präsentation. Alle Zahlen stammen aus den Projektdateien (`models/`, `MODEL_CARD.md`, die Notebooks). Antworten Sie mit eigenen Worten; der fette Teil ist der eine Satz, den man sich merken sollte.

## Zahlen, die man auswendig kennen sollte

| Was | Wert |
|---|---|
| Inserate in Madrid (roh) | 23.109 |
| Verwendete Inserate | 1.209 (967 Training, 242 Test) |
| Merkmale | 19 |
| Verglichene Modelle | 6 überwachte + Referenz, dazu KMeans |
| Endmodell | LightGBM |
| Testfehler (MAE) | 33,2 EUR (95-%-KI 30,0-36,8) |
| Fehler der Referenz | 36,2 EUR (95-%-KI 32,8-40,1) |
| Gewinn | 3,0 EUR, 8,4 %, Wilcoxon p = 0,008 |
| R2 | etwa 0,13 |
| 80-%-Spanne | im Mittel 118 EUR breit (110 bis 126 EUR je nach vorhergesagtem Preis); deckt 85 % der Testinserate ab |
| Demo | Studio in Embajadores 148 EUR (95-213); mit Geschirrspüler und Aufzug 192 EUR (140-257) |

## Zum Problem und zu den Daten

**1. Warum ist dieses Problem nützlich?**
**Neue Gastgebende kennen den Markt nicht, und ein falscher Preis kostet Buchungen (zu hoch) oder Einnahmen (zu niedrig).** Das Werkzeug gibt vor der Veröffentlichung eine Referenz.

**2. Woher stammen die Daten, und dürfen Sie sie nutzen?**
Von Inside Airbnb, Madrid, Datenstand vom 17. September 2026, Lizenz CC BY 4.0. Ich nenne die Quelle und veröffentliche die Daten nicht erneut; deshalb liegt `data/` nicht im Repository, und das README erklärt den Download.

**3. Warum nur 1.209 von 23.109 Inseraten?**
**Ich habe nur die Gruppe behalten, für die das Werkzeug gedacht ist:** ganze Wohnungen für bis zu 2 Gäste und höchstens 1 Schlafzimmer, aktiv (eine Bewertung im letzten Jahr), mit mindestens 4 Sternen, innerhalb von 1,3 km um die Puerta del Sol und mit einem Preisangebot für bis zu 14 Nächte.

**4. Ist die Auswahl nach Bewertung und Aktivität eine Verzerrung?**
Ja, und sie ist gewollt: **Das Werkzeug soll von Preisen lernen, die funktionieren, nicht von leeren oder vernachlässigten Inseraten.** Die Grenze: Es sagt, was aktive, gut bewertete Inserate verlangen, nicht was ein schlechtes verlangen könnte. Bewertungen wählen die Zeilen aus; sie sind nie Merkmale des Modells.

**5. Warum haben Sie die Preisangebote auf 14 Nächte begrenzt?**
Ein Preis ist das Angebot für einen bestimmten Aufenthalt. Längere Aufenthalte haben oft einen Rabatt, deshalb habe ich Angebote bis 14 Nächte behalten. Der angezeigte Preis ist nicht der tatsächlich gezahlte Preis; das ist eine genannte Grenze.

**6. Haben Sie auf Datenlecks geprüft?**
Ja. **Bewertungen, Gastgeber-Historie und die Spalten des Preisangebots sind ausgeschlossen.** Imputation, Skalierung und Kodierung laufen in jedem Fold der Kreuzvalidierung, und der Test wurde nur einmal am Ende genutzt.

## Zur Methode

**7. Warum Regression, und warum MAE?**
Das Ziel ist ein Preis in Euro, also Regression. **Der MAE ist in Euro pro Nacht, das versteht jeder Gastgebende direkt.** RMSE und R2 sind ergänzende Kennzahlen.

**8. Welche Modelle haben Sie getestet, und warum diese?**
Ridge und KNN (einfach, linear und abstandsbasiert), Random Forest und Gradient Boosting (Bäume), XGBoost und LightGBM (modernes Boosting), dazu eine Referenz (Median des Viertels). Sechs überwachte Modelle, mehr als das Minimum von fünf. Alle nutzen eine Pipeline und GridSearchCV mit 5 Folds.

**9. Warum LightGBM, wenn XGBoost im Test besser war?**
**Ich habe LightGBM per Kreuzvalidierung gewählt, bevor ich den Test geöffnet habe.** Danach den Testsieger zu nehmen, wäre Rosinenpickerei. Die sechs Modelle unterscheiden sich nicht klar (die CV-Intervalle überlappen sich), die Wahl ändert praktisch wenig.

**10. Woher wissen Sie, dass es kein Overfitting gibt?**
Kreuzvalidierung innerhalb einer Pipeline, Hyperparametersuche nur auf den Trainingsdaten und ein Test (242 Inserate), der einmal genutzt wurde. Der Testfehler (33,2) liegt im gleichen Bereich wie der CV-Fehler (37,1; bei nur 242 Testinseraten ist diese Schätzung ungenau), und das Modell schlägt in beiden die Referenz.

**11. Was hat KMeans gebracht?**
Es ist der unüberwachte Teil. **k = 2 mit einer Silhouette von 0,19, also schwache Segmente.** Ich berichte das ehrlich: Der Markt teilt sich nicht in klare Gruppen.

**12. Haben Sie Deep Learning probiert?**
Nein. Bei etwa 970 Zeilen und tabellarischen Merkmalen sind lineare und baumbasierte Modelle die übliche Wahl, ein neuronales Netz würde voraussichtlich nicht helfen.

## Zu den Ergebnissen

**13. Der Gewinn beträgt nur 3 EUR. Lohnt sich das?**
Der Gewinn ist bescheiden. **Das Modell liefert eine Marktreferenz und eine typische Spanne; es liefert keine Genauigkeit auf den Euro.** Die Renditezahl ist nur eine Veranschaulichung (10 EUR Fehlpreis bei etwa 180 Nächten sind rund 1.800 EUR pro Jahr); ich habe nicht gemessen, wie weit neue Gastgebende mit eigenen Schätzungen danebenliegen.

**14. Ist der Gewinn von 3 EUR echt oder Zufall?**
**Ein gepaarter Wilcoxon-Test ergibt p = 0,008.** Die beiden 95-%-Intervalle überlappen sich, aber der gepaarte Test vergleicht beide Modelle auf denselben Inseraten, und das ist der richtige Vergleich.

**15. Warum ist R2 nur 0,13?**
Ein großer Teil des Preises hängt von Dingen ab, die das Werkzeug nicht sieht: Fotos, Ausstattungsqualität, die genaue Straße und der Service der Gastgebenden. Das Signal in den Daten ist schwach (alle Korrelationen mit dem Preis liegen unter 0,25), deshalb messe ich das Modell an einer Referenz und nicht an einem perfekten Wert.

**16. Was bedeutet die Preisspanne?**
Sie ist das 10. bis 90. Perzentil der Out-of-fold-Fehler auf den Trainingsdaten, skaliert mit einer Geraden, die mit dem vorhergesagten Preis wächst. **Sie zielt auf 8 von 10 Inseraten und deckte 85 % der Testinserate ab (95-%-Intervall 80 bis 89 %).** Die Breite folgt dem vorhergesagten Preis, von etwa 110 EUR im untersten bis 126 EUR im obersten Drittel, aber nur wenig, weil der Fehler nur schwach mit dem Preis wächst. Sie ist ein sinnvoller Bereich, kein genauer Preis.

**17. Wo ist das Modell schwächer?**
Es überschätzt günstige und unterschätzt teure Inserate (Spearman 0,85 zwischen Fehler und tatsächlichem Preis), ein typischer Effekt bei schwachem Signal. Der Fehler ist im obersten Drittel der vorhergesagten Preise größer (37,3 gegenüber 31,2 EUR). Die Abdeckung der Spanne ist dort ebenfalls niedriger (83 % gegenüber 88 %), aber die 95-%-Intervalle überlappen sich (73 bis 89 % und 79 bis 93 %), dieser Unterschied ist also nicht gesichert. Nach Gruppen werden Studios im Schnitt um etwa 11 EUR überschätzt.

**18. Erhöhen Geschirrspüler und Aufzug den Preis?**
**Nein, das ist ein Zusammenhang, keine Ursache.** Sie deuten vermutlich auf ein besseres oder saniertes Gebäude hin. Ein zusätzliches Merkmal erhöht Ihren Preis nicht unbedingt, und die Demo weist darauf hin.

**19. Hält das Ergebnis, wenn Sie die Auswahl ändern?**
**Die Schlussfolgerung hält, aber das beste Modell wechselt.** Mit einem strengeren Filter (Bewertung ab 4,5, 1.032 Inserate) schlägt weiterhin jedes Modell die Referenz in der Kreuzvalidierung (39,9 EUR), aber das beste Modell ist nun der Random Forest (35,9 EUR), ein weiteres Zeichen, dass sich die Modelle nicht klar unterscheiden. Im Test dieser Tabelle liegt KNN gleichauf mit der Referenz (36,4 gegenüber 36,3 EUR).

## Zu Demo, Umfang und Ethik

**20. Warum gibt die Demo für "Anderswo in Madrid" keinen Preis aus?**
**Weil das Werkzeug nur dort einen Preis nennt, wo es Belege hat.** Es deckt sechs zentrale Viertel ab; außerhalb würde es raten.

**21. Warum nutzen Sie keine Koordinaten, Bewertungen oder Fotos?**
Neue Gastgebende haben keine Bewertungen, und die Demo kennt nur das Viertel, nicht die genaue Adresse. Fotos nutze ich nicht, weil ich sie nicht abgerufen habe: Sie gehören den Gastgebenden, und die Bedingungen von Airbnb erlauben keinen automatisierten Zugriff. Fotos sind ein möglicher nächster Schritt, nur mit Erlaubnis. Das Ersetzen exakter Koordinaten, Distanzen und Dichte durch die Lage auf Viertelebene erhöhte den Kreuzvalidierungsfehler des Random Forest nur um etwa 0,3 EUR (36,07 auf 36,38; Rauschen etwa 2,2 EUR).

**22. Gibt es ein ethisches oder Fairness-Risiko?**
Ich habe entschieden, Viertel nicht danach zu bewerten, wer dort wohnt: Das wäre Profiling nach Herkunft und kein gültiges Maß für Sicherheit oder Qualität. Das Modell nutzt nur Merkmale des Inserats, keine personenbezogenen Daten. Die Modellkarte nennt Verwendungen außerhalb des Umfangs, etwa automatische Preisgestaltung ohne Kontrolle durch einen Menschen.

**23. Lässt sich das einsetzen?**
Es läuft als Streamlit-App auf einem Laptop, ohne Lizenzkosten. Online-Hosting ist möglich, aber noch nicht getestet. Im Betrieb würde ich die Daten jedes Quartal aktualisieren, damit die Preise dem Markt folgen.

## Zur Zukunft

**24. Was würden Sie mit mehr Zeit tun?**
Auf andere Städte und äußere Bezirke erweitern, die Daten jedes Quartal aktualisieren, Qualitätssignale ergänzen (Ausstattung, Text; Fotos mit Erlaubnis), neben dem Preis auch die Auslastung vorhersagen und die Spanne an das Preisniveau anpassen. Außerdem messen, wie weit neue Gastgebende mit eigenen Schätzungen danebenliegen, um den echten Nutzen zu beziffern.

**25. Was ist die größte Einschränkung?**
**Bescheidene Genauigkeit bei einem kleinen Datensatz aus einer einzigen Momentaufnahme mit angezeigten Preisen, nur für das Zentrum von Madrid.** Es ist eine Referenz für neue Gastgebende, keine Garantie.

## Zur Verallgemeinerung

**26. Funktioniert das Modell in einem Viertel, das es nicht gesehen hat?**
**Teilweise.** Ich habe jeweils ein Viertel zurückgehalten und es mit einem Modell vorhergesagt, das auf den übrigen trainiert wurde. Der Fehler stieg um etwa 2,4 EUR gegenüber einer zufälligen Aufteilung (39,2 gegenüber 36,7 EUR), ein Teil der Leistung des Modells ist also auf die gesehenen Viertel zugeschnitten. Es schlug dennoch eine Referenz ohne Lage um 1,1 EUR (95-%-Intervall 0,2 bis 2,3 EUR, Viertel neu gezogen), und Ridge war dort etwa so gut wie LightGBM. Alle sechs Viertel liegen im Zentrum, das sagt also nichts über äußere Bezirke oder andere Städte.

**27. Hält das Modell über die Zeit?**
**Nicht über Datenstände hinweg.** Ich habe es mit einem früheren Datenstand (Juni 2026) getestet. Das Preisniveau verschob sich in drei Monaten um etwa 30 EUR, ein auf einem Datenstand angepasstes Modell lag also auf dem anderen ungefähr um so viel daneben: Der Fehler betrug 42 bis 50 EUR, gegenüber 32 bis 37 EUR innerhalb eines Datenstands. Es behielt etwas Ranking-Fähigkeit, hatte aber über die Zeit keinen durchgehenden Vorteil gegenüber dem Median des Viertels, und die typische Spanne deckte 57 bis 73 % statt 80 % ab. Die Daten müssen für jeden Datenstand oder jede Saison aktualisiert werden. Rechnet man die Preise mit einem Marktindex des jeweiligen Datenstands um (dem Median der angezeigten Preise aller kleinen ganzen Wohnungen der Datei), verschwindet der größte Teil der Niveauverschiebung: Der mittlere Fehler sinkt auf höchstens 3 EUR und der Fehler auf 36 bis 40 EUR. Danach ist das Modell bei den Juni-Inseraten aber nicht besser als der Median des Viertels und bei neuen September-Inseraten nur 1,0 EUR besser (nicht signifikant). Nur ein früherer Datenstand war nutzbar (die Datei von Dezember 2025 hat keine Preise), ein Vergleich von Jahr zu Jahr wurde also nicht gemacht.

**28. Würden mehr Daten oder ein modelliertes Preisniveau das Modell verbessern?**
**Nur wenig.** Ich habe es getestet. Frühere Datenstände (März und Juni) zum Training hinzuzufügen half nicht eindeutig (32,7 bis 33,2 EUR gegenüber 33,2 EUR), weil die meisten Inserate in jedem Datenstand vorkommen, es also kaum neue Wohnungen gibt. Abstands- und Dichtemerkmale halfen ebenfalls nicht. Die Lernkurve fällt weiter langsam, mehr verschiedene Inserate würden also etwas helfen. Das Preisniveau zu modellieren (den Preis relativ zu einem Marktindex des Datenstands vorherzusagen) beseitigte die Verzerrung zwischen den Datenständen: Der mittlere Fehler sank von bis zu 34 EUR auf höchstens 5 EUR, und die Spanne deckte in sechs von sieben Fällen mehr Inserate ab. Gegenüber einer Referenz, die das Preisniveau ebenfalls kennt, ist der Vorteil des Modells bei ganz neuen Inseraten aber nur 0,4 bis 1,2 EUR (1 bis 3 %) und nicht statistisch signifikant. Das sind explorative Ergebnisse; das veröffentlichte Modell bleibt unverändert.
