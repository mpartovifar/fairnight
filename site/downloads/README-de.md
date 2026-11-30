# Airbnb-Preishilfe für Madrid

[English](README.md) | [Español](README-es.md) | **Deutsch**

[![CI](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml/badge.svg)](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml)
[![Pages](https://github.com/mpartovifar/fairnight/actions/workflows/pages.yml/badge.svg)](https://mpartovifar.github.io/fairnight/)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Code-Lizenz](https://img.shields.io/badge/code-MIT-green)
![Dokumenten-Lizenz](https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey)

Ein Machine-Learning-Projekt, das einen Preis pro Nacht mit einer typischen Spanne für eine kleine Wohnung im Zentrum von Madrid vorschlägt.

| | |
|---|---|
| **Projektseite** | <https://mpartovifar.github.io/fairnight/de/index.html> (Deutsch, Englisch, Spanisch) |
| **Live-Demo** | <https://fairnight-mmom3wkdvxddsuf2wmmb5h.streamlit.app/> |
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
- Sechs Modelle (Ridge, KNN, Random Forest, Gradient Boosting, XGBoost, LightGBM) sind statistisch gleichauf; ihre Kreuzvalidierungsintervalle überlappen sich. XGBoost hat den niedrigsten Testfehler (32,7 EUR), aber LightGBM wurde vorher per Kreuzvalidierung gewählt.
- Geschirrspüler und Aufzug sind die stärksten Signale (Permutationswichtigkeit). Sie stehen vermutlich für die Gebäudequalität; es sind Zusammenhänge, keine Ursachen.
- Die typische 80-%-Spanne ist etwa 118 EUR breit und deckte 85 % der Testinserate ab.

## Daten

| | |
|---|---|
| Quelle | [Inside Airbnb](https://insideairbnb.com/get-the-data/), Madrid, erhoben am 17. September 2026 |
| Lizenz | Creative Commons Namensnennung 4.0 (CC BY 4.0) |
| Umfang | 23.109 Inserate, gefiltert auf 1.209 (967 Training, 242 Test) |
| Auswahl | Ganze Wohnungen für bis zu 2 Gäste und höchstens 1 Schlafzimmer, aktiv im letzten Jahr, mindestens 4 Sterne, innerhalb von 1,3 km um die Puerta del Sol |
| Merkmale | 19: Viertel, Gebietsbewertung, Größe, Mindestaufenthalt, Objekttyp, 10 Ausstattungsmerkmale |
| Nicht als Merkmale genutzt | Bewertungen, Gastgeber-Historie, exakte Koordinaten, Fotos, Text |

Die Daten dürfen nicht erneut veröffentlicht werden, deshalb sind sie **nicht in diesem Repository gespeichert**. Laden Sie diese Dateien von Inside Airbnb herunter und legen Sie sie in `data/raw/` ab:

- `listings.csv.gz` (detaillierte Inserate)
- `reviews.csv.gz` (detaillierte Bewertungen)
- `neighbourhoods.geojson`
- `calendar.csv.gz` (optional, nicht genutzt)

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
streamlit run app-streamlit/app.py
```

Die trainierten Modelle liegen bereits in `models/`, die Demo läuft also ohne neues Training. Sie braucht nur `models/`, nicht `data/`. Mit `make help` sehen Sie alle Kurzbefehle.

### Tests

```
pip install -r requirements-dev.txt
make check          # ruff, bandit, Datenschutzprüfung und pytest mit Abdeckung
```

Die Tests nutzen kleine synthetische Daten (die echten Daten liegen nicht im Repository) und decken Datenverarbeitung, Referenzmodell, Trainingsfunktionen, Auswertung, die Beispiele der Dokumentation und die App in allen drei Sprachen ab. Die Kommandozeilen-Einstiegspunkte und die vollständige Parametersuche sind nicht abgedeckt. Dieselben Prüfungen laufen bei jedem Push in GitHub Actions.

## Struktur des Repositorys

```
data/            raw, processed, train, test (Inhalt steht in .gitignore)
notebooks/       01-data-sources, 02-cleaning-eda, 03-training-evaluation
src/             data_processing.py, training.py, evaluation.py, baseline.py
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
