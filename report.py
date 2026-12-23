from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
import pandas as pd
import csv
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
    p('Free delivery increased orders per assigned user by 14.86% (95% interval 10.09% to 19.83%). Night contribution before store cost fell INR 12.48 per assigned user (95% interval for the loss 10.80 to 14.16). Even at the control rate, 42,000 users would generate about INR 1.69m against INR 2.06m in store costs if conditions held.')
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
p('AI helped draft SQL and the user-level statistical tests. Its first exact-row comparison found only 1,133 duplicates. That would have left 2,569 extra rows. Comparing distinct IDs revealed the error. One pair recorded 20:57:47 in Hyderabad and 15:27:47 UTC under Hyd. After normalization, the distinct event count equals the distinct order ID count.')
p('Build checks also reconcile joins, every refund, fee compliance, assignment uniqueness and the entire store calendar. No test flag, promo code or refund is treated as a separate customer.')
end()
page('FINANCE','Fixed costs explain the night deficit')
h('Average INR per delivered order')
p('Revenue equals 22% of (gross GMV less discount) plus the collected fee. Subtract the hourly rider rate, INR 7 packaging and the store allocation. The supplied cost formula does not deduct refunds again. Daytime store overhead is outside this definition.')
e=pd.read_csv('economics.csv')
for band in ['Night','Day']:
    h(band+'    /    '+('00:00 to 03:59' if band=='Night' else '04:00 to 23:59'))
    table(['Market','Orders','GMV','Disc.','Fee','Rev.','Rider','Pack','Store','CM'],[[r.city,f'{r.orders:,}']+[f'{v:.2f}' for v in list(r)[3:-1]] for r in e[e.band==band].itertuples(index=False)],[81,58,52,43,40,52,45,36,54,60])
h('Every opening counts')
p('Sixteen enabled stores across 56 nights produce 896 openings at INR 2,300 each, or INR 2,060,800. All 896 had deliveries. The calendar charges any empty opening separately and divides occupied opening costs among its actual deliveries. Day riders cost INR 42 at 04-05 and 22-23, and INR 34 at 06-21. Night riders cost INR 58.')
h('Where to intervene')
p('Gurugram lost INR 265,380 in total, slightly more than Hyderabad at INR 263,896. Together they explain 84% of the loss. Bengaluru averaged 45 orders per opening versus 23 in Hyderabad. A paid pilot has a clearer path to break-even in Bengaluru.')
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
h('Do night buyers also buy more during the day?')
p('Night buyers averaged 3.439 daytime orders after launch versus 3.437 for other users. Before launch they averaged 3.454 versus 3.399. These self-selected groups show little daytime advantage. The randomized fee effect on daytime orders was +0.033 per user, with a 95% interval from -0.026 to +0.091.')
h('Demand plan under unchanged pricing and coverage')
p('Weekly night orders were 3,946, 3,766, 3,791, 3,560, 3,538, 3,637, 3,567 and 3,538. A four-week moving average gives a stable staffing baseline. Use 3,570 each week starting 23 Nov, 30 Nov, 7 Dec and 14 Dec, or 14,280 total. Reforecast immediately after any fee change.')
p('On four rolling one-week checks the mean absolute error was 89 orders versus 55 for carrying the latest week forward. The latter gives 3,538 per week as a sensitivity case. Eight weeks cannot establish seasonality or validate a four-week horizon. Treat these as planning scenarios.')
end()
c.save()

