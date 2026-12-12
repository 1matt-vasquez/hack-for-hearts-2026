"""Mathew's zoomable map, fed with our data."""

import pandas as pd

from app.ausmap.heat_map_adapter import heat_map_html


def _tables():
    return {
        "communities": pd.DataFrame(
            {
                "community_id": ["A", "B"],
                "clinic_name": ["Alpha Clinic", "Bravo Clinic"],
                "region_id": ["R1", "R1"],
            }
        ),
        "regions": pd.DataFrame(
            {"region_id": ["R1"], "health_region": ["NT Region A"], "jurisdiction": ["NT"]}
        ),
    }


def _pts():
    return pd.DataFrame(
        {
            "community_id": ["A", "B"],
            "community": ["Alpha <script>", "Bravo"],
            "lat": [-12.0, -13.0],
            "lon": [131.0, 132.0],
            "count": [3, 40],
            "weight": [3, 40],
            "label": ["3", "40"],
        }
    )


def test_map_page_has_our_places_and_hides_small_counts():
    html = heat_map_html(_pts(), _tables(), "count", "Positive Strep A tests")
    assert "Bravo" in html and "Bravo Clinic" in html and "NT Region A" in html
    assert '"number": "<5"'.replace("<", "\\u003c") in html  # 3 is shown as <5
    assert '"number": "40"' in html


def test_names_cannot_break_out_of_the_page():
    html = heat_map_html(_pts(), _tables(), "count", "Positive Strep A tests")
    assert "Alpha <script>" not in html
    assert "Alpha \\u003cscript>" in html


def test_focus_and_tiles_pass_through():
    tiles = {"url": "https://example.test/{z}/{x}/{y}.png", "credit": "test"}
    html = heat_map_html(_pts(), _tables(), "count", "Tests", focus="B", tiles=tiles)
    assert '"focus": "B"' in html and "example.test" in html
