"""Heat map data: Strep A positives per community per month, each place's own usual, and a
simple prediction for the next months. No Streamlit imports.

The prediction is deliberately plain so a person can check it: for each community, the
average for that calendar month in earlier years (its own season), scaled by how busy the
last three months were compared with the same months before. `backtest` measures how well
that would have worked on months we already know.
"""

from __future__ import annotations

from typing import cast

import numpy as np
import pandas as pd


def season_index(cm: pd.DataFrame) -> dict[int, float]:
    """How busy each calendar month is compared with an average month, across all communities
    (1.2 = 20% more positives than usual). Pooled because each community alone is too small."""
    by_month = cm.groupby(cm["month"].dt.month)["positives"].mean()
    overall = float(cm["positives"].mean())
    if overall <= 0:
        return dict.fromkeys(range(1, 13), 1.0)
    return {m: float(by_month.get(m, overall) / overall) for m in range(1, 13)}


def _predict_one(
    c: pd.DataFrame, months: list[pd.Timestamp], index: dict[int, float]
) -> list[float]:
    """This community's own level (its last 12 months, season taken out) times the season."""
    recent = c.sort_values("month").tail(12)
    if recent.empty:
        return [0.0 for _ in months]
    deseason = recent["positives"] / recent["month"].dt.month.map(index).clip(lower=0.1)
    level = float(deseason.mean())
    return [max(0.0, level * index[m.month]) for m in months]


def predict_positives(cm: pd.DataFrame, horizon: int = 3) -> pd.DataFrame:
    """Expected positives per community for the `horizon` months after the data ends."""
    last = cm["month"].max()
    months = [last + pd.DateOffset(months=i) for i in range(1, horizon + 1)]
    index = season_index(cm)
    rows = []
    for comm, c in cm.groupby("community_id"):
        for m, e in zip(months, _predict_one(c, months, index), strict=True):
            rows.append({"community_id": comm, "month": pd.Timestamp(m), "expected": e})
    return pd.DataFrame(rows)


def heat_points(
    cm: pd.DataFrame, month: pd.Timestamp, prediction: pd.DataFrame | None = None
) -> pd.DataFrame:
    """One point per community for `month`: positives (actual or predicted), its own usual
    (average of the 12 months before), and how far above that usual it is (never negative)."""
    info = cm.groupby("community_id").agg(
        community=("community", "first"), lat=("lat", "first"), lon=("lon", "first")
    )
    rows = []
    for comm, c in cm.groupby("community_id"):
        before = c[c["month"] < month].sort_values("month").tail(12)["positives"]
        usual = float(before.mean()) if len(before) else float("nan")
        hit = c[c["month"] == month]
        if len(hit):
            value, predicted = float(hit["positives"].iloc[0]), False
        elif prediction is not None:
            p = prediction[(prediction["community_id"] == comm) & (prediction["month"] == month)]
            if p.empty:
                continue
            value, predicted = float(p["expected"].iloc[0]), True
            # the usual for a future month: the 12 months before the data ended
            usual = float(c.sort_values("month").tail(12)["positives"].mean())
        else:
            continue
        rows.append(
            {
                "community_id": comm,
                "value": value,
                "usual": usual,
                "above_usual": max(0.0, value - usual) if np.isfinite(usual) else 0.0,
                "predicted": predicted,
            }
        )
    out = pd.DataFrame(rows).merge(info, left_on="community_id", right_index=True)
    return out.dropna(subset=["lat", "lon"]).reset_index(drop=True)


def backtest(cm: pd.DataFrame, cutoff: pd.Timestamp, horizon: int = 3) -> dict:
    """Predict the `horizon` months from `cutoff` using only earlier data; compare with what
    happened. Errors are mean absolute differences in positives per community-month, for the
    model and for a simple guess (each place's average over its last 12 months)."""
    months = [cutoff + pd.DateOffset(months=i) for i in range(horizon)]
    index = season_index(cm[cm["month"] < cutoff])
    model_err, naive_err = [], []
    for _, c in cm.groupby("community_id"):
        past = pd.DataFrame(c[c["month"] < cutoff])
        if len(past) < 12:
            continue
        guess = _predict_one(past, [cast(pd.Timestamp, pd.Timestamp(m)) for m in months], index)
        naive = float(past.sort_values("month").tail(12)["positives"].mean())
        for m, g in zip(months, guess, strict=True):
            actual = c[c["month"] == m]["positives"]
            if len(actual):
                model_err.append(abs(g - float(actual.iloc[0])))
                naive_err.append(abs(naive - float(actual.iloc[0])))
    return {
        "cutoff": cutoff,
        "months": horizon,
        "model_error": float(np.mean(model_err)) if model_err else float("nan"),
        "naive_error": float(np.mean(naive_err)) if naive_err else float("nan"),
        "n": len(model_err),
    }


