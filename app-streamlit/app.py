"""Streamlit demo: suggested nightly price for a first-time host's small apartment in central Madrid.

Available in English, Spanish and German (language selector in the sidebar).

Run from the repo root:  streamlit run app-streamlit/app.py
"""
import hashlib
import json
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
OTHER_AREA = "__other__"  # sentinel value of the neighbourhood dropdown
MIN_PRICE_EUR, MAX_PRICE_EUR = 20, 300  # the model was trained on prices between 20 and 300 EUR

AMENITY_FLAGS = [
    "has_wifi", "has_kitchen", "has_air_conditioning", "has_heating", "has_washer",
    "has_elevator", "has_tv", "has_workspace", "has_dishwasher", "has_self_check_in",
]
DEFAULT_ON = {"has_wifi", "has_kitchen"}
LANGUAGES = {"en": "English", "es": "Español", "de": "Deutsch"}

TEXT = {
    "en": {
        "language": "Language", "and": "and",
        "credits": "Data: Inside Airbnb (Madrid, snapshot dated 17 Sep 2026, CC BY 4.0).",
        "title": "What nightly price should I charge?",
        "intro": (
            "For first-time hosts with a **small studio or one-bedroom apartment (up to 2 guests) in central Madrid**, "
            "about a 20-minute walk from Puerta del Sol. The suggestion is based on active, well-rated listings "
            "(September 2026 data)."
        ),
        "neighbourhood": "Neighbourhood", "other_area": "Somewhere else in Madrid",
        "apt_type": "Apartment type", "studio": "Studio", "one_bedroom": "One bedroom",
        "guests": "Guests", "beds": "Beds", "bathrooms": "Bathrooms", "property_type": "Property type",
        "min_nights": "Minimum nights", "amenities": "**Amenities you offer**",
        "amenity": {
            "has_wifi": "Wi-Fi", "has_kitchen": "Kitchen", "has_air_conditioning": "Air conditioning",
            "has_heating": "Heating", "has_washer": "Washer", "has_elevator": "Elevator", "has_tv": "TV",
            "has_workspace": "Dedicated workspace", "has_dishwasher": "Dishwasher", "has_self_check_in": "Self check-in",
        },
        "property": {"Entire rental unit": "Entire rental unit", "Entire loft": "Entire loft",
                     "Entire condo": "Entire condo", "Other": "Other"},
        "blocked": (
            "**This model does not cover that area.** It only works for central Madrid "
            "({areas}). "
            "No price is shown because it would be a guess."
        ),
        "result": "Suggested nightly price", "price": "Suggested price", "range": "Typical range (80%)",
        "note": (
            "Read this as **a reasonable region, not an exact price**. The range is wide because photos, finishes, "
            "the exact street and your own service also affect what guests will pay."
        ),
        "level_title": 'Price level (advanced)', "level_label": 'Median quoted price now (EUR per night)',
        "level_caption": 'The suggestion is at the price level of September 2026: the median quoted price of small entire homes in Madrid was {level} EUR. Prices move with the season (about 30 EUR between June and September 2026). If you know the current level, enter it and the price and the range are scaled by the ratio.',
        "level_help": 'How to measure it: the median quoted price (20 to 300 EUR, stays of up to 14 nights) of all entire homes for up to 2 guests in a fresh Inside Airbnb file for Madrid.',
        "how": "How was this calculated, and how reliable is it?",
        "details": """
- **Model:** {model} trained on about {n} active, well-rated (4+ stars) small apartments within
  1.3 km of Puerta del Sol.
- **Accuracy on unseen listings:** off by about **{mae} EUR per night on average** (the naive "median of the
  neighbourhood" is off by {base} EUR), so it helps, but only modestly.
- **The range** comes from the model's past errors: 8 in 10 listings fell inside it.
- **What matters most:** a dishwasher, an elevator, the minimum nights and the area's guest location score.
  These are associations, not proof that adding one raises your price.
- **Price level:** the suggestion is at the level of the September 2026 snapshot (median quoted price {level} EUR). The level moved by about 30 EUR between June and September, so if you know the current level, enter it under "Price level" and the price and the range are rescaled. Even then, on new listings the model is only slightly better than the neighbourhood median (about 1 EUR, not significant).
- **Limits:** central Madrid only, quoted (not final) prices, no photos or reviews, one September 2026 snapshot.
""",
    },
    "es": {
        "language": "Idioma", "and": "y",
        "credits": "Datos: Inside Airbnb (Madrid, captura fechada el 17 sep 2026, CC BY 4.0).",
        "title": "¿Qué precio por noche debería cobrar?",
        "intro": (
            "Para anfitriones que empiezan, con un **estudio pequeño o un apartamento de un dormitorio (hasta 2 huéspedes) "
            "en el centro de Madrid**, a unos 20 minutos a pie de la Puerta del Sol. La sugerencia se basa en anuncios "
            "activos y bien valorados (datos de septiembre de 2026)."
        ),
        "neighbourhood": "Barrio", "other_area": "En otra zona de Madrid",
        "apt_type": "Tipo de alojamiento", "studio": "Estudio", "one_bedroom": "Un dormitorio",
        "guests": "Huéspedes", "beds": "Camas", "bathrooms": "Baños", "property_type": "Tipo de propiedad",
        "min_nights": "Noches mínimas", "amenities": "**Servicios que ofreces**",
        "amenity": {
            "has_wifi": "Wi-Fi", "has_kitchen": "Cocina", "has_air_conditioning": "Aire acondicionado",
            "has_heating": "Calefacción", "has_washer": "Lavadora", "has_elevator": "Ascensor", "has_tv": "TV",
            "has_workspace": "Zona de trabajo", "has_dishwasher": "Lavavajillas", "has_self_check_in": "Llegada autónoma",
        },
        "property": {"Entire rental unit": "Vivienda completa en alquiler", "Entire loft": "Loft completo",
                     "Entire condo": "Apartamento completo (en comunidad)", "Other": "Otro"},
        "blocked": (
            "**Este modelo no cubre esa zona.** Solo funciona para el centro de Madrid "
            "({areas}). "
            "No se muestra ningún precio porque sería una suposición."
        ),
        "result": "Precio sugerido por noche", "price": "Precio sugerido", "range": "Rango habitual (80 %)",
        "note": (
            "Interprétalo como **una zona razonable, no como un precio exacto**. El rango es amplio porque las fotos, "
            "los acabados, la calle exacta y tu propio servicio también influyen en lo que pagarán los huéspedes."
        ),
        "level_title": 'Nivel de precios (avanzado)', "level_label": 'Mediana actual de precios cotizados (EUR por noche)',
        "level_caption": 'La sugerencia está al nivel de precios de septiembre de 2026: la mediana de los precios cotizados de las viviendas enteras pequeñas de Madrid era {level} EUR. Los precios cambian con la temporada (unos 30 EUR entre junio y septiembre de 2026). Si conoces el nivel actual, introdúcelo y el precio y el rango se escalan por la proporción.',
        "level_help": 'Cómo medirlo: la mediana de los precios cotizados (20 a 300 EUR, estancias de hasta 14 noches) de todas las viviendas enteras para hasta 2 huéspedes en un archivo reciente de Inside Airbnb para Madrid.',
        "how": "¿Cómo se calculó y qué fiabilidad tiene?",
        "details": """
- **Modelo:** {model}, entrenado con unos {n} apartamentos pequeños activos y bien valorados (4+ estrellas)
  a menos de 1,3 km de la Puerta del Sol.
- **Precisión con anuncios no vistos:** se equivoca en promedio unos **{mae} EUR por noche** (el método ingenuo de la
  "mediana del barrio" se equivoca {base} EUR), así que ayuda, pero solo de forma modesta.
- **El rango** viene de los errores pasados del modelo: 8 de cada 10 anuncios cayeron dentro.
- **Lo que más pesa:** lavavajillas, ascensor, noches mínimas y la valoración de ubicación de la zona.
  Son asociaciones, no prueba de que añadir uno suba tu precio.
- **Nivel de precios:** la sugerencia está al nivel de la captura de septiembre de 2026 (mediana de precios cotizados {level} EUR). El nivel se movió unos 30 EUR entre junio y septiembre, así que si conoces el nivel actual, introdúcelo en "Nivel de precios" y el precio y el rango se reescalan. Aun así, en anuncios nuevos el modelo solo es algo mejor que la mediana del barrio (unos 1 EUR, no significativo).
- **Límites:** solo el centro de Madrid, precios cotizados (no finales), sin fotos ni reseñas, una sola captura de septiembre de 2026.
""",
    },
    "de": {
        "language": "Sprache", "and": "und",
        "credits": "Daten: Inside Airbnb (Madrid, Datenstand vom 17. Sep. 2026, CC BY 4.0).",
        "title": "Welchen Preis pro Nacht sollte ich verlangen?",
        "intro": (
            "Für Gastgebende, die zum ersten Mal vermieten, mit einem **kleinen Studio oder einer Ein-Zimmer-Wohnung "
            "(bis zu 2 Gäste) im Zentrum von Madrid**, etwa 20 Gehminuten von der Puerta del Sol entfernt. Der Vorschlag "
            "basiert auf aktiven, gut bewerteten Inseraten (Daten von September 2026)."
        ),
        "neighbourhood": "Stadtviertel", "other_area": "Anderswo in Madrid",
        "apt_type": "Art der Unterkunft", "studio": "Studio", "one_bedroom": "Ein Schlafzimmer",
        "guests": "Gäste", "beds": "Betten", "bathrooms": "Badezimmer", "property_type": "Objekttyp",
        "min_nights": "Mindestaufenthalt (Nächte)", "amenities": "**Angebotene Ausstattung**",
        "amenity": {
            "has_wifi": "WLAN", "has_kitchen": "Küche", "has_air_conditioning": "Klimaanlage",
            "has_heating": "Heizung", "has_washer": "Waschmaschine", "has_elevator": "Aufzug", "has_tv": "Fernseher",
            "has_workspace": "Arbeitsplatz", "has_dishwasher": "Geschirrspüler", "has_self_check_in": "Self-Check-in",
        },
        "property": {"Entire rental unit": "Gesamte Mietwohnung", "Entire loft": "Gesamtes Loft",
                     "Entire condo": "Gesamte Eigentumswohnung", "Other": "Sonstige"},
        "blocked": (
            "**Dieses Modell deckt dieses Gebiet nicht ab.** Es funktioniert nur für das Zentrum von Madrid "
            "({areas}). "
            "Es wird kein Preis angezeigt, weil es nur geraten wäre."
        ),
        "result": "Empfohlener Preis pro Nacht", "price": "Empfohlener Preis", "range": "Typische Spanne (80 %)",
        "note": (
            "Verstehen Sie dies als **einen sinnvollen Bereich, nicht als genauen Preis**. Die Spanne ist groß, weil auch "
            "Fotos, Ausstattungsqualität, die genaue Straße und Ihr eigener Service beeinflussen, was Gäste zahlen."
        ),
        "level_title": 'Preisniveau (erweitert)', "level_label": 'Aktueller Median der angezeigten Preise (EUR pro Nacht)',
        "level_caption": 'Der Vorschlag liegt auf dem Preisniveau von September 2026: Der Median der angezeigten Preise kleiner ganzer Wohnungen in Madrid lag bei {level} EUR. Die Preise ändern sich mit der Saison (etwa 30 EUR zwischen Juni und September 2026). Wenn Sie das aktuelle Niveau kennen, geben Sie es ein; Preis und Spanne werden mit dem Verhältnis umgerechnet.',
        "level_help": 'So messen Sie es: der Median der angezeigten Preise (20 bis 300 EUR, Aufenthalte bis 14 Nächte) aller ganzen Wohnungen für bis zu 2 Gäste in einer frischen Inside-Airbnb-Datei für Madrid.',
        "how": "Wie wurde das berechnet und wie verlässlich ist es?",
        "details": """
- **Modell:** {model}, trainiert mit etwa {n} aktiven, gut bewerteten (ab 4 Sternen) kleinen Wohnungen im Umkreis
  von 1,3 km um die Puerta del Sol.
- **Genauigkeit bei unbekannten Inseraten:** Im Durchschnitt liegt es etwa **{mae} EUR pro Nacht** daneben (die naive
  Methode „Median des Viertels“ liegt {base} EUR daneben) – es hilft also, aber nur bescheiden.
- **Die Spanne** stammt aus den bisherigen Fehlern des Modells: 8 von 10 Inseraten lagen darin.
- **Was am meisten zählt:** Geschirrspüler, Aufzug, Mindestaufenthalt und die Standortbewertung des Viertels.
  Das sind Zusammenhänge, kein Beweis, dass ein zusätzliches Merkmal Ihren Preis erhöht.
- **Preisniveau:** Der Vorschlag liegt auf dem Niveau des Datenstands von September 2026 (Median der angezeigten Preise {level} EUR). Das Niveau verschob sich zwischen Juni und September um etwa 30 EUR; wenn Sie das aktuelle Niveau kennen, geben Sie es unter „Preisniveau“ ein, und Preis und Spanne werden umgerechnet. Auch dann ist das Modell bei neuen Inseraten nur wenig besser als der Median des Viertels (etwa 1 EUR, nicht signifikant).
- **Grenzen:** nur Zentrum von Madrid, angezeigte (nicht endgültige) Preise, keine Fotos oder Bewertungen,
  eine Momentaufnahme vom September 2026.
""",
    },
}


