"""Shared fixtures: the organisers' synthetic dataset, plus small made-up tables."""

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


@pytest.fixture(scope="session")
def trial_tables() -> dict[str, pd.DataFrame]:
    """The organisers' dataset as committed in data/trial (the only data the app uses)."""
    from app.core.data import DEFAULT_DATA_DIR, load_folder_tables

    return load_folder_tables(DEFAULT_DATA_DIR)


@pytest.fixture(scope="session")
def trial_joined(trial_tables) -> pd.DataFrame:
    from app.core.trial import trial_tests

    return trial_tests(trial_tables)


@pytest.fixture(autouse=True)
def offline_dirs(tmp_path_factory, monkeypatch):
    """Keep tests away from the real outbox and shared store."""
    monkeypatch.setenv("OUTBOX_DIR", str(tmp_path_factory.mktemp("outbox")))
    monkeypatch.setenv("SHARED_DIR", str(tmp_path_factory.mktemp("shared")))
