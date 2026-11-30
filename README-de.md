# Preishilfe für Airbnb in Madrid

[English](README.md) | [Español](README-es.md) | **Deutsch**

![CI](https://github.com/mpartovifar/fairnight/actions/workflows/ci.yml/badge.svg)

**Frage:** Ich vermiete zum ersten Mal ein kleines Studio oder eine Ein-Zimmer-Wohnung für bis zu 2 Gäste im Zentrum von Madrid (etwa 20 Gehminuten von der Puerta del Sol entfernt). Welchen Preis pro Nacht sollte ich verlangen, um mit gut bewerteten Inseraten zu konkurrieren?

Ein Machine-Learning-Projekt, das einen datenbasierten Preis pro Nacht (mit einer typischen Spanne) vorschlägt, damit neue Gastgebende ihre Unterkunft weder zu teuer noch zu billig anbieten. Es enthält eine Streamlit-Demo auf Englisch, Spanisch und Deutsch.

*Ein unabhängiges Projekt, weder mit Airbnb noch mit Inside Airbnb verbunden, noch von ihnen unterstützt oder gesponsert (siehe [DATA_NOTICE.md](DATA_NOTICE.md), auf Englisch).*

## Ergebnisse

Trainiert mit etwa 970 aktiven, gut bewerteten (ab 4 Sternen) kleinen Wohnungen; einmalig mit 242 unbekannten Inseraten ausgewertet.

| | Test-MAE pro Nacht |
|---|---|
| Endgültiges Modell (LightGBM) | **33,2 EUR** (95-%-KI 30,0-36,8) |
| Referenz (Medianpreis des Viertels) | 36,2 EUR (95-%-KI 32,8-40,1) |

- Das Modell ist etwa **3,0 EUR (8,4 %) besser** als die Referenz (gepaarter Wilcoxon-Test p = 0,008); das R2 liegt bei etwa 0,13.
- Sechs Modelle (Ridge, KNN, Random Forest, Gradient Boosting, XGBoost, LightGBM) sind statistisch gleichauf; LightGBM wurde per Kreuzvalidierung gewählt, bevor der Testdatensatz angesehen wurde.
- Geschirrspüler und Aufzug sind die stärksten Signale (vermutlich Hinweise auf die Gebäudequalität, keine Ursachen).
- Die 80-%-Spanne ist breit (etwa 118 EUR): Das Ergebnis ist als sinnvoller Bereich zu verstehen, nicht als genauer Preis.

## Grenzen

- Nur das Zentrum von Madrid (etwa 1,3 km um die Puerta del Sol); andere Städte und äußere Bezirke folgen später. Die Demo gibt außerhalb der sechs abgedeckten Viertel keinen Preis aus.
- Etwa 970 Trainingszeilen, eine Momentaufnahme vom September 2026, angezeigte (nicht realisierte) Preise, keine Fotos und keine Bewertungstexte.
- Bewertungen werden zur Auswahl der Trainingsinserate und in der explorativen Analyse genutzt, nie als Merkmale des Modells (neue Gastgebende haben keine).

## Daten

Quelle: [Inside Airbnb](https://insideairbnb.com/get-the-data/), Madrid, Stand 17. September 2026. Lizenz: Creative Commons Namensnennung 4.0 (CC BY 4.0); bitte Inside Airbnb als Quelle mit Ort und Erhebungsdatum nennen. Die Daten dürfen nicht neu veröffentlicht werden, deshalb liegen sie nicht in diesem Repository. Die Nutzungsbedingungen stehen in [DATA_NOTICE.md](DATA_NOTICE.md) (auf Englisch).

Die Daten liegen nicht in diesem Repository. Laden Sie diese Dateien herunter und legen Sie sie in `data/raw/` ab:
- `listings.csv.gz` (detaillierte Inserate)
- `reviews.csv.gz` (detaillierte Bewertungen)
- `neighbourhoods.geojson`
- `calendar.csv.gz` (optional, wird nicht verwendet)

Koordinaten der U-Bahn-Stationen: OpenStreetMap-Mitwirkende (ODbL), über die Overpass-API nach `data/raw/metro-stations/stations.json` geladen:

```
mkdir -p data/raw/metro-stations
curl -A "ml-study-project" -o data/raw/metro-stations/stations.json \
  --data-urlencode 'data=[out:json][timeout:60];(node["station"="subway"](40.30,-3.85,40.55,-3.55););out;' \
  https://overpass-api.de/api/interpreter
```

## Einrichtung

Python 3.12.

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Ausführen

Im Hauptverzeichnis des Repositorys:

```
python -m src.data_processing   # data/raw -> data/processed
python -m src.training          # trainiert die Modelle, schreibt data/train, data/test und models/
python -m src.evaluation        # bewertet die Modelle mit data/test
streamlit run app-streamlit/app.py
```

Die trainierten Modelle liegen bereits in `models/`, die App läuft also ohne erneutes Training (sie braucht nur `models/`, nicht `data/`).

## Tests

```
pip install -r requirements-dev.txt
ruff check .
bandit -q -r src app-streamlit scripts -ll
pytest --cov=src
```

Oder alles auf einmal: `make check` (`make help` listet alle Ziele: `data`, `train`, `evaluate`, `app`, `test`, `lint`, `security`, `privacy`, `changelog`).

Die Tests verwenden kleine synthetische Daten (die echten Daten liegen nicht im Repository) und decken Datenverarbeitung, Referenzmodell, Trainingsfunktionen, Auswertung, die Beispiele der Dokumentation und die App in allen drei Sprachen ab. Die Abdeckung zeigt `pytest --cov=src` und das CI-Protokoll. Die Kommandozeilen-Einstiegspunkte und die vollständige Hyperparametersuche sind nicht abgedeckt. Dieselben Prüfungen laufen bei jedem Push in GitHub Actions (`.github/workflows/ci.yml`).

## Struktur

- `data/`: `raw`, `processed`, `train`, `test` (Inhalt von git ignoriert)
- `notebooks/`: `01-data-sources`, `02-cleaning-eda`, `03-training-evaluation`
- `src/`: `data_processing.py`, `training.py`, `evaluation.py`, `baseline.py`
- `tests/`: automatische Tests (pytest)
- `MODEL_CARD.md`: was das Modell tut, vorgesehene Nutzung, Ergebnisse nach Gruppen und Grenzen (auf Englisch)
- `scripts/`: Hilfsskripte (Changelog-Generator)
- `models/`: `trained-model-<n>.pkl`, `final-model.pkl`, Ergebnisse der Kreuzvalidierung und des Tests
- `app-streamlit/`: die Demo-App und ihre `requirements.txt`
- `docs/`: eine Präsentation (Business und Technik) auf Deutsch, Englisch und Spanisch (`presentation-<Sprache>.pptx`) und einen Business-Bericht ([English](docs/report-en.md), [Español](docs/report-es.md), [Deutsch](docs/report-de.md))
- `site/`: einseitige Website auf Deutsch, Englisch und Spanisch mit dem ganzen Projekt (`python site/build.py` erzeugt sie neu; `site/index.html` öffnen)
- `docs/tech-stack.md`: die verwendeten Werkzeuge und Bibliotheken (auf Englisch)

## Zitieren

Siehe `CITATION.cff` (GitHub zeigt eine Schaltfläche „Cite this repository“). Bitte zitieren Sie auch den Datensatz von Inside Airbnb; das Modell wird in [MODEL_CARD.md](MODEL_CARD.md) beschrieben (auf Englisch); Quellen und Nutzungsbedingungen stehen in [DATA_NOTICE.md](DATA_NOTICE.md) (auf Englisch). Das Änderungsprotokoll steht in [CHANGELOG.md](CHANGELOG.md).

## Lizenz

Der Code steht unter der MIT-Lizenz (siehe `LICENSE`). Die Dokumente (READMEs, Berichte, Präsentationen, Abbildungen) stehen unter CC BY 4.0 (siehe `LICENSE-DOCS.md`). Die Daten sind nicht Teil dieses Repositorys und behalten ihre eigene Lizenz (siehe Daten und `DATA_NOTICE.md`).
