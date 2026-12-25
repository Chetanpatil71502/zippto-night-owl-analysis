import json
import math

import altair as alt
import pandas as pd
import streamlit as st

from questions import DIMS, LABELS, query, select

st.set_page_config(page_title="Night Owl | Zippto", layout="wide")
TEAL, INK, RED, BLUE = "#058477", "#213d61", "#c14f32", "#6371c9"
HOME = "https://chetanpatil71502.github.io/zippto-night-owl-analysis/"


@st.cache_data
def read(name):
    return pd.read_csv(
        name + ".csv", dtype={"wk": str, "hr": str} if name == "dashboard" else None
    )


df = read("dashboard")
with open("facts.json", encoding="utf8") as source:
    facts = json.load(source)
notebook = (
    "https://github.com/Chetanpatil71502/zippto-night-owl-analysis/blob/main/walkthrough.ipynb"
)

st.sidebar.title("Zippto / Night Owl")
st.sidebar.caption("28 Sep – 22 Nov 2026 · IST")


def pick(title, col):
    return st.sidebar.selectbox(title, sorted(df[col].unique(), key=lambda x: (x != "All", x)))


city = pick("City", "city")
band = st.sidebar.selectbox("Hour band", ["Night", "Day", "All"])
week = pick("Launch week", "wk")
arm = pick("Assignment", "arm")
filters = dict(city=city, band=band, wk=week, arm=arm)
st.sidebar.caption(
    "Night runs from midnight to 03:59 IST. Week 1 starts on 28 September. Repeat counts buyers with at least two orders in the selection."
)
stores = select(df, filters, ["store_id"])
st.sidebar.download_button("Export filtered stores", stores.to_csv(index=False), "stores.csv")
st.sidebar.markdown(
    f"[Report]({HOME}report.pdf) · [CFO memo]({HOME}memo.pdf) · [SQL](https://github.com/Chetanpatil71502/zippto-night-owl-analysis/blob/main/answers.md)"
)
st.sidebar.markdown(f"[Open the step-by-step notebook]({notebook})")
st.caption("ZIPPTO    /    FIRST EIGHT WEEKS OF NIGHT DELIVERY")
st.title(f"{city if city != 'All' else 'Four cities'}  /  {band} orders")
row = select(df, filters).iloc[0]
metrics = ["orders", "gmv", "aov", "margin", "repeat_pct", "ontime"]
labels = ["Orders", "GMV", "AOV", "CM / order", "Repeat", "On time"]
for box, k, label, fmt in zip(
    st.columns(6),
    metrics,
    labels,
    ["{:,}", "₹{:,.0f}", "₹{:,.2f}", "₹{:,.2f}", "{:.2f}%", "{:.2f}%"],
):
    box.metric(label, fmt.format(row[k]))
st.caption(
    f"After allocated costs   ₹{row.cm:,.0f}   •   {row.buyers:,} buyers   •   Net GMV ₹{row.net_gmv:,.2f}   •   Refund rate {row.refund_rate:.2f}%"
)
if arm != "All":
    st.info(
        "Group CM allocates shared store costs across orders. See Fee experiment for the comparison across all assigned users."
    )
view = st.radio(
    "Explore",
    ["Performance", "Store drill-down", "Fee experiment", "Cohorts", "Forecast", "Ask the data"],
    index=5 if st.query_params.get("view") == "ask" else 0,
    horizontal=True,
    label_visibility="collapsed",
)


def grid(data):
    st.dataframe(data, hide_index=True, width="stretch")


def show(plot, box=st):
    box.altair_chart(plot, width="stretch")


def table(data, dim):
    d = data[[dim] + metrics + ["net_gmv", "refund_rate"]].copy()
    if dim in ["hr", "wk"]:
        d[dim] = d[dim].astype(int)
    return d.sort_values(dim).rename(columns={**LABELS, **DIMS}).round(2)


