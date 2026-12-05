# Preishilfe pro Nacht in Madrid: Projektbericht

[English](report-en.md) | [Español](report-es.md) | **Deutsch**

*Eine Zusammenfassung für den Geschäftsbereich. Die technischen Details stehen in den technischen Folien der Präsentation und in den Notebooks.*

## Zusammenfassung

- **Das Problem:** Wer zum ersten Mal eine Wohnung auf Airbnb vermietet, weiß nicht, welchen Preis er verlangen soll. Ein Preis nach Gefühl ist oft zu hoch (keine Buchungen) oder zu niedrig (liegengelassenes Geld).
- **Was wir gebaut haben:** ein Werkzeug, das einen Preis pro Nacht und eine typische Spanne vorschlägt, für ein kleines Studio oder eine Ein-Zimmer-Wohnung (bis zu 2 Gäste) im Zentrum von Madrid, etwa 20 Gehminuten von der Puerta del Sol entfernt.
- **Wie gut es ist:** Bei Inseraten, die es nie gesehen hatte, liegt der Vorschlag im Durchschnitt etwa **33 EUR pro Nacht** daneben. Den üblichen Preis des Viertels zu raten, liegt 36 EUR daneben. Das Werkzeug ist also etwa **8 % genauer**: eine echte, aber bescheidene Verbesserung.
- **Wie man es liest:** als sinnvollen Bereich, nicht als genauen Preis. Die typische Spanne ist etwa 120 EUR breit.
- **Was es nicht ist:** Es deckt keine anderen Städte oder äußeren Bezirke ab und garantiert keine Buchungen.

## Das Problem

Wer neu vermietet, kennt den Markt nicht. Zwei Fehler sind häufig:

| Fehler | Folge |
|---|---|
| Preis zu hoch | Der Kalender bleibt leer |
| Preis zu niedrig | Es gibt Buchungen, aber Einnahmen gehen verloren |

Erfahrene Gastgebende lernen über Monate durch Ausprobieren. Neue Gastgebende hätten gern vor der Veröffentlichung eine Marktreferenz.

## Wem es hilft und wie

Das Werkzeug ist für **neue Gastgebende** kleiner Wohnungen im Zentrum von Madrid. Sie beschreiben die Wohnung (Viertel, Studio oder ein Schlafzimmer, Betten, Bäder, Mindestaufenthalt und die angebotene Ausstattung) und erhalten einen Preisvorschlag und eine Spanne.

Typische Einsatzfälle:
- den Startpreis eines neuen Inserats festlegen;
- einen Preis nach Gefühl am Markt prüfen;
- sehen, wie Inserate mit Geschirrspüler oder Aufzug bepreist sind.

Das Geschäftsziel sind weniger leere Nächte und weniger liegengelassenes Geld, mit Entscheidungen auf Basis von Daten statt Gefühlen.

## Was wir getan haben

- **Daten:** öffentliche Airbnb-Inserate für Madrid (Inside Airbnb, CC BY 4.0; 23.109 Inserate, erhoben am 17. September 2026) sowie die Standorte der U-Bahn-Stationen aus OpenStreetMap.
- **Woraus das Werkzeug lernt:** 1.209 kleine Wohnungen nahe dem Zentrum, die im letzten Jahr gebucht wurden und von Gästen mit 4 Sternen oder mehr bewertet wurden. Es soll aus Preisen lernen, die funktionieren, nicht aus leeren oder vernachlässigten Inseraten.
- **Was wir bewusst weggelassen haben:** Bewertungen und die Historie der Gastgebenden. Neue haben keine, ein Werkzeug, das sich darauf stützt, würde für die Zielgruppe nicht funktionieren.
- **Wie wir es getestet haben:** Wir haben etwa jedes fünfte Inserat (242 Inserate) zurückgehalten und dem Werkzeug beim Bau nie gezeigt. Alle Genauigkeitswerte unten stammen von diesen unbekannten Inseraten.
- **Fairness:** Wir haben überlegt, Viertel danach zu bewerten, wer dort wohnt, und uns **dagegen** entschieden. Das wäre Profiling nach Herkunft und kein gültiges Maß für Sicherheit oder Qualität.

## Was wir im Markt gefunden haben

Das sind Muster in früheren Inseraten. Sie zeigen Zusammenhänge, keine Ursachen.

- Der typische Preis dieser Wohnungen liegt bei etwa **163 EUR pro Nacht**.
- **Das Viertel zählt:** etwa 151 EUR in Embajadores gegenüber etwa 175 EUR in Cortes.
- **Studios** sind günstiger als Ein-Zimmer-Wohnungen (etwa 154 EUR gegenüber 166 EUR).
- Inserate mit **Geschirrspüler** oder **Aufzug** sind etwa 35 EUR beziehungsweise 22 EUR teurer. Sie deuten vermutlich auf ein besseres oder renoviertes Gebäude hin, ein Nachrüsten erhöht Ihren Preis also nicht unbedingt.
- **Besser bewertete Inserate verlangen mehr** (etwa 142, 158 und 176 EUR von der niedrigsten zur höchsten Bewertungsgruppe), und teurere Inserate werden etwas seltener gebucht.

## Wie genau ist es

