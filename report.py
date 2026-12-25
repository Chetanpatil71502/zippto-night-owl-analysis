import pandas as pd
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from figures import bridge, heatmap, lines, purple

DASHBOARD = "https://zippto-nightowl-insights.streamlit.app/"
navy = "#162C46"
teal = "#08756F"
red = "#AB4126"


def put(x, y, t, size=11, color=navy, b=False, right=False):
    c.setFillColor(color)
    c.setFont("Helvetica-Bold" if b else "Helvetica", size)
    (c.drawRightString if right else c.drawString)(x, 842 - y, str(t))


def page(k, title):
    global y
    c.setFillColor(navy)
    c.rect(0, 742, 595, 100, fill=1, stroke=0)
    put(
        36,
        34,
        "ZIPPTO     /     NIGHT OWL                                      FINANCE & GROWTH     /     "
        + k,
        10,
        "#84DED0",
        True,
    )
    put(36, 77, title, 23, "#FFFFFF", True)
    put(
        36,
        816,
        "28 SEP - 22 NOV 2026     /     IST                                          INR     /     ZIPPTO     "
        + str(c.getPageNumber()).zfill(2),
        9,
        teal,
    )
    link = "Open live dashboard"
    put(559, 816, link, 9, teal, True, right=True)
    c.linkURL(DASHBOARD, (559 - c.stringWidth(link, "Helvetica-Bold", 9), 22, 559, 37))
    y = 131


def h(t):
    global y
    put(36, y, t, 14, teal, True)
    y += 21


def p(t, size=11):
    global y
    for line in simpleSplit(t, "Helvetica", size, 518):
        put(36, y, line, size)
        y += size + 5
    y += 12


def table(headers, lines, widths, fs=9):
    global y
    for i, line in enumerate([headers] + lines):
        c.setFillColor(navy if i == 0 else ("#EAF2F3" if i % 2 else "#F7FAFB"))
        c.rect(36, 842 - y - 6, sum(widths), 20, fill=1, stroke=0)
        x = 36
        for j, (v, w) in enumerate(zip(line, widths)):
            assert (
                c.stringWidth(str(v), "Helvetica-Bold" if not i else "Helvetica", fs) < w - 6
            ), (v, w)
            put(
                x + w - 5 if j else x + 5,
                y,
                v,
                fs,
                "#FFFFFF" if not i else red if str(v).startswith("-") else navy,
                not i,
                j != 0,
            )
            x += w
        y += 20
    y += 13


def end():
    print(c.getPageNumber(), y)
    assert y < 810
    c.showPage()


# All numeric findings come from the analysis. Review policy recommendations
# and qualitative interpretations when the study period changes.
import json
import math
from pathlib import Path
from types import SimpleNamespace

facts = SimpleNamespace(**json.loads(Path("facts.json").read_text()))
audit = pd.read_csv("audit.csv").astype(int).iloc[0]
e = pd.read_csv("economics.csv")
night = e[e.band == "Night"].set_index("city")
n = night.loc["Total"]
day = e[(e.band == "Day") & (e.city == "Total")].iloc[0]
t = pd.read_csv("experiment.csv")
exp = t.set_index("Metric")
gap = exp.loc["Night variable CM / user"]
fade = exp.loc["Late minus early"]
pre = exp.loc["Pre orders"]
hist = pd.read_csv("dashboard.csv", dtype={"wk": str, "hr": str})
network_rows = hist[
    (hist.scope == "total") & (hist.city == "All") & (hist.arm == "All") & (hist.band == "Night")
]
kpi = network_rows[network_rows.wk == "All"].iloc[0]
before_store = n.cm + n.store
paid_cm = gap.Control * facts.users - facts.store_cost
plan = pd.read_csv("forecast.csv")
network = plan[plan.city == "All"]
ret = pd.read_csv("retention.csv")
first = ret[ret.first_week == 1].iloc[-1]


