from streamlit.testing.v1 import AppTest
from pathlib import Path

a = AppTest.from_file(str(Path(__file__).with_name("app.py"))).run(timeout=20)
assert not a.exception
for s in a.slider:
    if s.label != "Rent ($/month)":
        s.set_value(0)
next(b for b in a.button if b.label == "Update matches").click().run()
assert not a.exception
assert a.metric[0].value == "100.0 / 100"
a.number_input[0].set_value(1).run()
assert not a.exception and a.info
for s in a.slider:
    s.set_value(0)
next(b for b in a.button if b.label == "Update matches").click().run()
assert not a.exception and any("positive weight" in x.value for x in a.warning)
print("Checks passed")

import pandas as pd

base = Path(__file__).resolve().parent
x = pd.read_csv(base / "counties.csv", dtype={"fips": str})
assert x.fips.str.fullmatch("[0-9]{5}").all() and x.fips.is_unique and len(x) == 3222
d = x[x.eligible].set_index("place")
assert len(d) == 1358 and d.week11_screen.sum() == 149 and x.rent.isna().sum() == 1864
assert d.loc["Benton County, AR", "fips"] == "05007"
assert round(d.loc["Benton County, AR", "finance"], 2) == 12.63
assert round(d.loc["Benton County, AR", "rent_share"], 2) == 22.33
assert d[d.week11_screen].sort_values("rent_share").index[0] == "Benton County, IA"
assert round(d[d.USPS == "AR"].rent.median()) == 1178
assert round(d[d.USPS == "TX"].rent.median()) == 1449
assert round(d.rent.corr(d.income), 2) == 0.61
h = pd.read_csv(base / "data_clean/rent_history.csv", dtype={"GEOID": str}).set_index(
    "GEOID"
)
assert len(h) == 1358 and h.shape[1] == 141
assert (
    h.iloc[:, -1].sort_index() - d.set_index("fips").rent.sort_index()
).abs().max() < 1e-8
a = AppTest.from_file(str(base / "app.py")).run(timeout=30)


def widget(items, label):
    return next(item for item in items if item.label == label)


def verify(weights):
    # Independent lookup of each distinct value, ordered from worst to best.
    total = pd.Series(0.0, index=d.index)
    for k, v in zip(["rent", "unemployment", "finance", "income"], weights):
        values = sorted(set(d[k]), reverse=k in ["rent", "unemployment"])
        points = {val: 100 * i / (len(values) - 1) for i, val in enumerate(values)}
        total += d[k].map(points) * v / sum(weights)
    shown = a.dataframe[0].value
    assert list(shown.index) == list(total.nlargest(25).index)
    assert (shown["Fit / 100"] - total.loc[shown.index]).abs().max() < 0.006


verify([1, 1, 1, 1])
widget(a.selectbox, "Starting point").select("Finance network").run()
verify([2, 2, 5, 1])
a.checkbox[0].check().run()
assert a.metric[2].value == "149"
a.multiselect[0].set_value(["AR"]).run()
assert a.metric[2].value == "3"
widget(a.selectbox, "First county").select("Benton County, AR").run()
widget(a.selectbox, "Second county").select("Washington County, AR").run()
widget(a.number_input, "Gross annual salary ($)").set_value(80000).run()
assert not a.exception and widget(a.metric, "Gross pay spent on rent").value == "24.1%"
print("Coverage, history, ranking, comparison, filters and salary checks passed.")

from extras import redistribute, report

points = pd.read_csv(base / "data_clean/points.csv", dtype={"fips": str}).set_index(
    "fips"
)
assert points.index.is_unique and points.loc[d.fips].notna().all().all()
assert points.loc["05007", "INTPTLONG"] < 0
for initial in [[0.25] * 4, [1.0, 0.0, 0.0, 0.0]]:
    w = pd.Series(initial, index=["rent", "unemployment", "finance", "income"])
    for k in w.index:
        for v in [0, 0.37, 1]:
            trial = redistribute(w, k, v)
            assert abs(trial.sum() - 1) < 1e-10 and trial[k] == v and trial.min() >= 0
assert report(d.head(5).assign(Rank=1, **{"Fit / 100": 65}), w, 65000, 30).startswith(
    b"%PDF"
)
widget(a.slider, "Trial weight (%)").set_value(100).run()
assert not a.exception
widget(a.button, "Use the two counties in Compare").click().run()
assert not a.exception and widget(a.multiselect, "My counties").value == [
    "Benton County, AR",
    "Washington County, AR",
]
assert (base / "assets/ocean-drive.mp3").stat().st_size > 10000
print("Map coverage, trial weights, shortlist and PDF checks passed.")
demo = AppTest.from_file(str(base / "app.py")).run(timeout=30)
widget(demo.selectbox, "First county").select("Benton County, AR").run()
widget(demo.selectbox, "Second county").select("Washington County, AR").run()
widget(demo.slider, "Trial weight (%)").set_value(75).run()
assert not demo.exception and any("70.3%" in item.value for item in demo.success)
values = [float(m.value) for m in demo.metric if m.label == "Trial fit / 100"]
assert values[1] > values[0]
print("Arkansas demonstration verified.")
