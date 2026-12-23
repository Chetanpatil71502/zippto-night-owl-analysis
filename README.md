# Zippto Night Owl

**Night delivery lost ₹631,513 over eight weeks.** Each night delivery earned ₹48.71 before fixed store costs of ₹70.23. Restore the ₹25 fee, run a paid pilot in Bengaluru and Mumbai and test a smaller overnight footprint in Gurugram and Hyderabad.

[Live Streamlit dashboard](https://chetanpatil71502.github.io/zippto-night-owl-analysis/streamlit.html) · [Fast dashboard](https://chetanpatil71502.github.io/zippto-night-owl-analysis/) · [Report PDF](report.pdf) · [CFO memo](memo.pdf) · [12 answers with SQL](answers.md)

## Walkthrough

1. **Clean the orders.** India uses UTC+05:30. Normalize time and city before deduplication, then exclude tests and cancellations. Match each negative refund to the original placement. The result is 316,981 deliveries from 340,249 raw records. See [model.sql](model.sql), [audit counts](audit.csv) and report page 2.
2. **Follow one rupee.** Start at 22% of the discounted basket, add the collected fee and deduct the hourly rider rate, ₹7 packaging and a share of ₹2,300 for every enabled store-night. The calendar covers empty openings. Refunds reduce net GMV. The supplied contribution formula uses GMV less discounts. See the waterfall on report page 3 and [city economics](economics.csv).
3. **Test the waiver.** Include all 42,000 assignments. Night orders per user increased 14.855% while night variable contribution fell ₹12.48 per user. Shared fixed costs cancel at unchanged coverage. The advantage faded. The trial measures the waiver and cannot identify the effect of launching overnight delivery. See report pages 4–6, [tests](experiment.csv), [3,000 bootstrap resamples](bootstrap.csv) and [city estimates](markets.csv).
4. **Explore a store.** Select Hyderabad, Night, week 8 and control. Expect 287 orders and −₹45.07 per order. Open Store drill-down for specific hours. Repeat is recomputed for each slice. Cells with fewer than five buyers are omitted. City, band, week and group filters apply to the KPI strip and performance views. The trial and cohorts cover everyone. Forecast uses only city.
5. **Compare customer behavior.** Report page 7 shows [return by first purchase week](retention.csv) and [day orders by city](daytime.csv). The adjusted daytime gap is −0.034 per person with a 95% interval spanning zero. Buyers choose whether to shop at night.
6. **Plan staffing.** The [backtest](backtest.csv) favors the previous week over two- and four-week averages at network level. The [four-week plan](forecast.csv) gives 14,152 baseline night orders or 13,648 in a paid scenario. Report page 8 explains 90% model ranges, the recent control-rate assumption and the limitations of four rolling tests.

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

[build.py](build.py) runs [model.sql](model.sql) then [answers.sql](answers.sql) in one DuckDB session. [insights.py](insights.py) generates uncertainty estimates, adjusted cohort results and forecasts. [verify.py](verify.py) independently recomputes the orders in Pandas, compares all published slices, checks all 12 queries and chat answers, simulates an empty opening and checks the forecast. Pass the ZIP path as an optional argument to read the independent inputs straight from the archive. The reference assertions and report narrative are specific to v1.1.

Dashboard rows are overlapping rollups. Select one scope and combination of dimensions. Adding totals across levels double-counts orders. Published data contain no order records or customer IDs.

## AI disclosure

AI assisted with SQL, statistics, dashboard coding, testing, report drafting and publication. Initially, matching exact rows found 1,133 duplicates. Comparing event IDs after normalizing timestamps and cities found 3,702. A second issue surfaced when an early question box ignored city and time constraints. Regression tests now check that a Mumbai daytime question returns 44,353 deliveries even with contradictory sidebar settings. Automated checks do not establish agreement with a private competition key. No personal review by the entrant is assumed.
