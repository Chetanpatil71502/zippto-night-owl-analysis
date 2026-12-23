create table raw as select * from read_csv('data/orders.csv',types={'created_at':'VARCHAR'});
create table stores as from 'data/stores.csv';
create table arms as from 'data/experiment_assignment.csv';
create table costs as from 'data/cost_sheet.json';
create table events as
select distinct r.* exclude(city,created_at,source_system),s.city,
replace(created_at,'Z','')::timestamp + if(ends_with(created_at,'Z'),interval 330 minute,interval 0 minute) as ist
from raw r join stores s using(store_id);
create table clean as
select e.*,coalesce(-f.gmv,0) refund, hour(e.ist) hr, e.ist::date dt,
if(hr<4,'Night','Day') band, e.delivered_minutes<=e.promised_minutes timely
from events e left join events f on f.order_id=e.order_id||'-R' and f.status='REFUNDED'
where e.status='DELIVERED' and not e.is_test;
create table calendar as
select store_id,city,d::date dt,night_store_cost_per_store_per_night_inr fixed
from stores cross join costs cross join generate_series(date '2026-09-28',date '2026-11-22',interval 1 day) t(d)
where night_enabled;
create table post as
select e.*,experiment_group arm,1+((e.dt-date '2026-09-28')//7) wk,
gross_margin_on_goods*(gmv-discount)+delivery_fee revenue,
rider_cost_per_order rider, packaging_cost_per_order pack,
revenue-rider-pack variable_cm,
if(band='Night',fixed/count(*) over(partition by e.store_id,e.dt,band),0) allocated
from clean e join arms using(customer_id)
join 'data/cost_rider_by_hour.csv' h on hr=h.hour cross join costs
left join calendar c on c.dt=e.dt and c.store_id=e.store_id
where e.dt>=date '2026-09-28';
create table idle as select c.*,1+((dt-date '2026-09-28')//7) wk from calendar c
anti join (select * from post where band='Night') p using(store_id,dt);
create table ledger as
select city,band,store_id,wk,arm,customer_id,hr,1 n,gmv,refund,discount,delivery_fee fee,revenue,rider,pack,allocated fixed,variable_cm-allocated cm,timely::int hits from post
union all
select city,'Night',store_id,wk,null,null,null,0,0,0,0,0,0,0,0,fixed,-fixed,0 from idle;
create table users as select a.customer_id,a.experiment_group arm,c.city,
count(p.order_id) filter(band='Night') nights,count(p.order_id) filter(band='Day') daytime,
coalesce(sum(gmv) filter(band='Night'),0) basket,
coalesce(sum(variable_cm) filter(band='Night'),0) profit,
coalesce(sum(variable_cm),0) overall
from arms a join 'data/customers.csv' c using(customer_id)
left join post p using(customer_id) group by all;

