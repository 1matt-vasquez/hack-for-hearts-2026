import numpy as np
import pandas as pd
import pytest

from app.core.data import load_sample_tables
from app.core.model import (
    ModelError,
    confusion_at,
    fairness_table,
    make_target,
    reasons_for_row,
    shap_values,
    suggest_features,
    train_baselines,
)


@pytest.fixture(scope="module")
def tables():
    return load_sample_tables()


@pytest.fixture(scope="module")
def generic_run(generic_table):
    df = generic_table
    return train_baselines(df, "outcome", suggest_features(df, "outcome"))


def test_train_on_generic_table(generic_run):
    assert set(generic_run.models) == {"Logistic regression", "Gradient boosting"}
    assert generic_run.metrics["Logistic regression"]["roc_auc"] > 0.7
    for m in generic_run.metrics.values():
        assert set(m) >= {"roc_auc", "recall", "precision", "accuracy", "n_test"}


def test_train_on_strep(tables):
    df = tables["strep_a_tests"]
    feats = suggest_features(df, "lab_result")
    assert "poc_result" in feats
    run = train_baselines(df, "lab_result", feats, positive="Positive")
    assert run.metrics["Gradient boosting"]["n_test"] > 400
    assert run.y_test.isin([0, 1]).all()


def test_train_random_schema():
    rng = np.random.default_rng(1)
    n = 200
    df = pd.DataFrame(
        {
            "x1": rng.normal(size=n),
            "x2": rng.choice(["a", "b", "c"], n),
            "x3": np.where(rng.random(n) < 0.2, np.nan, rng.integers(0, 50, n)),
            "flag": rng.choice(["Y", "N"], n),
        }
    )
    df["target"] = np.where(df["x1"] + (df["x2"] == "a") > 0.5, "yes", "no")
    run = train_baselines(df, "target", suggest_features(df, "target"))
    assert run.metrics["Logistic regression"]["roc_auc"] > 0.6


def test_train_rejects_degenerate():
    one_class = pd.DataFrame({"x": range(100), "y": ["No"] * 100})
    with pytest.raises(ModelError):
        train_baselines(one_class, "y", ["x"])
    tiny = pd.DataFrame({"x": range(20), "y": ["Yes", "No"] * 10})
    with pytest.raises(ModelError):
        train_baselines(tiny, "y", ["x"])
    with pytest.raises(ModelError):
        train_baselines(pd.DataFrame({"y": ["Yes", "No"] * 50}), "y", [])


def test_suggest_features_excludes_ids(tables):
    feats = suggest_features(tables["strep_a_tests"], "lab_result")
    assert "test_id" not in feats
    assert "lab_result" not in feats
    assert "test_date" not in feats
    assert "record_id" not in suggest_features(
        pd.DataFrame({"record_id": [f"R{i}" for i in range(80)], "y": ["Yes", "No"] * 40}), "y"
    )
    notes = pd.DataFrame(
        {
            "notes": [f"free text note number {i} about a visit" for i in range(80)],
            "y": ["Yes", "No"] * 40,
        }
    )
    assert suggest_features(notes, "y") == []


def test_make_target_one_vs_rest():
    s = pd.Series(["Mild", "Severe", "None", "Severe", None])
    t = make_target(s, positive="Severe")
    assert t.tolist()[:4] == [0, 1, 0, 1]
    assert pd.isna(t.iloc[4])


def test_confusion_at(generic_run):
    name = "Logistic regression"
    c = confusion_at(generic_run.y_test, generic_run.proba[name], 0.5)
    assert c["tp"] + c["fp"] + c["fn"] + c["tn"] == len(generic_run.y_test)


def test_shap_values_shape(generic_run):
    values, names, X = shap_values(generic_run, "Gradient boosting", max_rows=50)
    assert values.shape == (len(X), len(names))
    assert set(names) == set(generic_run.features)


def test_reasons_for_row(generic_run):
    for name in generic_run.models:
        reasons = reasons_for_row(generic_run, name, 0, top_k=3)
        assert 1 <= len(reasons) <= 3
        assert all(any(f in r for f in generic_run.features) for r in reasons)
        assert all(("raised" in r) or ("lowered" in r) for r in reasons)


def test_fairness_table(generic_run, generic_table):
    group = generic_table.loc[generic_run.X_test.index, "group"]
    out = fairness_table(generic_run, "Logistic regression", group, threshold=0.5)
    assert set(out["group"]) == set(group.unique())
    assert list(out.columns) == ["group", "n", "recall", "selection_rate"]
    assert out["recall"].dropna().between(0, 1).all()


# --- review fixes ---


def test_train_tolerates_infinite_values():
    rng = np.random.default_rng(2)
    df = pd.DataFrame({"x": rng.normal(size=120), "y": ["Yes", "No"] * 60})
    df.loc[3, "x"] = np.inf
    run = train_baselines(df, "y", ["x"])
    assert run.metrics


def test_train_all_blank_features_is_a_model_error():
    df = pd.DataFrame({"blank": [np.nan] * 100, "y": ["Yes", "No"] * 50})
    with pytest.raises(ModelError):
        train_baselines(df, "y", ["blank"])
