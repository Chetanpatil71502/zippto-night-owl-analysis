import streamlit as st
import pandas as pd
import altair as alt
import re

st.set_page_config(page_title="Night Owl | Zippto",layout="wide")
@st.cache_data
def load():
    return pd.read_csv("dashboard.csv",dtype={"wk":str,"hr":str})
df=load()
st.sidebar.title("Zippto  /  Night Owl")
st.sidebar.caption("28 Sep – 22 Nov 2026  ·  IST")
def pick(title,col):
    return st.sidebar.selectbox(title,sorted(df[col].unique(),key=lambda x:(x!="All",x)))
city=pick("City","city")
band=st.sidebar.selectbox("Hour band",["Night","Day","All"])
week=pick("Launch week","wk")
arm=pick("Assignment","arm")
filters=dict(city=city,band=band,wk=week,arm=arm)
def select(scope,by=None,store=None):
    mask=df.scope.eq(scope)
    for k,v in filters.items():
        if k=='city' and scope!='total':
            if v!='All': mask &= df.store_id.str.slice(1,4).eq(dict(Bengaluru='BEN',Gurugram='GUR',Hyderabad='HYD',Mumbai='MUM')[v])
        else: mask &= df[k].ne('All') if k==by and v=='All' else df[k].eq(v)
    if store: mask &= df.store_id.eq(store)
    return df[mask]
st.sidebar.caption("Night runs from midnight to 03:59 IST. Week 1 starts on 28 September. Repeat counts buyers with at least two orders in the selection.")
st.sidebar.download_button("Export filtered totals",select('store').to_csv(index=False),"totals.csv")
st.title(f"{city if city!='All' else 'Four cities'}  /  {band} orders")
labels=['Orders','GMV','AOV','CM / order','Repeat %','On time %']
def table(d,key):
    t=d[[key]+list(df.columns[7:13])].copy()
    t.columns=[key]+labels
    if key=='hr': t[key]=t[key].astype(int)
    return t.sort_values(key).round(2)
row=select('total').iloc[0]
values=row.iloc[7:13].tolist()
values[0]=int(values[0])
for box,name,v,fmt in zip(st.columns(6),labels,values,['{:,}','₹{:,.0f}','₹{:,.2f}','₹{:,.2f}','{:.1f}%','{:.1f}%']):
    box.metric(name,fmt.format(v))
st.caption(f"Contribution after allocated costs   ₹{row.cm:,.0f}   •   {row.buyers:,} buyers   •   Gross basket value before refunds")
if arm!="All": st.info("Group margin allocates store costs across actual orders. See the experiment tab for the causal fee comparison across all assigned users.")
overview,detail,trial,ask=st.tabs(["Performance","Store drill-down","Fee experiment","Ask the data"])
with overview:
    metric=st.selectbox("Plot",labels,index=3)
    for box,key,title in zip(st.columns(2),['wk','city'],["Launch week","City"]):
        t=table(select('total',key),key)
        chart=alt.Chart(t).mark_bar(cornerRadiusEnd=4).encode(x=alt.X(key+':O',title=title,axis=alt.Axis(labelAngle=0)),y=alt.Y(metric+':Q'),color=alt.condition(alt.datum[metric]<0,alt.value('#c45034'),alt.value('#087e79')),tooltip=list(t.columns)).properties(height=260)
        box.altair_chart(chart,width='stretch')
    st.dataframe(table(select('total','city'),'city'),hide_index=True,width='stretch')
with detail:
    st.dataframe(table(select('store'),'store_id'),hide_index=True,width='stretch')
    store=st.selectbox('Explore a store',sorted(select('store').store_id.unique()))
    st.write("Placement hour (IST) - groups below five buyers omitted")
    st.dataframe(table(select('hour',store=store),'hr'),hide_index=True,width='stretch')
with trial:
    st.subheader("Free delivery lifted volume but lowered contribution")
    st.write("Full experiment across 42,000 assigned users, independent of filters. Delta is free minus control. Low and High give 95% bounds. Fixed store openings are shared across arms.")
    t=pd.read_csv('experiment.csv')
    t['p']=t.p.map(lambda p:'<0.001' if p<.001 else f'{p:.3f}')
    st.dataframe(t.round(5),hide_index=True,width='stretch')
with ask:
    st.caption("Keyword assistant for the current selection. Ask about orders, GMV, AOV, margin per order, repeat or on-time rate. Add ‘by city’, ‘by store’, ‘by hour’ or ‘by week’.")
    question=st.text_input("Question","What is margin per order by city?").lower()
    key=next((k for word,k in [('city','city'),('store','store_id'),('hour','hr'),('week','wk')] if word in question),None)
    i=next((j for pattern,j in [('margin|cm',3),('repeat',4),('on.time',5),('aov|average order',2),('gmv',1),('orders',0)] if re.search(pattern,question)),None)
    if i is None: st.write("Choose one of the six metrics above.")
    elif key: st.dataframe(table(select('store') if key=='store_id' else select('hour',store=store) if key=='hr' else select('total',key),key)[[key,labels[i]]],hide_index=True)
    else: st.metric(labels[i],f'{values[i]:,.2f}')
