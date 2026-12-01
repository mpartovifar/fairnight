"""Feature policy and training/serving consistency (ML Test Score: Data 4, Data 5 and Monitor 3).

The model may only use what a first-time host knows when listing, and the demo must build exactly the columns
the model was trained on. These tests fail when a banned feature slips in or when the app and the training
code drift apart.
"""
import ast
from pathlib import Path

from src import training as tr
from src import validation as v
from tests.conftest import make_table

ROOT = Path(__file__).resolve().parent.parent
# a new host has none of these, or they identify a listing, a person or a place more finely than the demo can
BANNED_FRAGMENTS = ("review", "host", "quote", "photo", "picture", "url", "latitude", "longitude", "dist_",
                    "density", "amenities_count", "name", "description")
BANNED_EXACT = ("id", "district", tr.TARGET)
DOCUMENTED = {"neighbourhood", "location_score", "property_type", "accommodates", "bedrooms", "is_studio", "beds",
              "bathrooms", "minimum_nights", *v.FLAGS}  # the 19 features listed in MODEL_CARD.md


def model_features() -> set:
    X, _ = tr.split_xy(make_table(n=120))
    return set(X.columns)


def test_the_model_uses_only_the_documented_features():
    features = model_features()
    assert features == DOCUMENTED and len(features) == 19


def test_no_banned_feature_reaches_the_model():
    features = model_features()
    assert not [f for f in features if any(fragment in f for fragment in BANNED_FRAGMENTS)]
    assert not features & set(BANNED_EXACT)


def app_tree():
    return ast.parse((ROOT / "app-streamlit" / "app.py").read_text(encoding="utf-8"))


def assigned_list(tree, name) -> list:
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return [e.value for e in node.value.elts]
    raise AssertionError(f"{name} not found in the app")


def test_the_demo_builds_exactly_the_columns_the_model_was_trained_on():
    tree = app_tree()
    amenity_flags = set(assigned_list(tree, "AMENITY_FLAGS"))
    assert amenity_flags == set(v.FLAGS)  # the same ten amenities, spelled the same way
    build_row = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "build_row")
    row = next(n for n in ast.walk(build_row) if isinstance(n, ast.Dict))
    named = {k.value for k in row.keys if isinstance(k, ast.Constant)}  # the dict also spreads the amenity flags
    assert named | amenity_flags == model_features()