def memo():
    global y
    page("CFO MEMO", "End the blanket night fee waiver")
    h("Keep a paid pilot and freeze expansion")
    p(
        f"""Restore the INR {facts.fee:g} fee. Keep Bengaluru and Mumbai on a four-week paid trial. Test fewer open stores in Gurugram and Hyderabad where contracts allow savings. Review contribution per store-night and delivery times weekly before expanding."""
    )
    for i, (v, label) in enumerate(
        [
            (f"{n.total_cm:,.0f}", "Night contribution"),
            (f"{n.cm:+.2f}", "Per night order"),
            (f"{day.cm:+.2f}", "Per day order"),
        ]
    ):
        put(36 + i * 177, y + 13, v, 22, red if v.startswith("-") else teal, True)
        put(36 + i * 177, y + 33, label, 10)
    y += 74
    h("1    Store costs overwhelm positive order economics")
    p(
        f"""Each night order leaves INR {before_store:.2f} toward a store bill of INR {facts.per_opening:,.0f}. It takes {math.ceil(facts.per_opening / before_store)} orders to cover that bill at the current mix. Stores averaged {n.orders / facts.openings:.2f}. Bengaluru came closest to covering costs, losing INR {-night.loc["Bengaluru", "cm"]:.2f} per order."""
    )
    h("2    The waiver bought volume at a loss")
    p(
        f"""Free delivery lifted orders per assigned user by {facts.lift:.3f}% (95% interval {facts.lift_low:.2f}% to {facts.lift_high:.2f}%). Night contribution before store costs fell INR {-gap.Delta:.2f} per person (loss interval {-gap.High:.2f} to {-gap.Low:.2f}). Even if everyone behaved like the paying group, the same stores would still lose about INR {-paid_cm:,.0f} over eight weeks."""
    )
    h("3    High repeat does not establish a lasting habit")
    p(
        f"""Of {kpi.buyers:,} night buyers, {facts.repeaters:,} ordered twice or more. But the extra weekly orders per assigned user fell from {exp.loc["Week 1", "Delta"]:.3f} in week one to nearly zero by week eight. Daytime demand showed no clear improvement."""
    )
    h("Risks and decision rule")
    p(
        f"""Fewer stores could slow delivery or shift orders elsewhere. Confirm closures actually save cash. Keep sites with positive four-week contribution and monitor on-time delivery against {kpi.ontime:.2f}%. Test different store coverage at random before attributing new demand to night service. Night refunds consume {kpi.refund_rate:.2f}% of GMV."""
    )
    end()


for name in ["memo", "report"]:
    c = Canvas(name + ".pdf", pagesize=(595, 842))
    c.setTitle("Zippto Night Owl | " + name.title())
    memo()
    if name == "memo":
        c.save()
page("METHODS", f"How {audit.raw_rows:,} rows became {audit.delivered:,} orders")
h("Normalize before counting")
p(
    f"""The file has {facts.raw_delivered:,} delivery rows, {facts.raw_cancelled:,} cancellations and {facts.raw_refunds:,} refund entries. A row can need both clock and city corrections. Neither step removes orders."""
)
steps = [
    ("Convert Z timestamps to IST (+05:30)", audit.utc_rows, False),
    (f"Use store city for {facts.city_labels} different labels", audit.city_changes, False),
    ("Collapse copies after normalization", audit.duplicates, True),
    ("Exclude test records", audit.test_events, True),
    ("Exclude remaining cancellations", audit.cancelled, True),
    ("Attach refunds to delivered parents", audit.refunds, True),
    ("Restrict to launch onward", audit.delivered - audit.post_launch, True),
]
remaining = audit.raw_rows
flow = []
for step, affected, remove in steps:
    after = remaining - affected if remove else remaining
    flow.append([step, f"{remaining:,}", f"{affected:,}", f"{after:,}"])
    remaining = after
