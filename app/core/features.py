"""Features for predicting Strep A positives per community per month, and a model that uses
them. No Streamlit imports.

Every feature is about a community (or its region) in a month, never about a person. A model
for "h months ahead" only sees features from h months before the month it predicts, plus the
calendar of the target month (which is known in advance). It is kept only if it beats simpler
predictions on months we hid from it (see `compare_models`).

Not included, and why: rainfall (the communities are invented, so real weather can't be
attached honestly; the wet-season and calendar features stand in), housing crowding (real
data about real places, against the ground rules), ceremony seasons (needs the communities'
own input), healthy-skin pack handouts and staffing (not in the data).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from app.core.heat import season_index

NEARBY_KM = 300

# Approximate share of each month that is school holidays across Australian states, and the
# number of national public holidays (New Year, Australia Day, Easter, Anzac Day, King's
# Birthday in most states, Christmas, Boxing Day). A public calendar pattern, not data.
SCHOOL_HOLIDAY_SHARE = {
    1: 0.85,
    2: 0.0,
    3: 0.0,
    4: 0.45,
    5: 0.0,
    6: 0.0,
    7: 0.5,
    8: 0.0,
    9: 0.2,
    10: 0.35,
    11: 0.0,
    12: 0.55,
}
PUBLIC_HOLIDAYS = {1: 2, 2: 0, 3: 0.5, 4: 2.5, 5: 0, 6: 1, 7: 0, 8: 0, 9: 0, 10: 0, 11: 0, 12: 2}

GROUPS: dict[str, list[str]] = {
    "Own past positives": ["positives", "level_12m", "seasonal_guess"],
    "Tests done and positive rate": ["tests", "positivity"],
    "Point-of-care testing": ["poct_live", "months_since_poct"],
    "How people were found (screening, outreach)": ["screening_share"],
    "Diagnosis and skin sores": ["impetigo_share", "skin_sores_share", "mean_lesions"],
    "Recent infections and antibiotics": ["recent_infection_share", "recent_abx_share"],
    "Untreated positives and follow-up": ["untreated", "follow_up_share"],
    "Data quality (failed runs, protocol)": ["failed_share", "off_protocol_share"],
    "Nearby and same-region positives": ["nearby_positives", "region_positives"],
    "People staying away from home": ["staying_away_share"],
    "Community size, remoteness, children": ["population", "remoteness", "child_share"],
    "Register: region ARF, injections, programs": [
        "region_arf",
        "region_adherence",
        "programs_active",
    ],
    "Calendar: wet season, school and public holidays": [
        "t_month_sin",
        "t_month_cos",
        "t_wet_season",
        "t_school_holidays",
        "t_public_holidays",
    ],
}
REMOTENESS = {
    "Major City": 0,
    "Inner Regional": 1,
    "Outer Regional": 2,
    "Remote": 3,
    "Very Remote": 4,
}


def _share(s: pd.Series, value: str) -> float:
    s = s.dropna()
    return float((s == value).mean()) if len(s) else np.nan


def _km(lat1, lon1, lat2, lon2) -> np.ndarray:
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    )
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def nearby_sums(frame: pd.DataFrame, value: str, km: float = NEARBY_KM) -> pd.Series:
    """For each community-month row, the sum of `value` in OTHER communities within `km`."""
    places = frame.groupby("community_id")[["lat", "lon"]].first()
    ids = places.index.tolist()
    d = _km(
        places["lat"].to_numpy()[:, None],
        places["lon"].to_numpy()[:, None],
        places["lat"].to_numpy()[None, :],
        places["lon"].to_numpy()[None, :],
    )
    near = pd.DataFrame((d <= km) & (d > 0), index=ids, columns=ids).astype(float)
    wide = (
        frame.pivot_table(index="month", columns="community_id", values=value, aggfunc="sum")
        .reindex(columns=ids)
        .fillna(0)
    )
    summed = wide @ near  # month x community: total in its neighbours
    return frame.apply(lambda r: summed.at[r["month"], r["community_id"]], axis=1)


def build_features(tables: dict[str, pd.DataFrame], tests: pd.DataFrame) -> pd.DataFrame:
    """One row per community per complete month, with every feature for that month."""
    t = tests.dropna(subset=["visit_date"]).copy()
    t["month"] = t["visit_date"].dt.to_period("M").dt.to_timestamp()
    visits = tables["gas_visits"].copy()
    parts = tables["gas_participants"][
        [
            "participant_id",
            "date_of_birth",
            "community_of_residence",
            "community_currently_staying_in",
        ]
    ]
    visits = visits.merge(parts, on="participant_id", how="left")
    visits["visit_date"] = pd.to_datetime(visits["visit_date"], errors="coerce")
    age = (
        visits["visit_date"] - pd.to_datetime(visits["date_of_birth"], errors="coerce")
    ).dt.days / 365.25
    visits["child"] = age.between(5, 14.99)
    visits["away"] = visits["community_currently_staying_in"].notna() & (
        visits["community_currently_staying_in"] != visits["community_of_residence"]
    )
    t = t.merge(
        visits[
            [
                "visit_id",
                "recruitment_source",
                "diagnosis",
                "skin_sores_present",
                "number_of_lesions",
                "skin_infection_previous_14_days",
                "abx_for_impetigo_previous_14_days",
                "child",
                "away",
            ]
        ],
        on="visit_id",
        how="left",
    )
    if "gas_outcomes" in tables:
        t = t.merge(
            tables["gas_outcomes"][["visit_id", "follow_up_completed"]], on="visit_id", how="left"
        )
    t["pos"] = t["result"] == "Positive"
    t["untreated_pos"] = t["pos"] & (t["treated"] != "Yes")
    t["screen"] = t["recruitment_source"].isin(
        ["Community Screening activity", "Community Outreach activity"]
    )

    g = t.groupby(["community_id", "month"])
    f = pd.DataFrame(
        {
            "positives": g["pos"].sum(),
            "tests": g["pos"].size(),
            "poct_live": g["poct_live"].apply(lambda s: _share(s, "Yes")),
            "screening_share": g["screen"].mean(),
            "impetigo_share": g["diagnosis"].apply(lambda s: _share(s, "GAS impetigo")),
            "skin_sores_share": g["skin_sores_present"].apply(lambda s: _share(s, "Yes")),
            "mean_lesions": g["number_of_lesions"].mean(),
            "recent_infection_share": g["skin_infection_previous_14_days"].apply(
                lambda s: _share(s, "Yes")
            ),
            "recent_abx_share": g["abx_for_impetigo_previous_14_days"].apply(
                lambda s: _share(s, "Yes")
            ),
            "untreated": g["untreated_pos"].sum(),
            "follow_up_share": g["follow_up_completed"].apply(lambda s: _share(s, "Yes"))
            if "follow_up_completed" in t
            else np.nan,
            "failed_share": g["first_run_failed"].apply(lambda s: _share(s, "Yes")),
            "off_protocol_share": g["collected_to_protocol"].apply(lambda s: _share(s, "No")),
            "staying_away_share": g["away"].mean(),
            "child_share": g["child"].mean(),
        }
    ).reset_index()

    # every community-month in the data period, empty months included
    months = pd.date_range(t["month"].min(), t["month"].max(), freq="MS")
    grid = pd.MultiIndex.from_product(
        [sorted(t["community_id"].unique()), months], names=["community_id", "month"]
    ).to_frame(index=False)
    f = grid.merge(f, on=["community_id", "month"], how="left")
    f[["positives", "tests", "untreated"]] = f[["positives", "tests", "untreated"]].fillna(0)
    f["positivity"] = f["positives"] / f["tests"].where(f["tests"] > 0)

    info = t.groupby("community_id").agg(
        community=("community", "first"),
        lat=("lat", "first"),
        lon=("lon", "first"),
        region_id=("region_id", "first"),
        poct_start=("poct_start", "first"),
    )
    f = f.merge(info, on="community_id", how="left")
    start = pd.to_datetime(f["poct_start"])
    f["months_since_poct"] = (
        ((f["month"].dt.year - start.dt.year) * 12 + (f["month"].dt.month - start.dt.month))
        .clip(lower=-1)
        .fillna(-1)
    )
    f["poct_live"] = f["poct_live"].fillna((f["months_since_poct"] >= 0).astype(float))

    comm = tables["communities"].set_index("community_id")
    f["population"] = f["community_id"].map(comm.get("population"))
    f["remoteness"] = f["community_id"].map(comm.get("remoteness")).map(REMOTENESS)

    f["nearby_positives"] = nearby_sums(f, "positives")
    region_total = f.groupby(["region_id", "month"])["positives"].transform("sum")
    f["region_positives"] = region_total - f["positives"]

    # register (region level)
    if "monthly_counts" in tables:
        mc = tables["monthly_counts"].assign(
            month=lambda d: pd.to_datetime(d["year_month"].astype(str) + "-01")
        )
        f = f.merge(
            mc[["region_id", "month", "arf_cases"]].rename(columns={"arf_cases": "region_arf"}),
            on=["region_id", "month"],
            how="left",
        )
    if {"adherence_summary", "patients"} <= set(tables):
        adh = tables["adherence_summary"].merge(
            tables["patients"][["patient_id", "region_id"]], on="patient_id"
        )
        adh["met"] = adh["met_80pct_target"].astype(str).str.upper().isin(["Y", "YES"])
        ra = (
            adh.groupby(["region_id", "year"])["met"]
            .mean()
            .rename("region_adherence")
            .reset_index()
        )
        f = (
            f.assign(year=f["month"].dt.year)
            .merge(ra, on=["region_id", "year"], how="left")
            .drop(columns="year")
        )
    if "initiatives" in tables:
        ini = tables["initiatives"]

        def active(row) -> int:
            n = 0
            for _, p in ini.iterrows():
                regions = [r.strip() for r in str(p["region_ids"]).split(";")]
                start_p = pd.Timestamp(str(p["start_date"]))
                end_p = (
                    pd.Timestamp(str(p["end_date"]))
                    if pd.notna(p["end_date"])
                    else pd.Timestamp.max
                )
                n += int(
                    row["region_id"] in regions
                    and start_p <= row["month"] <= end_p
                    and p["effect_on"] != "reporting"
                )
            return n

        keys = f[["region_id", "month"]].drop_duplicates()
        keys["programs_active"] = keys.apply(active, axis=1)
        f = f.merge(keys, on=["region_id", "month"], how="left")
    return f.sort_values(["community_id", "month"]).reset_index(drop=True)


def calendar(months: pd.Series) -> pd.DataFrame:
    m = months.dt.month
    return pd.DataFrame(
        {
            "t_month_sin": np.sin(2 * np.pi * m / 12),
            "t_month_cos": np.cos(2 * np.pi * m / 12),
            "t_wet_season": m.isin([11, 12, 1, 2, 3, 4]).astype(float),
            "t_school_holidays": m.map(SCHOOL_HOLIDAY_SHARE),
            "t_public_holidays": m.map(PUBLIC_HOLIDAYS),
        },
        index=months.index,
    )


FEATURES = [c for cols in GROUPS.values() for c in cols]
# Chosen by forward selection on the organisers' data (12 Dec): start from own past positives,
# add whichever group lowers the miss most, stop when nothing helps. Across 13 sets of hidden
# months (1,677 predictions) these missed by 1.49 positives, against 1.52 for all features or
# the seasonal method, and 1.61 for last year's average.
SELECTED_GROUPS = [
    "Own past positives",
    "Community size, remoteness, children",
    "Calendar: wet season, school and public holidays",
    "Nearby and same-region positives",
    "Tests done and positive rate",
    "Untreated positives and follow-up",
    "Recent infections and antibiotics",
]
SELECTED = [c for g in SELECTED_GROUPS for c in GROUPS[g]]
BASE = [c for c in FEATURES if not c.startswith("t_") and c not in ("level_12m", "seasonal_guess")]


def design(f: pd.DataFrame, h: int, index: dict[int, float]) -> pd.DataFrame:
    """Rows = (community, target month). Features from h months before the target month,
    the community's 12-month level and seasonal guess as of then, and the target's calendar."""
    f = f.sort_values(["community_id", "month"]).copy()
    by = f.groupby("community_id")
    out = f[["community_id", "community", "month", "positives"]].rename(
        columns={"positives": "target"}
    )
    for c in BASE:
        out[c] = by[c].shift(h)
    out["level_12m"] = by["positives"].transform(
        lambda s: s.shift(h).rolling(12, min_periods=6).mean()
    )
    season = f["month"].dt.month.map(index).clip(lower=0.1)
    deseason = (f["positives"] / season).groupby(f["community_id"])
    own_level = deseason.transform(lambda s: s.shift(h).rolling(12, min_periods=6).mean())
    out["seasonal_guess"] = own_level * out["month"].dt.month.map(index)
    return out.join(calendar(out["month"]))


def _fit(rows: pd.DataFrame, columns: list[str], iters: int = 200) -> HistGradientBoostingRegressor:
    model = HistGradientBoostingRegressor(
        loss="poisson",
        max_depth=3,
        learning_rate=0.05,
        max_iter=iters,
        min_samples_leaf=20,
        random_state=0,
    )
    model.fit(rows[columns], rows["target"])
    return model


def compare_models(
    f: pd.DataFrame,
    cutoffs: list[pd.Timestamp],
    horizon: int = 3,
    drop: list[str] | None = None,
    iters: int = 200,
    keep: list[str] | None = None,
) -> dict:
    """Hide the months from each cutoff, predict them 1..horizon months ahead, and compare
    the feature model with the seasonal guess and last year's average (mean absolute miss).
    The season pattern is learned only from months before the first cutoff."""
    cols = [c for c in (keep or FEATURES) if c not in (drop or [])]
    index = season_index(f[f["month"] < min(cutoffs)][["month", "positives"]])
    errs: dict[str, list[float]] = {"model": [], "seasonal": [], "average": []}
    for h in range(1, horizon + 1):
        rows = design(f, h, index)
        rows = rows[rows["level_12m"].notna()]
        for cutoff in cutoffs:
            target_month = cutoff + pd.DateOffset(months=h - 1)
            train = rows[rows["month"] < cutoff]
            test = rows[rows["month"] == target_month]
            if train.empty or test.empty:
                continue
            pred = _fit(train, cols, iters).predict(test[cols])
            errs["model"] += list(np.abs(pred - test["target"]))
            guess = test["seasonal_guess"].fillna(test["level_12m"])
            errs["seasonal"] += list(np.abs(guess - test["target"]))
            errs["average"] += list(np.abs(test["level_12m"] - test["target"]))
    return {k: float(np.mean(v)) if v else float("nan") for k, v in errs.items()} | {
        "n": len(errs["model"])
    }


def group_check(f: pd.DataFrame, cutoffs: list[pd.Timestamp]) -> pd.DataFrame:
    """How much worse the model gets without each feature group (positive = the group helps).
    Uses a lighter model so it finishes in seconds."""
    full = compare_models(f, cutoffs, iters=120)["model"]
    rows = []
    for name, cols in GROUPS.items():
        without = compare_models(f, cutoffs, drop=cols, iters=120)["model"]
        rows.append({"group": name, "features": len(cols), "help": without - full})
    return pd.DataFrame(rows).sort_values("help", ascending=False).reset_index(drop=True)


def predict_with_features(
    f: pd.DataFrame, horizon: int = 3, columns: list[str] | None = None
) -> pd.DataFrame:
    """Expected positives per community for the `horizon` months after the data ends, one
    model per horizon, each trained on everything known."""
    last = f["month"].max()
    index = season_index(f[["month", "positives"]])
    # extend each community with empty future months so the same design code builds the rows
    future_months = [last + pd.DateOffset(months=h) for h in range(1, horizon + 1)]
    ids = f["community_id"].unique()
    pad = pd.DataFrame(
        [{"community_id": c, "month": pd.Timestamp(m)} for c in ids for m in future_months]
    )
    info = f.groupby("community_id")[["community"]].first().reset_index()
    pad = pad.merge(info, on="community_id")
    full = pd.concat([f, pad], ignore_index=True)
    out = []
    for h in range(1, horizon + 1):
        rows = design(full, h, index)
        known = rows[rows["month"] <= last]
        known = known[known["level_12m"].notna()]
        cols = columns or SELECTED
        model = _fit(known, cols)
        target = rows[rows["month"] == last + pd.DateOffset(months=h)]
        out.append(
            pd.DataFrame(
                {
                    "community_id": target["community_id"].values,
                    "month": target["month"].values,
                    "expected": model.predict(target[cols]).clip(min=0),
                }
            )
        )
    return pd.concat(out, ignore_index=True)
