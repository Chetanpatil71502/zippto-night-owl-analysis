"""Deterministic natural-language queries over published aggregates only."""
import re
import pandas as pd

CITIES = {'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru',
          'hyderabad':'Hyderabad','hyd':'Hyderabad','gurugram':'Gurugram',
          'gurgaon':'Gurugram','mumbai':'Mumbai','bombay':'Mumbai'}
STORE = {'BEN':'Bengaluru','GUR':'Gurugram','MUM':'Mumbai','HYD':'Hyderabad'}
LABELS = {'orders':'Orders','gmv':'Gross GMV (₹)','net_gmv':'Net GMV (₹)',
          'aov':'AOV (₹)','margin':'CM / order (₹)','cm':'Total CM (₹)',
          'repeat_pct':'Repeat (%)','ontime':'On time (%)','buyers':'Buyers',
          'refunded':'Refunds (₹)','refund_rate':'Refund rate (%)',
          'revenue':'Revenue / order (₹)','fee':'Fee / order (₹)'}
DIMS = {'city':'City','band':'Band','arm':'Group','wk':'Week','hr':'Hour IST','store_id':'Store'}
DEFAULT = dict.fromkeys(DIMS,'All')


def select(df, filters, groups=()):
    """Pick the exact grouping level. Never sum overlapping rollups."""
    q={**DEFAULT,**filters}
    store=q['store_id']!='All' or 'store_id' in groups
    clock=q['hr']!='All' or 'hr' in groups
    level=('hour' if store else 'clock') if clock else ('store' if store else 'total')
    d=df[df.scope.eq(level)]
    if store:
        d=d.assign(city=d.store_id.str.slice(1,4).map(STORE))
    for k,v in q.items():
        if store and k=='city' and v=='All':
            continue
        if k in groups and v=='All':
            d=d[d[k]!='All']
        else:
            d=d[d[k]==str(v)]
    return d


