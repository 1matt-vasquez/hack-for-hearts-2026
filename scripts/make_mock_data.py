"""Generate clearly fake (synthetic) sample data for the Hack for Hearts base app.

Nothing here is real patient data. Community names are placeholders ("Community 01" ...),
coordinates are random points inside a box over Western Australia, not real places.

Run: uv run python scripts/make_mock_data.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "sample"

COMMUNITIES = [f"Community {i:02d}" for i in range(1, 13)]
HOTSPOTS = {"Community 03", "Community 08"}
REMOTENESS = ["regional", "remote", "very remote"]


def _community_table(rng: np.random.Generator) -> pd.DataFrame:
    """One row per fake community: remoteness, fake centre point, baseline Strep A rate."""
    rows = []
    for name in COMMUNITIES:
        base = rng.uniform(0.18, 0.28)
        if name in HOTSPOTS:
            base = rng.uniform(0.48, 0.55)
        rows.append(
            {
                "community": name,
                "remoteness": rng.choice(REMOTENESS, p=[0.25, 0.4, 0.35]),
                "lat_centre": rng.uniform(-34.0, -15.0),
                "lon_centre": rng.uniform(114.0, 128.5),
                "base_rate": base,
            }
        )
    return pd.DataFrame(rows).set_index("community")


def make_strep_a_tests(n: int = 2000, seed: int = 7) -> pd.DataFrame:
    """Point-of-care Strep A skin-sore tests with a lab reference result.

    Built-in signal: Community 03 and 08 are hotspots, with a wet-season rise (Dec-Mar);
    the point-of-care test has ~0.9 sensitivity and ~0.95 specificity against the lab.
    """
    rng = np.random.default_rng(seed)
    comms = _community_table(rng)

    community = rng.choice(COMMUNITIES, size=n)
    start = np.datetime64("2025-12-01")
    test_date = start + rng.integers(0, 365, size=n).astype("timedelta64[D]")
    month = pd.DatetimeIndex(test_date).month
    wet_season = np.isin(month, [12, 1, 2, 3])

    rate = comms.loc[community, "base_rate"].to_numpy() + np.where(wet_season, 0.08, 0.0)
    infected = rng.random(n) < rate

    poc_positive = np.where(infected, rng.random(n) < 0.90, rng.random(n) < 0.05)
    lab = np.where(infected, "Positive", "Negative").astype(object)
    pending = rng.random(n) < 0.03
    lab[pending] = None

    remoteness = comms.loc[community, "remoteness"].to_numpy()
    lab_days = np.select(
        [remoteness == "regional", remoteness == "remote"],
        [rng.integers(2, 5, size=n), rng.integers(4, 9, size=n)],
        default=rng.integers(6, 15, size=n),
    ).astype(float)
    lab_days[pending] = np.nan

    treated = np.where(poc_positive, rng.random(n) < 0.85, rng.random(n) < 0.10)

    df = pd.DataFrame(
        {
            "test_id": [f"T{i:05d}" for i in range(1, n + 1)],
            "test_date": pd.DatetimeIndex(test_date).strftime("%Y-%m-%d"),
            "community": community,
            "remoteness": remoteness,
            "latitude": (
                comms.loc[community, "lat_centre"].to_numpy() + rng.normal(0, 0.05, n)
            ).round(4),
            "longitude": (
                comms.loc[community, "lon_centre"].to_numpy() + rng.normal(0, 0.05, n)
            ).round(4),
            "age": np.clip(rng.gamma(2.2, 3.5, n).round(), 1, 17).astype(int),
            "sex": rng.choice(["F", "M"], size=n),
            "sore_site": rng.choice(
                ["leg", "arm", "foot", "face", "trunk"], size=n, p=[0.35, 0.2, 0.2, 0.15, 0.1]
            ),
            "sore_count": np.clip(rng.poisson(np.where(infected, 3.0, 1.8)), 1, 12),
            "poc_result": np.where(poc_positive, "Positive", "Negative"),
            "lab_result": lab,
            "days_to_lab_result": lab_days,
            "treated_same_day": np.where(treated, "Yes", "No"),
            "household_size": np.clip(rng.poisson(6, n), 1, 15),
            "prior_skin_sores_12m": rng.poisson(np.where(infected, 2.2, 1.2)),
        }
    )
    return df.sort_values("test_date", kind="stable").reset_index(drop=True)


def make_patient_register(n: int = 600, seed: int = 11) -> pd.DataFrame:
    """Fake ARF/RHD register (secondary prevention) with a binary high_risk label."""
    rng = np.random.default_rng(seed)
    region = rng.choice(REMOTENESS, size=n, p=[0.3, 0.4, 0.3])
    distance = np.select(
        [region == "regional", region == "remote"],
        [rng.uniform(2, 40, n), rng.uniform(20, 150, n)],
        default=rng.uniform(80, 400, n),
    ).round(1)
    prior_arf = rng.poisson(0.8, n)
    doses_due = np.full(n, 13)
    adherence_p = np.clip(rng.beta(5, 2, n) - distance / 2000, 0.05, 1.0)
    received = rng.binomial(doses_due, adherence_p)
    adherence = (received / doses_due * 100).round(1)
    missed = rng.poisson(1 + (100 - adherence) / 25)

    echo = rng.choice(["Normal", "Borderline RHD", "Definite RHD"], size=n, p=[0.45, 0.25, 0.3])
    severity = np.where(
        echo == "Definite RHD",
        rng.choice(["Mild", "Moderate", "Severe"], size=n, p=[0.5, 0.35, 0.15]),
        "None",
    )

    logit = (
        -2.6
        + 0.7 * prior_arf
        - 0.03 * (adherence - 70)
        + 0.25 * missed
        + 0.004 * distance
        + np.where(echo == "Definite RHD", 0.8, 0.0)
    )
    high_risk = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)

    return pd.DataFrame(
        {
            "patient_id": [f"P{i:04d}" for i in range(1, n + 1)],
            "age": rng.integers(5, 41, n),
            "sex": rng.choice(["F", "M"], size=n),
            "region": region,
            "household_size": np.clip(rng.poisson(6, n), 1, 15),
            "prior_arf_episodes": prior_arf,
            "sore_throat_presentations_12m": rng.poisson(1.2, n),
            "skin_sore_presentations_12m": rng.poisson(1.8, n),
            "bpg_doses_due": doses_due,
            "bpg_doses_received": received,
            "adherence_pct": adherence,
            "distance_to_clinic_km": distance,
            "missed_appointments": missed,
            "echo_result": echo,
            "rhd_severity": severity,
            "high_risk": high_risk,
        }
    )


SAMPLE_README = """# Sample data: SYNTHETIC, NOT REAL

Every row in this folder is made up by `scripts/make_mock_data.py` (fixed random seeds).
No real patients, communities or places. "Community 01" to "Community 12" are placeholders and
the coordinates are random points, not real locations.

- `strep_a_tests.csv`: 2,000 fake point-of-care Strep A skin-sore tests with a lab reference
  result (about 3% still pending). Community 03 and 08 are built-in hotspots, with a
  wet-season rise from December to March.
- `patient_register.csv`: 600 fake ARF/RHD register entries with a `high_risk` label.

The real synthetic data sets arrive on the day of the hackathon. These files only exist to
test the app.
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    make_strep_a_tests().to_csv(OUT_DIR / "strep_a_tests.csv", index=False)
    make_patient_register().to_csv(OUT_DIR / "patient_register.csv", index=False)
    (OUT_DIR / "README.md").write_text(SAMPLE_README)
    print(f"Wrote synthetic sample data to {OUT_DIR}")


if __name__ == "__main__":
    main()
