"""Vector charts for the printable Night Owl report. Coordinates from top left."""

import pandas as pd

navy, teal, red, purple = "#162C46", "#08756F", "#AB4126", "#655BBD"


def segment(c, x, y, u, v, color, width=1):
    c.setStrokeColor(color)
    c.setLineWidth(width)
    c.line(x, 842 - y, u, 842 - v)


def bridge(c, put, y, row):
    values = [row.revenue - row.fee, row.fee, -row.rider, -row.pack, -row.store, row.cm]
    running = 0
    baseline = y + 93
    c.setDash(3, 2)
    segment(c, 36, baseline, 555, baseline, navy, 0.6)
    c.setDash()
    for i, (v, label) in enumerate(
        zip(values, ["Goods", "Delivery fee", "Rider", "Packaging", "Store", "Contribution"])
    ):
        x = 46 + 87 * i
        if i == 5:
            running = 0
        hi = baseline - max(running, running + v) * 0.68
        color = navy if i == 5 else teal if v >= 0 else red
        c.setFillColor(color)
        c.rect(x, 842 - hi - abs(v) * 0.68, 59, abs(v) * 0.68, fill=1, stroke=0)
        put(x, hi - 6, f"{v:+.2f}", 10, color, True)
        put(x, baseline + 23, label, 9, navy)
        running += v
        if i < 4:
            segment(
                c,
                x + 59,
                baseline - running * 0.68,
                x + 87,
                baseline - running * 0.68,
                "#82939E",
                0.6,
            )
    return y + 143


def lines(c, put, y, series, low, high, ticks, band=None):
    def X(i):
        return 86 + i * 453 / (ticks - 1)

    def Y(v):
        return y + 98 - 94 * (v - low) / (high - low)

    for i in range(4):
        v = low + i * (high - low) / 3
        segment(c, 78, Y(v), 550, Y(v), "#D7E2E5", 0.6)
        put(72, Y(v) + 3, f"{v:.3f}" if high < 1 else f"{v:,.0f}", 9, navy, right=True)
    if band is not None:
        a = c.beginPath()
        a.moveTo(X(8), 842 - Y(band.high.iloc[0]))
        for i, row in enumerate(band.itertuples()):
            a.lineTo(X(i + 8), 842 - Y(row.high))
        for i, row in reversed(list(enumerate(band.itertuples()))):
            a.lineTo(X(i + 8), 842 - Y(row.low))
        a.close()
        c.setFillColor("#D4EDE8")
        c.drawPath(a, stroke=0, fill=1)
    for i in range(ticks):
        put(X(i) - 7, y + 114, "W" + str(i + 1), 8, navy)
    for start, values, color in series:
        for i, v in enumerate(values):
            if i:
                segment(c, X(start + i - 1), Y(values[i - 1]), X(start + i), Y(v), color, 1.8)
            c.setFillColor(color)
            c.circle(X(start + i), 842 - Y(v), 2.6, stroke=0, fill=1)
    return y + 134


def heatmap(c, put, y):
    data = pd.read_csv("retention.csv")
    put(36, y, "First night", 9, navy, True)
    put(100, y, "Buyers", 9, navy, True)
    for i in range(8):
        put(159 + 50 * i, y, "+" + str(i), 9, navy, True)
    for i in range(1, 9):
        t = data[data.first_week == i]
        pos = y + 22 * i
        put(36, pos, "Week " + str(i), 9)
        put(100, pos, f"{int(t['size'].iloc[0]):,}", 9)
        for r in t.itertuples():
            x = 150 + r.age * 50
            c.setFillColor(
                navy
                if r.age == 0
                else teal
                if r.pct >= 32
                else "#A1DAD0"
                if r.pct >= 30
                else "#E4F2EE"
            )
            c.rect(x, 842 - pos - 6, 48, 20, stroke=0, fill=1)
            put(x + 6, pos, f"{r.pct:.1f}%", 9, "#FFFFFF" if r.pct >= 32 else navy)
    return y + 202