assert remaining == audit.post_launch
table(["Operation", "Before", "Affected", "After"], flow, [282, 80, 80, 80])
h("Why the order of operations matters")
p(
    f"""An order logged at 20:00 UTC belongs to 01:30 the next day in India. Converting clocks changes the day or night label on {audit.reclassified:,} raw rows. Night begins at midnight and ends just before 04:00 IST."""
)
p(
    f"""All {audit.refunds:,} distinct refunds matched a delivered purchase. Use the original placement time, including for later refunds. Subtract refunded money from gross merchandise value (GMV) to calculate net GMV. Divide refunded money by gross GMV for the refund rate."""
)
h("AI judgment and verification")
p(
    f"""AI helped write the SQL, analysis, notebook, dashboards, tests and report, and published the project. Its first exact-row check found {facts.exact_duplicates:,} duplicates. That missed {audit.duplicates - facts.exact_duplicates:,} copies. A comparison of order IDs showed why. The two systems sometimes recorded one purchase with different clocks and city names."""
)
p(
    "A separate AI-assisted Pandas calculation checks the SQL against the ZIP. Testing also exposed a chat error. A request for daytime orders in Mumbai returned the night total for all cities. The test now checks the city, period and count together. These checks are automated."
)
end()
page("FINANCE", "Fixed costs explain the night deficit")
h("Average INR per delivered order")
p(
    f"""Zippto keeps {facts.goods_rate:.0%} of the discounted basket plus fees. Subtract rider, packaging and store costs to get contribution margin (CM). The supplied formula excludes refunds and daytime overhead."""
)
for band in ["Night", "Day"]:
    h(band + "    /    " + ("00:00 to 03:59" if band == "Night" else "04:00 to 23:59"))
    table(
        ["Market", "Orders", "GMV", "Disc.", "Fee", "Rev.", "Rider", "Pack", "Store", "CM"],
        [
            [r.city, f"{r.orders:,}"] + [f"{v:.2f}" for v in list(r)[3:-1]]
            for r in e[e.band == band].itertuples(index=False)
        ],
        [81, 58, 52, 43, 40, 52, 45, 36, 54, 60],
    )
put(36, y, "NIGHT   /   INR per delivery      Dashed line marks break-even.", 9, teal, True)
y = bridge(c, put, y + 6, e[(e.city == "Total") & (e.band == "Night")].iloc[0])
h("Every opening counts")
p(
    f"""{facts.enabled} stores x {facts.openings // facts.enabled} nights x INR {facts.per_opening:,.0f} = INR {facts.store_cost:,.0f}. Each store spreads its bill over deliveries that night. Empty openings still count. This period had {audit.empty_nights} empty openings. Night riders cost INR {n.rider:.0f} per delivery, versus INR {day.rider:.2f} on average during the day."""
)
cities = night.drop("Total")
p(
    f"{cities.total_cm.idxmin()} lost the most in total (INR {-cities.total_cm.min():,.0f}). {cities.cm.idxmin()} lost the most per order (INR {-cities.cm.min():.2f}). Volume explains why the rankings differ.",
    10,
)
end()
page("EXPERIMENT", "The fee waiver lost money per user")
h("Assignment and checks")
p(
    f"""Include all {facts.free:,} users offered free delivery and {facts.control:,} controls, even if they never ordered. The split looks consistent with 50/50 (p={facts.ratio_p:.3f}). City mix (p={facts.city_p:.3f}) and earlier orders ({pre.Free:.3f} vs {pre.Control:.3f}, p={pre.p:.3f}) look similar. All observed fees matched assignment. These checks cannot prove randomization."""
)


def tests(f):
    table(
        ["Metric", "Free", "Control", "Delta", "Low", "High", "p"],
        [
            [r.Metric]
            + [f"{v:.4f}" for v in list(r)[1:-1]]
            + ["<.001" if r.p < 0.001 else f"{r.p:.3f}"]
            for r in f.itertuples(index=False)
        ],
        [155, 67, 67, 61, 60, 60, 52],
        8.6,
    )


