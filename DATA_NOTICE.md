# Data notice

This repository does **not** contain the raw data files. It contains code, trained models, small result tables and documents. This notice says where the data comes from and what you may do with it.

**Independence:** this is an independent project. It is not affiliated with, endorsed by or sponsored by Airbnb, Inc. or Inside Airbnb. "Airbnb" is a trademark of its owner and is used here only to describe where the data comes from.

## Sources

| Data | Provider | Licence | How it is used |
|---|---|---|---|
| Listings, reviews (dates only), neighbourhood boundaries for Madrid, collected 17 September 2026 | [Inside Airbnb](https://insideairbnb.com/get-the-data/) | Creative Commons Attribution 4.0 (CC BY 4.0) | Training data, exploratory analysis, maps |
| Listings (price, location, features) for Madrid, snapshot dated 20 June 2026 | [Inside Airbnb](https://insideairbnb.com/get-the-data/) | Creative Commons Attribution 4.0 (CC BY 4.0) | Time check only (`src/temporal.py`); not used to train the model |
| Metro station coordinates for Madrid | OpenStreetMap contributors, via the Overpass API | Open Database Licence (ODbL) | Exploratory analysis only; the final model does not use it |

## How the data is used

- **Credit the source.** Inside Airbnb is named as the provider, with the location, the collection date and a link, in the READMEs, the reports, the decks and the app sidebar. Formal citations are in `CITATION.cff`.
- **Do not republish the data.** Inside Airbnb asks users not to republish its data, so `data/` is gitignored and the READMEs tell you how to download the files yourself. Download them once, not on every run.
- **Take only what you need.** The project uses the detailed listings file, the reviews file (dates only), the neighbourhood boundaries and the metro stations. The calendar file is not used.
- **Derived material.** The trained models, result tables and documents in this repo are derived from the data. They are released under the licences in `LICENSE` (code) and `LICENSE-DOCS.md` (documents), with the attribution above. The data was filtered, transformed and aggregated; the READMEs and notebooks describe the changes.
- **One model file stores training rows.** `models/trained-model-2.pkl` (k-nearest neighbours) contains a transformed copy of the 967 training rows: 30 numeric features and the price, with no listing identifiers, names, coordinates, URLs or text. Every k-nearest-neighbours model must keep its training data. It is a derived, de-identified adaptation, shared under the CC BY attribution above. The other six model files do not store row-level data. If you prefer not to redistribute it, delete that file and run `python -m src.training` to regenerate it locally.

## Third-party material

- **OpenStreetMap:** metro station locations, © OpenStreetMap contributors, ODbL (<https://www.openstreetmap.org/copyright>). Used in the exploratory analysis only; the station data itself is not in this repository.
- **Icons in the decks:** Font Awesome Free (<https://fontawesome.com>), icons licensed CC BY 4.0, used through the `react-icons` package and embedded as images. They are not covered by this repository's licences.

## What we did not do

- **No photos.** The data contains picture URLs, but we never fetched the pictures. They are hosted on Airbnb's servers and belong to the hosts; the CC BY licence covers the tabular data, not the images, and Airbnb's terms ban automated access.
- **No personal data in the model.** Host names and other host details present in the raw files are not used. The model uses only characteristics of the listing and its neighbourhood.
- **No judgement of areas by who lives there.** We deliberately did not rate neighbourhoods by residents' origin; that would be profiling and not a valid measure of safety or quality.

## Limits of the data

One snapshot (September 2026), quoted prices (for stays of up to 14 nights) rather than prices actually paid, and listings that were active and well rated. See the READMEs and the reports for the consequences.
