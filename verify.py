import itertools
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.stats as stats

z = zipfile.ZipFile(sys.argv[1]) if len(sys.argv) > 1 else None


def source(name):
    return z.read(name) if z else Path("data", name).read_bytes()


def csv(name):
    from io import BytesIO

    return pd.read_csv(BytesIO(source(name + ".csv")))


x = csv("orders")
cust = csv("customers").set_index("customer_id")
a = csv("experiment_assignment").set_index("customer_id")
s = csv("stores").set_index("store_id")
cost = json.loads(source("cost_sheet.json"))
rc = csv("cost_rider_by_hour").set_index("hour").rider_cost_per_order
print(
    "assign dates",
    a.assigned_at.value_counts(),
    "after assignment signup",
    (cust.signup_date > "2026-09-28").sum(),
    "pre-signup orders",
    (x.created_at.str[:10] < x.customer_id.map(cust.signup_date)).sum(),
)
utc = x.created_at.str.endswith("Z")
print(
    "counts, utc, exact duplicates, ID duplicates, cities changed",
    len(x),
    utc.sum(),
    x.duplicated().sum(),
    x.order_id.duplicated().sum(),
    (x.city != x.store_id.map(s.city)).sum(),
)
assert (
    len(x),
    utc.sum(),
    x.duplicated().sum(),
    x.order_id.duplicated().sum(),
    (x.city != x.store_id.map(s.city)).sum(),
) == (340249, 102224, 1133, 3702, 102359)
x.loc[utc, "created_at"] = (
    pd.to_datetime(x.loc[utc, "created_at"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
    .dt.strftime("%Y-%m-%d %H:%M:%S")
)
x["dt"] = pd.to_datetime(x.created_at)
x["city"] = x.store_id.map(s.city)
assert x.drop(columns=["source_system"]).drop_duplicates().order_id.is_unique
x = x.drop_duplicates("order_id")
print(pd.crosstab(x.status, x.is_test))
f = (
    x[x.status == "REFUNDED"]
    .set_index(x.loc[x.status == "REFUNDED", "order_id"].str.removesuffix("-R"))
    .gmv
)
x = x[(x.status == "DELIVERED") & (~x.is_test)].copy()
print("Q1", len(x), "refund orphans", len(f.index.difference(x.order_id)))
assert len(x) == 316981 and len(f) == 10005 and len(f.index.difference(x.order_id)) == 0
x["refund"] = -x.order_id.map(f).fillna(0)
x["net"] = x.gmv - x.refund
x["hr"] = x.dt.dt.hour
x["band"] = np.where(x.hr < 4, "Night", "Day")
x["wk"] = 1 + (x.dt - pd.Timestamp("2026-09-28")).dt.days // 7
x["arm"] = x.customer_id.map(a.experiment_group)
x["hit"] = 100 * (x.delivered_minutes <= x.promised_minutes)
x["variable"] = (
    (x.gmv - x.discount) * cost["gross_margin_on_goods"]
    + x.delivery_fee
    - x.hr.map(rc)
    - cost["packaging_cost_per_order"]
)
x["date"] = x.dt.dt.normalize()
pre = x[x.wk < 1]
p = x[x.wk > 0].copy()
n = p[p.band == "Night"]
fixed = cost["night_store_cost_per_store_per_night_inr"]
allnights = pd.MultiIndex.from_product(
    [s[s.night_enabled].index, pd.date_range("2026-09-28", "2026-11-22")]
)
print(
    "idle",
    len(allnights.difference(n.groupby(["store_id", "date"]).size().index)),
    "calendar",
    len(allnights),
)
p["cm"] = p.variable - n.groupby(["store_id", "date"]).order_id.transform(
    lambda a: fixed / len(a)
).reindex(p.index, fill_value=0)
p["revenue"] = (p.gmv - p.discount) * cost["gross_margin_on_goods"] + p.delivery_fee
p["rider"] = p.hr.map(rc)
p["fixed"] = p.variable - p.cm
print("Q2", p.groupby("city").net.sum().sort_values(ascending=False))
print("Q3", len(n) / len(p) * 100)
print("Q4-6", p.groupby("band").agg({"gmv": "mean", "hit": "mean", "cm": ["mean", "sum"]}))
print(
    "Q7",
    (n.groupby("city").variable.sum() - s[s.night_enabled].city.value_counts() * 56 * fixed)
    / n.city.value_counts(),
)
print("Q8", n.customer_id.value_counts().ge(2).mean() * 100)
print("Q9", p.groupby("band").refund.sum() / p.groupby("band").gmv.sum() * 100)
print("Q12", n.arm.value_counts() / a.experiment_group.value_counts())
u = a.join(
    n.groupby("customer_id").agg(
        cnt=("gmv", "size"), v=("variable", "sum"), basket=("gmv", "sum")
    )
).fillna(0)
u["conv"] = 100 * (u.cnt > 0)
u["pre"] = pre.customer_id.value_counts().reindex(u.index, fill_value=0)
u["days"] = p[p.band == "Day"].customer_id.value_counts().reindex(u.index, fill_value=0)
u["fade"] = (
    n[n.wk > 4].customer_id.value_counts().reindex(u.index, fill_value=0)
    - n[n.wk <= 4].customer_id.value_counts().reindex(u.index, fill_value=0)
) / 4
print(
    "balances",
    stats.chi2_contingency(pd.crosstab(cust.city, a.experiment_group)).pvalue,
    stats.binomtest((a.experiment_group == "control").sum(), len(a)).pvalue,
)
F, C = [u[u.experiment_group == g] for g in ["free_delivery", "control"]]
print("lift", 100 * (F.cnt.mean() / C.cnt.mean() - 1))
for col in ["pre", "conv", "cnt", "v", "fade", "days"]:
    t = stats.ttest_ind(F[col], C[col], equal_var=False)
    print(col, F[col].mean() - C[col].mean(), t.pvalue, t.confidence_interval())
print("day comparison", u.groupby(u.cnt.gt(0)).days.mean())
print("daily forecast inputs", n.wk.value_counts().sort_index().tolist())
print("AOV diff", F.basket.sum() / F.cnt.sum() - C.basket.sum() / C.cnt.sum())
# check every group with size threshold
d = pd.read_csv("dashboard.csv", dtype={"wk": str, "hr": str})
print("Dashboard scopes", d.scope.value_counts())
for scope, additional in [
    ("total", []),
    ("clock", ["hr"]),
    ("store", ["store_id"]),
    ("hour", ["store_id", "hr"]),
]:
    b = d[d.scope == scope]
    cols = ["city", "band", "wk", "arm"] if scope in ("total", "clock") else ["band", "wk", "arm"]
    checks = skips = 0
    for bits in itertools.product([True, False], repeat=len(cols)):
        keys = [k for k, v in zip(cols, bits) if v] + additional
        sub = b.loc[
            np.logical_and.reduce([(b[k] != "All") == v for k, v in zip(cols, bits)])
        ].copy()
        if not keys:
            keys = ["globalkey"]
            p["globalkey"] = "All"
            sub["globalkey"] = "All"
        for k in ["wk", "hr"]:
            if k in keys:
                sub[k] = sub[k].astype(int)
        g = p.groupby(keys).agg(
            orders=("gmv", "size"),
            gmv=("gmv", "sum"),
            aov=("gmv", "mean"),
            margin=("cm", "mean"),
            ontime=("hit", "mean"),
            buyers=("customer_id", "nunique"),
            cm=("cm", "sum"),
            net_gmv=("net", "sum"),
            refunded=("refund", "sum"),
            rider=("rider", "mean"),
            fixed=("fixed", "mean"),
            fee=("delivery_fee", "mean"),
            revenue=("revenue", "mean"),
        )
        g["packaging"] = cost["packaging_cost_per_order"]
        g["refund_rate"] = 100 * g.refunded / g.gmv
        g["repeat_pct"] = (
            p.groupby(keys + ["customer_id"])
            .size()
            .ge(2)
            .groupby(level=list(range(len(keys))))
            .mean()
            * 100
        )
        skips += (g.buyers < 5).sum()
        g = g[g.buyers >= 5]
        saved = sub.set_index(keys).sort_index()[list(g.columns)]
        assert saved.index.equals(g.index), (scope, keys)
        np.testing.assert_allclose(saved.values, g.values, rtol=0, atol=0.000001)
        checks += len(g)
    assert checks == len(b)
    print(scope, checks, "match, suppressed", skips)
# Re-run the SQL answer table and compare each answer to an independent computation.
import duckdb

db = duckdb.connect()
model = Path("model.sql").read_text()
db.execute(model)
bands = p.groupby("band")
margins = n.groupby("city").variable.sum() - s[s.night_enabled].city.value_counts() * 56 * fixed
margins = margins / n.city.value_counts()
expected = [
    [(len(x),)],
    list(p.groupby("city").net.sum().sort_values(ascending=False).round(2).items()),
    [(round(100 * len(n) / len(p), 4),)],
    list(bands.gmv.mean().round(2).items()),
    list(bands.hit.mean().round(4).items()),
    list(bands.cm.mean().round(4).items()),
    [(margins.idxmin(), round(margins.min(), 4))],
    [(round(n.customer_id.value_counts().ge(2).mean() * 100, 4),)],
    list((100 * bands.refund.sum() / bands.gmv.sum()).round(4).items()),
    [(3702,)],
    [(int(utc.sum()),)],
    [
        (
            round(F.cnt.mean(), 7),
            round(C.cnt.mean(), 7),
            round(100 * (F.cnt.mean() / C.cnt.mean() - 1), 4),
        )
    ],
]
for i, q in enumerate(Path("answers.sql").read_text().strip().rstrip(";").split(";")):
    result = db.execute(q).fetchall()
    assert result == expected[i], (i + 1, result, expected[i])
assert i == 11
print("All 12 verified")
# Reproduce the empty-opening case without modifying source files.
db.close()
db = duckdb.connect()
before, after = model.split("CREATE TABLE post AS", 1)
db.execute(before)
db.execute("delete from clean where band='Night' and dt=date '2026-11-22' and store_id='SGUR02'")
db.execute("create table post as" + after)
assert db.execute("select sum(fixed) from idle").fetchone()[0] == 2300
assert round(db.execute("select sum(fixed) from ledger").fetchone()[0]) == 2060800
print("Empty opening verified")
bt = pd.read_csv("backtest.csv")
fc = pd.read_csv("forecast.csv")
for city, g in [("All", n), *n.groupby("city")]:
    totals = g.groupby("wk").size().values
    for _, r in bt[bt.city == city].iterrows():
        mae = np.mean(
            [abs(totals[i] - totals[i - int(r.window) : i].mean()) for i in range(4, 8)]
        )
        assert np.isclose(mae, r.mae)
    fcast = fc[fc.city == city]
    assert fcast.orders.eq(totals[-1]).all() and (fcast.high - fcast.low).is_monotonic_increasing
assert fc[fc.city == "All"].orders.sum() == fc[fc.city != "All"].orders.sum() == 14152
assert fc[fc.city == "All"].paid.sum() == fc[fc.city != "All"].paid.sum() == 13648
assert pd.read_csv("retention.csv").query("age==0").active.sum() == n.customer_id.nunique()
print("Forecast and cohort checks passed")


import re

from questions import query

prompts = [
    line.split(". ", 1)[1].strip()
    for line in source("questions.md").decode().splitlines()
    if re.match(r"^\d+\.", line)
]
assert len(prompts) == 12
for i, prompt in enumerate(prompts):
    table = query(prompt, d)[1]
    print("Chat", i + 1, table.to_string(index=False)[:240])
    if i == 11:
        np.testing.assert_allclose(
            table.iloc[0][["Free", "Control", "Lift %"]].astype(float),
            expected[i][0],
            atol=0.00001,
        )
    else:
        for j, answer in enumerate(expected[i]):
            if len(answer) == 2:
                assert table.iloc[j, 0] == answer[0]
            assert np.isclose(table.iloc[j, -1], answer[-1], atol=0.00501, rtol=0)
print("All twelve chat questions match")