def verified_model(name: str):
    """Load a model file only if its SHA-256 matches models/SHA256SUMS.

    Pickles can run code when loaded, so a changed file must not be opened. (Kept here, not imported from
    src/artifacts.py, so the app stays a self-contained folder when it is deployed.)"""
    sums_file = MODELS_DIR / "SHA256SUMS"
    if not sums_file.is_file():
        raise RuntimeError("models/SHA256SUMS is missing: the model file cannot be verified.")
    sums = {}
    for line in sums_file.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, file_name = line.split("  ", 1)
            sums[file_name.strip()] = digest
    actual = hashlib.sha256((MODELS_DIR / name).read_bytes()).hexdigest()
    if sums.get(name) != actual:
        raise RuntimeError(f"{name} does not match its checksum: it was not loaded.")
    return joblib.load(MODELS_DIR / name)


@st.cache_resource
def load_artifacts():
    model = verified_model("final-model.pkl")
    price_range = json.loads((MODELS_DIR / "prediction-range.json").read_text(encoding="utf-8"))
    meta = json.loads((MODELS_DIR / "app-metadata.json").read_text(encoding="utf-8"))
    test = pd.read_csv(MODELS_DIR / "test-results.csv").set_index("model")["mae_eur"]
    if list(getattr(model, "feature_names_in_", meta["feature_columns"])) != meta["feature_columns"]:
        raise RuntimeError("The model and app-metadata.json disagree about the feature columns.")
    stats = {"n": int(round(meta["n_train"], -1)), "mae": round(test[price_range["model"]]),
             "base": round(test["baseline-neighbourhood-median"]),
             "level": round(meta.get("market_index_eur", 0))}
    return model, price_range, meta, stats


