# Handoff: heat map UX and UI

For the session that develops the main app. Take the heat map from this folder. The rest of the folder is a working reference.

## What is worth taking

1. **Two zoom levels.** Far out: one pin per region, with a name and a total. From zoom 6: one pin per community.
2. **Numbers on the pins.** A person reads the value without pointing at anything.
3. **Click to zoom.** A click on a region zooms to its communities. "Show all of Australia" goes back.
4. **Detail card.** A click on a community shows its name, clinic, region, state and values.
5. **Find a community.** A select box zooms the map to one community and opens its card.
6. **Names that do not collide.** Each name tries below, right, left, then above its pin. If nothing fits, it shows on hover.
7. **Colour that fades out.** The heat layer is hidden from zoom 7, so streets stay readable.
8. **Page scroll is safe.** The mouse wheel zooms only after one click on the map.
9. **Works offline.** Leaflet is bundled. If tiles fail, the state outline shows, with a short message.

## Files to copy

| File | Job |
|---|---|
| `assets/map.html` | All map UI: styles, pins, cards, zoom rules. This is the main file |
| `ausmap.py` | `build_map()` fills the template. `google_tiles()` starts a Google session |
| `heat_map_adapter.py` | `heat_map_html()` accepts the main app's `pts` table |
| `assets/leaflet/` | Leaflet 1.9.4 and its licence (BSD-2). Keep the licence |
| `assets/australia_states.json` | State outline |

Keep the files in the same layout, because `ausmap.py` looks for `assets/` beside itself.
None of them imports Streamlit, so they fit the `app/core/` rule.

Run `uv add contourpy requests`. The heat layer needs `contourpy`. Only the Google option needs `requests`.

## Use it in `app_pages/heat_map.py`

Replace the `with right:` block. `pts`, `tables`, `show` and `SHOW` already exist there.

```python
names = pts.set_index("community_id")["community"].sort_values()
focus = left.selectbox("Find a community", list(names.index), index=None, format_func=names.get, placeholder="All of Australia")
predicted = show in ("rising", "predicted")
with right:
    st.iframe(
        heat_map_html(pts, tables, "value" if predicted else "count", SHOW[show], hide_small=not predicted, decimals=1 if predicted else 0, focus=focus),
        height=600,
        alt=f"Zoomable map of Australia: {SHOW[show]}, with a pin for each region and community",
    )
```

For "Rising above its own usual", `value` is the month's positives. The colour still comes from `weight`.

## Google Maps

The two versions use **different Google products**, so a key must allow the right one.

- Main app: Maps JavaScript API.
- This map: Map Tiles API. Pass `tiles=ausmap.google_tiles(key)`. Cache the result for up to 12 hours. Catch `requests.RequestException`, `KeyError` and `ValueError`, then pass `tiles=None`.

`google_tiles()` was tested with a wrong key and a simulated reply only, never with a real key.
Google prefers its logo. This map shows the text "Google Maps".

## Things to check in the main app

- **CARTO raster tiles now say "API KEY REQUIRED"** across the map. That is why this map uses OpenStreetMap. The main app uses CARTO through pydeck, which may load a different tile type. Look at the "Street map" option on screen.
- **The heat image may be out of line with the coast.** The heat PNG has equal steps of latitude, but web maps use Mercator. A stretched image can be wrong by about 1.5 degrees in the middle of the map. This map avoids that: it draws the heat as polygons with real coordinates. Compare the edge of the heat with the coast.
- **Some invented communities sit in the sea**, such as Quandong Bay. The dataset has rough locations. Do not move them. Dingo Waters is on land and is good for a demo.
- **OpenStreetMap tiles are for light use.** They suit a demo. Choose a tile provider before a public launch.

## Ground rules

- The map compares no places. There is no ranked list, and tables are alphabetical.
- Counts below 5 show as "<5".
- Keep the note that the communities are invented, because real towns now appear beside them.
