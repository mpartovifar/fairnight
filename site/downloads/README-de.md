# Airbnb-Preishilfe für Madrid

[English](readme_detailed.md) | [Español](README-es.md) | **Deutsch**

[![CI](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml/badge.svg)](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml)
[![Pages](https://github.com/mpartovifar/fairnight/actions/workflows/pages.yml/badge.svg)](https://mpartovifar.github.io/fairnight/)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Code-Lizenz](https://img.shields.io/badge/code-MIT-green)
![Dokumenten-Lizenz](https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey)

Ein Machine-Learning-Projekt, das einen Preis pro Nacht mit einer typischen Spanne für eine kleine Wohnung im Zentrum von Madrid vorschlägt.

| | |
|---|---|
| **Projektseite** | <https://mpartovifar.github.io/fairnight/de/index.html> (Deutsch, Englisch, Spanisch) |
| **Live-Demo** | <https://fairnight-6v5dm3nmbp2qjruylb5xrb.streamlit.app/> |
| **Präsentation** | [Deutsch](docs/presentation-de.pptx) · [English](docs/presentation-en.pptx) · [Español](docs/presentation-es.pptx) |
| **Modellkarte** | [MODEL_CARD.md](MODEL_CARD.md) (auf Englisch) |

*Ein unabhängiges Projekt, weder mit Airbnb oder Inside Airbnb verbunden noch von ihnen unterstützt oder gesponsert (siehe [DATA_NOTICE.md](DATA_NOTICE.md), auf Englisch).*

## Zusammenfassung

**Frage.** Neue Gastgebende haben ein kleines Studio oder eine Wohnung mit einem Schlafzimmer für bis zu 2 Gäste im Zentrum von Madrid, etwa 20 Gehminuten von der Puerta del Sol. Welchen Preis pro Nacht sollten sie verlangen, um mit gut bewerteten Inseraten zu konkurrieren?

**Vorgehen.** Öffentliche Inserate von Inside Airbnb (Madrid, 17. September 2026) werden auf diesen Fall gefiltert; es bleiben 1.209 Inserate: 967 zum Trainieren und 242 für einen einzigen abschließenden Test. Sechs Regressionsmodelle und eine Referenz werden mit Parametersuche und Kreuzvalidierung verglichen. Das Endmodell ist LightGBM, per Kreuzvalidierung gewählt, bevor der Testdatensatz genutzt wurde.

**Ergebnis.** Das Modell ist eine bescheidene, aber echte Verbesserung gegenüber der Referenz (dem Median des Viertels). Seine Ausgabe ist ein sinnvoller Bereich, kein genauer Preis.

## Wichtigste Ergebnisse

Einmal ausgewertet an 242 Inseraten, die weder für das Training noch für die Modellwahl genutzt wurden. Der Fehler ist der mittlere absolute Fehler (MAE) in EUR pro Nacht; kleiner ist besser.

| | Test-MAE pro Nacht |
|---|---|
| Endmodell (LightGBM) | **33,2 EUR** (95-%-KI 30,0-36,8) |
| Referenz (Median des Viertels) | 36,2 EUR (95-%-KI 32,8-40,1) |

- Das Modell ist etwa **3,0 EUR (8,4 %) besser** als die Referenz (gepaarter Wilcoxon p = 0,008); R² liegt bei etwa 0,13.
- Sechs Modelle (Ridge, KNN, Random Forest, Gradient Boosting, XGBoost, LightGBM) unterscheiden sich nicht klar; ihre Kreuzvalidierungsintervalle überlappen sich (eine grobe Prüfung, kein formaler Gleichheitstest). XGBoost hat den niedrigsten Testfehler (32,7 EUR), aber LightGBM wurde vorher per Kreuzvalidierung gewählt.
- Geschirrspüler und Aufzug sind die stärksten Signale (Permutationswichtigkeit). Sie stehen vermutlich für die Gebäudequalität; es sind Zusammenhänge, keine Ursachen.
- Die typische 80-%-Spanne ist im Mittel etwa 118 EUR breit (110 EUR im untersten Drittel der vorhergesagten Preise, 126 EUR im obersten) und deckte 85 % der Testinserate ab.

## Daten

| | |
|---|---|
| Quelle | [Inside Airbnb](https://insideairbnb.com/get-the-data/), Madrid, Datenstand vom 17. September 2026 (`last_scraped`-Werte in der Datei: 19. bis 22. September 2026) |
| Lizenz | Creative Commons Namensnennung 4.0 (CC BY 4.0) |
| Umfang | 23.109 Inserate, gefiltert auf 1.209 (967 Training, 242 Test) |
| Auswahl | Ganze Wohnungen für bis zu 2 Gäste und höchstens 1 Schlafzimmer, aktiv im letzten Jahr, mindestens 4 Sterne, innerhalb von 1,3 km um die Puerta del Sol |
| Merkmale | 19: Viertel, Gebietsbewertung, Größe, Mindestaufenthalt, Objekttyp, 10 Ausstattungsmerkmale |
| Nicht als Merkmale genutzt | Bewertungen, Gastgeber-Historie, exakte Koordinaten, Fotos, Text |

Die Daten dürfen nicht erneut veröffentlicht werden, deshalb sind sie **nicht in diesem Repository gespeichert**. Laden Sie diese Dateien von Inside Airbnb herunter und legen Sie sie in `data/raw/` ab:

- [`listings.csv.gz`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/data/listings.csv.gz) (detaillierte Inserate)
- [`reviews.csv.gz`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/data/reviews.csv.gz) (detaillierte Bewertungen)
- [`neighbourhoods.geojson`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/visualisations/neighbourhoods.geojson)
- [`calendar.csv.gz`](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-09-17/data/calendar.csv.gz) (optional, nicht genutzt)

**Filtertrichter.** `python -m src.data_processing` gibt diese Zahlen aus (ebenso das Notebook 02); vergleichen Sie sie mit Ihrem Download. Nutzungsbedingungen: [Datenrichtlinien von Inside Airbnb](https://insideairbnb.com/data-policies/).

| Schritt | Inserate |
|---|---:|
| Inserate in Madrid (roh) | 23.109 |
| Ganze Wohnungen | 16.182 |
| Bis zu 2 Gäste und höchstens 1 Schlafzimmer | 4.716 |
| Mit Preis | 3.864 |
| Preis für einen Aufenthalt von bis zu 14 Nächten | 2.879 |
| Preis zwischen 20 und 300 EUR | 2.674 |
| Nach Entfernen doppelter IDs | 2.674 |
| Mindestens 1 Bewertung im letzten Jahr | 2.437 |
| Bewertung 4,0 oder höher | 2.368 |
| Innerhalb von 1,3 km um die Puerta del Sol (final) | 1.209 |

Für die Zeitprüfung (`python -m src.temporal`, optional) laden Sie außerdem den früheren Datenstand herunter, [`listings.csv.gz` vom 2026-06-20](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-06-20/data/listings.csv.gz), nach `data/raw/snapshots/2026-06-20/`. Ein Datenstand vom 2025-12-14 existiert, aber seine Preisspalte ist leer, er ist also nicht nutzbar. Die Experimente in `experiments/` (optional) nutzen außerdem den Datenstand vom [2026-03-24](https://data.insideairbnb.com/spain/comunidad-de-madrid/madrid/2026-03-24/data/listings.csv.gz), abgelegt in `data/raw/snapshots/2026-03-24/`.

Die Koordinaten der Metrostationen stammen von OpenStreetMap-Mitwirkenden (ODbL), geladen über die Overpass-API:

```
mkdir -p data/raw/metro-stations
curl -A "ml-study-project" -o data/raw/metro-stations/stations.json \
  --data-urlencode 'data=[out:json][timeout:60];(node["station"="subway"](40.30,-3.85,40.55,-3.55););out;' \
  https://overpass-api.de/api/interpreter
```

Nennen Sie Inside Airbnb als Quelle, mit Ort und Erhebungsdatum. Nutzungsbedingungen: [DATA_NOTICE.md](DATA_NOTICE.md) (auf Englisch).

## Methode

1. **Zuerst teilen:** 80 % Training, 20 % Test (Seed 42). Der Test wird nur einmal, am Ende, genutzt.
2. **Pipeline:** Imputation, Skalierung und Kodierung laufen in jedem Fold der Kreuzvalidierung, es entsteht kein Datenleck.
3. **Modelle:** Ridge, KNN, Random Forest, Gradient Boosting, XGBoost und LightGBM, jeweils mit `GridSearchCV` (5-fach, bewertet mit MAE), dazu eine Referenz, die den Median des Viertels vorhersagt. KMeans dient als unüberwachter Teil (k = 2, Silhouette 0,19: schwache Segmente).
4. **Auswertung:** MAE, RMSE und R² auf dem zurückgehaltenen Test, Bootstrap-Konfidenzintervalle, ein gepaarter Wilcoxon-Test gegen die Referenz, Ergebnisse nach Gruppen und Permutationswichtigkeit.

Details und alle Abbildungen stehen in den Notebooks und in der [Modellkarte](MODEL_CARD.md) (auf Englisch).

## Reproduzieren

Python 3.12. Die Versionen der Abhängigkeiten sind in `requirements.txt` festgelegt.

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Mit den Daten in `data/raw/` (siehe Daten), aus dem Stammverzeichnis des Repositorys:

```
python -m src.data_processing   # data/raw -> data/processed
python -m src.training          # trainiert die Modelle, schreibt data/train, data/test und models/
python -m src.evaluation        # bewertet die Modelle mit data/test
python -m src.spatial           # Prüfung mit jeweils einem zurückgehaltenen Viertel
python -m src.temporal          # Prüfung mit eingefrorenem Modell und vorwärts in der Zeit (braucht den früheren Datenstand)
streamlit run app-streamlit/app.py
```

Die trainierten Modelle liegen bereits in `models/`, die Demo läuft also ohne neues Training. Sie braucht nur `models/`, nicht `data/`. Mit `make help` sehen Sie alle Kurzbefehle.

### Tests

```
pip install -r requirements-dev.txt
make check          # ruff, bandit, Datenschutzprüfung und pytest mit Abdeckung
```

Die Tests nutzen kleine synthetische Daten (die echten Daten liegen nicht im Repository) und decken Datenverarbeitung, Referenzmodell, Trainingsfunktionen, Auswertung, die Beispiele der Dokumentation und die App in allen drei Sprachen ab. Ein Ende-zu-Ende-Test führt Datenverarbeitung, Training und Auswertung mit synthetischen Daten aus, mit einer Einstellung pro Modell statt des vollständigen Rasters, und prüft, dass ein zweiter Lauf dieselbe Aufteilung, dieselben Modelle und dieselbe Spanne liefert. Die Daten werden vor dem Speichern und vor dem Training gegen ein Schema geprüft (`src/validation.py`). Die Modelldateien tragen SHA-256-Prüfsummen (`models/SHA256SUMS`), die die Demo und ein CI-Test überprüfen. Die vollständige Parametersuche und die Kommandozeilen-Aufrufe selbst laufen nicht in der CI. Dieselben Prüfungen laufen bei jedem Push in GitHub Actions.

Jeder Trainingslauf schreibt `models/run-metadata.json`: Datenstand und Fingerabdruck (SHA-256), Code-Revision, Paketversionen, Aufteilung, Auswahlregel und, nach `python -m src.evaluation`, die Testkennzahlen. Die hier enthaltenen Modelle wurden trainiert, bevor dieses Protokoll existierte; die Datei entsteht also beim nächsten Training.

## Struktur des Repositorys

```
data/            raw, processed, train, test (Inhalt steht in .gitignore)
notebooks/       01-data-sources, 02-cleaning-eda, 03-training-evaluation
src/             data_processing.py, training.py, evaluation.py, spatial.py, temporal.py, validation.py, artifacts.py, baseline.py, runinfo.py
models/          trained-model-<n>.pkl, final-model.pkl, Ergebnisse der Kreuzvalidierung und des Tests
app-streamlit/   die Demo-App und ihre requirements.txt
tests/           automatische Tests (pytest)
scripts/         Hilfsskripte (Changelog-Generator, Datenschutzprüfung)
docs/            Präsentation (en, es, de), Bericht, Fragen-und-Antworten-Notizen, Tech-Stack
site/            einseitige Projektseite (python site/build.py erzeugt sie neu)
.github/         CI und der GitHub-Pages-Workflow
```

## Grenzen und Ethik

- Nur das Zentrum von Madrid (etwa 1,3 km um die Puerta del Sol). Die Demo gibt außerhalb der sechs abgedeckten Viertel keinen Preis aus.
- Etwa 970 Trainingszeilen, eine Momentaufnahme vom September 2026, angezeigte (nicht realisierte) Preise, keine Fotos oder Bewertungstexte.
- Günstige Inserate werden überschätzt, teure unterschätzt; das Modell ist für Premium-Wohnungen schwächer.
- Bewertungen wählen die Trainingsinserate aus, sind aber nie Merkmale des Modells, weil Neue keine haben.
- Es werden keine personenbezogenen Daten genutzt. Viertel wurden bewusst nicht danach bewertet, wer dort wohnt.
- **Unbekannte Viertel (nur Zentrum):** Wird jeweils ein Viertel zurückgehalten, ist der Fehler etwa 2,4 EUR höher als bei einer zufälligen Aufteilung (39,2 gegenüber 36,7 EUR) und weiterhin 1,1 EUR niedriger als bei einer Referenz ohne Lage. Siehe die [Modellkarte](MODEL_CARD.md) (auf Englisch).
- **Über die Zeit (ein früherer Datenstand, Juni 2026):** Das Preisniveau verschob sich in drei Monaten um etwa 30 EUR, der Fehler lag zwischen den Datenständen bei 42 bis 50 EUR gegenüber 32 bis 37 EUR innerhalb eines Datenstands, und das Modell hatte keinen durchgehenden Vorteil gegenüber dem Median des Viertels. Die typische Spanne deckte 57 bis 73 % statt 80 % ab. Für jeden Datenstand oder jede Saison sollte mit frischen Daten neu trainiert werden. Siehe die [Modellkarte](MODEL_CARD.md) (auf Englisch). Eine Umrechnung mit einem Marktindex des jeweiligen Datenstands (dem Median der angezeigten Preise aller kleinen ganzen Wohnungen der Datei) beseitigt die Niveauverzerrung: Der mittlere Fehler sinkt von etwa 30 EUR auf höchstens 3 EUR, der Fehler auf 36 bis 40 EUR und die Abdeckung der Spanne steigt auf 67 bis 84 %; danach ist das Modell bei Juni-Inseraten aber nicht besser als der Median des Viertels und bei neuen September-Inseraten nur 1,0 EUR besser (nicht signifikant).
- **Mehr Daten und eine Preisniveau-Anpassung (explorativ):** Frühere Datenstände zum Training hinzuzufügen oder Abstands- und Dichtemerkmale zu nutzen, half nicht eindeutig (32,7 bis 33,2 EUR gegenüber 33,2 EUR). Das Preisniveau zu modellieren beseitigt die Verzerrung zwischen den Datenständen (der mittlere Fehler sinkt von bis zu 34 EUR auf höchstens 5 EUR) und erhöht die Abdeckung der Spanne in sechs von sieben Fällen, aber bei ganz neuen Inseraten schlägt das Modell eine niveaubewusste Referenz nur um 0,4 bis 1,2 EUR (1 bis 3 %, nicht signifikant). Das veröffentlichte Modell bleibt unverändert. Siehe die [Modellkarte](MODEL_CARD.md) (auf Englisch).
- **Noch nicht getestet:** ein Vergleich von Jahr zu Jahr und das Gebiet außerhalb des Zentrums. Der Haupttest sind zufällige 20 % eines einzigen Datenstands.
- Die Spanne der Demo hängt vom vorhergesagten Preis ab (etwa 110 EUR breit im untersten Drittel, 126 EUR im obersten; im Mittel 118 EUR). Sie deckte 85 % der Testinserate ab (95-%-Intervall 80 bis 89 %), 88 % im untersten Drittel der vorhergesagten Preise (79 bis 93 %) und 83 % im obersten (73 bis 89 %). Mit dem früheren festen Band lag das oberste Drittel bei 80 %; der Unterschied ist statistisch nicht gesichert. Der Fehler wächst nur schwach mit dem Preis (Korrelation 0,09), das Band kann für bescheidene Inserate daher nicht viel schmaler werden. Siehe die [Modellkarte](MODEL_CARD.md) (auf Englisch).
- **Breiteres Segment (explorativ):** bei einem Radius von 2 bis 3 km, ganz Madrid, bis zu 4 Gästen und 2 Schlafzimmern oder ohne Größenlimit bleibt der Vorsprung vor dem Viertelmedian bei jedem Radius bei etwa 3 EUR (8 %) und steigt auf 4 bis 6 EUR (10 bis 15 %), wenn größere Wohnungen zugelassen werden (nur Kreuzvalidierung). Siehe die [Modellkarte](MODEL_CARD.md) (auf Englisch).
- **Ausstattungsindex per PCA (explorativ):** Ersetzt man die zehn Ausstattungsmerkmale durch 1 bis 3 Hauptkomponenten, wird das Modell schlechter: Kreuzvalidierungsfehler 39,0 bis 39,6 EUR gegenüber 37,3 EUR (Streuung über Seeds 0,2 bis 0,4) und 2 bis 3 EUR schlechter in unbekannten Vierteln. Die erste Komponente ist eine Komfortachse, nicht Geschirrspüler und Aufzug, die das Preissignal tragen. Siehe die [Modellkarte](MODEL_CARD.md) (auf Englisch).

Vorgesehene Nutzung, Verwendungen außerhalb des Umfangs und Ergebnisse nach Gruppen stehen in der [Modellkarte](MODEL_CARD.md) (auf Englisch).

## Dokumentation

| | |
|---|---|
| [Projektseite](https://mpartovifar.github.io/fairnight/de/index.html) | Das ganze Projekt auf einer Seite |
| [Bericht](docs/report-de.md) | Zusammenfassung des Projekts ([English](docs/report-en.md), [Español](docs/report-es.md)) |
| [Fragen und Antworten](docs/qa-de.md) | Kurze Antworten auf mögliche Fragen ([English](docs/qa-en.md), [Español](docs/qa-es.md)) |
| [Modellkarte](MODEL_CARD.md) | Was das Modell tut, Einsatz und Grenzen (auf Englisch) |
| [Datenhinweis](DATA_NOTICE.md) | Quellen, Lizenzen und Nutzungsbedingungen (auf Englisch) |
| [Tech-Stack](docs/tech-stack.md) | Werkzeuge und Bibliotheken (auf Englisch) |
| [ML Test Score](docs/ml-test-score.md) | Selbstbewertung nach dem Google-Raster, mit den Belegen für jeden Test (auf Englisch) |
| [Changelog](CHANGELOG.md) | Änderungsverlauf |

## Zitieren

Siehe [CITATION.cff](CITATION.cff); GitHub zeigt eine Schaltfläche „Cite this repository“. Bitte zitieren Sie auch den Datensatz von Inside Airbnb.

```bibtex
@software{partovifar_fairnight_2026,
  author  = {Partovifar, Michael Arman},
  title   = {Madrid Airbnb Price Helper},
  year    = {2026},
  url     = {https://github.com/mpartovifar/fairnight},
  license = {MIT}
}
```

## Lizenz

Der Code steht unter der MIT-Lizenz (siehe [LICENSE](LICENSE)). Die Dokumente (READMEs, Berichte, Präsentationen, Abbildungen) stehen unter CC BY 4.0 (siehe [LICENSE-DOCS.md](LICENSE-DOCS.md)). Die Daten sind nicht Teil dieses Repositorys und behalten ihre eigene Lizenz (siehe Daten und [DATA_NOTICE.md](DATA_NOTICE.md)).

## Autor

Michael Arman Partovifar · [GitHub](https://github.com/mpartovifar)
