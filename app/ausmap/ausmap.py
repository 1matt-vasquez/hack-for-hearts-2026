"""Build the zoomable map of Australia as one HTML page. It still works, as an outline, without internet."""

import json
from pathlib import Path

import contourpy
import numpy as np
import requests

ASSETS = Path(__file__).parent / "assets"
SQUEEZE = 0.89  # cos(27 deg): a degree of longitude is shorter than a degree of latitude
BOX = (111.0, 156.0, -45.0, -8.5)
RAMP = ["#FBE3C0", "#F5C48A", "#E99C58", "#D0703A", "#A84A24", "#742E17"]
LEVELS = [0.04, 0.12, 0.25, 0.42, 0.62, 0.82]
STREET = {
    "url": "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    "credit": '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a> contributors',
}


def google_tiles(key):
    """Start a Google Map Tiles session. Raise requests.RequestException or KeyError if Google says no."""
    reply = requests.post(
        "https://tile.googleapis.com/v1/createSession",
        params={"key": key},
        timeout=8,
        json={"mapType": "roadmap", "language": "en-AU", "region": "AU"},
    )
    reply.raise_for_status()
    login = f"session={reply.json()['session']}&key={key}"
    return {
        "url": "https://tile.googleapis.com/v1/2dtiles/{z}/{x}/{y}?" + login,
        "credit": "",
        "viewport": f"https://tile.googleapis.com/tile/v1/viewport?{login}",
    }


def density_grid(points, spread=1.4):
    """Add one smooth hill per community. A taller hill means more records there.
    The grid is finer for tighter hills, and only covers the area around the communities."""
    step = min(0.25, spread / 4)
    pad = 4 * spread
    west = max(BOX[0], points["lon"].min() - pad) if len(points) else BOX[0]
    east = min(BOX[1], points["lon"].max() + pad) if len(points) else BOX[1]
    south = max(BOX[2], points["lat"].min() - pad) if len(points) else BOX[2]
    north = min(BOX[3], points["lat"].max() + pad) if len(points) else BOX[3]
    lon, lat = np.arange(west, east, step), np.arange(south, north, step)
    gx, gy = np.meshgrid(lon, lat)
    z = np.zeros_like(gx)
    for p in points.itertuples():
        z += p.records * np.exp(
            -(((gx - p.lon) * SQUEEZE) ** 2 + (gy - p.lat) ** 2) / (2 * spread**2)
        )
    return lon, lat, z


def _glow(points, top=None, spread=1.4):
    if not points["records"].sum():
        return []
    grid = density_grid(points, spread)
    top = grid[2].max() if top is None or spread != 1.4 else top
    contours = contourpy.contour_generator(*grid, fill_type=contourpy.FillType.OuterOffset)
    layers = []
    for share, colour in zip(LEVELS, RAMP):
        polygons, offsets = contours.filled(share * top, 1e12)
        shapes = [
            [poly[a:b].round(3).tolist() for a, b in zip(off[:-1], off[1:])]
            for poly, off in zip(polygons, offsets)
        ]
        if shapes:
            layers.append(
                {"colour": colour, "shape": {"type": "MultiPolygon", "coordinates": shapes}}
            )
    return layers


def build_map(points, regions, top, tiles=None, focus=None, insights=None, region_insights=None, layers="Both"):
    """Return the map page.

    points: community_id, community_name, clinic_name, health_region, jurisdiction, lat, lon, records, number, rows.
    regions: the same for whole regions: health_region, number. number: text on the pin. rows: [label, value] pairs.
    """
    places = [
        {
            "id": p.community_id,
            "name": p.community_name,
            "where": f"{p.clinic_name}, {p.health_region}, {p.jurisdiction}",
            "lat": p.lat,
            "lon": p.lon,
            "number": p.number,
            "rows": p.rows,
            "insight": (insights or {}).get(str(p.community_id)),
        }
        for p in points.itertuples()
    ]
    groups = []
    for name, group in points.groupby("health_region"):
        groups.append(
            {
                "name": name,
                "lat": group["lat"].mean(),
                "lon": group["lon"].mean(),
                "number": regions[name],
                "where": "",
                "rows": [],
                "box": [
                    [group["lat"].min(), group["lon"].min()],
                    [group["lat"].max(), group["lon"].max()],
                ],
                "insight": (region_insights or {}).get(str(name)),
            }
        )
    states = json.loads((ASSETS / "australia_states.json").read_text())
    outline = [{"type": "MultiPolygon", "coordinates": s["polygons"]} for s in states]
    show = {"pins": layers in ("Numbers", "Both"), "glow": layers in ("Heat", "Both")}
    content = {
        "tiles": tiles or STREET,
        "states": outline,
        "glow": _glow(points, top),
        # Sharper glow as you zoom in: broad across Australia, tight around each community.
        "glows": [
            {"min": 0, "max": 5, "layers": _glow(points, spread=1.0)},
            {"min": 5, "max": 7.5, "layers": _glow(points, spread=0.4)},
            {"min": 7.5, "max": 99, "layers": _glow(points, spread=0.12)},
        ],
        "places": places,
        "regions": groups,
        "focus": focus,
        "show": show,
    }
    # "<" is escaped so that no name in the data can end the script early.
    text = json.dumps(content).replace("<", "\\u003c")
    page = (ASSETS / "map.html").read_text(encoding="utf-8")
    page = page.replace(
        "/*LEAFLET_CSS*/", (ASSETS / "leaflet" / "leaflet.css").read_text(encoding="utf-8")
    )
    page = page.replace(
        "/*LEAFLET_JS*/", (ASSETS / "leaflet" / "leaflet.js").read_text(encoding="utf-8")
    )
    return page.replace("/*DATA*/", text)
