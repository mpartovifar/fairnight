"""Checks that the model card's code example runs and that its numbers match the result files."""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CARD = (ROOT / "MODEL_CARD.md").read_text()


def test_model_card_code_example_runs(monkeypatch, capsys):
    code = re.search(r"```python\n(.*?)```", CARD, re.S).group(1)
    monkeypatch.chdir(ROOT)
    exec(compile(code, "MODEL_CARD.md", "exec"), {})  # our own documentation example
    out = capsys.readouterr().out
    price = int(re.search(r"suggested price: (\d+) EUR", out).group(1))
    assert 20 <= price <= 300


def test_model_card_overall_numbers_match_the_result_files():
    test = pd.read_csv(ROOT / "models" / "test-results.csv").set_index("model")
    final = (ROOT / "models" / "prediction-range.json").read_text()
    name = re.search(r'"model": "([^"]+)"', final).group(1)
    assert f"**{test.loc[name, 'mae_eur']:.1f}**" in CARD
    assert f"| Baseline (neighbourhood median) | {test.loc['baseline-neighbourhood-median', 'mae_eur']:.1f} |" in CARD


def test_model_card_group_table_matches_the_group_results():
    groups = pd.read_csv(ROOT / "models" / "test-by-group.csv")
    studio = groups[groups["group"] == "studio"].iloc[0]
    line = next(row for row in CARD.splitlines() if row.startswith("| Studio |"))
    n, mae, bias, cover = int(studio["n"]), studio["mae_eur"], studio["bias_eur"], studio["range_coverage"]
    expected = f"| {n} | {mae:.1f} | {bias:+.1f} | {cover:.0%} |"
    assert expected in line
