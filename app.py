import pandas as pd
import streamlit as st
import altair as alt
from questions import query, select, LABELS, DIMS

st.set_page_config(page_title="Night Owl | Zippto",layout="wide")
TEAL, INK, RED, BLUE = '#058477', '#213d61', '#c14f32', '#6371c9'
HOME='https://chetanpatil71502.github.io/zippto-night-owl-analysis/'

@st.cache_data
def read(name):
    return pd.read_csv(name+'.csv',dtype={'wk':str,'hr':str} if name=='dashboard' else None)

df=read('dashboard')
st.sidebar.title('Zippto / Night Owl')
st.sidebar.caption('28 Sep – 22 Nov 2026 · IST')
def pick(title,col):
    return st.sidebar.selectbox(title,sorted(df[col].unique(),key=lambda x:(x!='All',x)))
city=pick('City','city')
band=st.sidebar.selectbox('Hour band',['Night','Day','All'])
week=pick('Launch week','wk')
arm=pick('Assignment','arm')
filters=dict(city=city,band=band,wk=week,arm=arm)
st.sidebar.caption('Night runs from midnight to 03:59 IST. Week 1 starts on 28 September. Repeat counts buyers with at least two orders in the selection.')
stores=select(df,filters,['store_id'])
st.sidebar.download_button('Export filtered stores',stores.to_csv(index=False),'stores.csv')
st.sidebar.markdown(f'[Report]({HOME}report.pdf) · [CFO memo]({HOME}memo.pdf) · [SQL](https://github.com/Chetanpatil71502/zippto-night-owl-analysis/blob/main/answers.md)')
st.caption('ZIPPTO     /     DELIVERY ECONOMICS                                      •     8 WEEKS SINCE LAUNCH')
st.title(f"{city if city!='All' else 'Four cities'}  /  {band} orders")
row=select(df,filters).iloc[0]
metrics=['orders','gmv','aov','margin','repeat_pct','ontime']
labels=['Orders','GMV','AOV','CM / order','Repeat','On time']
for box,k,label,fmt in zip(st.columns(6),metrics,labels,['{:,}','₹{:,.0f}','₹{:,.2f}','₹{:,.2f}','{:.2f}%','{:.2f}%']):
    box.metric(label,fmt.format(row[k]))
st.caption(f"After allocated costs   ₹{row.cm:,.0f}   •   {row.buyers:,} buyers   •   Net GMV ₹{row.net_gmv:,.2f}   •   Refund rate {row.refund_rate:.2f}%")
if arm!='All':
    st.info('Group CM allocates shared store costs across orders. See Fee experiment for the comparison across all assigned users.')
view=st.radio('Explore',['Performance','Store drill-down','Fee experiment','Cohorts','Forecast','Ask the data'],index=5 if st.query_params.get('view')=='ask' else 0,horizontal=True,label_visibility='collapsed')
def grid(data):
    st.dataframe(data,hide_index=True,width='stretch')
def show(plot,box=st):
    box.altair_chart(plot,width='stretch')
def table(data,dim):
    d=data[[dim]+metrics+['net_gmv','refund_rate']].copy()
    if dim in ['hr','wk']:d[dim]=d[dim].astype(int)
    return d.sort_values(dim).rename(columns={**LABELS,**DIMS}).round(2)

