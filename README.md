# Zippto Night Owl

**Night delivery lost ₹631,513 over eight weeks.** Each night delivery earned ₹48.71 before fixed store costs of ₹70.23. Restore the ₹25 fee, run a paid pilot in Bengaluru and Mumbai and test a smaller overnight footprint in Gurugram and Hyderabad.

[Live Streamlit dashboard](https://chetanpatil71502.github.io/zippto-night-owl-analysis/streamlit.html) · [Fast dashboard](https://chetanpatil71502.github.io/zippto-night-owl-analysis/) · [Report PDF](report.pdf) · [CFO memo](memo.pdf) · [12 answers with SQL](answers.md)

## Start with one store

A store pays ₹2,300 to open for the night. After paying the rider and packaging, each delivery leaves ₹48.71 on average. The store needs 48 deliveries to cover the bill. It averaged about 33.

Open **Performance** in the [dashboard](https://chetanpatil71502.github.io/zippto-night-owl-analysis/streamlit.html). Under the waterfall chart, open **Try a different number of orders**. Move from 47 orders to 48 and watch the amount change sign. That one extra delivery is worth roughly ₹49 only if the basket, fees and delivery costs stay similar.

The [walkthrough notebook](walkthrough.ipynb) shows each calculation with its output. You can read it on GitHub without installing anything.

## Three questions worth asking

### Why did removing identical rows miss so many duplicates?

The order systems use different clocks and city names. One copy might say 20:00 UTC while the other says 01:30 the following day in India. [model.sql](model.sql) first converts times and takes the city from the store record. After removing copies, tests and cancellations and attaching refunds, 316,981 deliveries remain from 340,249 raw rows. Check [the audit](audit.csv) or report page 2.

### How can more orders leave less money?

The waiver raised night orders per assigned user by 14.855%. Those extra orders did not recover the fees given up. Night contribution fell ₹12.48 per person before fixed costs. All 42,000 assigned users count, even people who placed zero orders. Both groups share the same store bill. This experiment can estimate what the fee changed. The effect of opening at night would require a separate test.

### Does 85.72% repeat mean a lasting habit?

Two purchases on the same night count as repeat. A tougher question is how many first-week buyers came back seven weeks later. Of 3,191 buyers, 1,015 did (31.8%). The two rates answer different questions.

## Where to check the evidence

| Question | Project files | Report |
|---|---|---|
| What did each city earn? | [Costs and contribution](economics.csv) | Page 3 |
| Could the waiver result be chance? | [Experiment](experiment.csv), [resampling](bootstrap.csv), [cities](markets.csv) | Pages 4–6 |
| Did customers return or order more during the day? | [Return by week](retention.csv), [day orders](daytime.csv) | Page 7 |
| How many orders should stores plan for? | [Forecast errors](backtest.csv), [four-week plan](forecast.csv) | Page 8 |

For a quick filter check, choose Hyderabad, Night, week 8 and control. Expect 287 orders and −₹45.07 per order. The store view hides cells with fewer than five buyers. The experiment and cohort sections always use the full sample. The forecast uses the city filter only.

## Ask the data

Use **Ask the data** in Streamlit. This local rules-based chat uses published summary data. It starts each new question across all post-launch deliveries independently of the sidebar. Begin a follow-up with “What about” to keep the previous filters. No external model receives the text.

- How many day orders were there in Mumbai?
- What about Hyderabad?
- What is net GMV by city?
- How many night orders in Hyderabad in week 8 for control?
- Which city has the most negative contribution margin per night order?
- What is the experiment lift?
- Forecast for Bengaluru

Ask for one metric at a time. The chat supports the brief's 12 questions, named cities, individual weeks, bands, groups and store or hour breakdowns. It cannot answer arbitrary queries or infer why an effect occurred. Check the scope shown with each response.

## Reproduce and audit

Use Python 3.13 in the repository root. Streamlit uses the published aggregates without the raw ZIP. The [Stlite runtime](https://github.com/whitphx/stlite) downloads Python on a first browser visit. For slow connections the fast dashboard uses JavaScript only.

~~~sh
python -m pip install -r requirements.txt
python test_app.py
python -m streamlit run app.py
~~~

Extract the supplied v1.1 challenge ZIP directly into the ignored data/ folder to rebuild. Run these commands from the repository root.

~~~sh
python build.py
python report.py
python test_app.py
python verify.py
~~~

[build.py](build.py) runs [model.sql](model.sql) then [answers.sql](answers.sql) in one DuckDB session. [insights.py](insights.py) generates uncertainty estimates, adjusted cohort results and forecasts. [verify.py](verify.py) independently recomputes the orders in Pandas, compares all published slices, checks all 12 queries and chat answers, simulates an empty opening and checks the forecast. Pass the ZIP path as an optional argument to read the independent inputs straight from the archive. The report reads calculated figures from [facts.json](facts.json) and the analysis tables. Review the recommendations and reference tests if the v1.1 data or pilot dates change. To run the optional notebook locally, open it in Jupyter from this folder and use Run All.

Dashboard rows are overlapping rollups. Select one scope and combination of dimensions. Adding totals across levels double-counts orders. Published data contain no order records or customer IDs.

## AI disclosure

AI assisted with SQL, statistics, notebook creation, dashboard coding, testing, report drafting and publication. Initially, matching exact rows found 1,133 duplicates. Comparing event IDs after normalizing timestamps and cities found 3,702. A second issue surfaced when an early question box ignored city and time constraints. Regression tests now check that a Mumbai daytime question returns 44,353 deliveries even with contradictory sidebar settings. Automated checks do not establish agreement with a private competition key. No personal review by the entrant is assumed.
