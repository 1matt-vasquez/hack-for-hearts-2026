import pandas as pd
import pytest

from app.core.data import load_sample_tables
from app.core.insights import agreement, hotspots, rate_by_group, trend, wilson


@pytest.fixture(scope="module")
def strep():
    return load_sample_tables()["strep_a_tests"]


def test_wilson_known():
    low, high = wilson(8, 10)
    assert round(low, 3) == 0.490
    assert round(high, 3) == 0.943


def test_wilson_zero_n():
    assert wilson(0, 0) == (0.0, 0.0)


def _two_by_two(tp, fn, fp, tn):
    quick = ["Positive"] * tp + ["Negative"] * fn + ["Positive"] * fp + ["Negative"] * tn
    ref = ["Positive"] * (tp + fn) + ["Negative"] * (fp + tn)
    return pd.DataFrame({"quick": quick, "ref": ref})


def test_agreement_hand_2x2():
    out = agreement(_two_by_two(45, 5, 3, 47), "quick", "ref")
    assert (out["tp"], out["fn"], out["fp"], out["tn"], out["n"]) == (45, 5, 3, 47, 100)
    assert out["sensitivity"][0] == pytest.approx(0.90)
    assert out["specificity"][0] == pytest.approx(0.94)
    assert out["agreement"][0] == pytest.approx(0.92)
    assert out["ppv"][0] == pytest.approx(45 / 48)
    low, high = out["sensitivity"][1:]
    assert low < 0.90 < high


def test_agreement_zero_denominator():
    df = pd.DataFrame({"quick": ["Negative", "Positive"], "ref": ["Negative", "Negative"]})
    out = agreement(df, "quick", "ref")
    assert out["sensitivity"] is None
    assert out["specificity"][0] == pytest.approx(0.5)


def test_agreement_skips_blanks(strep):
    out = agreement(strep, "poc_result", "lab_result")
    assert out["n"] == strep["lab_result"].notna().sum()


def test_rate_by_group_flags_min_n():
    df = pd.DataFrame(
        {"place": ["A"] * 5 + ["B"] * 100, "result": ["Positive"] * 5 + ["Negative"] * 100}
    )
    out = rate_by_group(df, "place", "result", min_n=10).set_index("group")
    assert out.loc["A", "rate"] == 1.0
    assert not out.loc["A", "flagged"]
    assert list(out.columns) == ["n", "positives", "rate", "rate_low", "rate_high", "flagged"]


def test_rate_by_group_custom_positive():
    df = pd.DataFrame({"g": ["x", "x", "y"], "o": ["High", "Low", "High"]})
    out = rate_by_group(df, "g", "o", positive="High", min_n=1).set_index("group")
    assert out.loc["x", "rate"] == 0.5


def test_hotspots_on_sample(strep):
    rates = rate_by_group(strep, "community", "lab_result")
    overall = rates["positives"].sum() / rates["n"].sum()
    hot = hotspots(rates, overall)
    assert {"Community 03", "Community 08"} <= set(hot["group"])
    assert len(hot) <= 4


def test_trend_monthly(strep):
    out = trend(strep, "test_date", "lab_result")
    assert list(out.columns) == ["period", "n", "positives", "rate"]
    assert len(out) == 12
    assert out["n"].sum() == strep["lab_result"].notna().sum()


def test_trend_none_without_dates(strep):
    assert trend(strep, None, "lab_result") is None
    bad = pd.DataFrame({"d": ["soon", "later"], "o": ["Yes", "No"]})
    assert trend(bad, "d", "o") is None


def test_hotspots_none_when_overall_rate_is_zero():
    rates = pd.DataFrame(
        {
            "group": ["A", "B"],
            "n": [50, 50],
            "positives": [0, 0],
            "rate": [0.0, 0.0],
            "rate_low": [0.0, 0.0],
            "rate_high": [0.07, 0.07],
            "flagged": [False, False],
        }
    )
    assert hotspots(rates, 0.0).empty
