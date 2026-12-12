"""Predict how many Strep A tests and treatments each clinic will need in the next three months.

The model is a Poisson regression: a formula for counts. It learns two things from past months:
how busy each clinic usually is, and how the season changes the number of visits.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import PoissonRegressor

from worklist import TODAY

AHEAD = [1, 2, 3]  # months after the current, unfinished month
FIRST_TEST = 18  # months of history before the first check, so the model sees every season
LIKELY = 0.8  # the range should hold the real number 8 times in 10


def monthly_counts(records):
    """Months down, clinics across. Uses only months that were complete on TODAY."""
    months = pd.period_range("2023-01", TODAY.to_period("M") - 1, freq="M")
    month = records["visit_date"].dt.to_period("M").rename("month")
    return records.groupby([month, "community_id"]).size().unstack(fill_value=0).reindex(months, fill_value=0)


def _inputs(months, clinics):
    """One row for each month and clinic: which clinic it is, and the time of year as a smooth wave."""
    angle = np.repeat([2 * np.pi * m.month / 12 for m in months], clinics)
    return np.column_stack([np.tile(np.eye(clinics), (len(months), 1)), np.sin(angle), np.cos(angle)])


def predict(history, months):
    """Predicted count for each month and clinic."""
    clinics = history.shape[1]
    model = PoissonRegressor(alpha=1e-3, max_iter=500).fit(_inputs(history.index, clinics), history.to_numpy().ravel())
    return pd.DataFrame(model.predict(_inputs(months, clinics)).reshape(len(months), clinics), index=months, columns=history.columns)


def check_past(counts):
    """Pretend to be at earlier dates, predict three months, then compare with what really happened."""
    predicted, recent, last_year, actual = [], [], [], []
    for cut in range(FIRST_TEST, len(counts) - max(AHEAD)):
        target = [cut + step for step in AHEAD]
        history = counts.iloc[:cut]
        predicted.append(predict(history, counts.index[target]).sum())
        recent.append(history.iloc[-3:].sum())
        last_year.append(counts.iloc[[t - 12 for t in target]].sum())
        actual.append(counts.iloc[target].sum())
    return tuple(np.array(x, float) for x in (predicted, recent, last_year, actual))


def build_forecast(records):
    """Return (table with one row per clinic, monthly totals, accuracy numbers)."""
    counts = monthly_counts(records)
    this_month = TODAY.to_period("M")
    coming = predict(counts, [this_month + step for step in [0, *AHEAD]])
    expected = coming.iloc[1:].sum()

    predicted, recent, last_year, actual = check_past(counts)
    # Busy clinics vary more. Past misses tell us how wide the range must be.
    width = np.quantile(np.abs(actual - predicted) / np.sqrt(predicted), LIKELY)
    margin = width * np.sqrt(expected)
    table = pd.DataFrame({"recent": counts.iloc[-3:].sum(), "expected": expected, "low": np.floor((expected - margin).clip(lower=0)), "high": np.ceil(expected + margin)})
    change = table["expected"] - table["recent"]
    # Say "more" or "less" only when the change is bigger than the model's usual miss.
    table["change"] = np.select([change > margin, change < -margin], ["More", "Less"], "About the same")

    totals = pd.concat(
        [
            pd.DataFrame({"Month": counts.index.to_timestamp(), "Count": counts.sum(axis=1).to_numpy(), "Type": "Recorded"}),
            pd.DataFrame({"Month": coming.index.to_timestamp(), "Count": coming.sum(axis=1).to_numpy(), "Type": "Predicted"}),
        ]
    )
    miss = lambda guess: float(np.abs(guess - actual).mean())
    accuracy = {"model": miss(predicted), "recent": miss(recent), "last_year": miss(last_year), "typical": float(actual.mean()), "checks": len(actual)}
    return table, totals, accuracy


def share_stock(needed, stock):
    """Split the stock in proportion to need. Whole items only, and never more than a clinic needs."""
    needed = needed.astype(float)
    if stock >= needed.sum():
        return needed.astype(int)
    exact = needed * stock / needed.sum()
    share = np.floor(exact)
    left = int(stock - share.sum())
    share[(exact - share).sort_values(ascending=False, kind="stable").index[:left]] += 1
    return share.astype(int)
