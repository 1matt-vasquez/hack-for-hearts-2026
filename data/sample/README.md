# Sample data: SYNTHETIC, NOT REAL

Every row in this folder is made up by `scripts/make_mock_data.py` (fixed random seeds).
No real patients, communities or places. "Community 01" to "Community 12" are placeholders and
the coordinates are random points, not real locations.

- `strep_a_tests.csv`: 2,000 fake point-of-care Strep A skin-sore tests with a lab reference
  result (about 3% still pending). Rates differ between places, with a wet-season rise
  from December to March, so the charts have something to show.

The real synthetic data sets arrive on the day of the hackathon. These files only exist to
test the app.