tests(t.iloc[1:9])
p(
    "Delta is free minus control. Low and high are 95% bounds. Conversion means at least one night delivery. Percentage differences are percentage points. Orders and 2+ orders refer to night. All variable CM combines day and night. Shared fixed costs cancel under unchanged coverage."
)
h("Frequency rose while conversion and AOV remain uncertain")
overall = exp.loc["All variable CM / user"]
p(
    f"More people placed multiple orders. The data allow for little or no change in first purchases or average order value (AOV). Counting only buyers could bias the result because the fee can influence who buys. Across day and night, the estimated change per assigned user is INR {overall.Delta:+.2f} (p={overall.p:.3f}). Treat this as a secondary finding."
)
h("Inference and limits")
p(
    "Two-sided normal tests use independent customer observations and separate arm variances. AOV and CM per order are ratios of totals. Their standard errors use user-level residuals divided by mean orders. The lift interval uses the log ratio. Secondary tests are exploratory without multiplicity adjustment. Shared capacity could cause spillovers between groups."
)
end()
page("GROWTH", "The order advantage faded")
h("Night deliveries per assigned user per week")
tests(t.iloc[9:])
p(
    f"""For each person, subtract average weekly orders in weeks 1-4 from weeks 5-8. Compare those changes across groups. The free-delivery advantage fell by {-fade.Delta:.4f} orders per user per week (95% interval {-fade.High:.4f} to {-fade.Low:.4f}). The offer may have lost its novelty. Changes in capacity could also matter."""
)
h("Free and control converged by week eight")
w = t[t.Metric.str.startswith("Week ")]
y = lines(
    c, put, y, [(0, w.Free.to_list(), teal), (0, w.Control.to_list(), purple)], 0.075, 0.111, 8
)
p(
    "Teal shows free delivery. Purple shows control. The scale is expanded to show small changes. Week eight alone cannot establish equality. The paired early versus late test uses all eight weeks."
)
end()
page("SENSITIVITY", "The loss persists across all four cities")
h("Resampling whole customers")
p(
    "For each of 3,000 draws, resample assigned customers with replacement within their original arms, keeping zero buyers and all weeks together. Recompute order rates, ratios and differences. The table compares the original 95% intervals with the 2.5th and 97.5th bootstrap percentiles."
)
boot = pd.read_csv("bootstrap.csv")
robust = []
for r in boot.itertuples():
    if r.metric == "Lift %":
        v, l, u = facts.lift, facts.lift_low, facts.lift_high
    else:
        a = t[t.Metric == r.metric].iloc[0]
        v, l, u = a.Delta, a.Low, a.High
    robust.append([r.metric] + [f"{a:.4f}" for a in (v, l, u, r.low, r.high)])