if view == "Performance":
    result = "earned" if row.margin >= 0 else "lost"
    st.write(
        f"**Each delivery {result} ₹{abs(row.margin):,.2f}** after rider pay, packaging and the share of overnight store costs."
    )
    with st.expander("How do I read these numbers?"):
        st.write(
            f"A customer spent ₹{row.aov:,.2f} on average before discounts. That is average order value (AOV). Add up the baskets to get gross merchandise value (GMV). Refunds reduced GMV by ₹{row.refunded:,.2f}."
        )
        st.write(
            f"Zippto kept ₹{row.revenue:,.2f} per order from goods and fees. Subtract ₹{row.rider:.2f} for the rider, ₹{row.packaging:.2f} for packaging and ₹{row.fixed:.2f} for the overnight store. That leaves ₹{row.margin:.2f} in contribution margin (CM). Totals use unrounded figures."
        )
        st.write(
            "Try switching from Night to Day. Then compare Bengaluru and Hyderabad at night. Which city spreads its store bill over more orders?"
        )
    choice = st.selectbox(
        "Chart metric",
        metrics + ["net_gmv", "refund_rate", "cm", "buyers"],
        index=3,
        format_func=LABELS.get,
    )
    for box, k, title in zip(st.columns(2), ["wk", "city"], ["Launch week", "City"]):
        t = select(df, filters, [k])[[k, choice]].rename(
            columns={k: title, choice: LABELS[choice]}
        )
        base = (
            alt.Chart(t)
            .mark_bar(cornerRadiusEnd=4)
            .encode(
                x=alt.X(title + ":O", axis=alt.Axis(labelAngle=0)),
                y=alt.Y(LABELS[choice] + ":Q"),
                color=alt.condition(
                    alt.datum[LABELS[choice]] < 0, alt.value(RED), alt.value(TEAL)
                ),
                tooltip=list(t.columns),
            )
        )
        line = alt.Chart(pd.DataFrame({"zero": [0]})).mark_rule(color=INK).encode(y="zero:Q")
        show((base + line).properties(height=215), box)
    grid(table(select(df, filters, ["city"]), "city"))
    st.subheader("Where the money goes per delivery")
    steps = ["Goods margin", "Fee", "Rider", "Packaging", "Store", "CM"]
    changes = [row.revenue - row.fee, row.fee, -row.rider, -row.packaging, -row.fixed, row.margin]
    start = [sum(changes[:i]) for i in range(5)] + [0]
    wf = pd.DataFrame(
        {
            "Step": steps,
            "INR": changes,
            "start": start,
            "end": [a + b for a, b in zip(start, changes)],
        }
    )
    wf["text"] = wf.INR.map(lambda v: f"{v:+.2f}")
    wf["top"] = wf[["start", "end"]].max(axis=1)
    wf["color"] = [TEAL if v >= 0 else RED for v in changes[:-1]] + [INK]
    axis = alt.Chart(wf).encode(
        x=alt.X("Step:N", sort=steps, title=None, axis=alt.Axis(labelAngle=0))
    )
    bars = axis.mark_bar(size=42).encode(
        y=alt.Y("start:Q", title="₹ per order"),
        y2="end:Q",
        color=alt.Color("color:N", scale=None),
        tooltip=["Step", "INR"],
    )
    texts = axis.mark_text(dy=-9).encode(y="top:Q", text="text:N")
    zero = (
        alt.Chart(pd.DataFrame({"v": [0]}))
        .mark_rule(strokeDash=[5, 3], color=INK)
        .encode(y="v:Q")
    )
    show((bars + texts + zero).properties(height=260))
    st.caption(
        "The dashed line marks break-even. Goods margin is 22% of the discounted basket. Teal adds revenue, orange subtracts costs and navy shows the result."
    )
    if band == "Night" and arm == "All":
        openings = (
            facts["openings"]
            if city == "All"
            else stores.store_id.nunique() * facts["openings"] // facts["enabled"]
        )
        if week != "All":
            openings = 7 * stores.store_id.nunique()
        needed = facts["per_opening"] / (row.margin + row.fixed)
        st.write(
            f"The average store saw **{row.orders / openings:.2f} night orders** per opening. At the current mix it takes **{math.ceil(needed)} whole orders** to cover the bill."
        )
        with st.expander("Try a different number of orders"):
            volume = st.slider(
                "Orders at one store tonight", 0, 150, min(150, round(row.orders / openings))
            )
            remaining = volume * (row.margin + row.fixed) - facts["per_opening"]
            st.write(
                f"At {volume} orders, the store would finish at **₹{remaining:,.2f}** for the night. This assumes the same basket mix, fees and cost per delivery."
            )

elif view == "Store drill-down":
    st.subheader("Compare stores and explore an hour")
    grid(table(stores, "store_id"))
    store = st.selectbox("Explore a store", sorted(stores.store_id.unique()))
    hourly = select(df, {**filters, "store_id": store}, ["hr"])
    st.caption(
        "Placement hour in IST. Groups below five buyers are hidden. Hour totals may be lower than the store total."
    )
    if hourly.empty:
        st.info("Widen the filters to show published hours.")
    else:
        grid(table(hourly, "hr"))
