from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
import pandas as pd
from figures import bridge, lines, heatmap, purple
navy='#162C46'
teal='#08756F'
red='#AB4126'
def put(x,y,t,size=11,color=navy,b=False,right=False):
    c.setFillColor(color)
    c.setFont('Helvetica-Bold' if b else 'Helvetica',size)
    (c.drawRightString if right else c.drawString)(x,842-y,str(t))
def page(k,title):
    global y
    c.setFillColor(navy)
    c.rect(0,742,595,100,fill=1,stroke=0)
    put(36,34,'ZIPPTO     /     NIGHT OWL                                      FINANCE & GROWTH     /     '+k,10,'#84DED0',True)
    put(36,77,title,23,'#FFFFFF',True)
    put(36,816,'28 SEP - 22 NOV 2026     /     IST                                          INR     /     ZIPPTO     '+str(c.getPageNumber()).zfill(2),9,teal)
    y=131
def h(t):
    global y
    put(36,y,t,14,teal,True)
    y+=21
def p(t,size=11):
    global y
    for line in simpleSplit(t,'Helvetica',size,518):
        put(36,y,line,size)
        y+=size+5
    y+=12
def table(headers,lines,widths,fs=9):
    global y
    for i,line in enumerate([headers]+lines):
        c.setFillColor(navy if i==0 else ('#EAF2F3' if i%2 else '#F7FAFB'))
        c.rect(36,842-y-6,sum(widths),20,fill=1,stroke=0)
        x=36
        for j,(v,w) in enumerate(zip(line,widths)):
            assert c.stringWidth(str(v),'Helvetica-Bold' if not i else 'Helvetica',fs)<w-6,(v,w)
            put(x+w-5 if j else x+5,y,v,fs,'#FFFFFF' if not i else red if str(v).startswith('-') else navy,not i,j!=0)
            x+=w
        y+=20
    y+=13
def end():
    print(c.getPageNumber(),y)
    assert y<810
    c.showPage()
def memo():
    global y
    page('CFO MEMO','End the blanket night fee waiver')
    h('Keep a paid pilot and freeze expansion')
    p('Restore the INR 25 fee. Keep Bengaluru and Mumbai on a four-week paid trial. Test fewer open stores in Gurugram and Hyderabad where contracts allow savings. Review contribution per store-night and service levels each week before expanding.',12)
    for i,(v,label) in enumerate([('-631,513','Night contribution'),('-21.52','Per night order'),('+97.17','Per day order')]):
        put(36+i*177,y+13,v,22,red if i<2 else teal,True)
        put(36+i*177,y+33,label,10)
    y+=74
    h('1    Store costs overwhelm positive order economics')
    p('Each night delivery generates INR 48.71 before store costs. At INR 2,300 per opening, break-even takes 48 orders at the observed mix. Stores averaged 32.75. Bengaluru lost INR 1.77 per order and Mumbai lost 9.41. Gurugram and Hyderabad each lost more than 50.')
    h('2    The waiver bought volume at a loss')
    p('Free delivery increased orders per assigned user by 14.855% (95% interval 10.09% to 19.83%). Night contribution before store cost fell INR 12.48 per assigned user (95% interval for the loss 10.80 to 14.16). Even at the control rate, 42,000 users would generate about INR 1.69m against INR 2.06m in store costs if conditions held.')
    h('3    High repeat does not establish a lasting habit')
    p('Of 8,968 night buyers, 7,687 ordered twice or more. Yet the randomized weekly order advantage fell from 0.029 per user in week one to essentially zero in week eight. Daytime demand showed no clear improvement.')
    h('Risks and decision rule')
    p('A smaller footprint could slow delivery or displace demand. Confirm that closures save cash. Keep sites with positive four-week contribution after all openings and monitor on-time delivery against 80.31%. Randomize store coverage before claiming incremental demand from night service. Track refunds separately as night refunds consume 2.72% of GMV.')
    end()
