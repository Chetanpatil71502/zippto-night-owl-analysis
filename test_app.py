"""Browser-free regression checks, using only the published rollups."""

import pandas as pd
from streamlit.testing.v1 import AppTest

from questions import query

df = pd.read_csv("dashboard.csv", dtype={"wk": str, "hr": str})
examples = {
    "Break even at night": 48,
    "Net GMV (Mumbai, day)": 25039875.45,
    "Orders in Bangalore at night": 10070,
    "What is the average order value for day deliveries in Bombay?": 575.08,
    "Night order count (Hyderabad, week 8)": 585,
    "How many day orders were there in Mumbai?": 44353,
    "What is net GMV?": 95121024.41,
    "How many night orders in Hyderabad in week 8?": int(
        df.query(
            "scope=='total' and city=='Hyderabad' and wk=='8' and band=='Night' and arm=='All'"
        ).orders.iloc[0]
    ),
    "How many night orders in Hyderabad in week 8 for control?": 287,
    "Night repeat rate": 85.72,
    "Night refund rate": 2.72,
    "How many UTC rows?": 102224,
    "How many duplicates were removed?": 3702,
    "Total night CM": -631513.43,
    "Day AOV": 575.30,
    "Night share of orders": 16.89,
    "On-time rate for night orders": 80.31,
    "Delivered orders over 16 weeks": 316981,
    "Night orders for SBEN00": 2517,
    "Night orders at 2 am in SBEN00": 463,
    "Free delivery day orders in Mumbai in week 1": 2746,
}
for q, v in examples.items():
    _, d, c = query(q, df)
    assert d.shape == (1, 1) and d.iat[0, 0] == v, (q, d, v)
_, d, context = query("What is margin per order by city?", df)
assert len(d) == 4
_, d, context = query("How many day orders were there in Mumbai?", df)
assert query("What about Hyderabad?", df, context)[1].iat[0, 0] == 25581
assert query("How many orders were there?", df, context)[1].iat[0, 0] == 173726
assert (
    query("Which city has the most negative contribution margin per night order?", df)[1].iat[
        0, 0
    ]
    == "Hyderabad"
)
assert len(query("Net GMV by city", df)[1]) == 4
assert len(query("Night orders by hour", df)[1]) == 4
assert len(query("Forecast for Mumbai", df)[1]) == 4
assert round(query("Experiment lift", df)[1]["Lift %"].iloc[0], 3) == 14.855
for q in [
    "Orders in Delhi",
    "How many orders in week 9?",
    "Revenue by product",
    "orders in Mumbai and Hyderabad",
    "orders in October",
    "weekly cancellations",
]:
    try:
        query(q, df)
    except ValueError:
        continue
    raise AssertionError(q)
print("Query checks passed")
a = AppTest.from_file("app.py", default_timeout=90).run()


def check():
    assert not a.exception, [e.message for e in a.exception]


check()
assert a.metric[0].value == "29,343"
# At the observed basket mix the next whole order flips the sign.
for count in [47, 48]:
    a.slider[0].set_value(count).run()
    check()
    note = next(m.value for m in a.markdown if "the store would finish" in m.value)
    assert ("₹-" in note) == (count == 47), note
    print(note)
for box, value in zip(a.sidebar.selectbox, ["Hyderabad", "Night", "8", "control"]):
    box.set_value(value)
a.run()
check()
assert a.metric[0].value == "287" and a.metric[3].value.endswith("-45.07")
for section in a.radio[0].options:
    a.radio[0].set_value(section).run()
    print("View", section)
    check()
    if section == "Ask the data":
        for q, v in list(examples.items())[5:8]:
            a.text_input[0].set_value(q)
            a.button[0].click().run()
            check()
            assert float(a.metric[6].value.replace(",", "")) == v
print("App tests passed")