elif view == "Fee experiment":
    st.subheader("More orders, less contribution")
    test = read("experiment").set_index("Metric")
    cost = test.loc["Night variable CM / user"]
    st.write(
        f"Across all {facts['users']:,} assigned customers, waiving the fee lifted night orders per person by {facts['lift']:.3f}%. It reduced contribution by ₹{-cost.Delta:.2f} per person before store costs. Both groups shared the same stores."
    )
    with st.expander("Why count customers who ordered nothing?"):
        st.write(
            "The offer can change who buys. Keeping everyone in their original group lets us compare the two pricing policies fairly. Each person who never ordered counts as zero."
        )
        st.write(
            "The graph compares average weekly orders per person. The wider the gap, the larger the estimated effect that week. The sidebar filters only the summary at the top."
        )
    t = read("experiment").copy()
    w = t[t.Metric.str.startswith("Week ")][["Metric", "Free", "Control"]]
    long = w.melt("Metric", var_name="Assignment", value_name="Orders")
    show(
        alt.Chart(long)
        .mark_line(point=True, strokeWidth=3)
        .encode(
            x=alt.X("Metric:O", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y(
                "Orders:Q", title="Night orders per assigned user", scale=alt.Scale(zero=False)
            ),
            color=alt.Color(
                "Assignment:N", scale=alt.Scale(domain=["Free", "Control"], range=[TEAL, BLUE])
            ),
            tooltip=["Metric", "Assignment", alt.Tooltip("Orders:Q", format=".5f")],
        )
        .properties(height=250)
    )
    st.caption(
        f"The extra orders per user per week fell by {-test.loc['Late minus early', 'Delta']:.4f} between the first and last four weeks. The vertical scale starts above zero."
    )
    t["p"] = t.p.map(lambda p: "<0.001" if p < 0.001 else f"{p:.3f}")
    st.write(
        "Read Delta as free minus control. Low and High show a 95% interval. When it crosses zero, the data leave room for no change. Conversion means making at least one night purchase."
    )
    with st.expander("Which tests did we use?"):
        st.write(
            "The binomial test checks whether the split looks close to half. A chi-square test checks the city mix. We compare outcomes across users. For basket size we account for multiple orders from one person."
        )
        st.write(
            "A small p-value means a result this extreme would be unusual under a no-effect model. It cannot tell us how much the offer is worth. For that, use the contribution difference."
        )
    grid(t.round(5))
    st.subheader("Does the conclusion hold?")
    st.write(
        "We repeated the comparison 3,000 times by sampling customers with replacement within each group. Keeping each customer’s full history avoids treating repeat orders as independent. These are the middle 95% of the estimates."
    )
    grid(read("bootstrap").round(4))
    st.write(
        "All four city estimates are negative. Lift is percent. CM and its 95% limits are ₹ per assigned user. City comparisons are exploratory."
    )
    grid(read("markets").round(3))
elif view == "Cohorts":
    st.subheader("Do night buyers order more during the day?")
    overall = read("daytime").iloc[0]
    st.write(
        f"Across all cities, night buyers placed {overall.buyer_day:.3f} daytime orders each. Everyone else placed {overall.other_day:.3f}. After allowing for earlier orders, city and fee assignment the gap was {overall.adjusted:+.3f} (95% interval {overall.low:+.3f} to {overall.high:+.3f})."
    )
    st.caption(
        "Customers chose whether to order at night. This comparison alone cannot establish that one habit caused the other."
    )
    a = read("daytime")
    grid(a.round(3))
    st.caption(
        "Buyer and other columns compare customers with at least one night delivery against everyone else. Pre and day cover eight weeks each. Low and high refer to the adjusted gap."
    )
    st.subheader("Return to night delivery by first purchase week")
    r = read("retention").copy()
    r["cohort"] = r.apply(lambda x: f"W{int(x.first_week)} · {int(x['size']):,}", axis=1)
    r["percent"] = r.pct.map(lambda x: f"{x:.1f}%")
    base = alt.Chart(r).encode(
        x=alt.X("age:O", title="Weeks since first night order"),
        y=alt.Y("cohort:O", title="First week · buyers"),
    )
    heat = base.mark_rect().encode(
        color=alt.Color(
            "pct:Q",
            scale=alt.Scale(domain=[25, 36], clamp=True, range=["#e7f4f2", "#086661"]),
            legend=None,
        ),
        tooltip=["cohort", "age", "active", "percent"],
    )
    show(
        (
            heat
            + base.mark_text().encode(
                text="percent:N",
                color=alt.condition(alt.datum.pct > 31, alt.value("white"), alt.value(INK)),
            )
        ).properties(height=295)
    )
    first = r[r.first_week == 1].iloc[-1]
    st.caption(
        f"Each row is a group of buyers who first ordered in the same week. Blank cells have no follow-up yet. Among the first {int(first['size']):,} buyers, {int(first.active):,} came back seven weeks later."
    )
elif view == "Forecast":
    st.subheader("How many night deliveries should we staff for?")
    st.caption("Night demand · city filter only · 23 November to 20 December 2026")
    f = read("forecast")
    f = f[f.city == city].copy()
    h = select(df, dict(city=city, band="Night"), ["wk"])[["wk", "orders"]].sort_values("wk")
    h["wk"] = h.wk.astype(int)
    f["wk"] = f.horizon + 8
    st.write(
        f"**{f.orders.sum():,}** orders over four weeks at the observed fee mix. **{f.paid.sum():,}** if everyone pays ₹25 and the recent control pattern persists."
    )
    x = alt.X(
        "wk:Q",
        title="Launch week · forecast begins at 9",
        axis=alt.Axis(tickMinStep=1, format="d"),
    )
    area = (
        alt.Chart(f)
        .mark_area(color=TEAL, opacity=0.15)
        .encode(
            x=x,
            y=alt.Y("low:Q", scale=alt.Scale(zero=False), title="Orders"),
            y2="high:Q",
            tooltip=["week_start", "low", "high"],
        )
    )
    line = (
        alt.Chart(h)
        .mark_line(point=True, color=INK)
        .encode(x=x, y="orders:Q", tooltip=["wk", "orders"])
    )
    baseline = (
        alt.Chart(f)
        .mark_line(point=True, color=TEAL)
        .encode(x=x, y="orders:Q", tooltip=["week_start", "orders"])
    )
    paid = (
        alt.Chart(f)
        .mark_line(point=True, color=RED, strokeDash=[4, 3])
        .encode(x=x, y="paid:Q", tooltip=["week_start", "paid"])
    )
    show((area + line + baseline + paid).properties(height=265))
    st.caption(
        "Navy shows actuals, teal shows the baseline with a 90% prediction range and dashed orange shows the paid scenario. The vertical scale starts above zero."
    )
    grid(f.drop(columns="wk"))
    st.write(
        "Last week gave the lowest network error over four one-week checks. We apply the same window in each city so totals reconcile. Forecast ranges assume independent, normally distributed weekly changes with zero drift. With just seven changes these ranges are illustrative."
    )
    back = read("backtest")
    grid(back[back.city == city].round(2))
    st.caption(
        "Window is weeks averaged. MAE is the average size of the miss, in orders. RMSE gives extra weight to large misses. Smaller values are better."
    )
    with st.expander("Why is the forecast flat?"):
        st.write(
            "The most recent week predicted the next week better across the network than averaging two or four weeks. With only eight observations there is little evidence for a seasonal pattern. The shaded range grows because later weeks are harder to predict."
        )
        st.write(
            "To estimate paid demand, each city uses the recent orders per person in the paying group divided by the rate across both groups. Actual demand may change if stores close."
        )
else:
    st.subheader("Ask the data")
    st.caption(
        "Questions start with all cities and all post-launch orders, independent of sidebar filters. Specify a city, day or night, group and launch week. Start a follow-up with “What about …” to reuse the previous scope."
    )
    st.write(
        "Try “Night orders in Mumbai”, then “What about Hyderabad?” You can also ask “Net GMV by city”, “Break even at night” or “Experiment lift”."
    )
    if "history" not in st.session_state:
        st.session_state.history = []
    with st.form("question", clear_on_submit=True):
        prompt = st.text_input(
            "Question", placeholder="Which city has the lowest night margin per order?"
        )
        send = st.form_submit_button("Ask")
    if st.button("Clear conversation"):
        st.session_state.history = []
    if send and prompt.strip():
        hist = st.session_state.history
        context = hist[-1][-1] if hist else None
        try:
            scope, result, state = query(prompt, df, context)
        except ValueError as err:
            scope, result, state = str(err), None, context
        st.session_state.history = (hist + [(prompt, scope, result, state)])[-6:]
    for question, scope, result, state in reversed(st.session_state.history):
        st.markdown("---")
        st.text(question)
        if result is None:
            st.warning(scope)
        else:
            st.caption(scope)
            if result.shape == (1, 1):
                v = result.iat[0, 0]
                st.metric(
                    result.columns[0], f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}"
                )
            else:
                grid(result)
    st.caption(
        "Local rule-based chat · six recent turns. Ask for one metric at a time. CM defaults to per order. Use “total CM” for the sum. Refund rate uses GMV. Group and store metrics describe delivered orders."
    )
