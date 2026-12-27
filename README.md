# PromoLens

[![tests](https://github.com/yush08/PromoLens/actions/workflows/tests.yml/badge.svg)](https://github.com/yush08/PromoLens/actions/workflows/tests.yml)

Which grocery campaigns were worth running, and who should get the next one?

**[Open the live app](https://yush08.github.io/PromoLens/)** (the first visit takes about 20 seconds to start)

PromoLens estimates campaign lift when campaigns were **not** randomized. The retailer chose
who received each one, so every comparison is tested at fake start dates before its lift is trusted.

**The recommendation:** don't repeat campaign 8 on the current evidence. Run the next campaign with a
randomized holdout group. [Why, and how big a test](docs/recommendation.md).

![The app's verdict on campaign 8: no detectable effect on spending](docs/images/app.png)

## Results

| Campaign | Pre-campaign check | Lift per household per week |
|---|---|---|
| [8](docs/readouts/campaign_8.md) (type A) | Pass | $0.16 (95% interval -$2.49 to $2.90): no detectable effect |
| [13](docs/readouts/campaign_13.md) (type A) | Fail | Not claimed |
| [5](docs/readouts/campaign_5.md) (type B) | Fail | Not claimed, too few recipients |

None of [seven segments](docs/readouts/campaign_8_segments.md) of campaign 8 shows a lift either: past
spend, kids and income were tested.

A first version matched households on past spend and showed a $3.17 lift for campaign 8. It also
found a false lift at a fake start date, so it was dropped. The campaign 8 readout explains why.

**Would it have caught a real effect?** In 2,000 simulated campaigns with a known lift added, the final
method found the right size on average, and detected a $5 lift 85% of the time and a $3 lift half the time.
Matching overstated every lift by about $5. The final method narrowly missed two of its three preset
accuracy rules: see the [planted-lift test](docs/readouts/planted_lift.md).

These three were chosen from 27 campaigns: see [the campaign picks](docs/campaign_picks.md).

## Run it yourself

The [live app](https://yush08.github.io/PromoLens/) is `index.html`, which runs the same Streamlit code in the browser with
[stlite](https://github.com/whitphx/stlite). To run it with a normal Python server instead, you need Python 3.12. Run from the project root:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

On macOS or Linux, activate with `source .venv/bin/activate`. The app shows each campaign's check,
and for campaign 8 its segments, a profit calculator with your own cost and margin, and the size of
test needed next. It reads the saved summaries in `reports/`, so it needs no data download.

## Analyze your own campaign

The app's second page runs the same method on any shop's data. Upload two CSV files, purchases
(customer ID, date, amount) and campaign recipients (customer ID), then enter the campaign's dates. To
try it without data, choose the made-up sample.

- **It needs** at least 12 full weeks of purchases before the campaign, ideally 18, and at least 100
  active customers in each group.
- **It refuses to answer** when the fake start dates show a false effect. In 200 made-up shops with
  nothing wrong, it still refused 13.5%. When it did answer, its 95% interval contained the planted lift
  94.8% of the time.
- **It was checked** by exporting campaign 8 to CSV and uploading it, which gives the same result as the
  original analysis.
- **Privacy:** in the live app, Python runs inside your browser, so your files never leave your computer.
  If you run the app on a server instead, uploaded files go to that server's memory and aren't saved.

## Rebuild everything

```
python scripts/export_raw.py
dbt build --profiles-dir .
python analysis/unmatched.py 8
python analysis/unmatched.py 13
python analysis/unmatched.py 5
python analysis/planted_lift.py 8
python analysis/segments.py 8
python analysis/worth_it.py 8
python app_tests/test_app.py
python app_tests/test_upload.py
python app_tests/test_engine.py
```

The build creates `data/promolens.duckdb` and runs every dbt test. The dropped matching method is in
`analysis/lift.py`. GitHub runs the data build and all three test files on every push.

## Models

Staging models clean one raw table each. The marts:

| Model | One row per |
|---|---|
| `household_weekly_spend` | household and week, including weeks with no spending |
| `campaign_calendar` | campaign |
| `campaign_overlap` | pair of campaigns that ran at the same time |
| `household_campaign_exposure` | household and campaign, with its comparison group |
| `household_weekly_department_spend` | household, week and department with a purchase |
| `campaign_product_weekly_spend` | campaign, household and week with a purchase of its coupon products |
| `coupon_cost` | recipient and campaign |
| `campaign_screen` | campaign, with each selection rule |

## Decisions in the data

- **Shopping dates are US Eastern.** Raw timestamps are UTC, which puts 18% of baskets on the
  wrong day. In Eastern time the package's weeks run exactly Monday to Sunday.
- **Weeks without a purchase count as $0.** Leaving them out would hide changes in how often
  people shop.
- **Week 1 is a single day** (Jan 1, 2017), so it is flagged as incomplete.
- **Repeated coupon rows are removed:** 4,872 exact duplicates.
- **4,836 transaction rows have no product record.** They are kept, and a test fails if the
  number grows.

## Limits

- `sales_value` is what the retailer receives. It is revenue, not profit.
- The data is a panel of 2,469 frequent shoppers, not a whole store.
- Demographics cover only 801 households.
- Lift estimates assume both groups would have changed by the same amount without the campaign.
  Fake start dates test this but cannot prove it.

## Data

The Complete Journey (dunnhumby / 84.51°), through the
[completejourney-py](https://cunningjames.github.io/completejourney_py/user-guide/datasets)
package. The raw data is not in this repository.
