"""Smoke tests for the Streamlit app, using the model files committed in models/."""
import json
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
APP = str(ROOT / "app-streamlit" / "app.py")
META = json.loads((ROOT / "models" / "app-metadata.json").read_text())
LANGS = ["en", "es", "de"]


def run_app(lang="en", **changes) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=90).run()
    at.sidebar.selectbox[0].select(lang)
    for key, value in changes.items():
        kinds = (at.selectbox, at.slider, at.checkbox, at.radio, at.number_input)
        widget = next(w for kind in kinds for w in kind if w.key == key)
        widget.select(value) if hasattr(widget, "select") else widget.set_value(value)
    return at.run()


def numbers(text: str) -> list:
    return [int(x) for x in re.findall(r"\d+", text)]


@pytest.mark.parametrize("lang", LANGS)
def test_shows_a_price_with_an_ordered_range_inside_the_trained_band(lang):
    at = run_app(lang)
    assert not at.exception and not at.error
    (price,), (low, high) = (numbers(m.value) for m in at.metric)
    assert 20 <= low <= price <= high <= 300


@pytest.mark.parametrize("lang", LANGS)
def test_an_area_outside_the_centre_is_blocked_with_no_price(lang):
    at = run_app(lang, area="__other__")
    assert not at.exception and len(at.error) == 1 and len(at.metric) == 0
    assert all(name in at.error[0].value for name in META["neighbourhoods"])  # lists the covered areas


def test_language_changes_the_texts_not_the_numbers():
    pages = {lang: run_app(lang) for lang in LANGS}
    assert len({p.title[0].value for p in pages.values()}) == 3
    assert len({tuple(m.value for m in p.metric) for p in pages.values()}) == 1
    for lang, page in pages.items():
        assert "Inside Airbnb" in page.sidebar.caption[0].value, lang


def test_inputs_persist_when_the_language_changes():
    at = run_app("de", area="Sol", has_dishwasher=True)
    before = [m.value for m in at.metric]
    at.sidebar.selectbox[0].select("es").run()
    assert [m.value for m in at.metric] == before


def test_the_model_responds_to_the_inputs():
    plain = [m.value for m in run_app().metric]
    equipped = [m.value for m in run_app(has_dishwasher=True, has_elevator=True).metric]
    assert plain != equipped


@pytest.mark.parametrize("area", list(META["neighbourhoods"]))
def test_every_covered_neighbourhood_works(area):
    at = run_app(area=area)
    assert not at.exception and len(at.metric) == 2


def test_extreme_inputs_stay_inside_the_band():
    at = run_app(min_nights=30, **dict.fromkeys(("has_dishwasher", "has_elevator", "has_tv", "has_washer"), True))
    (price,), (low, high) = (numbers(m.value) for m in at.metric)
    assert 20 <= low <= price <= high <= 300


INDEX = META["market_index_eur"]


def test_the_default_price_level_leaves_the_price_unchanged():
    default = [m.value for m in run_app().metric]
    assert [m.value for m in run_app(level=round(INDEX)).metric] == default


def test_a_higher_price_level_scales_the_price_and_the_range():
    (base_price,), (base_low, base_high) = (numbers(m.value) for m in run_app().metric)
    level = round(INDEX * 1.2)
    (price,), (low, high) = (numbers(m.value) for m in run_app(level=level).metric)
    ratio = level / INDEX
    assert price == pytest.approx(base_price * ratio, abs=1.5)
    assert (high - low) == pytest.approx((base_high - base_low) * ratio, abs=3)  # the range scales too


@pytest.mark.parametrize("level", [60, 400])
def test_extreme_price_levels_stay_inside_the_band(level):
    at = run_app(level=level)
    assert not at.exception
    (price,), (low, high) = (numbers(m.value) for m in at.metric)
    assert 20 <= low <= price <= high <= 300


@pytest.mark.parametrize("lang", LANGS)
def test_the_price_level_control_is_available_in_every_language(lang):
    at = run_app(lang)
    assert len(at.number_input) == 1
    assert str(round(INDEX)) in at.expander[0].caption[0].value

