"""Creates the made-up shop used by the app's sample. Nobody in it is real.

A lift averaging about $6 per recipient per week is planted during the campaign, so the
right answer is known. Recipients spend more to begin with, as they usually do.

The seed was chosen so this shop passes the fake-start check. About 1 in 7 made-up shops
like it are turned away by chance.

    python samples/make_sample.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(2026)
CUSTOMERS, WEEKS, FIRST_DAY = 1600, 26, pd.Timestamp("2025-01-06")
START_WEEK, CAMPAIGN_WEEKS, LIFT = 21, 5, 6.0

ids = np.array([f"C{n:05d}" for n in range(1, CUSTOMERS + 1)])
usual = rng.gamma(6, 6, CUSTOMERS)
treated = rng.random(CUSTOMERS) < np.clip(usual / 110, 0.05, 0.8)
visits = np.clip(rng.normal(0.75, 0.12, CUSTOMERS), 0.3, 0.98)

rows = []
for week in range(WEEKS):
    shops = rng.random(CUSTOMERS) < visits
    amount = usual / visits * rng.gamma(9, 1 / 9, CUSTOMERS)
    if START_WEEK <= week < START_WEEK + CAMPAIGN_WEEKS:
        amount = amount + treated * LIFT / visits
    day = FIRST_DAY + pd.to_timedelta(7 * week + rng.integers(0, 7, CUSTOMERS), unit="D")
    rows.append(pd.DataFrame({"customer_id": ids, "date": day, "amount": amount.round(2)})[shops])

folder = Path(__file__).resolve().parent
sales = pd.concat(rows).sort_values(["date", "customer_id"])
sales.to_csv(folder / "purchases.csv", index=False, date_format="%Y-%m-%d")
pd.DataFrame({"customer_id": ids[treated]}).to_csv(folder / "recipients.csv", index=False)
print(len(sales), "purchases,", treated.sum(), "recipients")
