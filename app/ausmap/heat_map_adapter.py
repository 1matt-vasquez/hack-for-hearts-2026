"""Feed the main app's heat map points into the zoomable map in ausmap.py.

Input is the `pts` table from app_pages/heat_map.py: community_id, community, lat, lon, weight, label.
"""

import pandas as pd

try:
    from . import ausmap
except ImportError:  # run from inside clinic_followup/
    import ausmap


def heat_map_html(pts, tables, value, title, hide_small=True, decimals=0, focus=None, tiles=None, insights=None, region_insights=None, layers="Both", suffix="", region_text=None):
    """Return one HTML page for st.iframe.

    value: the numeric column shown on the pins, such as "count". Region pins show its sum.
    title: what the number means, such as "Positive Strep A tests".
    hide_small: show counts below 5 as "<5". Turn it off for predicted values.
    focus: a community_id to zoom to, with its card open.
    """
    places = tables["communities"][["community_id", "clinic_name", "region_id"]].merge(
        tables["regions"][["region_id", "health_region", "jurisdiction"]], on="region_id"
    )
    points = pts.merge(places, on="community_id", how="inner").rename(
        columns={"community": "community_name"}
    )
    points["records"] = points["weight"].astype(float).clip(lower=0)

    def text(number):
        if pd.isna(number):
            return "–"
        return "<5" if hide_small and number < 5 else f"{number:,.{decimals}f}{suffix}"

    points["number"] = points[value].map(text)
    # The label can hold the exact count, so leave it out when that count is hidden.
    points["rows"] = [
        [[title, p.number]] + ([] if p.number == "<5" else [["Detail", str(p.label)]])
        for p in points.itertuples()
    ]
    if region_text is not None:  # e.g. a rate worked out from each region's own totals
        regions = pd.Series(region_text).reindex(points["health_region"].unique()).fillna("–")
    else:
        regions = points.groupby("health_region")[value].sum().map(text)
    top = ausmap.density_grid(points)[2].max() if len(points) else 1
    return ausmap.build_map(points, regions, top, tiles, focus, insights, region_insights, layers)
