"""python app_tests/test_app.py  - runs the app without a browser."""
import json
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))


def text(at):
    return " ".join(e.value for kind in (at.header, at.warning, at.error, at.success, at.markdown, at.caption) for e in kind)


def slider(at, label):
    return next(s for s in at.slider if s.label.startswith(label))


def metric(at, label):
    return next(m.value for m in at.metric if m.label.startswith(label)).replace("\\", "")


at = AppTest.from_file(str(ROOT / "views/example.py"), default_timeout=30).run()
assert not at.exception, at.exception
assert "No detectable effect" in text(at)
assert [t.label for t in at.tabs] == ["Can we trust it?", "Did anyone respond?", "Did it pay off?", "What next?"]

# The sliders reproduce every row of the published break-even table
saved = json.loads((ROOT / "reports/campaign_8/worth_it.json").read_text())
for case in saved["cases"]:
    slider(at, "Cost").set_value(case["contact_cost"])
    slider(at, "Profit").set_value(round(case["margin"] * 100))
    at.run()
    assert not at.exception
    assert metric(at, "Weekly lift needed") == f"${case['break_even_lift_per_week']:.2f}", case
    net = case["net_per_household"]["estimate"]
    assert metric(at, "Best estimate") == f"-${abs(net):.2f}", (case, metric(at, "Best estimate"))
    assert "can’t settle it" in text(at)

for effect, households in saved["households_per_arm_by_effect"].items():
    slider(at, "Smallest").set_value(float(effect)).run()
    assert metric(at, "Households") == f"{households:,}"

slider(at, "Cost").set_value(5.0)
slider(at, "Profit").set_value(5)
at.run()
assert "very likely lost money" in text(at)

# The planted-lift sentence matches the saved simulation
planted = {r["planted"]: r["unmatched"]["detected"] for r in json.loads((ROOT / "reports/campaign_8/planted_lift.json").read_text())["results"]}
assert f"{planted[5]:.0%}" in text(at) and f"{planted[3]:.0%}" in text(at)

# Failed campaigns must never show a lift, segments or profit
for campaign in (13, 5):
    at.button_group[0].set_value(campaign).run()
    assert not at.exception, at.exception
    assert "the check failed" in text(at) and "No lift is claimed" in text(at)
    assert not at.tabs and not at.metric and "No detectable effect" not in text(at)
print("app tests passed")
