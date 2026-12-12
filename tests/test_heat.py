"""Heat map data: positives per community per month, each place's own usual, and a prediction.
Made-up tables only."""

import numpy as np
import pandas as pd
import pytest

from app.core.heat import backtest, heat_points, predict_positives

MONTHS = pd.date_range("2023-01-01", "2025-11-01", freq="MS")


def _cm(seasonal: bool = True) -> pd.DataFrame:
    """Two communities sharing a wet season (positives double in Feb-Mar). A runs at 10 a
    month, B at 5. With seasonal=False both are flat."""
    rows = []
    for comm, lat, lon in [("A", -12.0, 130.0), ("B", -20.0, 120.0)]:
        for m in MONTHS:
            base = 10.0 if comm == "A" else 5.0
            if seasonal and m.month in (2, 3):
                base *= 2
            rows.append(
                {
                    "community_id": comm,
                    "community": f"Community {comm}",
                    "month": m,
                    "positives": int(base),
                    "tests": int(base * 2),
                    "lat": lat,
                    "lon": lon,
                }
            )
    return pd.DataFrame(rows)


def test_prediction_uses_shared_season_and_own_level():
    pred = predict_positives(_cm(), horizon=4).set_index(["community_id", "month"])
    assert pred.loc[("A", pd.Timestamp("2026-02-01")), "expected"] == pytest.approx(20, abs=1)
    assert pred.loc[("A", pd.Timestamp("2025-12-01")), "expected"] == pytest.approx(10, abs=1)
    assert pred.loc[("B", pd.Timestamp("2026-02-01")), "expected"] == pytest.approx(10, abs=1)
    assert pred.loc[("B", pd.Timestamp("2025-12-01")), "expected"] == pytest.approx(5, abs=1)
    assert pred.index.get_level_values("month").min() == pd.Timestamp("2025-12-01")


def test_heat_points_actual_month_against_own_usual():
    cm = _cm()
    pts = heat_points(cm, month=pd.Timestamp("2025-03-01")).set_index("community_id")
    assert pts.loc["A", "value"] == 20
    assert pts.loc["A", "usual"] == pytest.approx(
        cm[cm.community_id == "A"].positives.iloc[-13:-1].mean(), abs=2
    )
    assert pts.loc["A", "above_usual"] > 5
    assert pts.loc["B", "above_usual"] > 2  # B also doubles in March
    assert {"lat", "lon", "community"} <= set(pts.columns)


def test_heat_points_for_a_predicted_month():
    cm = _cm()
    pred = predict_positives(cm, horizon=4)
    pts = heat_points(cm, month=pd.Timestamp("2026-02-01"), prediction=pred).set_index(
        "community_id"
    )
    assert pts.loc["A", "value"] == pytest.approx(20, abs=1)
    assert bool(pts.loc["A", "predicted"])


def test_backtest_reports_error_against_a_simple_guess():
    res = backtest(_cm(), cutoff=pd.Timestamp("2025-01-01"), horizon=3)
    assert set(res) >= {"model_error", "naive_error", "months", "cutoff"}
    assert res["model_error"] < res["naive_error"]  # it learns the wet-season rise


def test_backtest_on_noise_is_not_magic():
    rng = np.random.default_rng(0)
    cm = _cm(seasonal=False)
    cm["positives"] = rng.poisson(10, len(cm))  # no pattern at all
    res = backtest(cm, cutoff=pd.Timestamp("2025-06-01"), horizon=3)
    assert res["model_error"] > 1  # can't predict pure noise


def test_map_counts_tests_positives_and_arf_by_year():
    from app.core.heat import map_counts

    tests = pd.DataFrame(
        {
            "community_id": ["A", "A", "B"],
            "community": ["Alpha", "Alpha", "Bravo"],
            "lat": [-12.0, -12.0, -20.0],
            "lon": [130.0, 130.0, 120.0],
            "visit_date": pd.to_datetime(["2024-03-01", "2025-03-01", "2025-04-01"]),
            "result": ["Positive", "Negative", "Positive"],
        }
    )
    tables = {
        "communities": pd.DataFrame(
            {
                "community_id": ["A", "B", "C"],
                "community_name": ["Alpha", "Bravo", "Charlie"],
                "lat": [-12.0, -20.0, -30.0],
                "lon": [130.0, 120.0, 140.0],
            }
        ),
        "patients": pd.DataFrame({"patient_id": ["P1", "P2"], "community_id": ["C", "A"]}),
        "arf_episodes": pd.DataFrame(
            {
                "patient_id": ["P1", "P1", "P2"],
                "onset_date": ["2015-01-01", "2025-02-01", "2025-05-01"],
            }
        ),
    }
    pos = map_counts(tables, tests, "positives").set_index("community")["count"]
    assert pos.to_dict() == {"Alpha": 1, "Bravo": 1}
    every = map_counts(tables, tests, "tests", year=2025).set_index("community")["count"]
    assert every.to_dict() == {"Alpha": 1, "Bravo": 1}
    arf = map_counts(tables, tests, "arf").set_index("community")["count"]
    assert arf.to_dict() == {"Alpha": 1, "Charlie": 2}
    assert map_counts(tables, tests, "arf", year=2015)["count"].sum() == 1