table(
    ["Metric", "Estimate", "Low", "High", "Boot low", "Boot high"],
    robust,
    [158, 72, 70, 70, 76, 76],
)
p(
    "Both methods put the order lift above zero and night contribution below zero. Both also leave room for no change in conversion or basket value. Bootstrap intervals cannot correct for competition between customers for the same riders."
)
h("Fee waiver effect by city")
m = pd.read_csv("markets.csv")
table(
    ["City", "Free users", "Control", "Order lift", "CM gap", "Low", "High"],
    [
        [
            r.city,
            f"{r.free:,}",
            f"{r.control:,}",
            f"{r.lift:.2f}%",
            f"{r.cm_delta:.2f}",
            f"{r.low:.2f}",
            f"{r.high:.2f}",
        ]
        for r in m.itertuples()
    ],
    [100, 77, 75, 73, 67, 65, 65],
)
p(
    "CM gap is free minus control night variable contribution in INR per assigned user. Bounds use separate arm variances within each city. These exploratory intervals do not adjust for testing several cities. The data do not establish which city responds most strongly."
)
h("Decision sensitivity")
best = m.loc[m.lift.idxmax()]
p(
    f"{best.city} had the largest estimated order lift, yet the waiver cost INR {-best.cm_delta:.2f} per assigned user there. Across all cities, restoring fees alone still leaves an estimated INR {-paid_cm:,.0f} shortfall at current coverage."
)
end()
page("COHORTS", "Night buyers show little daytime gain")
h("Average daytime deliveries over eight weeks")
d = pd.read_csv("daytime.csv")
table(
    ["City", "Buyers", "Others", "Buyer day", "Other day", "Adj. gap", "Low", "High"],
    [
        [r.city, f"{r.buyers:,}", f"{r.others:,}"]
        + [f"{v:.3f}" for v in (r.buyer_day, r.other_day, r.adjusted, r.low, r.high)]
        for r in d.itertuples()
    ],
    [86, 59, 59, 69, 69, 62, 59, 59],
)
all_day = d[d.city == "All"].iloc[0]
p(
    f"Night buyers averaged {all_day.buyer_day:.3f} daytime orders versus {all_day.other_day:.3f} among others. Before launch the figures were {all_day.buyer_pre:.3f} and {all_day.other_pre:.3f}. Allowing for earlier orders, city and assignment gives a gap of {all_day.adjusted:.3f}. Its 95% interval includes zero."
)
dt_effect = exp.loc["Day orders / user"]
p(
    f"Buyers chose whether to order at night. The adjusted comparison is descriptive (linear regression with HC1 robust errors). Each city model omits city indicators. Random assignment gives a separate estimate for the fee effect on day orders of {dt_effect.Delta:+.3f} per user, with a 95% interval from {dt_effect.Low:+.3f} to {dt_effect.High:+.3f}."
)
h("Night activity by weeks since first night purchase")
y = heatmap(c, put, y)
p(
    "Each row starts with the first week a buyer ordered at night. Darker cells indicate higher shares of that original group who ordered at night in the indicated week. Blank cells fall after the study ended. Each buyer is assigned to only one row."
)
p(
    f"""Of {int(first["size"]):,} first-week buyers, {int(first.active):,} ordered again in week eight ({first.pct:.1f}%). The {kpi.repeat_pct:.2f}% repeat rate counts any two purchases over eight weeks, even on the same night. Later buyers had less time to return."""
)
end()
page("PLANNING", f"Plan for {network.orders.sum():,} night orders over four weeks")
h("Weekly night orders and 90% baseline prediction range")
f = plan
history = (
    hist[
        (hist.scope == "total")
        & (hist.city == "All")
        & (hist.arm == "All")
        & (hist.band == "Night")
        & (hist.wk != "All")
    ]
    .sort_values("wk")
    .orders.to_list()
)
y = lines(
    c,
    put,
    y,
    [(0, history, navy), (8, network.orders.to_list(), teal), (8, network.paid.to_list(), red)],
    3000,
    4050,
    12,
    network,
)
p(
    "Navy shows recorded demand. Teal carries forward week eight, with shading for uncertainty. Orange estimates demand if everyone pays INR 25. The vertical scale begins at 3,000."
)
table(
    ["Week starting", "Baseline", "Low", "High", "Paid scenario"],
    [[r.week_start, r.orders, r.low, r.high, r.paid] for r in network.itertuples()],
    [132, 98, 92, 92, 108],
)
h("City forecasts and backtesting")
bt = pd.read_csv("backtest.csv")
table(
    ["City", "Weekly", "Paid / wk", "MAE 1 wk", "MAE 2 wk", "MAE 4 wk"],
    [
        [r.city, r.orders, r.paid] + [f"{v:.2f}" for v in bt[bt.city == r.city].mae]
        for r in f[f.horizon == 1].itertuples()
    ],
    [105, 70, 80, 89, 89, 89],
)
p(
    f"""For weeks 5-8, each forecast used only earlier weeks. MAE is the average number of orders missed, ignoring direction. Last week gave the smallest network error. Apply that rule in every city so totals add up. The paid estimate scales each city by recent control orders per user divided by the combined rate in weeks 5-8. It totals {network.paid.sum():,} orders."""
)
h("Use these ranges for staffing, then update weekly")
p(
    "The baseline assumes independent normal weekly changes with zero drift. Each horizon uses the root mean square of seven changes times the square root of weeks ahead and a 90% Student t critical value with seven degrees of freedom. Ranges are model-based and uncalibrated. They exclude policy changes, holidays and model selection risk. Reforecast after fee or coverage changes.",
    10.5,
)
end()

# Use the same generated answer table as the repository.
from pathlib import Path

rows = Path("answers.md").read_text(encoding="utf8").splitlines()[4:]
assert len(rows) == 12
for start in (0, 6):
    page("APPENDIX", f"Business questions {start + 1} to {start + 6}")
    p("Run model.sql in DuckDB first. Questions 1, 10 and 11 cover the full file. The other answers cover deliveries since launch. CM means contribution margin.")
    for row in rows[start : start + 6]:
        number, label, answer, sql = row.split(" | ")
        h(f"{number}    {label}")
        if number == "12":
            free, control, lift = answer.split()
            answer = f"Orders per assigned user     Free {free}     Control {control}     Lift {lift}%"
        p(answer, 11)
        for line in simpleSplit(sql.strip("`"), "Courier", 9, 518):
            c.setFont("Courier", 9)
            c.setFillColor(navy)
            c.drawString(36, 842 - y, line)
            y += 12
        y += 23
    end()
c.save()