if view=='Performance':
    choice=st.selectbox('Chart metric',metrics+['net_gmv','refund_rate','cm','buyers'],index=3,format_func=LABELS.get)
    for box,k,title in zip(st.columns(2),['wk','city'],['Launch week','City']):
        t=select(df,filters,[k])[[k,choice]].rename(columns={k:title,choice:LABELS[choice]})
        base=alt.Chart(t).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X(title+':O',axis=alt.Axis(labelAngle=0)),y=alt.Y(LABELS[choice]+':Q'),
            color=alt.condition(alt.datum[LABELS[choice]]<0,alt.value(RED),alt.value(TEAL)),
            tooltip=list(t.columns))
        line=alt.Chart(pd.DataFrame({'zero':[0]})).mark_rule(color=INK).encode(y='zero:Q')
        show((base+line).properties(height=215),box)
    grid(table(select(df,filters,['city']),'city'))
    st.subheader('Where the money goes per delivery')
    steps=['Goods margin','Fee','Rider','Packaging','Store','CM']
    changes=[row.revenue-row.fee,row.fee,-row.rider,-row.packaging,-row.fixed,row.margin]
    start=[sum(changes[:i]) for i in range(5)]+[0]
    wf=pd.DataFrame({'Step':steps,'INR':changes,'start':start,'end':[a+b for a,b in zip(start,changes)]})
    wf['text']=wf.INR.map(lambda v:f'{v:+.2f}')
    wf['top']=wf[['start','end']].max(axis=1)
    wf['color']=[TEAL if v>=0 else RED for v in changes[:-1]]+[INK]
    axis=alt.Chart(wf).encode(x=alt.X('Step:N',sort=steps,title=None,axis=alt.Axis(labelAngle=0)))
    bars=axis.mark_bar(size=42).encode(y=alt.Y('start:Q',title='₹ per order'),y2='end:Q',color=alt.Color('color:N',scale=None),tooltip=['Step','INR'])
    texts=axis.mark_text(dy=-9).encode(y='top:Q',text='text:N')
    zero=alt.Chart(pd.DataFrame({'v':[0]})).mark_rule(strokeDash=[5,3],color=INK).encode(y='v:Q')
    show((bars+texts+zero).properties(height=260))
    st.caption('The dashed line marks break-even. Goods margin is 22% of the discounted basket. Teal adds revenue, orange subtracts costs and navy shows the result.')
    if band=='Night' and arm=='All':
        openings=(16 if city=='All' else 4)*(56 if week=='All' else 7)
        needed=2300/(row.margin+row.fixed)
        st.write(f'**{row.orders/openings:.1f} orders per store-night** against **{needed:.1f}** needed to break even at this mix.')
elif view=='Store drill-down':
    st.subheader('Compare stores and explore an hour')
    grid(table(stores,'store_id'))
    store=st.selectbox('Explore a store',sorted(stores.store_id.unique()))
    hourly=select(df,{**filters,'store_id':store},['hr'])
    st.caption('Placement hour in IST. Groups below five buyers are hidden. Hour totals may be lower than the store total.')
    if hourly.empty: st.info('Widen the filters to show published hours.')
    else: grid(table(hourly,'hr'))
elif view=='Fee experiment':
    st.subheader('More orders, less contribution')
    st.write('Full trial · 42,000 assigned users, independent of filters. The waiver raised night orders per user by 14.855% but lowered variable contribution by ₹12.48 per user. Shared fixed costs cancel at unchanged coverage.')
    t=read('experiment').copy()
    w=t[t.Metric.str.startswith('Week ')][['Metric','Free','Control']]
    long=w.melt('Metric',var_name='Assignment',value_name='Orders')
    show(alt.Chart(long).mark_line(point=True,strokeWidth=3).encode(
        x=alt.X('Metric:O',title=None,axis=alt.Axis(labelAngle=0)),
        y=alt.Y('Orders:Q',title='Night orders per assigned user',scale=alt.Scale(zero=False)),
        color=alt.Color('Assignment:N',scale=alt.Scale(domain=['Free','Control'],range=[TEAL,BLUE])),
        tooltip=['Metric','Assignment',alt.Tooltip('Orders:Q',format='.5f')]).properties(height=250))
    st.caption('Week 8 converges. The free advantage fell by 0.0119 orders per user per week between the first and last four weeks. The vertical scale starts above zero.')
    t['p']=t.p.map(lambda p:'<0.001' if p<.001 else f'{p:.3f}')
    st.write('Delta is free minus control. Low and high give 95% bounds. Conversion differences are percentage points.')
    grid(t.round(5))
    st.subheader('Does the conclusion hold?')
    st.write('3,000 customer resamples within assignment groups. Percentile intervals cover differences, except for relative lift.')
    grid(read('bootstrap').round(4))
    st.write('All four city estimates are negative. Lift is percent. CM and its 95% limits are ₹ per assigned user. City comparisons are exploratory.')
    grid(read('markets').round(3))
elif view=='Cohorts':
    st.subheader('Do night buyers order more during the day?')
    st.write('Full sample, independent of sidebar filters. Daytime orders differ by just 0.002 per person. After adjusting for pre-launch orders, city and assignment the gap is −0.034 (95% interval −0.089 to +0.022). Buyers self-select, so this association cannot establish causation.')
    a=read('daytime')
    grid(a.round(3))
    st.caption('Buyer and other columns compare customers with at least one night delivery against everyone else. Pre and day cover eight weeks each. Low and high refer to the adjusted gap.')
    st.subheader('Return to night delivery by first purchase week')
    r=read('retention').copy()
    r['cohort']=r.apply(lambda x:f"W{int(x.first_week)} · {int(x['size']):,}",axis=1)
    r['percent']=r.pct.map(lambda x:f'{x:.1f}%')
    base=alt.Chart(r).encode(x=alt.X('age:O',title='Weeks since first night order'),y=alt.Y('cohort:O',title='First week · buyers'))
    heat=base.mark_rect().encode(color=alt.Color('pct:Q',scale=alt.Scale(domain=[25,36],clamp=True,range=['#e7f4f2','#086661']),legend=None),
        tooltip=['cohort','age','active','percent'])
    show((heat+base.mark_text().encode(text='percent:N',color=alt.condition(alt.datum.pct>31,alt.value('white'),alt.value(INK)))).properties(height=295))
    st.caption('Each cell is the share of original buyers active in that specific week. Blank cells have no follow-up yet. In the first cohort, 1,015 of 3,191 buyers returned seven weeks later.')