def query(text, df, previous=None):
    """Return a label, table and explicit context for follow-up questions."""
    s=re.sub(r'\s+',' ',text.strip().lower().replace('_',' ').replace('–','-'))
    # Descriptions of standard metrics in the brief can contain additional metric
    # names. Strip only recognized explanatory parentheses, preserving filters.
    s=s.replace('**','')
    s=re.sub(r'\((?:gmv(?: minus refunds)?|delivered within the promised minutes|refunded gmv as % of gmv|net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)\)', '', s)
    s=re.sub(r'\s+',' ',s)
    s=re.sub(r'\bon time\b','on-time',s)
    s=re.sub(r'\bhow much (?:did we |did zippto )?lose\b','total loss',s)
    s=s.replace('zippto','').replace('night-time','night').replace('day-time','day')
    def has(pattern):
        return re.search(r'\b(?:'+pattern+r')\b',s)
    def special(title,d):
        return title,d,None
    if not s or len(s)>350:
        raise ValueError('Ask one short question about orders, buyers, GMV, refunds or margin.')
    if has(r'week\s*\d+\s*(?:-|to|through|and)\s*(?:week\s*)?\d+|weeks\s+\d|today|yesterday|last month|median|percentile|cancel\w*|missing|late orders|hourly wage|profit margin|margin %|top \d+|bottom \d+'):
        raise ValueError('Use a single launch week (1–8), or ask for a breakdown by week. Only delivered orders and the listed metrics are supported.')
    follow = previous and has(r'what about|how about|instead|same|now|and in|and for|there|those|also|this time')
    filters=previous['filters'].copy() if follow else DEFAULT.copy()
    cities = {v for k,v in CITIES.items() if has(k)}
    if len(cities)>1:
        raise ValueError('Choose one city or ask “by city” for all four.')
    if cities:
        filters['city']=next(iter(cities))
        if follow: filters['store_id']='All'
    if has('all cities|every city|overall|network'):
        filters['city']=filters['store_id']='All'
    if has('all weeks'): filters['wk']='All'
    if has('all groups|both groups'): filters['arm']='All'
    if has('all hours|all bands|all times'): filters['band']=filters['hr']='All'
    if has(r'week\s+(?:zero|nine|ten)|[0-9]+[/.-][0-9]+|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?'):
        raise ValueError('Use launch week 1–8 for dates. Week 1 starts 28 September.')
    if re.search(r'\b(?:week|wk)\s*\d+\s*(?:and|to|through|-)\s*(?:week|wk)?\s*\d+',s):
        raise ValueError('Ask for one week or a breakdown by week.')
    if has('duplicate[s]?|utc|test orders|16 weeks|before launch|pre-launch|after cleaning|all time'):
        a=pd.read_csv('audit.csv').iloc[0]
        if cities or filters['city']!='All' or has(r'week\s*\d|by city|control|free delivery|daytime|night'):
            raise ValueError('The cleaning audit covers all cities and all 16 weeks. Ask for an unfiltered count.')
        key=next((k for pat,k in [('duplicates?','duplicates'),('utc','utc_rows'),('test orders','test_events'),('before launch|pre-launch','pre')] if has(pat)),'delivered')
        if key=='delivered' and has('gmv|margin|aov|repeat|refund'): raise ValueError('Only delivered order counts are available here for all 16 weeks.')
        val=a.delivered-a.post_launch if key=='pre' else a[key]
        return special('Cleaning audit · all cities',pd.DataFrame({key.replace('_',' ').title():[int(val)]}))
    if has(r'forecast|predict\w*|next four weeks'):
        if has('day|daytime|gmv|margin|by store|week [0-9]'): raise ValueError('Forecasts cover night order counts over the next four weeks by city.')
        d=pd.read_csv('forecast.csv')
        d=d[d.city!='All'] if has('by city') else d[d.city==filters['city']]
        return special('Night forecast · 90% baseline range · paid assumes ₹25 for everyone',d.drop(columns='horizon'))
    night=bool(has('nights?|overnight|midnight|nighttime|late-night'))
    day=bool(has('day|daytime|day-time'))
    free=bool(has('free(?:[ -]delivery)?|treatment|waiver'))
    control=bool(has('control|paid'))
    if has(r'orders? per (?:assigned )?user|lift|conversion|experiment results|effect of'):
        if filters['city']!='All' or has(r'by city|by week|week\s*\d|by store|daytime|day'):
            raise ValueError('Ask for overall experiment lift or open the Fee experiment view for city results.')
        t=pd.read_csv('experiment.csv')
        if has('conversion'): key='Conversion %'
        elif has('margin|cm|contribution'): key='Night variable CM / user'
        elif has('aov|average order value'):key='Night AOV'
        else:key='Orders / user'
        row=t[t.Metric==key].copy()
        if key=='Orders / user':row['Lift %']=100*(row.Free/row.Control-1)
        return special('Full night experiment · all assigned users · 95% bounds on free minus control',row.drop(columns='p').round(6))
    if night or day: filters['band']='All' if night and day else ('Night' if night else 'Day')
    if control or free: filters['arm']='All' if control and free else ('control' if control else 'free_delivery')
    weeks=re.findall(r'\b(?:week|wk|w)\s*#?(\d+)\b',s)
    for i,num in enumerate('one two three four five six seven eight'.split(),1):
        if has('week '+num): weeks.append(str(i))
    if weeks:
        if len(weeks)!=1 or not 1<=int(weeks[0])<=8:raise ValueError('Choose one launch week from 1 to 8.')
        filters['wk']=str(int(weeks[0]))
    if has('last week|final week'):filters['wk']='8'
    if has('first week'):filters['wk']='1'
    store=re.search(r'\bs[a-z]{3}\d{2}\b',s)
    if store:
        filters['store_id']=store[0].upper()
    hour=re.search(r'\b(?:hour\s*|at\s+)(\d{1,2})(?::00)?\s*(am|pm)?\b',s)
    if hour:
        h=int(hour[1])
        if h>23 or (hour[2] and not 1<=h<=12): raise ValueError('Use a valid placement hour.')
        if hour[2]: h=h%12+12*(hour[2]=='pm')
        filters['hr']=str(h)
    if re.search(r'\b(?:week|wk)\s*\d+\s*[-/]\s*\d+',s) or re.search(r'\b\d{1,2}:(?!00)\d{2}',s):
        raise ValueError('Use a single week or a full hour.')
    if has('morning|afternoon|evening|weekend|weekday|tonight|tomorrow|monday|tuesday|wednesday|thursday|friday|saturday|sunday|last year|monthly|daily|per day|ytd|minutes|discount|cancelled|rider|promo|per customer') or re.search(r'\b\d+:\d[1-9]|\b\d+\s*(am|pm)\b',s) and not hour:
        raise ValueError('I cannot resolve this breakdown. Use day or night, launch week 1–8, or “at 2 am”.')
    if has(r'week\s+[a-z]+') and not weeks and not has('by week|per week|each week|week by week|last week|first week|final week|week of'):
        raise ValueError('Please specify a week from 1 to 8.')
    groups=[]
    for pattern,k in [(r'cit(?:y|ies)','city'),('week','wk'),('store','store_id'),('hour','hr'),
                      ('band|hour band|time of day','band'),('assignment|arm|group|experiment group','arm')]:
        if has(r'(?:by|per|each|every|across|for all|for each|compare|rank|and)\s+(?:the )?(?:'+pattern+r')|(?:'+pattern+r')[- ]wise'):
            groups.append(k)
    if night and day:groups.append('band')
    if control and free:groups.append('arm')
    if has('which city|rank cities|all cities ranked|best city|worst city|top city|cities by|city has'):groups.append('city')
    if has('which store|stores by|rank stores'):groups.append('store_id')
    if has('which week|weekly|week has'):groups.append('wk')
    if has('hourly'):groups.append('hr')
    groups=list(dict.fromkeys(groups))
    if follow and not groups:groups=[g for g in previous['groups'] if filters[g]=='All']
    # Refuse unknown qualifiers instead of returning a plausible national number.
    vocab="""a about after all amount and any are arm as assigned assignment at average band bands basket best both breakdown break down buyer buyers by can charge charges cities city cm collected compare comparing contribution cost costs count control customer customers data day days daytime delivery deliveries delivered did do does each earned experiment fee fees for four free from give gmv gross group groups had has have highest hit hour hourly hours how i in india is ist its last late launch least lost loss losses lowest made many margin me money most much negative net network night nights nighttime number of on only order orders or overall overnight paid per percent percentage period placed please positive post postlaunch profit profits promised purchasing rate rank ranked received refund refunded refunds repeat revenue sale sales same service share show since split store stores successful sum tell the their this time to total treatment user users value versus vs waiver was we week weekly weeks were what which who with within worst would you aov midnight first final one two three five six seven eight at am pm hr wk w instead now there those also for across every wise return returning unique delivered total how count currently during times get list sort descending ascending using then other compare between respectively two more than order out so far break even making losing by me buyers bought group grouped people times comparing versus given minus made count per selling higher lower most generating receive generated received shown the payment spend charged"""
    allowed=set(vocab.split())|set(CITIES)
    unknown=[word for word in re.findall(r'[a-z]+',s) if word not in allowed and not re.fullmatch('s(ben|hyd|mum|gur)',word)]
    if unknown:
        raise ValueError('Unrecognized wording: '+', '.join(sorted(set(unknown)))+'. Try “night orders in Mumbai in week 3” or “net GMV by city”.')
    metric=None
    if has(r'share|percent(?:age)? of orders') and night: metric='share'
    elif has(r'average order value|aov|average basket'):metric='aov'
    elif has('refund rate|refund percentage|refund percent') or ('%' in s and has('refunds?|refunded')):metric='refund_rate'
    elif has('net gmv|net sales|gmv after refunds'):metric='net_gmv'
    elif has('refunds?|refunded'):metric='refunded'
    elif has('repeat|returning'):metric='repeat_pct'
    elif has('on[ -]?time|within promise'):metric='ontime'
    elif has('cm|margin|profit|loss|contribution|losses|profits|lost|losing'):
        metric='cm' if has('total|sum|overall|lost|losing') and not has('per (?:night |day )?order') else 'margin'
    elif has('revenue'):metric='revenue'
    elif has('gmv|sales'):metric='gmv'
    elif has('buyers?|customers?|users?|people'):metric='buyers'
    elif has('orders?|deliveries'):metric='orders'
    elif has('fees?|charge'):metric='fee'
    elif follow:metric=previous['metric']
    if not metric:raise ValueError('Choose a metric such as orders, net GMV, refund rate, AOV, repeat, on time or CM per order.')
    if has('total revenue|total fees|total delivery fees|net profit|average orders|average gmv|average number|margin rate|per buyer|per user|profit rate|share of gmv') or ('%' in s and metric not in ['repeat_pct','share','ontime','refund_rate']):
        raise ValueError('This metric is unsupported. Ask for a single order count, AOV, net GMV or CM per order.')
    if re.search(r'\b(?:and|vs|versus|,)\s+(?:the\s+)?(?:total |net |gross )?(?:gmv|aov|orders|margin|cm|on.time|repeat|refunds?|revenue|contribution|average order value)\b',s):
        raise ValueError('Ask for one metric at a time.')
    if metric=='share':
        if 'band' in groups or 'hr' in groups or filters['hr']!='All':raise ValueError('Ask for night share by city, group or week.')
        filters['band']='All'
    d=select(df,filters,groups).copy()
    if d.empty:raise ValueError('No matching published cells. Check the filters and store ID. Groups below five buyers are hidden.')
    if metric=='share':
        nights=select(df,{**filters,'band':'Night'},groups)
        if groups:d=d.merge(nights[groups+['orders']].rename(columns={'orders':'night_n'}),on=groups)
        else:d['night_n']=nights.orders.iloc[0]
        d['share']=100*d.night_n/d.orders
    if has('rank|ranked|highest|best|lowest|most|worst|least|negative|ascending|descending|top|which'):
        d=d.sort_values(metric,ascending=bool(has('lowest|worst|least|negative|ascending')))
    elif groups:
        d=d.sort_values(groups,key=lambda v:v.astype(int) if v.name in ('hr','wk') else v)
    if len(d)>150:
        raise ValueError('This produces too many rows. Narrow the city, band, week or store.')
    scope=' · '.join(DIMS[k]+' '+str(v) for k,v in filters.items() if v!='All') or 'All deliveries'
    detail='Since launch · '+scope
    if 'hr' in groups or 'store_id' in groups or filters['store_id']!='All':detail+=' · groups below five buyers hidden'
    label='Night share (%)' if metric=='share' else LABELS[metric]
    return detail,d[groups+[metric]].rename(columns={**DIMS,metric:label}).round(2).reset_index(drop=True),dict(filters=filters,groups=groups,metric=metric)
