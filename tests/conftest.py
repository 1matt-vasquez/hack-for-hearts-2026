"""Shared fixtures. Every table here is made up in code (synthetic only)."""

import numpy as np
import pandas as pd
import pytest


@pytest.fixture(scope="session")
def generic_table() -> pd.DataFrame:
    """A neutral made-up table for exercising the model code: no people, no places."""
    rng = np.random.default_rng(7)
    n = 600
    df = pd.DataFrame(
        {
            "record_id": [f"R{i:04d}" for i in range(n)],
            "x1": rng.normal(size=n),
            "x2": rng.integers(0, 20, n),
            "kind": rng.choice(["a", "b", "c"], n),
            "group": rng.choice(["g1", "g2", "g3"], n),
        }
    )
    logit = -0.5 + 1.2 * df["x1"] + 0.08 * (df["x2"] - 10) + np.where(df["kind"] == "a", 0.8, 0)
    df["outcome"] = np.where(rng.random(n) < 1 / (1 + np.exp(-logit)), "Yes", "No")
    return df


@pytest.fixture(autouse=True)
def no_trial_data(tmp_path_factory, monkeypatch):
    """Tests use the bundled sample, whatever is in data/raw. A test can set DATA_DIR itself."""
    monkeypatch.setenv("DATA_DIR", str(tmp_path_factory.mktemp("no_trial_data")))
