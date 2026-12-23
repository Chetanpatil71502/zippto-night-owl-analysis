# Night Owl | DuckDB after model.sql

No. | Metric | Answer | SQL
---|---|---|---
1 | Delivered, 16 weeks | 316981 | `SELECT count(*) FROM clean;`
2 | Net GMV by rank (INR) | Bengaluru 32123771.74, Mumbai 29164027.49, Gurugram 17017372.66, Hyderabad 16815852.52 | `SELECT city,round(sum(gmv-refund),2) FROM post GROUP BY city ORDER BY 2 DESC;`
3 | Night share (%) | 16.8904 | `SELECT round(100*avg((band='Night')::int),4) FROM post;`
4 | AOV (INR) | Day 575.3, Night 475.08 | `SELECT band,round(avg(gmv),2) FROM post GROUP BY band ORDER BY band;`
5 | On time (%) | Day 66.584, Night 80.3122 | `SELECT band,round(100*avg(timely::int),4) FROM post GROUP BY band ORDER BY band;`
6 | CM/order (INR) | Day 97.1743, Night -21.5218 | `SELECT band,round(sum(cm)/sum(n),4) FROM ledger GROUP BY band ORDER BY band;`
7 | Lowest night CM (INR) | Hyderabad -52.1431 | `SELECT city,round(sum(cm)/sum(n),4) FROM ledger WHERE band='Night' GROUP BY city ORDER BY 2 LIMIT 1;`
8 | Repeat (%) | 85.7159 | `SELECT round(100*countif(nights>=2)/countif(nights>0),4) FROM users;`
9 | Refund (%) | Day 1.8104, Night 2.7188 | `SELECT band,round(100*sum(refund)/sum(gmv),4) FROM post GROUP BY band ORDER BY band;`
10 | Duplicate rows | 3702 | `SELECT count(*)-count(DISTINCT order_id) FROM raw;`
11 | UTC rows | 102224 | `SELECT countif(ends_with(created_at,'Z')) FROM raw;`
12 | Free, control, lift (%) | 0.7467058 0.6501292 14.855 | `WITH rates AS (SELECT avg(nights) FILTER(arm='free_delivery') f, avg(nights) FILTER(arm='control') c FROM users) SELECT round(f,7),round(c,7),round(100*(f/c-1),4) FROM rates;`