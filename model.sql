-- Read the timestamp as text so we can see which records carry the UTC marker.
CREATE TABLE raw AS
SELECT * FROM read_csv('data/orders.csv', types = {'created_at':'VARCHAR'});
CREATE TABLE stores AS FROM 'data/stores.csv';
CREATE TABLE arms AS FROM 'data/experiment_assignment.csv';
CREATE TABLE costs AS FROM 'data/cost_sheet.json';

-- Two systems can log the same purchase with different clocks and city names.
-- Compare rows only after assigning the store's city and the local time.
CREATE TABLE events AS
SELECT DISTINCT
    r.* EXCLUDE (city, created_at, source_system),
    s.city,
    replace(created_at, 'Z', '')::timestamp
        + CASE WHEN ends_with(created_at, 'Z') THEN INTERVAL 330 MINUTE
               ELSE INTERVAL 0 MINUTE END AS ist
FROM raw r
JOIN stores s USING (store_id);

-- Keep every real delivery. A refund belongs to its original purchase date.
CREATE TABLE clean AS
SELECT
    e.*,
    coalesce(-f.gmv, 0) AS refund,
    hour(e.ist) AS hr,
    e.ist::date AS dt,
    CASE WHEN hr < 4 THEN 'Night' ELSE 'Day' END AS band,
    e.delivered_minutes <= e.promised_minutes AS timely
FROM events e
LEFT JOIN events f
    ON f.order_id = e.order_id || '-R' AND f.status = 'REFUNDED'
WHERE e.status = 'DELIVERED' AND NOT e.is_test;

-- Each enabled store incurs a cost on every night, even without a delivery.
CREATE TABLE calendar AS
SELECT store_id, city, d::date AS dt,
       night_store_cost_per_store_per_night_inr AS fixed
FROM stores
CROSS JOIN costs
CROSS JOIN generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) t(d)
WHERE night_enabled;

-- Split each occupied opening's cost over that store's night orders only.
CREATE TABLE post AS
SELECT
    e.*,
    experiment_group AS arm,
    1 + ((e.dt - DATE '2026-09-28') // 7) AS wk,
    gross_margin_on_goods * (gmv - discount) + delivery_fee AS revenue,
    rider_cost_per_order AS rider,
    packaging_cost_per_order AS pack,
    revenue - rider - pack AS variable_cm,
    CASE WHEN band = 'Night'
         THEN fixed / count(*) OVER (PARTITION BY e.store_id, e.dt, band)
         ELSE 0 END AS allocated
FROM clean e
JOIN arms USING (customer_id)
JOIN 'data/cost_rider_by_hour.csv' h ON hr = h.hour
CROSS JOIN costs
LEFT JOIN calendar c ON c.dt = e.dt AND c.store_id = e.store_id
WHERE e.dt >= DATE '2026-09-28';

-- Empty openings add cost and zero orders to the ledger.
CREATE TABLE idle AS
SELECT c.*, 1 + ((dt - DATE '2026-09-28') // 7) AS wk
FROM calendar c
ANTI JOIN (SELECT * FROM post WHERE band = 'Night') p USING (store_id, dt);

CREATE TABLE ledger AS
SELECT city, band, store_id, wk, arm, customer_id, hr,
       1 AS n, gmv, refund, discount, delivery_fee AS fee,
       revenue, rider, pack, allocated AS fixed, variable_cm - allocated AS cm,
       timely::int AS hits
FROM post
UNION ALL
SELECT city, 'Night', store_id, wk, NULL, NULL, NULL,
       0, 0, 0, 0, 0, 0, 0, 0, fixed, -fixed, 0
FROM idle;

-- Start with the assignment list to include customers who ordered nothing.
CREATE TABLE users AS
SELECT
    a.customer_id, a.experiment_group AS arm, c.city,
    count(p.order_id) FILTER (band = 'Night') AS nights,
    count(p.order_id) FILTER (band = 'Day') AS daytime,
    coalesce(sum(gmv) FILTER (band = 'Night'), 0) AS basket,
    coalesce(sum(variable_cm) FILTER (band = 'Night'), 0) AS profit,
    coalesce(sum(variable_cm), 0) AS overall
FROM arms a
JOIN 'data/customers.csv' c USING (customer_id)
LEFT JOIN post p USING (customer_id)
GROUP BY ALL;
