"""Modelled programs: before/after in the program's regions against other regions, same years.
Small made-up tables only."""

import numpy as np
import pandas as pd
import pytest

from app.core.programs import program_comparison, program_options, region_year_outcome

REGIONS = ["R1", "R2", "R3", "R4", "R5", "R6"]


@pytest.fixture
def tables() -> dict[str, pd.DataFrame]:
    """ARF ~200 per 100k Indigenous a year everywhere; the program in R1 from 2016 halves it.
    R6 has a different program starting in 2017, so it must not be a comparison region."""
    rng = np.random.default_rng(2)
    months = pd.period_range("2010-01", "2025-12", freq="M")
    rows, pop = [], []
    for r in REGIONS:
        for year in range(2010, 2026):
            pop.append(
                {
                    "region_id": r,
                    "year": year,
                    "indigenous_status": "Indigenous",
                    "population": 50_000,
                }
            )
            pop.append(
                {
                    "region_id": r,
                    "year": year,
                    "indigenous_status": "Non-Indigenous",
                    "population": 90_000,
                }
            )
        for m in months:
            rate = 200 * (0.5 if (r == "R1" and m.year >= 2016) else 1.0)
            cases = rng.poisson(rate * 50_000 / 1e5 / 12)
            rows.append({"region_id": r, "year_month": str(m), "arf_cases_indigenous": cases})
    initiatives = pd.DataFrame(
        {
            "initiative_id": ["I1", "I2", "I3"],
            "name": ["Skin program", "Reporting change", "Other program"],
            "type": ["Primary prevention", "Reporting", "Primary prevention"],
            "region_ids": ["R1", "R2;R3", "R6"],
            "start_date": ["2016-01-01", "2015-01-01", "2017-01-01"],
            "end_date": [None, None, None],
            "effect_on": ["incidence", "reporting", "incidence"],
        }
    )
    regions = pd.DataFrame(
        {"region_id": REGIONS, "health_region": [f"Region {r}" for r in REGIONS]}
    )
    patients = pd.DataFrame(
        {"patient_id": [f"P{i}" for i in range(600)], "region_id": np.repeat(REGIONS, 100)}
    )
    adherence = pd.DataFrame(
        [
            {
                "patient_id": f"P{i}",
                "year": y,
                "met_80pct_target": "Y" if rng.random() < 0.4 else "N",
            }
            for i in range(600)
            for y in range(2010, 2026)
        ]
    )
    return {
        "initiatives": initiatives,
        "monthly_counts": pd.DataFrame(rows),
        "population": pd.DataFrame(pop),
        "regions": regions,
        "patients": patients,
        "adherence_summary": adherence,
    }


def test_region_year_outcome_rates(tables):
    out = region_year_outcome(tables, "incidence")
    assert set(out.columns) == {"region_id", "year", "events", "base"}
    r2 = out[(out["region_id"] == "R2")]
    assert (r2["base"] == 50_000).all()
    rate = r2["events"].sum() / r2["base"].sum() * 1e5
    assert rate == pytest.approx(200, rel=0.1)


def test_region_year_outcome_adherence(tables):
    out = region_year_outcome(tables, "adherence")
    assert out["base"].eq(100).all()


def test_program_comparison_finds_the_planted_effect(tables):
    res = program_comparison(tables, "I1", n_boot=200)
    assert res["effect"] == pytest.approx(-100, abs=25)  # 200 -> 100 per 100k
    assert res["high"] < 0
    assert res["regions"] == ["Region R1"]
    assert "R6" not in res["comparison_ids"]  # another program started in the window
    assert "R1" not in res["comparison_ids"]
    assert set(res["series"]["group"]) == {"Program regions", "Comparison regions"}


def test_reporting_change_is_labelled_not_health(tables):
    res = program_comparison(tables, "I2", n_boot=50)
    assert res["is_reporting"]
    assert "not" in res["note"].lower() and "disease" in res["note"].lower()


def test_program_options_lists_every_initiative(tables):
    opts = program_options(tables)
    assert list(opts) == ["I1", "I2", "I3"]
    assert "Skin program" in opts["I1"]
