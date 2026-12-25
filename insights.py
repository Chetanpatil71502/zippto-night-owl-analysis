"""Aggregate analyses. No buyer records are written to disk."""

import numpy as np
import pandas as pd
from scipy.stats import t


def save(name, rows):
    frame = pd.DataFrame(rows)
    frame.to_csv(name + ".csv", index=False, float_format="%.8f")
    print(name, frame.round(4).to_string(index=False))


def resample(g, rng, draws=3000):
    # Draw customers (including zero buyers) within an arm. Keep each customer's
    # order count, basket, variable CM and conversion together in each replicate.
    x = g[["nights", "basket", "profit", "converted", "fade"]].to_numpy(float).T.copy()
    out = []
    for start in range(0, draws, 40):
        i = rng.integers(0, len(g), size=(min(40, draws - start), len(g)))
        n, basket, cm, converted, fade = (row[i].mean(axis=1) for row in x)
        out.append(np.column_stack([n, basket / n, cm, converted, fade]))
    return np.vstack(out)


def sensitivity(u):
    rng = np.random.default_rng(20261223)
    f = resample(u[u.arm == "free_delivery"], rng)
    c = resample(u[u.arm == "control"], rng)
    diffs = np.column_stack([f - c, 100 * (f[:, 0] / c[:, 0] - 1)])
    names = [
        "Orders / user",
        "Night AOV",
        "Night variable CM / user",
        "Conversion %",
        "Late minus early",
        "Lift %",
    ]
    save(
        "bootstrap",
        [
            dict(metric=name, low=np.percentile(d, 2.5), high=np.percentile(d, 97.5))
            for name, d in zip(names, diffs.T)
        ],
    )
    rows = []
    for city, g in u.groupby("city"):
        a, b = (g[g.arm == arm] for arm in ["free_delivery", "control"])
        delta = a.profit.mean() - b.profit.mean()
        se = np.sqrt(a.profit.var() / len(a) + b.profit.var() / len(b))
        rows.append(
            dict(
                city=city,
                free=len(a),
                control=len(b),
                lift=100 * (a.nights.mean() / b.nights.mean() - 1),
                cm_delta=delta,
                low=delta - 1.96 * se,
                high=delta + 1.96 * se,
            )
        )
    save("markets", rows)


def cohorts(u, weekly):
    # Descriptive association, controlling for historical orders, assignment and city.
    rows = []
    for city, g in [("All", u), *u.groupby("city")]:
        ever = g.nights > 0
        x = np.column_stack(
            [
                np.ones(len(g)),
                ever,
                g.pre,
                g.arm.eq("free_delivery"),
                pd.get_dummies(g.city, drop_first=True),
            ]
        ).astype(float)
        y = g.daytime.to_numpy()
        beta = np.linalg.lstsq(x, y, rcond=None)[0]
        inv = np.linalg.inv(x.T @ x)
        score = x * (y - x @ beta)[:, None]
        cov = (len(g) / (len(g) - x.shape[1])) * inv @ score.T @ score @ inv
        half = 1.96 * np.sqrt(cov[1, 1])
        rows.append(
            dict(
                city=city,
                buyers=ever.sum(),
                others=(~ever).sum(),
                buyer_pre=g.pre[ever].mean(),
                other_pre=g.pre[~ever].mean(),
                buyer_day=g.daytime[ever].mean(),
                other_day=g.daytime[~ever].mean(),
                adjusted=beta[1],
                low=beta[1] - half,
                high=beta[1] + half,
            )
        )
    save("daytime", rows)
    # A cohort is defined by its first night purchase. Future weeks are unobserved.
    first = weekly.gt(0).idxmax(axis=1).where(weekly.sum(axis=1) > 0)
    retention = []
    for w in range(1, 9):
        g = weekly.loc[first == w]
        for j in range(w, 9):
            retention.append(
                dict(
                    first_week=w,
                    size=len(g),
                    age=j - w,
                    active=int(g[j].gt(0).sum()),
                    pct=100 * g[j].gt(0).mean(),
                )
            )
    save("retention", retention)


def forecast(u, weekly):
    # One model for the network and all markets to preserve additivity.
    city_series = weekly.groupby(u.city).sum()
    history = {
        "All": weekly.sum().to_numpy(),
        **{k: v.to_numpy() for k, v in city_series.iterrows()},
    }
    errors = []
    for city, y in history.items():
        for m in [1, 2, 4]:
            err = np.array([y[j] - np.mean(y[j - m : j]) for j in range(4, 8)])
            errors.append(
                dict(city=city, window=m, mae=np.abs(err).mean(), rmse=np.sqrt((err**2).mean()))
            )
    save("backtest", errors)
    best = min([r for r in errors if r["city"] == "All"], key=lambda r: r["mae"])["window"]
    assert best == 1, "Review interval formula and narrative if the selected model changes"
    # Restore fees at the recent control rate relative to the blended rate in each city.
    paid = {}
    for city, y in list(history.items())[1:]:
        mask = u.city.eq(city)
        recent = weekly.loc[mask, 5:8].sum(axis=1)
        paid[city] = round(
            y[-1] * recent[u.loc[mask, "arm"].eq("control")].mean() / recent.mean()
        )
    paid["All"] = sum(paid.values())
    rows = []
    for city, y in history.items():
        # Unknown innovation variance, zero-drift Gaussian random walk.
        diffs = np.diff(y)
        scale = np.sqrt(np.mean(diffs**2)) * t.ppf(0.95, len(diffs))
        for h, dt in enumerate(pd.date_range("2026-11-23", periods=4, freq="7D"), 1):
            radius = scale * np.sqrt(h)
            rows.append(
                dict(
                    city=city,
                    week_start=dt.date(),
                    horizon=h,
                    orders=int(y[-1]),
                    low=max(0, int(np.floor(y[-1] - radius))),
                    high=int(np.ceil(y[-1] + radius)),
                    paid=paid[city],
                )
            )
    save("forecast", rows)


def run(u, weekly):
    assert u.index.equals(weekly.index) and (weekly.sum(axis=1) == u.nights).all()
    sensitivity(u)
    cohorts(u, weekly)
    forecast(u, weekly)