def band(price_range: dict, price: float) -> tuple:
    """Typical range around a predicted price. Same formula as src/prediction_range.py, copied so that this file
    runs on its own: the half-width follows the model's past errors at that price (older range files without
    the scale keys fall back to the fixed band)."""
    if "scale_slope" not in price_range:
        return price + price_range["lower_residual"], price + price_range["upper_residual"]
    scale = max(price_range["scale_slope"] * price + price_range["scale_intercept"], price_range["scale_floor"])
    return price + price_range["lower_z"] * scale, price + price_range["upper_z"] * scale


def level_scale(level, index) -> float:
    """Factor that moves a price from the training snapshot's level to the level the user entered.

    The index is the median quoted price of all small entire homes in a snapshot (see src/data_processing.py,
    market_index). The default input is the rounded training index and must leave the price untouched."""
    if not index or level is None or level == round(index):
        return 1.0
    return float(level) / float(index)


def build_row(meta: dict, neighbourhood: str, studio: bool, guests: int, beds: int, bathrooms: float,
              min_nights: int, property_type: str, amenities: dict) -> pd.DataFrame:
    row = {
        "neighbourhood": neighbourhood,
        "location_score": meta["neighbourhoods"][neighbourhood],
        "property_type": property_type,
        "accommodates": guests,
        "bedrooms": 0 if studio else 1,
        "is_studio": int(studio),
        "beds": beds,
        "bathrooms": bathrooms,
        "minimum_nights": min_nights,
        **{flag: int(on) for flag, on in amenities.items()},
    }
    return pd.DataFrame([row])[meta["feature_columns"]]


