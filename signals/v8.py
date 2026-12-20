"""Causal five-cost and multi-timeframe research. No forward labels in this module."""
from math import isfinite
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request,urlopen
import numpy as np
import pandas as pd
import v7

COSTS=['vw1','vw5','vw20','vw60x','anchorVW']
def features8(x):
    """All windows end at the signal close. Input ordered by date for one ticker."""
    x=x.reset_index(drop=True)
    d=x.date
    fac=x.factor.cumprod()
    close=x.c*fac
    cash=x.cash*fac
    shares=x.shares
    # Adjust earlier prices for distributions. Do not mix units across large capital changes.
    change=(x.factor>1.25)|((x.k=='3481') & (d=='20240826'))
    out=pd.DataFrame(index=x.index)
    for n,f in zip([1,5,20,60],COSTS):
        cost=cash.rolling(n).sum()/shares.rolling(n).sum()/fac
        out[f]=cost.where(change.rolling(n).sum()==0) if n>1 else cost
    # Daily slope of each rolling line on a common ex-distribution basis.
    for f in COSTS[1:4]:
        prev=out[f].shift()
        move=100*(out[f]*x.factor/prev-1)
        out[f+'Move']=move.where((prev>0)&(out[f]>0)&np.isfinite(move))
    breakout=((close>(x.h*fac).shift().rolling(20).max()) &
              (shares>=1.5*shares.shift().rolling(20).mean()))
    # Prefer the latest volume breakout in 60 sessions, else highest-volume up day.
    last=None
    anchors=[];kind=[];q=deque()
    for i,(b,u,v) in enumerate(zip(breakout,x.c>x.o,shares)):
        if b:last=i
        while q and q[0][0]<=i-60:q.popleft()
        if u and np.isfinite(v):
            while q and v>=q[-1][1]:q.pop()
            q.append((i,v))
        active=last is not None and last>i-60
        anchors.append(last if active else (q[0][0] if q else i))
        kind.append('break' if active else ('volume' if q else 'none'))
    def sums(z):
        p=np.r_[0,z.fillna(0).cumsum().to_numpy()]
        return p[1:]-p[anchors]
    good=(out.vw60x.notna() & (np.array(kind)!='none'))
    with np.errstate(invalid='ignore',divide='ignore'):
        out['anchorVW']=(sums(cash)/sums(shares)/fac).where(good)
    out['anchorDay']=pd.Series(d.to_numpy()[anchors]).where(good)
    out['anchorType']=pd.Series(kind).where(good)
    # Last fully completed week, measured at the last session of the previous week.
    wk=pd.to_datetime(d).dt.to_period('W-FRI')
    pos=(close-(x.l*fac).rolling(50).min())/((x.h*fac).rolling(50).max()-(x.l*fac).rolling(50).min())
    out['lastWeek']=pos.shift().where(wk.ne(wk.shift())).ffill(limit=5)
    out['peRank']=x.pe.rolling(60,min_periods=40).rank(pct=True)*100
    out['ft8']=(x.f+x.t).rolling(5).sum()
    out['mg8']=x.m.diff(5);out['sold8']=x.sold.diff(5)
    valid=out[['ft8','mg8','sold8']].notna().all(axis=1)&x.big.notna()
    out['chip8']=(8*(out.ft8<0)+7*(out.mg8>0)+8*(out.sold8>0)+7*(x.big<0)).where(valid)
    out['week8']=10*(out.lastWeek>=.8)+5*(out.peRank>=80)+5*(x.big<0)
    out['dev8']=100*(x.c/out.vw60x-1)
    heat=(x.rsi.rolling(5).max()>=75)|(x.vr>=1.5)|(x.upper>=35)
    out['day8']=5*((x.c<out.vw1).astype(int)+(x.c<out.vw5).astype(int)+
        (x.c>=1.05*out.vw20).astype(int)+(out.dev8>=15).astype(int)+
        (x.c<out.anchorVW).astype(int)+heat.astype(int))
    ready=valid&out[COSTS+['lastWeek']].notna().all(axis=1)
    out['score8']=(out.chip8+out.week8+out.day8).where(ready)
    out['daily8']=((out.score8>=50)&(out.chip8>=14)&(out.dev8>=10)&
        (x.c>out.vw20)&(x.c<out.vw1)&((x.c<out.vw5)|(x.c<out.anchorVW)|(x.upper>=35)))
    return out