for name in ['memo','report']:
    c=Canvas(name+'.pdf',pagesize=(595,842))
    c.setTitle('Zippto Night Owl | '+name.title())
    memo()
    if name=='memo': c.save()
page('METHODS','How 340,249 rows became 316,981 orders')
h('Normalize before counting')
p('The raw file has 321,328 delivery rows, 8,793 cancellations and 10,128 refund entries. The first two fixes overlap with each other and with later exclusions. They preserve row count.')
table(['Operation','Before','Affected','After'],[
['Convert Z timestamps to IST (+05:30)','340,249','102,224','340,249'],
['Use store city for 13 labels across 4 cities','340,249','102,359','340,249'],
['Collapse copies after normalization','340,249','3,702','336,547'],
['Exclude test records','336,547','900','335,647'],
['Exclude remaining cancellations','335,647','8,661','326,986'],
['Attach negative refunds to delivered parents','326,986','10,005','316,981'],
['Restrict to launch onward for commercial metrics','316,981','143,255','173,726']],[282,80,80,80])
h('Why the order of operations matters')
p('Converting UTC changes the day/night label on 17,710 raw rows. Classify by the original placement time in IST, including midnight and excluding 04:00. All 143,255 pre-launch deliveries fall in daytime. The 917 raw test flags reduce to 870 delivered and 30 cancelled test records after deduplication.')
p('Strip the logical -R suffix through a parent-ID join. All 10,005 distinct refunds attach to a clean delivery. The parent city, date and hour determine attribution even for refunds issued after the observation window. Refunds reduce net GMV. Their absolute value divided by gross GMV gives the refund rate.')
h('AI judgment and verification')
p('AI drafted the SQL, analysis, dashboard, tests and report, and handled deployment. Its first exact-row comparison found only 1,133 duplicates. That would have left 2,569 extra rows. Comparing distinct IDs revealed the error. One pair recorded 20:57:47 in Hyderabad and 15:27:47 UTC under Hyd. After normalization, the distinct event count equals the distinct order ID count.')
p('A separate AI-assisted Pandas calculation checks the SQL answers against the ZIP. A simulated empty opening checks fixed costs. These are automated checks. No independent human review is claimed. The earlier chat returned all-city night orders for a Mumbai daytime question. A regression test now requires 44,353 deliveries.')
end()
page('FINANCE','Fixed costs explain the night deficit')
h('Average INR per delivered order')
p('Revenue = 22% of (GMV less discount) plus fees. Subtract rider, packaging and store costs. The cost sheet excludes refund deductions and daytime store overhead from this measure.',10.5)
e=pd.read_csv('economics.csv')
for band in ['Night','Day']:
    h(band+'    /    '+('00:00 to 03:59' if band=='Night' else '04:00 to 23:59'))
    table(['Market','Orders','GMV','Disc.','Fee','Rev.','Rider','Pack','Store','CM'],[[r.city,f'{r.orders:,}']+[f'{v:.2f}' for v in list(r)[3:-1]] for r in e[e.band==band].itertuples(index=False)],[81,58,52,43,40,52,45,36,54,60])
put(36,y,'NIGHT   /   INR per delivery      Dashed line marks break-even.',9,teal,True)
y=bridge(c,put,y+6,e[(e.city=='Total')&(e.band=='Night')].iloc[0])
h('Every opening counts')
p('16 stores x 56 nights x INR 2,300 = INR 2,060,800. All 896 openings had orders. Each cost is spread over the deliveries that night at that store. Empty nights stay in the ledger. Riders earn INR 42 at 04-05 and 22-23, INR 34 at 06-21 and INR 58 overnight.')
p('Gurugram lost INR 265,380 versus INR 263,896 in Hyderabad. Together they explain 84% of losses. Hyderabad has the worst loss per order.',10)
end()
page('EXPERIMENT','The fee waiver lost money per user')
h('Assignment and checks')
p('All 21,098 free and 20,902 control users remain in their assigned groups, including zero buyers. The 50/50 exact binomial test gives p=.341. City balance gives chi-square p=.492. Pre-period orders averaged 3.408 vs 3.414 (p=.826). Every observed night fee was zero in treatment and INR 25 in control. Balance checks cannot prove randomization.')
t=pd.read_csv('experiment.csv')
def tests(f):
    table(['Metric','Free','Control','Delta','Low','High','p'],[[r.Metric]+[f'{v:.4f}' for v in list(r)[1:-1]]+['<.001' if r.p<.001 else f'{r.p:.3f}'] for r in f.itertuples(index=False)],[155,67,67,61,60,60,52],8.6)
