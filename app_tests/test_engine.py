"""python app_tests/test_engine.py  - needs data/promolens.duckdb

The engine sees only CSV-style tables, and must match the original analysis."""
import json
import sys
import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
from engine import analyze, prepare  # noqa: E402

con = duckdb.connect(str(ROOT / "data/promolens.duckdb"), read_only=True)
raw = con.execute("select household_id::varchar id, transaction_date::varchar d, sales_value::varchar v from stg_transactions").df()
purchases, _ = prepare(raw, "id", "d", "v", "year")

for campaign in (8, 13):
    start, end = con.execute("select start_date, end_date from campaign_calendar where campaign_id = ?", [campaign]).fetchall()[0]
    ids = con.execute("select household_id::varchar id from stg_campaigns where campaign_id = ?", [campaign]).df()["id"]
    others = con.execute("""select household_id::varchar customer, start_date::timestamp "start", end_date::timestamp "end"
        from stg_campaigns join campaign_calendar using (campaign_id) where campaign_id <> ?""", [campaign]).df()
    began = time.time()
    got = analyze(purchases, ids, start, end, others)
    want = json.loads((ROOT / f"reports/campaign_{campaign}/unmatched.json").read_text())
    print(f"campaign {campaign}: {time.time() - began:.1f}s pass={got['pass']} reason={got['reason']} n={got['recipients']}/{got['others']}", got.get("lift", {}).get("money"), got["placebo"]["money"]["average"])
    assert got["pass"] == want["pass"]
    if campaign == 8:  # starts on a Monday, so the weeks are the same and so must the numbers be
        assert (got["recipients"], got["others"]) == (want["recipients"], want["others"])
        pairs = [(got["lift"]["money"], want["lift"]["whole basket, dollars"]), (got["lift"]["percent"], want["lift"]["whole basket, percent"]),
                 (got["placebo"]["money"]["average"], want["placebo"]["whole basket, dollars"]["average"])]
        for mine, theirs in pairs:
            assert abs(mine["estimate"] - theirs["estimate"]) < 1e-6, (mine, theirs)
            assert all(abs(mine[k] - theirs[k]) < 0.3 for k in ("low", "high")), (mine, theirs)
        saved = json.loads((ROOT / "reports/campaign_8/worth_it.json").read_text())
        assert abs(got["adjusted_sd"] - saved["adjusted_sd"]) < 1e-6
print("engine tests passed")
