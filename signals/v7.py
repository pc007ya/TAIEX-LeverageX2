"""Close-only V7 research. Time order is determined strictly by completed bars."""
from datetime import datetime,timedelta
from math import isfinite,floor
from collections import defaultdict
from urllib.request import urlopen,Request
from concurrent.futures import ThreadPoolExecutor
import time
def cap(ref):
    a=ref*1.1
    tick=next(t for upper,t in [(10,.01),(50,.05),(100,.1),(500,.5),(1000,1),(float('inf'),5)] if a<upper)
    return round(floor(a/tick+1e-7)*tick,2)
def stamp(i):
    return '13:30' if i==269 else f'{9+i//60:02}:{i%60:02}'
def decode(body):
    fields=[v.split(',') for v in body.strip().split()]
    if len(fields)!=6 or len(set(map(len,fields)))!=1:raise ValueError('shape')
    out=defaultdict(list)
    for s,*vals in zip(*fields):
        if len(s)!=12 or not s.isdigit():raise ValueError('date')
        t=(int(s[8:10])-9)*60+int(s[10:12])
        out[s[:8]].append((t,*map(float,vals)))
    return out
def scan(bars,ohlc,limit):
    if [r[0] for r in bars]!=list(range(270)):raise ValueError('partial')
    q=[r for r in bars if r[5]>0]
    if not q or not all(all(isfinite(n) for n in r) and r[5]>=0 for r in bars):raise ValueError('invalid')
    if any(not (0<l<=min(o,c)<=max(o,c)<=h) for _,o,h,l,c,v in q):raise ValueError('range')
    if [q[0][1],max(r[2] for r in q),min(r[3] for r in q),q[-1][4]]!=list(ohlc):raise ValueError('OHLC')
    st=dict(hit=None,hold=None,opened=None,cross=None,retest=None,fail=None,ever=None,reclaim=None)
    cum=vol=0.;prior_above=False;last=0;bottom=None;pending=False;valid=False
    series=[];hits=0;reopens=0
    for i,o,h,l,c,v in q:
        vol+=v;cum+=(h+l+c)*v/3
        avg=cum/vol
        if len(bars[i])>6 and bars[i][6] is not None:avg=bars[i][6]
        if not isfinite(avg) or avg<=0:raise ValueError('vwap')
        if limit and h==limit and not st['hit']:st['hit']=stamp(i)
        if limit and l==limit and i<265:
            hits+=1
            if not st['hold']:st['hold']=stamp(i)
            if st['opened']:
                if valid:st.setdefault('invalid',stamp(i))
                st.update(opened=None,cross=None,retest=None,fail=None)
            pending=False;valid=False;bottom=None
        if st['hold'] and c<limit and not st['opened']:
            st['opened']=stamp(i);st.setdefault('firstOpen',stamp(i));reopens+=1
        if st['opened']:
            if c>=avg:
                if valid or pending:st['reclaim']=stamp(i)
                if valid:st.setdefault('invalid',stamp(i))
                valid=False;pending=False;bottom=None
                st.update(cross=None,retest=None,fail=None)
            elif prior_above:
                st['cross']=stamp(i);st.setdefault('firstCross',stamp(i));bottom=c
            elif st['cross'] and not valid:
                if pending and c<last:
                    valid=True;st['fail']=stamp(i)
                    if not st['ever']:st.update(ever=stamp(i),everCross=st['cross'],everTest=st['retest'])
                elif c>bottom and c>last and h>=avg*.998:
                    pending=True;st['retest']=stamp(i)
                elif pending:
                    pending=False;st['retest']=None
                bottom=min(bottom,c)
        prior_above=c>=avg;last=c
        if limit and ohlc[1]==limit:
            series.append([i,round(100*(c/limit-1),3),round(100*(avg/limit-1),3)])
    st.update(n=len(q),capBars=hits,opens=reopens,final=round(avg,4),ok=bool(valid and st['fail'] and last<limit))
    if series:
        # Compress for display only. Signal detection uses every traded minute.
        stops={x for x in st.values() if isinstance(x,str)}
        st['plot']=[r for j,r in enumerate(series) if j%4==0 or stamp(r[0]) in stops or j==len(series)-1]
    return st
def chip(five,mg,dloan,big):
    vals=[five,mg,dloan,big]
    if any(v is None or not isfinite(v) for v in vals):return None
    return int(five<0)+int(mg>0)+int(dloan>0)+int(big<0)
def gate(c,lim,day,bias,points):
    return (lim is not None and day is not None and bias is not None and points is not None
            and c<lim and c<day and bias>=15 and points>=2)
def trades(path,mode):
    """Two independent 50% exits, executed from entry. Use adjusted OHLC."""
    start=path[0][0];base=path[0][1]
    left=[True,True];legs=[]
    for n,(d,o,h,l,c) in enumerate(path[:3],1):
        o,h,l,c=(a/base for a in [o,h,l,c])
        for j in range(2):
            if not left[j]:continue
            take=[.96,.92][j] if mode!='single' else .96
            stop=[1.035,1.07][j] if mode=='split' else 1.07
            if o>=stop or o<=take:reason,r=('GAP_SL' if o>=stop else 'GAP_TP'),o
            elif h>=stop:reason,r='SL',stop
            elif l<=take:reason,r='TP',take
            elif n==3:reason,r='TIME',c
            else:continue
            days=(datetime.strptime(d,'%Y%m%d')-datetime.strptime(start,'%Y%m%d')).days+1
            gross=100*(1-r);fee=.5425+.2425*r+3*days/365
            legs.append(dict(leg=j+1,exit=d,why=reason,ratio=r,gross=gross,cost=fee,net=gross-fee,days=days,
                stress=gross-fee-.1*(1+r)-7*days/365))
            left[j]=False
        if not any(left):break
    return sorted(legs,key=lambda x:x['leg'])
