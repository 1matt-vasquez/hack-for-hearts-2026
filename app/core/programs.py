"""Modelled programs (initiatives.csv): did a program change its outcome? No Streamlit imports.

Same idea as the point-of-care comparison: the change in the program's regions from the years
before it started to the years after, minus the change over the same years in regions without
it (a difference-in-differences). Regions where another program on the same outcome started in
that window are left out of the comparison. Uncertainty is sampling noise only (counts
re-drawn), so with one or two program regions it is a floor, not the whole story.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

YEARS = 4  # years before and after the start year (the start year itself is left out)
OUTCOMES = {
    "incidence": ("ARF per 100,000 Indigenous people a year", 1e5),
    "reporting": ("ARF per 100,000 Indigenous people a year (as recorded)", 1e5),
    "adherence": ("Patients getting at least 80% of their injections (%)", 100.0),
}


def program_options(tables: dict[str, pd.DataFrame]) -> dict[str, str]:
    """initiative_id -> a readable label, in file order."""
    ini = tables["initiatives"]
    return {
        str(r["initiative_id"]): f"{r['name']} ({r['effect_on']}, from {str(r['start_date'])[:4]})"
        for _, r in ini.iterrows()
    }


def region_year_outcome(tables: dict[str, pd.DataFrame], effect_on: str) -> pd.DataFrame:
    """events and base per region per year: ARF cases / Indigenous population, or patients
    meeting the 80% injection target / patients on the register that year."""
    if effect_on in ("incidence", "reporting"):
        mc = tables["monthly_counts"].assign(
            year=lambda d: d["year_month"].astype(str).str[:4].astype(int)
        )
        events = mc.groupby(["region_id", "year"])["arf_cases_indigenous"].sum()
        pop = tables["population"]
        base = (
            pop[pop["indigenous_status"] == "Indigenous"]
            .groupby(["region_id", "year"])["population"]
            .sum()
        )
    else:
        adh = tables["adherence_summary"].merge(
            tables["patients"][["patient_id", "region_id"]], on="patient_id"
        )
        adh["met"] = adh["met_80pct_target"].astype(str).str.upper().isin(["Y", "YES", "TRUE", "1"])
        events = adh.groupby(["region_id", "year"])["met"].sum()
        base = adh.groupby(["region_id", "year"])["met"].size()
    out = pd.concat({"events": events, "base": base}, axis=1).dropna().reset_index()
    out["events"] = out["events"].astype(int)
    out["base"] = out["base"].astype(int)
    return out[out["base"] > 0]


def _rate(d: pd.DataFrame, years: range, scale: float) -> float:
    s = d[d["year"].isin(years)]
    return float(s["events"].sum() / s["base"].sum() * scale) if s["base"].sum() else np.nan


def _did(t: pd.DataFrame, c: pd.DataFrame, before: range, after: range, scale: float) -> float:
    return (_rate(t, after, scale) - _rate(t, before, scale)) - (
        _rate(c, after, scale) - _rate(c, before, scale)
    )


def program_comparison(
    tables: dict[str, pd.DataFrame], initiative_id: str, n_boot: int = 500, seed: int = 1
) -> dict:
    ini = tables["initiatives"].set_index("initiative_id")
    row = ini.loc[initiative_id]
    effect_on = str(row["effect_on"])
    unit, scale = OUTCOMES.get(effect_on, OUTCOMES["incidence"])
    regions = [r.strip() for r in str(row["region_ids"]).split(";") if r.strip()]
    start = int(pd.Timestamp(str(row["start_date"])).year)
    end_raw = row.get("end_date")
    end = int(pd.Timestamp(str(end_raw)).year) if pd.notna(end_raw) else None

    data = region_year_outcome(tables, effect_on)
    last = int(data["year"].max())
    before = range(max(int(data["year"].min()), start - YEARS), start)
    after = range(start + 1, min(last, end if end else last, start + YEARS) + 1)
    window = (before.start, after.stop - 1)

    # Leave out regions where another program on the same outcome (or a reporting change, for
    # ARF counts) started inside the window: their change is not "no program".
    same = {effect_on} | ({"reporting"} if effect_on == "incidence" else set())
    others = ini.drop(index=initiative_id)
    excluded: set[str] = set()
    for _, o in others.iterrows():
        o_start = pd.Timestamp(o["start_date"]).year
        if o["effect_on"] in same and window[0] < o_start <= window[1]:
            excluded |= {r.strip() for r in str(o["region_ids"]).split(";")}
    comp_ids = sorted(set(data["region_id"]) - set(regions) - excluded)

    t = data[data["region_id"].isin(regions)]
    c = data[data["region_id"].isin(comp_ids)]
    effect = _did(t, c, before, after, scale)

    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_boot):

        def redraw(d: pd.DataFrame) -> pd.DataFrame:
            if effect_on == "adherence":
                p = (d["events"] / d["base"]).clip(0, 1)
                ev = rng.binomial(d["base"].to_numpy(), p.to_numpy())
            else:
                ev = rng.poisson(d["events"].to_numpy())
            return d.assign(events=ev)

        boots.append(_did(redraw(t), redraw(c), before, after, scale))
    low, high = np.nanpercentile(boots, [2.5, 97.5]) if boots else (np.nan, np.nan)

    names = tables.get("regions", pd.DataFrame(columns=["region_id", "health_region"]))
    name_of = dict(zip(names["region_id"], names["health_region"], strict=False))
    yearly = []
    for label, d in (("Program regions", t), ("Comparison regions", c)):
        g = d.groupby("year")[["events", "base"]].sum()
        yearly.append(
            pd.DataFrame(
                {"year": g.index, "group": label, "value": g["events"] / g["base"] * scale}
            )
        )
    series = pd.concat(yearly, ignore_index=True)

    is_reporting = effect_on == "reporting"
    note = (
        "This was a change in how cases are recorded, not in disease: notification started, "
        "so more existing cases were counted. A rise here is not more ARF."
        if is_reporting
        else ""
    )
    return {
        "name": str(row["name"]),
        "type": str(row.get("type", "")),
        "effect_on": effect_on,
        "unit": unit,
        "regions": [name_of.get(r, r) for r in regions],
        "comparison_ids": comp_ids,
        "excluded": sorted(excluded - set(regions)),
        "start": start,
        "end": end,
        "before": (before.start, before.stop - 1),
        "after": (after.start, after.stop - 1),
        "program_before": _rate(t, before, scale),
        "program_after": _rate(t, after, scale),
        "comparison_before": _rate(c, before, scale),
        "comparison_after": _rate(c, after, scale),
        "effect": effect,
        "low": float(low),
        "high": float(high),
        "series": series,
        "is_reporting": is_reporting,
        "note": note,
    }