def main():
    st.set_page_config(page_title="Madrid nightly price", page_icon=":house:", layout="centered")
    model, price_range, meta, stats = load_artifacts()

    lang = st.sidebar.selectbox("Language / Idioma / Sprache", list(LANGUAGES), format_func=LANGUAGES.get, key="lang")
    t = TEXT[lang]
    st.sidebar.caption(t["credits"])

    st.title(t["title"])
    st.write(t["intro"])

    # Widget values are language-independent keys; format_func only translates the labels.
    left, right = st.columns(2)
    with left:
        area = st.selectbox(t["neighbourhood"], [*meta["neighbourhoods"], OTHER_AREA],
                            format_func=lambda a: t["other_area"] if a == OTHER_AREA else a, key="area")
        kind = st.radio(t["apt_type"], ["studio", "one_bedroom"], format_func=t.get, horizontal=True, key="kind")
        guests = st.radio(t["guests"], [1, 2], index=1, horizontal=True, key="guests")
        beds = st.radio(t["beds"], [1, 2], horizontal=True, key="beds")
        bathrooms = st.selectbox(t["bathrooms"], [1.0, 1.5, 2.0], format_func=lambda x: f"{x:g}", key="bathrooms")
        types = meta["property_types"]
        property_type = st.selectbox(t["property_type"], types, index=types.index("Entire rental unit"),
                                     format_func=lambda p: t["property"].get(p, p), key="ptype")
        min_nights = st.slider(t["min_nights"], 1, 30, 2, key="min_nights")
    with right:
        st.write(t["amenities"])
        amenities = {flag: st.checkbox(t["amenity"][flag], value=flag in DEFAULT_ON, key=flag) for flag in AMENITY_FLAGS}

    index = meta.get("market_index_eur")
    level = None
    if index:
        with st.expander(t["level_title"]):
            st.caption(t["level_caption"].format(level=round(index)))
            level = st.number_input(t["level_label"], min_value=60, max_value=400, value=round(index), step=1,
                                    help=t["level_help"], key="level")

    st.divider()

    if area == OTHER_AREA:
        areas = list(meta["neighbourhoods"])
        st.error(t["blocked"].format(areas=", ".join(areas[:-1]) + f" {t['and']} " + areas[-1]))
        return

    row = build_row(meta, area, kind == "studio", guests, beds, bathrooms, min_nights, property_type, amenities)
    scale = level_scale(level, index)  # 1.0 unless the user entered another price level
    # keep everything inside the price band the model was trained on, with low <= price <= high
    raw = float(model.predict(row)[0])  # at the price level of the training snapshot
    price = min(max(raw * scale, MIN_PRICE_EUR), MAX_PRICE_EUR)
    band_low, band_high = band(price_range, raw)  # the range is built at that level, then rescaled with the price
    low = min(price, max(MIN_PRICE_EUR, band_low * scale))
    high = max(price, min(MAX_PRICE_EUR, band_high * scale))

    st.subheader(t["result"])
    c1, c2 = st.columns(2)
    c1.metric(t["price"], f"{price:.0f} EUR")
    c2.metric(t["range"], f"{low:.0f} - {high:.0f} EUR")
    st.info(t["note"])

    with st.expander(t["how"]):
        st.markdown(t["details"].format(model=price_range["model"], **stats))


main()