def intraday(bars,n,ohlc):
    if [r[0] for r in bars]!=list(range(0,270,n)):raise ValueError('partial')
    if any(r[5]<0 or not all(map(isfinite,r)) for r in bars):raise ValueError('invalid volume')
    seq=[r for r in bars if r[5]>0]
    if not seq or any(not (0<l<=min(o,c)<=max(o,c)<=h) for _,o,h,l,c,v in seq):raise ValueError('bar')
    if [seq[0][1],max(r[2] for r in seq),min(r[3] for r in seq),seq[-1][4]]!=list(ohlc):raise ValueError('ohlc')
    vol=amt=0.;weak=[];cross=test=None;prev=None
    for i,o,h,l,c,v in seq:
        vol+=v;amt+=(h+l+c)*v/3
        avg=amt/vol
        if c>=avg:cross=test=None
        elif weak and not weak[-1]:cross=i
        elif cross is not None and c>prev and h>=.998*avg:test=i
        weak.append(c<avg);prev=c
    if n==15:
        return bool(cross is not None and len(weak)>=2 and all(weak[-2:]))
    return bool(test is not None and seq[-1][0]>test and c<seq[-2][4] and all(weak[-2:]))

def compact(row):
    return {f:(None if pd.isna(v) else bool(v) if isinstance(v,(bool,np.bool_)) else v if isinstance(v,str) else round(float(v),5))
            for f,v in row.items()}

def fetch8(job):
    k,n=job
    url=f'https://fubon-ebrokerdj.fbs.com.tw/z/BCD/czkc1.djbcd?a={k}&b={n}&c=1000'
    try:
        with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0 TW76 research'}),timeout=15) as r:
            return k,n,v7.decode(r.read().decode('ascii'))
    except Exception:return k,n,{}

def panel8(s,p,columns,feature_fn):
    day=p['cut'];cache=s.setdefault('tf8',{});todo=[]
    for k,row in p['rows'].items():
        if row.get('halt'):continue
        b=s['bars'][k]
        x=feature_fn(pd.DataFrame(b,columns=columns).assign(k=k))
        cash=[s['money'][k].get(r[0],[None,None]) for r in b]
        x['cash']=[a[0] for a in cash];x['shares']=[a[1] for a in cash]
        x['pe']=[s['pe8'][k].get(r[0]) for r in b]
        row.update(compact(features8(x).iloc[-1].to_dict()))
        row['pe8']=s['pe8'][k].get(day)
        if row['daily8']:
            for n in [15,5]:
                if str(n) not in cache.setdefault(day,{}).get(k,{}):todo.append((k,n))
    with ThreadPoolExecutor(3) as pool:
        for k,n,book in pool.map(fetch8,todo):
            try:
                ok=intraday(book.get(day,[]),n,s['bars'][k][-1][1:5])
                cache[day].setdefault(k,{})[str(n)]=ok
            except ValueError:print('::warning::V8 missing',k,n,day)
    for k,row in p['rows'].items():
        if row.get('halt'):continue
        a=cache.get(day,{}).get(k,{})
        row['ok15']=a.get('15');row['ok5']=a.get('5')
        row['v8']=bool(row['daily8'] and row['ok15'] and row['ok5'])
    # Use the same three-day simulator for both observation logs.
    for flag in ('daily8','v8'):
        book={'bars':s['bars'],'v7log':s.setdefault(flag+'log',[])}
        picks={'cut':day,'rows':{k:{'v7':row.get(flag) and day>'20261218'} for k,row in p['rows'].items()}}
        v7.forward7(book,picks)
        p[flag+'log']=book['v7log']