def livebar(k):
    url='https://fubon-ebrokerdj.fbs.com.tw/z/BCD/czkc1.djbcd?a='+k+'&b=1&c=1000'
    try:
        with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0 TW76 research'}),timeout=14) as r:
            return k,decode(r.read().decode('ascii'))
    except Exception:return k,{}
def update_minute(s,day):
    # Aggregate observations only, keep the historical backtest frozen.
    todo=[k for k,x in s['bars'].items() if x[-1][0]==day and day not in s['minutes'][k]
          and x[-1][11]==1 and x[-1][2]==cap(x[-2][4])]
    for k,b in s['bars'].items():
        s['minutes'][k]={dt:obs for dt,obs in s['minutes'][k].items() if dt>=b[-20][0]}
    def apply(pair):
        k,book=pair
        b=s['bars'][k]
        for i in range(len(b)-3,len(b)):
            d=b[i][0]
            if d in book and d not in s['minutes'][k]:
                try:
                    lim=cap(b[i-1][4]) if b[i][11]==1 else None
                    st=scan(book[d],b[i][1:5],lim)
                    s['minutes'][k][d]=st if st['hit'] else {'n':st['n'],'final':st['final']}
                except ValueError:continue
        for dt in list(s['minutes'][k]):
            if dt<b[-20][0]:s['minutes'][k].pop(dt)
    with ThreadPoolExecutor(4) as pool:
        for pair in pool.map(livebar,todo):apply(pair)
    missed=sum(day not in s['minutes'][k] for k in todo)
    if missed:print('::warning::V7 minute files unavailable for',missed,'stocks',day)
def liveinfo(b,money,minute):
    d,o,h,l,c=b[-1][:5]
    def val(i):
        x=b[i][0];return money.get(x)
    recent=[val(i) for i in range(-60,0)]
    day=recent[-1][0]/recent[-1][1] if recent[-1] else None
    cost=sum(a for a,v in recent)/sum(v for a,v in recent) if all(recent) and all(x[11]==1 for x in b[-60:]) else None
    bias=(c/cost-1)*100 if cost else None
    lim=cap(b[-2][4]) if b[-1][11]==1 else None
    def delta(j):
        return b[-1][j]-b[-6][j] if None not in [b[-1][j],b[-6][j]] else None
    ft=[x[j] for x in b[-5:] for j in [8,9]]
    points=chip(sum(ft) if None not in ft else None,delta(6),delta(12),b[-1][15])
    hit=h==lim
    ok=hit and gate(c,lim,day,bias,points)
    r=minute.get(d)
    def rd(v):return round(v,3) if v is not None else None
    return dict(dayVW=rd(day),cost60=rd(cost),dev60=rd(bias),chips7=points,big7=rd(b[-1][15]),hit7=hit,cap7=lim,
                minute7=r,proxy7=ok,v7=bool(r and r.get('ok') and ok))
def forward7(s,p):
    """Paper signals start after research cutoff. Only same-day picks enter this list."""
    log=s.setdefault('v7log',[])
    active=set()
    for z in log:
        if z['status'] not in ('WAIT','OPEN'):continue
        k=z['k'];b=[r for r in s['bars'][k] if r[0]>z['signal']]
        if not b:active.add(k);continue
        if b[0][2]==b[0][3]:z['status']='NO_FILL';continue
        rows=[];ratio=1
        for j,r in enumerate(b[:3]):
            if j:ratio*=r[11]
            rows.append((r[0],*[v*ratio for v in r[1:5]]))
        via=trades(rows,'split')
        z.update(entry=b[0][0],price=b[0][1],status='OPEN',legs=via)
        if any(r[2]==r[3] and (len(via)<2 or r[0]<=max(t['exit'] for t in via)) for r in rows):
            z.update(status='REVIEW',legs=[])
        elif len(via)==2:
            z.update(status='DONE',net=round(sum(l['net'] for l in via)/2,5))
        else:active.add(k)
    for k,r in p['rows'].items():
        if r.get('v7') and k not in active and not any(x['signal']==p['cut'] and x['k']==k for x in log):
            log.append(dict(signal=p['cut'],k=k,status='WAIT'))
    p['v7log']=log
    # Retain an audit trail of event times even after the rolling plots expire.
    if p['cut']>'20261218':
        book=s.setdefault('v7history',{})
        events={}
        for k,x in p['rows'].items():
            if not x.get('hit7'):continue
            events[k]={f:x.get(f) for f in ('c','dayVW','dev60','chips7','proxy7','v7')}
            events[k]['minute']={f:v for f,v in (x.get('minute7') or {}).items() if f!='plot'}
        book[p['cut']]={'checked':[k for k,x in p['rows'].items() if x.get('minute7')],'events':events}
        p['v7coverage']=[len(book),sum(len(u['checked']) for u in book.values()),
                         sum(len(u['events']) for u in book.values())]