elif view=='Forecast':
    st.subheader('How many night deliveries should we staff for?')
    st.caption('Night demand · city filter only · 23 November to 20 December 2026')
    f=read('forecast')
    f=f[f.city==city].copy()
    h=select(df,dict(city=city,band='Night'),['wk'])[['wk','orders']].sort_values('wk')
    h['wk']=h.wk.astype(int)
    f['wk']=f.horizon+8
    st.write(f"**{f.orders.sum():,}** orders over four weeks at the observed fee mix. **{f.paid.sum():,}** if everyone pays ₹25 and the recent control pattern persists.")
    x=alt.X('wk:Q',title='Launch week · forecast begins at 9',axis=alt.Axis(tickMinStep=1,format='d'))
    area=alt.Chart(f).mark_area(color=TEAL,opacity=.15).encode(x=x,y=alt.Y('low:Q',scale=alt.Scale(zero=False),title='Orders'),y2='high:Q',tooltip=['week_start','low','high'])
    line=alt.Chart(h).mark_line(point=True,color=INK).encode(x=x,y='orders:Q',tooltip=['wk','orders'])
    baseline=alt.Chart(f).mark_line(point=True,color=TEAL).encode(x=x,y='orders:Q',tooltip=['week_start','orders'])
    paid=alt.Chart(f).mark_line(point=True,color=RED,strokeDash=[4,3]).encode(x=x,y='paid:Q',tooltip=['week_start','paid'])
    show((area+line+baseline+paid).properties(height=265))
    st.caption('Navy shows actuals, teal shows the baseline with a 90% prediction range and dashed orange shows the paid scenario. The vertical scale starts above zero.')
    grid(f.drop(columns='wk'))
    st.write('Last week gave the lowest network error over four one-week checks. We apply the same window in each city so totals reconcile. Forecast ranges assume independent, normally distributed weekly changes with zero drift. With just seven changes these ranges are illustrative.')
    back=read('backtest')
    grid(back[back.city==city].round(2))
    st.caption('Window is weeks averaged. MAE and RMSE measure error in orders. Paid uses each city’s recent control orders per user relative to the blended rate. Reassess after pricing or store changes.')
else:
    st.subheader('Ask the data')
    st.caption('Questions start with all cities and all post-launch orders, independent of sidebar filters. Specify a city, day or night, group and launch week. Start a follow-up with “What about …” to reuse the previous scope.')
    st.write('Try “How many day orders were there in Mumbai?”, “Net GMV by city”, “Night orders in Hyderabad in week 8”, “Forecast for Mumbai” or “Experiment lift”.')
    if 'history' not in st.session_state: st.session_state.history=[]
    with st.form('question',clear_on_submit=True):
        prompt=st.text_input('Question',placeholder='Which city has the lowest night margin per order?')
        send=st.form_submit_button('Ask')
    if st.button('Clear conversation'): st.session_state.history=[]
    if send and prompt.strip():
        hist=st.session_state.history
        context=hist[-1][-1] if hist else None
        try:
            scope,result,state=query(prompt,df,context)
        except ValueError as err:
            scope,result,state=str(err),None,context
        st.session_state.history=(hist+[(prompt,scope,result,state)])[-6:]
    for question,scope,result,state in reversed(st.session_state.history):
        st.markdown('---')
        st.text(question)
        if result is None: st.warning(scope)
        else:
            st.caption(scope)
            if result.shape==(1,1):
                v=result.iat[0,0]
                st.metric(result.columns[0],f'{v:,.0f}' if float(v).is_integer() else f'{v:,.2f}')
            else:grid(result)
    st.caption('Local rule-based chat · six recent turns. Ask for one metric at a time. CM defaults to per order. Use “total CM” for the sum. Refund rate uses GMV. Group and store metrics describe delivered orders.')