tests(t.iloc[1:9])
p('Delta is free minus control. Low and high are 95% bounds. Conversion means at least one night delivery. Percentage differences are percentage points. Orders and 2+ orders refer to night. All variable CM combines day and night. Shared fixed costs cancel under unchanged coverage.')
h('Frequency rose while conversion and AOV remain uncertain')
p('The increase in multi-order users is consistent with more intensive use. The conversion interval includes zero, as does the gross basket difference. Comparing buyers alone would select on a behavior the offer can change. The combined contribution loss of INR 7.47 per assigned user is a secondary finding (p=.020).')
h('Inference and limits')
p('Two-sided normal tests use independent customer observations and separate arm variances. AOV and CM per order are ratios of totals. Their standard errors use user-level residuals divided by mean orders. The lift interval uses the log ratio. Secondary tests are exploratory without multiplicity adjustment. Shared capacity could cause spillovers between groups.')
end()
page('GROWTH','The order advantage faded')
h('Night deliveries per assigned user per week')
tests(t.iloc[9:])
p('Late minus early compares individual averages in weeks 5-8 with weeks 1-4. The treatment advantage shrank by 0.0119 orders per user per week (95% interval 0.0079 to 0.0159). This supports a fading effect. Calendar changes or capacity could also alter responsiveness.')
h('Free and control converged by week eight')
w=t[t.Metric.str.startswith('Week ')]
y=lines(c,put,y,[(0,w.Free.to_list(),teal),(0,w.Control.to_list(),purple)],.075,.111,8)
p('Teal shows free delivery. Purple shows control. The scale is expanded to show small changes. Week eight alone cannot establish equality. The paired early versus late test uses all eight weeks.')
end()
page('SENSITIVITY','The loss persists across all four cities')
h('Resampling whole customers')
p('For each of 3,000 draws, resample assigned customers with replacement within their original arms, keeping zero buyers and all weeks together. Recompute order rates, ratios and differences. The table compares the original 95% intervals with the 2.5th and 97.5th bootstrap percentiles.')
boot=pd.read_csv('bootstrap.csv')
robust=[]
for r in boot.itertuples():
    if r.metric=='Lift %':
        v,l,u=14.855,10.08828,19.82811
    else:
        a=t[t.Metric==r.metric].iloc[0]
        v,l,u=a.Delta,a.Low,a.High
    robust.append([r.metric]+[f'{a:.4f}' for a in (v,l,u,r.low,r.high)])
