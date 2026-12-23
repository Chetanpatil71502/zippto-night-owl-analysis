import duckdb as db, numpy as np, pandas as pd, scipy.stats as st
from pathlib import Path
db.execute(Path('model.sql').read_text())
def rows(q): return db.execute(q).fetchall()
def scalar(q): return rows(q)[0][0]
assert scalar("select count(*)-count(distinct order_id) from events")==0
assert scalar("select count(*) from events")==scalar("select count(distinct order_id) from raw")
assert scalar("select count(*) from clean where refund>0")==scalar("select count(*) from events where status='REFUNDED'")
assert scalar("select count(*) from post")==scalar("select count(*) from clean where dt>=date '2026-09-28'")
assert scalar("select count(*) from post where allocated is null or timely is null")==0
assert np.isclose(scalar("select sum(fixed) from ledger"),scalar("select sum(fixed) from calendar"))
assert scalar("select count(*) from users")==scalar("select count(distinct customer_id) from arms")==scalar('select count(*) from arms')
assert scalar("select count(*) from post where band='Night' and delivery_fee<>if(arm='control',25,0)")==0
questions=['Delivered, 16 weeks','Net GMV by rank (INR)','Night share (%)','AOV (INR)','On time (%)','CM/order (INR)','Lowest night CM (INR)','Repeat (%)','Refund (%)','Duplicate rows','UTC rows','Free, control, lift (%)']
answers=[]
for i,(q,s) in enumerate(zip(questions,Path('answers.sql').read_text().strip().split(';')),1):
    result=', '.join(' '.join(map(str,r)) for r in rows(s))
    answers.append([str(i),q,result,s.strip()])
    print(i,result)
assert len(answers)==12
Path('answers.md').write_text('# Night Owl | DuckDB after model.sql\n\n# | Metric | Answer | SQL\n---|---|---|---\n'.replace('# |','No. |')+'\n'.join(' | '.join(a[:3]+['`'+a[3]+';`']) for a in answers))
econ=db.sql("""select coalesce(city,'Total') city,band,sum(n)::int orders, sum(gmv)/sum(n) gmv,sum(discount)/sum(n) discount,sum(fee)/sum(n) fee,sum(revenue)/sum(n) revenue,sum(rider)/sum(n) rider,sum(pack)/sum(n) pack,sum(fixed)/sum(n) store,sum(cm)/sum(n) cm,sum(cm) total_cm from ledger group by grouping sets ((city,band),(band)) order by band desc,city""").df()
print(econ.round(2).to_string(index=False))
econ.to_csv('economics.csv',index=False)
u=db.sql("""select u.*,coalesce(pre,0) pre from users u left join
(select customer_id,count(*) pre from clean where dt<date '2026-09-28' group by 1) using(customer_id) order by customer_id""").df()
u['converted']=(u.nights>0)*100.
u['returning']=(u.nights>=2)*100.
u['daychange']=u.daytime-u.pre
free=u.arm=='free_delivery'
print('SRM',st.binomtest(free.sum(),len(u)).pvalue,'city',st.chi2_contingency(pd.crosstab(u.arm,u.city)).pvalue)
print(u.groupby(u.nights>0)[['pre','daytime','daychange']].mean())
stats=[]
def compare(label,col,den=None):
    # Independent user means or ratio of means with user influence functions.
    def estimate(g):
        x=g[col]
        y=g[den] if den else pd.Series(1.,index=g.index)
        theta=x.mean()/y.mean()
        return theta,((x-theta*y)/y.mean()).var()/len(g)
    f,vf=estimate(u[free]); c,vc=estimate(u[~free])
    diff=f-c; se=np.sqrt(vf+vc)
    stats.append([label,f,c,diff,diff-1.96*se,diff+1.96*se,2*st.norm.sf(abs(diff/se))])
    if col=='nights':
        print('Lift CI',100*(np.exp(np.log(f/c)+np.array([-1,1])*1.96*np.sqrt(vf/f**2+vc/c**2))-1))
for label,col in [('Pre orders','pre'),('Conversion %','converted'),('Orders / user','nights'),('2+ night orders %','returning'),('Night variable CM / user','profit'),('Day orders / user','daytime'),('All variable CM / user','overall')]:
    compare(label,col)
compare('Night AOV','basket','nights')
compare('Night variable CM / order','profit','nights')
weekly=db.sql("select customer_id,wk,count(*) n from post where band='Night' group by all").df().pivot(index='customer_id',columns='wk',values='n').reindex(u.customer_id).fillna(0).reset_index(drop=True)
for w in weekly:
    u['w']=weekly[w]
    compare('Week '+str(w),'w')
u['fade']=weekly.iloc[:,4:].mean(axis=1)-weekly.iloc[:,:4].mean(axis=1)
compare('Late minus early','fade')
tests=pd.DataFrame(stats,columns=['Metric','Free','Control','Delta','Low','High','p'])
tests.to_csv('experiment.csv',index=False)
print(tests.round(5).to_string(index=False))
import insights
insights.run(u,weekly)
db.sql("""select
    count(*) raw_rows, count(*)-count(distinct r.order_id) duplicates,
    countif(r.city<>s.city) city_changes,
    countif(ends_with(created_at,'Z')) utc_rows,
    countif((hour(replace(created_at,'Z','')::timestamp)<4)<>(hour(ist)<4)) reclassified,
    (select count(*) from events where is_test) test_events,
    (select count(*) from events where status='CANCELLED' and not is_test) cancelled,
    (select count(*) from events where status='REFUNDED') refunds,
    (select count(*) from clean) delivered,
    (select count(*) from post) post_launch,
    (select count(*) from idle) empty_nights
    from raw r join stores s using(store_id) join events e using(order_id)""").df().to_csv('audit.csv',index=False)
# Compute distinct repeat buyers at every supported filter level before publication.
summaries=[]
for level,extra in [('total',[]),('clock',['hr']),('store',['store_id']),('hour',['store_id','hr'])]:
    keys=['city','band','wk','arm']+extra
    for mask in range(16):
        if level in ('store','hour') and mask&1: continue
        dims=[k for i,k in enumerate(keys) if i>=4 or mask&(1<<i)]
        fields=','.join(dims+['customer_id'])
        selected=','.join([f"{k}::varchar as {k}" if k in dims else f"'All' as {k}" for k in ['city','band','wk','arm','store_id','hr']])
        summaries.append(db.sql(f"""with b as (select {fields},sum(n) n,sum(gmv) gmv,sum(cm) cm,sum(hits) hits,sum(refund) refunds,sum(revenue) revenue,sum(rider) rider,sum(pack) pack,sum(fixed) fixed,sum(fee) fee from ledger group by all)
        select {selected},'{level}' as scope,sum(n)::int orders,sum(gmv) gmv,sum(gmv)/sum(n) aov,sum(cm)/sum(n) margin,
        100*countif(n>=2)/count(customer_id) repeat_pct,100*sum(hits)/sum(n) ontime,count(customer_id) buyers,sum(cm) cm,
        sum(gmv-refunds) net_gmv,100*sum(refunds)/sum(gmv) refund_rate,sum(refunds) refunded,
        sum(revenue)/sum(n) revenue,sum(rider)/sum(n) rider,sum(pack)/sum(n) packaging,
        sum(fixed)/sum(n) fixed,sum(fee)/sum(n) fee
        from b group by all""").df())
public=pd.concat(summaries).query('buyers >= 5').sort_values(['scope','city','band','wk','arm','store_id','hr'])
public.to_csv('dashboard.csv',index=False,float_format='%.6f')
print(public.groupby('scope').size())
