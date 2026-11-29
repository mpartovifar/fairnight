"""Streamlit demo: suggested nightly price for a first-time host's small apartment in central Madrid.

Run from the repo root:  streamlit run app-streamlit/app.py
"""
import json
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

MODELS_DIR = Path(__file__).resolve().parent.parent / "models"
OTHER_AREA = "Somewhere else in Madrid"
MIN_PRICE_EUR = 20  # the model was trained on prices between 20 and 300 EUR

AMENITIES = {
    "has_wifi": "Wi-Fi",
    "has_kitchen": "Kitchen",
    "has_air_conditioning": "Air conditioning",
    "has_heating": "Heating",
    "has_washer": "Washer",
    "has_elevator": "Elevator",
    "has_tv": "TV",
    "has_workspace": "Dedicated workspace",
    "has_dishwasher": "Dishwasher",
    "has_self_check_in": "Self check-in",
}
DEFAULT_ON = {"has_wifi", "has_kitchen"}


@st.cache_resource
def load_artifacts():
    model = joblib.load(MODELS_DIR / "final-model.pkl")
    price_range = json.loads((MODELS_DIR / "prediction-range.json").read_text())
    meta = json.loads((MODELS_DIR / "app-metadata.json").read_text())
    return model, price_range, meta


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
    st.set_page_config(page_title="Madrid nightly price helper", page_icon=":house:", layout="centered")
    model, price_range, meta = load_artifacts()

    st.title("What nightly price should I charge?")
    st.write(
        "For first-time hosts with a **small studio or one-bedroom apartment (up to 2 guests) in central Madrid**, "
        "about a 20-minute walk from Puerta del Sol. The suggestion is based on active, well-rated listings "
        "(September 2026 data)."
    )

    left, right = st.columns(2)
    with left:
        area = st.selectbox("Neighbourhood", list(meta["neighbourhoods"]) + [OTHER_AREA])
        kind = st.radio("Apartment type", ["Studio", "One bedroom"], horizontal=True)
        guests = st.radio("Guests", [1, 2], index=1, horizontal=True)
        beds = st.radio("Beds", [1, 2], horizontal=True)
        bathrooms = st.selectbox("Bathrooms", [1.0, 1.5, 2.0], format_func=lambda x: f"{x:g}")
        property_type = st.selectbox("Property type", meta["property_types"], index=meta["property_types"].index("Entire rental unit"))
        min_nights = st.slider("Minimum nights", 1, 30, 2)
    with right:
        st.write("**Amenities you offer**")
        amenities = {flag: st.checkbox(label, value=flag in DEFAULT_ON) for flag, label in AMENITIES.items()}

    st.divider()

    if area == OTHER_AREA:
        st.error(
            "**This model does not cover that area.** It only works for central Madrid "
            "(Embajadores, Universidad, Palacio, Sol, Cortes and Justicia). "
            "No price is shown because it would be a guess."
        )
        return

    row = build_row(meta, area, kind == "Studio", guests, beds, bathrooms, min_nights, property_type, amenities)
    price = float(model.predict(row)[0])
    low = max(MIN_PRICE_EUR, price + price_range["lower_residual"])
    high = price + price_range["upper_residual"]

    st.subheader("Suggested nightly price")
    c1, c2 = st.columns(2)
    c1.metric("Suggested price", f"{price:.0f} EUR")
    c2.metric("Typical range (80%)", f"{low:.0f} - {high:.0f} EUR")
    st.info(
        "Read this as **a reasonable region, not an exact price**. The range is wide because photos, finishes, "
        "the exact street and your own service also affect what guests will pay."
    )

    with st.expander("How was this calculated, and how reliable is it?"):
        st.markdown(
            f"""
- **Model:** {price_range['model']} trained on about 970 active, well-rated (4+ stars) small apartments within
  1.3 km of Puerta del Sol.
- **Accuracy on unseen listings:** off by about **33 EUR per night on average** (the naive "median of the
  neighbourhood" is off by 36 EUR), so it helps, but only modestly.
- **The range** comes from the model's past errors: 8 in 10 listings fell inside it.
- **What matters most:** a dishwasher, an elevator, the minimum nights and the area's guest location score.
  These are associations, not proof that adding one raises your price.
- **Limits:** central Madrid only, quoted (not final) prices, no photos or reviews, one September 2026 snapshot.
"""
        )


main()
