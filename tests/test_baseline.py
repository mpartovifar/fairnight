import numpy as np
import pandas as pd

from src.baseline import NeighbourhoodMedian


def test_predicts_the_median_of_each_neighbourhood():
    X = pd.DataFrame({"neighbourhood": ["A", "A", "A", "B", "B"]})
    model = NeighbourhoodMedian().fit(X, [10, 20, 30, 100, 200])
    pred = model.predict(pd.DataFrame({"neighbourhood": ["A", "B"]}))
    assert pred.tolist() == [20.0, 150.0]


def test_unseen_neighbourhood_gets_the_global_median():
    X = pd.DataFrame({"neighbourhood": ["A", "B", "B"]})
    model = NeighbourhoodMedian().fit(X, [10, 20, 30])
    assert model.predict(pd.DataFrame({"neighbourhood": ["Z"]})).tolist() == [20.0]
    assert isinstance(model.predict(X), np.ndarray)