def map_counts(
    tables: dict[str, pd.DataFrame],
    tests: pd.DataFrame,
    what: str,
    year: int | None = None,
    month: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Records per community for the map: "tests", "positives" (Strep A) or "arf" (register
    ARF episodes, placed by the patient's community). Optionally one year only."""
    if what == "arf":
        arf = tables["arf_episodes"].merge(
            tables["patients"][["patient_id", "community_id"]], on="patient_id", how="left"
        )
        when = pd.to_datetime(arf["onset_date"], errors="coerce")
        if year is not None:
            arf = arf[when.dt.year == year]
        if month is not None:
            arf = arf[when.dt.to_period("M").dt.to_timestamp() == month]
        counts = arf.groupby("community_id").size()
        comm = tables["communities"]
        info = comm.set_index("community_id")[["lat", "lon"]].assign(
            community=comm.set_index("community_id").get("community_name", comm["community_id"])
        )
    else:
        d = tests if what == "tests" else tests[tests["result"] == "Positive"]
        if year is not None:
            d = d[d["visit_date"].dt.year == year]
        if month is not None:
            d = d[d["visit_date"].dt.to_period("M").dt.to_timestamp() == month]
        counts = d.groupby("community_id").size()
        info = tests.groupby("community_id")[["community", "lat", "lon"]].first()
    out = info.join(pd.Series(counts, name="count"), how="inner").reset_index()
    out = out[out["count"] > 0].dropna(subset=["lat", "lon"])
    return out[["community_id", "community", "lat", "lon", "count"]].reset_index(drop=True)


EARTH_BANDS = [
    (243, 232, 214),
    (231, 207, 170),
    (214, 174, 124),
    (189, 134, 80),
    (150, 88, 44),
    (108, 48, 20),
]


def land_mask(lon: np.ndarray, lat: np.ndarray, outline: dict) -> np.ndarray:
    """True where (lon, lat) falls inside any polygon of a GeoJSON outline (even-odd rule)."""
    inside = np.zeros(lon.shape, dtype=bool)
    for feature in outline["features"]:
        geom = feature["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polys:
            for ring in poly:
                r = np.asarray(ring, dtype=float)
                x1, y1 = r[:-1, 0], r[:-1, 1]
                x2, y2 = r[1:, 0], r[1:, 1]
                for a, b, c, d in zip(x1, y1, x2, y2, strict=True):
                    crosses = (b > lat) != (d > lat)
                    if not crosses.any():
                        continue
                    xs = a + (lat - b) * (c - a) / ((d - b) or 1e-12)
                    inside ^= crosses & (lon < xs)
    return inside


def density_image(
    points: pd.DataFrame,
    bounds: tuple[float, float, float, float],
    outline: dict,
    cell: float = 0.2,
    sigma: float = 1.6,
    bands: list[tuple[int, int, int]] = EARTH_BANDS,
    floor: float = 0.06,
    smooth: bool = False,
    mask: np.ndarray | None = None,
) -> np.ndarray:
    """An RGBA image (north row first) of weighted point density, smoothed with a Gaussian of
    `sigma` degrees and clipped to land. Stepped into colour bands like a contour map, or with
    `smooth`, a continuous colour ramp that fades out at the edges (for laying over a map).
    Pass a precomputed land `mask` (same grid) to save time on repeat draws."""
    west, south, east, north = bounds
    lons = west + cell * (np.arange(round((east - west) / cell)) + 0.5)
    lats = north - cell * (np.arange(round((north - south) / cell)) + 0.5)
    grid_lon, grid_lat = np.meshgrid(lons, lats)
    dens = np.zeros(grid_lon.shape)
    for lon, lat, w in zip(points["lon"], points["lat"], points["weight"], strict=True):
        if w > 0:
            dens += w * np.exp(-((grid_lon - lon) ** 2 + (grid_lat - lat) ** 2) / (2 * sigma**2))
    img = np.zeros((*dens.shape, 4), dtype=np.uint8)
    if dens.max() <= 0:
        return img
    level = dens / dens.max()
    land = mask if mask is not None else land_mask(grid_lon, grid_lat, outline)
    show = (level >= floor) & land
    palette = np.array(bands, dtype=float)
    if smooth:
        t = np.clip((level - floor) / (1 - floor), 0, 1) ** 0.7  # lift the mid tones
        pos = t * (len(bands) - 1)
        lo = np.floor(pos).astype(int).clip(0, len(bands) - 2)
        frac = (pos - lo)[..., None]
        img[..., :3] = (palette[lo] * (1 - frac) + palette[lo + 1] * frac).astype(np.uint8)
        fade = np.clip((level - floor) / 0.35, 0, 1) ** 0.8
        img[..., 3] = np.where(show, 40 + 195 * fade, 0).astype(np.uint8)
        return img
    edges = np.linspace(floor, 1.0, len(bands) + 1)[1:-1]
    which = np.digitize(level, edges)
    img[..., :3] = palette[which].astype(np.uint8)
    img[..., 3] = np.where(show, 215, 0).astype(np.uint8)
    return img


def onto_land(
    points: pd.DataFrame,
    outline: dict,
    max_shift: float = 1.5,
    step: float = 0.05,
    margin: float = 0.1,
) -> pd.DataFrame:
    """For display only: move points that fall in the sea to the nearest spot a little inland.
    The organisers' invented communities have rough locations; this keeps dots off the ocean.
    Points already on land are untouched. Adds a `moved` column."""
    out = points.copy()
    lon = out["lon"].to_numpy(dtype=float, copy=True)
    lat = out["lat"].to_numpy(dtype=float, copy=True)
    on = land_mask(lon, lat, outline)
    moved = np.zeros(len(out), dtype=bool)
    offsets = np.arange(-max_shift, max_shift + step / 2, step)
    dx, dy = np.meshgrid(offsets, offsets)
    order = np.argsort((dx**2 + dy**2).ravel())
    dx, dy = dx.ravel()[order], dy.ravel()[order]
    for i in np.where(~on)[0]:
        cx, cy = lon[i] + dx, lat[i] + dy
        ok = land_mask(cx, cy, outline)
        for ox, oy in ((margin, 0), (-margin, 0), (0, margin), (0, -margin)):
            ok &= land_mask(cx + ox, cy + oy, outline)
        if ok.any():
            j = int(np.argmax(ok))  # candidates are sorted nearest first
            lon[i], lat[i], moved[i] = cx[j], cy[j], True
    out["lon"], out["lat"], out["moved"] = lon, lat, moved
    return out
