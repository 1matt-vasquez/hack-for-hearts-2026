import pandas as pd
import pytest

from app.core.insights import agreement, rate_by_group, trend, wilson


@pytest.fixture(scope="module")
def strep(trial_joined):
    return trial_joined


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


def test_agreement_skips_blanks(trial_tables):
    poct = trial_tables["gas_tests"].query("test_type == 'PoCT'")
    detected = "Strep A detected"
    out = agreement(poct, "result_1", "lab_culture_result", detected, detected)
    assert out["n"] == poct["lab_culture_result"].notna().sum()
    assert out["sensitivity"][0] > 0.9


def test_rate_by_group_hides_small_numbers():
    df = pd.DataFrame(
        {"place": ["A"] * 5 + ["B"] * 100, "result": ["Positive"] * 5 + ["Negative"] * 100}
    )
    out = rate_by_group(df, "place", "result", min_n=10).set_index("group")
    assert bool(out.loc["A", "suppressed"]) and not bool(out.loc["B", "suppressed"])
    assert out.loc["A", "n"] == 5
    assert list(out.columns) == ["n", "positives", "rate", "rate_low", "rate_high", "suppressed"]


def test_rate_by_group_is_alphabetical_not_ranked(strep):
    """Ground rule: no scoring or ranking of communities. Places come back in name order."""
    rates = rate_by_group(strep, "community", "result")
    assert list(rates["group"]) == sorted(rates["group"])
    assert "flagged" not in rates.columns


def test_rate_by_group_custom_positive():
    df = pd.DataFrame({"g": ["x", "x", "y"], "o": ["High", "Low", "High"]})
    out = rate_by_group(df, "g", "o", positive="High", min_n=1).set_index("group")
    assert out.loc["x", "rate"] == 0.5


def test_trend_monthly(strep):
    out = trend(strep, "visit_date", "result")
    assert list(out.columns) == ["period", "n", "positives", "rate"]
    assert len(out) == 36  # Jan 2023 to Dec 2025
    assert out["n"].sum() == strep["result"].notna().sum()


def test_trend_none_without_dates(strep):
    assert trend(strep, None, "result") is None
    bad = pd.DataFrame({"d": ["soon", "later"], "o": ["Yes", "No"]})
    assert trend(bad, "d", "o") is None


def test_insights_has_no_hotspot_ranking():
    import app.core.insights as insights

    assert not hasattr(insights, "hotspots")
