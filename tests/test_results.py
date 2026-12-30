"""The numbers quoted in the repo must be the ones the code produces."""

import json

import pytest
from _common import ROOT
from evaluate import evaluate

from dpscore.pipeline import Params


def test_committed_metrics_are_current():
    saved = json.loads((ROOT / "results" / "metrics.json").read_text())
    params = Params.load()
    assert saved["params"] == params.to_dict()
    fresh = evaluate("test", params)
    assert fresh["pooled"] == pytest.approx(saved["test"]["pooled"])
    assert fresh["li_mae"] == pytest.approx(saved["test"]["li_mae"])