| | Durchschnittlicher Fehler pro Nacht |
|---|---|
| Naive Schätzung (üblicher Preis des Viertels) | 36 EUR |
| Unser Werkzeug | 33 EUR |

- Die Verbesserung beträgt etwa 3 EUR pro Nacht. Sie ist statistisch verlässlich, aber klein.
- Die typische Spanne ist etwa 120 EUR breit. Etwa 8 von 10 Inseraten lagen darin.
- Das Werkzeug überschätzt tendenziell günstige und unterschätzt teure Inserate, weil ein großer Teil des Preises von Dingen abhängt, die es nicht sieht: Fotos, Ausstattungsqualität, die genaue Straße und der Service der Gastgebenden.
- Mehrere Modellierungsansätze schnitten fast gleich ab. Wir haben einen gewählt, indem wir nur die Lerndaten genutzt haben, bevor wir die unbekannten Inserate angesehen haben.

## Die Demo

Die Streamlit-Demo gibt es auf Deutsch, Englisch und Spanisch. Drei Beispiele aus dem echten Werkzeug:

| Szenario | Ergebnis |
|---|---|
| Studio in Embajadores, WLAN und Küche | 148 EUR (Spanne 95 bis 213 EUR) |
| Dasselbe, plus Geschirrspüler und Aufzug | 192 EUR (Spanne 140 bis 257 EUR) |
| „Anderswo in Madrid“ | Kein Preis: „Das Modell deckt dieses Gebiet nicht ab“ |

Die Ablehnung im dritten Fall ist gewollt. Das Werkzeug nennt nur dort einen Preis, wo es Belege hat.

## Geschäftlicher Nutzen und Machbarkeit

- **Kosten:** von einer Person mit offenen Daten und Open-Source-Software gebaut, ohne Lizenzkosten. Es läuft auf einem Laptop. Es online zu stellen ist möglich, wurde aber nicht getestet.
- **Veranschaulichung des Nutzens:** Je 10 EUR Fehlpreis bei etwa 180 gebuchten Nächten sind rund 1.800 EUR pro Jahr. Das ist nur eine Veranschaulichung. **Wir haben nicht gemessen, wie weit neue Gastgebende mit eigenen Schätzungen danebenliegen**, deshalb können wir die tatsächliche Ersparnis nicht beziffern.
- **Datenschutz und Erklärbarkeit:** Das Werkzeug nutzt nur Merkmale des Inserats, keine personenbezogenen Daten, und kann zeigen, welche Faktoren am wichtigsten sind.

## Grenzen und Risiken

- **Abdeckung:** nur das Zentrum von Madrid, etwa 1,3 km um die Puerta del Sol.
- **Daten:** etwa 970 Inserate zum Lernen, eine Momentaufnahme (September 2026) und angezeigte statt tatsächlich gezahlte Preise.
- **Genauigkeit:** bescheiden. Das Werkzeug ist eine Marktreferenz, kein Versprechen.
- **Fehlende Informationen:** Fotos, Bewertungstexte und die genaue Straße werden nicht genutzt.
- **Preisangebote:** Einige Preise in den Daten sind Angebote für Aufenthalte von bis zu zwei Wochen, die einen Rabatt enthalten können.
- **Übersetzungen:** Die spanischen und deutschen Texte sollten vor der öffentlichen Nutzung von Muttersprachlern geprüft werden.

## Nächste Schritte

1. Auf andere Städte und äußere Bezirke ausweiten, mit eigenen Daten.
2. Die Daten jedes Quartal aktualisieren, damit die Preise dem Markt folgen.
3. Qualitätssignale wie Ausstattungsqualität und Inseratstext ergänzen; Fotos nur mit Erlaubnis der Rechteinhaber.
4. Neben dem Preis vorhersagen, wie oft ein Inserat gebucht wird.
5. Messen, wie weit neue Gastgebende mit eigenen Preisschätzungen danebenliegen, um den tatsächlichen Nutzen zu beziffern.

## Eine Forschungsrichtung

Über das Produkt hinaus fällt eine Frage auf: **Lässt sich die typische Spanne verlässlicher machen?** Die Spanne folgt jetzt dem vorhergesagten Preis, für günstige etwas schmaler und für teure breiter, doch der Gewinn ist klein, weil das Modell wenig vom Preis erklärt. Ein naheliegender nächster Schritt sind je Segment angepasste Intervalle (konforme Vorhersage), und ein Test, ob sie auch in späteren Monaten und in einer anderen Stadt wie Barcelona hält. Damit würde aus „es funktioniert für das Zentrum von Madrid im September 2026“ ein Beleg dafür, wie weit man ihm vertrauen kann. Das ist künftige Arbeit; Fotos der Wohnungen könnten die Qualität ergänzen, die das Werkzeug heute nicht sieht, aber nur mit Erlaubnis der Rechteinhaber.

## Wo es mehr gibt

- `README-de.md`: wie das Projekt und die Demo ausgeführt werden.
- `docs/`: eine Präsentation (Business und Technik) in drei Sprachen.
- `notebooks/`: Datenquellen, explorative Analyse sowie Training und Auswertung, mit allen Zahlen hinter diesem Bericht.