def _square_outline() -> dict:
    """A 10-degree square 'continent' from lon 120-130, lat -30 to -20."""
    ring = [[120, -30], [130, -30], [130, -20], [120, -20], [120, -30]]
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {},
                "geometry": {"type": "MultiPolygon", "coordinates": [[ring]]},
            }
        ],
    }


def test_land_mask_inside_and_outside():
    from app.core.heat import land_mask

    lon = np.array([125.0, 135.0, 121.0])
    lat = np.array([-25.0, -25.0, -29.0])
    assert land_mask(lon, lat, _square_outline()).tolist() == [True, False, True]


def test_density_image_is_clipped_to_land_and_peaks_at_heavy_points():
    from app.core.heat import density_image

    pts = pd.DataFrame({"lon": [123.0, 128.0], "lat": [-23.0, -27.0], "weight": [10.0, 1.0]})
    bounds = (115.0, -35.0, 135.0, -15.0)
    img = density_image(pts, bounds, _square_outline(), cell=0.5, sigma=1.0)
    assert img.shape == (40, 40, 4)
    alpha = img[..., 3]

    # row 0 is the north edge (lat -15), column 0 the west edge (lon 115)
    def px(lon, lat):
        return int((-15 - lat) / 0.5), int((lon - 115) / 0.5)

    assert alpha[px(133, -25)] == 0  # sea
    assert alpha[px(123, -23)] > 0  # heavy point on land
    assert (
        img[px(123, -23)][2] < img[px(128, -27)][2] or alpha[px(128, -27)] == 0
    )  # darker at the heavy point


def test_smooth_density_fades_out_from_the_peak():
    from app.core.heat import density_image, land_mask

    pts = pd.DataFrame({"lon": [125.0], "lat": [-25.0], "weight": [5.0]})
    bounds = (115.0, -35.0, 135.0, -15.0)
    outline = _square_outline()
    img = density_image(pts, bounds, outline, cell=0.5, sigma=1.5, smooth=True)
    alpha = img[..., 3].astype(int)
    peak, mid, edge = alpha[20, 20], alpha[20, 23], alpha[20, 26]  # 0, 1.5 and 3 degrees east
    assert peak >= mid > edge > 0  # solid core, fading edge
    rgb = img[..., :3].astype(int).sum(axis=-1)
    assert rgb[20, 20] < rgb[20, 23] < rgb[20, 26]  # darker towards the peak
    # a precomputed land mask gives the same picture
    lons = 115.0 + 0.5 * (np.arange(40) + 0.5)
    lats = -15.0 - 0.5 * (np.arange(40) + 0.5)
    mask = land_mask(*np.meshgrid(lons, lats), outline)
    same = density_image(pts, bounds, outline, cell=0.5, sigma=1.5, smooth=True, mask=mask)
    assert (same == img).all()


def test_map_counts_one_month():
    from app.core.heat import map_counts

    tests = pd.DataFrame(
        {
            "community_id": ["A", "A"],
            "community": ["Alpha", "Alpha"],
            "lat": [-12.0, -12.0],
            "lon": [130.0, 130.0],
            "visit_date": pd.to_datetime(["2025-03-05", "2025-04-02"]),
            "result": ["Positive", "Positive"],
        }
    )
    out = map_counts({}, tests, "positives", month=pd.Timestamp("2025-03-01"))
    assert out["count"].tolist() == [1]


def test_onto_land_moves_only_points_in_the_sea():
    from app.core.heat import land_mask, onto_land

    outline = _square_outline()  # land: lon 120-130, lat -30 to -20
    pts = pd.DataFrame({"lon": [125.0, 131.0], "lat": [-25.0, -25.0]})
    out = onto_land(pts, outline)
    assert out.loc[0, ["lon", "lat"]].tolist() == [125.0, -25.0]  # on land: untouched
    assert 129.0 < out.loc[1, "lon"] < 130.0  # in the sea: nudged just inside the coast
    assert land_mask(out["lon"].to_numpy(), out["lat"].to_numpy(), outline).all()
    assert out["moved"].tolist() == [False, True]