table(['Metric','Estimate','Low','High','Boot low','Boot high'],robust,[158,72,70,70,76,76])
p('Both methods put the order lift above zero and night contribution below zero. Both also leave room for no change in conversion or basket value. Bootstrap intervals cannot correct for competition between customers for the same riders.')
h('Fee waiver effect by city')
m=pd.read_csv('markets.csv')
table(['City','Free users','Control','Order lift','CM gap','Low','High'],[[r.city,f'{r.free:,}',f'{r.control:,}',f'{r.lift:.2f}%',f'{r.cm_delta:.2f}',f'{r.low:.2f}',f'{r.high:.2f}'] for r in m.itertuples()],[100,77,75,73,67,65,65])
p('CM gap is free minus control night variable contribution in INR per assigned user. Bounds use separate arm variances within each city. These exploratory intervals do not adjust for testing several cities. The data do not establish which city responds most strongly.')
h('Decision sensitivity')
p('Even Gurugram, with the largest estimated volume lift, lost INR 10.43 per assigned user. Returning to a paid service may improve contribution, but the control rate still leaves an estimated network shortfall near INR 368,000 over eight weeks at the current footprint.')
end()
page('COHORTS','Night buyers show little daytime gain')
h('Average daytime deliveries over eight weeks')
d=pd.read_csv('daytime.csv')
table(['City','Buyers','Others','Buyer day','Other day','Adj. gap','Low','High'],[[r.city,f'{r.buyers:,}',f'{r.others:,}']+[f'{v:.3f}' for v in (r.buyer_day,r.other_day,r.adjusted,r.low,r.high)] for r in d.itertuples()],[86,59,59,69,69,62,59,59])
p('Night buyers averaged 3.439 daytime deliveries versus 3.437 among other assigned users. Before launch the averages were 3.454 and 3.399. Adjusting for prior orders, city and assignment gives a gap of -0.034 orders per user. Its 95% interval includes zero.')
p('Ordinary least squares with HC1 robust errors compares buyers with nonbuyers. Each city model omits the city indicators. Customer self-selection limits causal claims. The randomized daytime effect of the fee offer was +0.033, with a 95% interval of -0.026 to +0.091.')
h('Night activity by weeks since first night purchase')
y=heatmap(c,put,y)
p('Each row starts with the first week a buyer ordered at night. Darker cells indicate higher shares of that original group who ordered at night in the indicated week. Blank cells fall after the study ended. Each buyer is assigned to only one row.')
p('Of 3,191 first-week buyers, 1,015 ordered again in week eight (31.8%). The 85.72% headline repeat rate instead counts any two or more orders over eight weeks, including purchases in the same week. Later cohorts have less time to return.')
end()
page('PLANNING','Plan for 14,152 night orders over four weeks')
h('Weekly night orders and 90% baseline prediction range')
f=pd.read_csv('forecast.csv')
network=f[f.city=='All']
hist=pd.read_csv('dashboard.csv',dtype={'wk':str,'hr':str})
history=hist[(hist.scope=='total')&(hist.city=='All')&(hist.arm=='All')&(hist.band=='Night')&(hist.wk!='All')].sort_values('wk').orders.to_list()
y=lines(c,put,y,[(0,history,navy),(8,network.orders.to_list(),teal),(8,network.paid.to_list(),red)],3000,4050,12,network)
p('Navy shows recorded demand. Teal carries forward week eight, with shading for uncertainty. Orange estimates demand if everyone pays INR 25. The vertical scale begins at 3,000.')
table(['Week starting','Baseline','Low','High','Paid scenario'],[[r.week_start,r.orders,r.low,r.high,r.paid] for r in network.itertuples()],[132,98,92,92,108])
h('City forecasts and backtesting')
bt=pd.read_csv('backtest.csv')
table(['City','Weekly','Paid / wk','MAE 1 wk','MAE 2 wk','MAE 4 wk'],[[r.city,r.orders,r.paid]+[f'{v:.2f}' for v in bt[bt.city==r.city].mae] for r in f[f.horizon==1].itertuples()],[105,70,80,89,89,89])
p('Across four rolling one-week tests on weeks 5-8, carrying the last week forward minimized network mean absolute error (MAE). Using that rule in every city keeps the plan additive. Gurugram alone favored four weeks. The paid scenario scales each city by control orders per user divided by blended orders per user during weeks 5-8. It totals 13,648 orders.')
h('Use these ranges for staffing, then update weekly')
p('The baseline assumes independent normal weekly changes with zero drift. Each horizon uses the root mean square of seven changes times the square root of weeks ahead and a 90% Student t critical value with seven degrees of freedom. Ranges are model-based and uncalibrated. They exclude policy changes, holidays and model selection risk. Reforecast after fee or coverage changes.',10.5)
end()
c.save()
