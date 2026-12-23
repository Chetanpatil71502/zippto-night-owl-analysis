# Zippto Night Owl

**Night delivery lost ₹631,513 in eight weeks.** Restore the ₹25 fee and test a smaller overnight footprint. Across 29,343 night deliveries, ₹48.71 in contribution before fixed cost could not cover ₹70.23 in store costs per order.

[Live dashboard](https://chetanpatil71502.github.io/zippto-night-owl-analysis/) · [Streamlit in browser](https://chetanpatil71502.github.io/zippto-night-owl-analysis/streamlit.html) · [Report](report.pdf) · [One-page CFO memo](memo.pdf) · [12 answers with SQL](answers.md)

## Walkthrough

1. **Cleaning.** Exact matching misses copies when one system writes UTC and the other uses IST. Normalize timestamps and city first, keep refund IDs separate, and verify a single event per ID. The result is 316,981 deliveries from 340,249 rows. See [model.sql](model.sql) and report page 2.
2. **Margin.** For a night order, start with 22% of the discounted basket and add collected fees. Deduct the hourly rider charge, ₹7 packaging and the share of ₹2,300 per enabled store-night. The ledger preserves even empty openings. Refunds reduce net GMV. The supplied revenue formula uses GMV less discounts. See [city and band economics](economics.csv).
3. **Experiment.** Use all 42,000 assignments. The waiver lifted night orders per person 14.86% but reduced night variable contribution by ₹12.48 per person. Shared store costs stay fixed when comparing policies with the same coverage. The advantage faded. Shared capacity and the short horizon limit extrapolation. The trial cannot identify the effect of launching the service itself. See [intervals and p-values](experiment.csv).
4. **Dashboard demo.** Select Hyderabad, Night, week 8 and control. Expect 287 orders and –₹45.07 per order. Drill into a store to see placement hours. Repeat is recomputed per filter combination. Small groups below five buyers are omitted from drill-down. The experiment tab always uses the full randomized sample.
5. **Bonus.** See report page 5 for daytime comparisons and the [forecast](forecast.csv). The Streamlit question box recognizes six metrics and supported groupings by keyword. Try “margin per order by city”. It does not send queries to an external model.

## Reproduce

Use Python 3.13 from the repository root. The app reads published aggregates and runs without the original ZIP. The [browser version](https://github.com/whitphx/stlite) loads a Python runtime on first visit. Use the lightweight dashboard for slower connections.

~~~sh
python -m pip install -r requirements.txt
python test_app.py
python -m streamlit run app.py
~~~

For a full rebuild, extract the challenge v1.1 archive into the ignored data/ folder with orders.csv directly under it. Run the commands below. The report text is specific to v1.1 and should be reviewed if the data changes.

~~~sh
python build.py
python report.py
python test_app.py
~~~

[build.py](build.py) executes [model.sql](model.sql) then [answers.sql](answers.sql) in one DuckDB session and generates the CSVs and answer table. Dashboard rows represent overlapping filter combinations. Select a single scope and dimension combination instead of adding rows across levels. No individual order records or customer IDs are included in the published data.
