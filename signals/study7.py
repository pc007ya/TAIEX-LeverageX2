"""Run inside signals/: python study7.py enhanced_with_cash.csv observed.json
Input daily columns of enhanced.csv plus cash in TWD and shares in individual shares.
No minute bars are synthesized from daily data."""
from model import *
from v7 import cap,chip,gate,trades,decode,scan
import csv
def clean(x):
 return None if pd.isna(x) else round(float(x),5)
def load7(path):
 a=dataset(path)
 g=a.groupby('k',sort=False)
 a['vw']=a.cash/a.shares
 a['vw60']=g.cash.transform(lambda x:x.rolling(60).sum())/g.shares.transform(lambda x:x.rolling(60).sum())
 a.loc[g.factor.transform(lambda x:(x!=1).rolling(60).sum())!=0,'vw60']=np.nan
 a['bias60']=100*(a.c/a.vw60-1)
 a['lim']=g.c.shift().map(lambda r:cap(r) if pd.notna(r) else np.nan)
 a['touch']=(a.age>=5)&(a.factor==1)&(a.h==a.lim)&(a.date>=start)
 a['miss']=a.touch&(a.c<a.lim)
 a['weak7']=a.miss&(a.c<a.vw)
 a['high7']=a.weak7&(a.bias60>=15)
 a['ft5']=g.f.transform(lambda s:s.rolling(5).sum())+g.t.transform(lambda s:s.rolling(5).sum())
 a['mg5']=g.m.diff(5);a['sb5']=g.sold.diff(5)
 a['points']=[chip(*r) for r in zip(a.ft5,a.mg5,a.sb5,a.big)]
 a['probe']=a.high7&(a.points>=2)
 a['base']=a.valid&(a.breadth<50)&(a.r5>15)&(a.borrow>0)&a.big.notna()
 a['mature']=(a.date>='20240101')&a.exit.notna()&(a.exit<a.date.str[:4]+'1231')
 return a
def path(a,i):
 return [(r.date,r.xo,r.xh,r.xl,r.xc) for r in a.iloc[i+1:i+4].itertuples() if r.k==a.k.iat[i]]
def legs7(a,i,mode):
 route=path(a,i);legs=trades(route,mode)
 if len(legs)!=2:return None
 rec=dict(entry=route[0][0],price=a.o.iat[i+1],exit=max(l['exit'] for l in legs))
 for j,l in enumerate(legs,1):
  rec.update({k+str(j):l[k] for k in ['why','exit','ratio','net']})
 for k in ['gross','cost','net','stress']:rec[k]=sum(l[k] for l in legs)/2
 rec['flat']=any(v[2]==v[3] for v in route if v[0]<=rec['exit'])
 return rec
def trial(a,mask,mode,name):
 held={};out=[]
 for i in a.index[a.mature&mask]:
  k=a.k.iat[i];d=a.date.iat[i]
  if held.get(k,'')>d:continue
  trade=legs7(a,i,mode);held[k]=trade['exit']
  out.append(dict(model=name,mode=mode,k=k,date=d,**trade))
 return out
def stats(z):
 if not len(z):return dict(n=0)
 net=z.net
 months=z.groupby(z.entry.str[:6]).net.agg(['size','sum']).values
 m=months[np.random.default_rng(76).integers(0,len(months),(5000,len(months)))].sum(1)
 lo,hi=np.percentile(m[:,1]/m[:,0],[2.5,97.5])
 byday=z.groupby('entry').net
 return dict(n=len(z),days=z.entry.nunique(),win=clean(100*(net>0).mean()),mean=clean(net.mean()),gross=clean(z.gross.mean()),cost=clean(z.cost.mean()),worst=clean(net.min()),stress=clean(z.stress.mean()),flat=int(z.flat.sum()),exflat=clean(z[~z.flat].net.mean()),day=clean(byday.mean().mean()),drop=clean(z[z.entry!=byday.sum().idxmax()].net.mean()),ci=[clean(lo),clean(hi)])
def build(a,obs):
 tests=[];results={}
 for name,key,mode in [('V6','base','single'),('V6_TP','base','take'),('V6_SPLIT','base','split'),('OPEN','miss','split'),('DAY','weak7','split'),('COST','high7','split'),('CHIP_FIXED','probe','single'),('CHIP_TP','probe','take'),('CHIP_SPLIT','probe','split'),('V7','strict','split')]:
  if key=='strict':
   mask=a.probe&pd.Series([bool(obs.get(k,{}).get(d,{}).get('ok')) for k,d in zip(a.k,a.date)])
  else:mask=a[key]
  q=trial(a,mask,mode,name);tests+=q
  results[name]={yr:stats(pd.DataFrame([t for t in q if t['date'].startswith(yr)])) for yr in ['','2024','2025','2026']}
  print(name,results[name][''],[results[name][y].get('mean') for y in ['2024','2025','2026']])
 z=pd.DataFrame(tests)
 old=pd.read_csv('chips-trades.csv',dtype={'k':str,'date':str,'entry':str,'exit':str}).query("group=='borrow'")
 match=z[z.model=='V6'].merge(old,on=['k','date','entry','exit'])
 assert len(match)==len(old)==len(z[z.model=='V6']) and (match.net_x-match.net_y).abs().max()<.00001
 z.to_csv('v7-trades.csv',index=False,float_format='%.6f')
 events=[];minutes=[];need=[]
 for r in a[a.touch].itertuples():
  st=obs.get(r.k,{}).get(r.date)
  rec=dict(k=r.k,date=r.date,limit=r.lim,close=r.c,dayVW=clean(r.vw),cost60=clean(r.vw60),dev60=clean(r.bias60),foreignTrust5=clean(r.ft5),margin5=clean(r.mg5),sold5=clean(r.sb5),big4=clean(r.big),chip=clean(r.points),openEnd=r.miss,below=r.weak7,costOK=r.high7,proxy=r.probe,mature=r.mature,minuteOK=st is not None,failed=st.get('ok') if st else None)
  events.append(rec)
  if st:minutes.append(dict(**rec,**st))
  if r.probe and not st:
   need.append(dict(**rec,open=r.o,low=r.l,**(legs7(a,r.Index,'split') if r.mature else {})))
 pd.DataFrame(events).sort_values(['date','k']).to_csv('v7-events.csv',index=False)
 pd.DataFrame(need).sort_values(['date','k']).to_csv('v7-missing.csv',index=False)
 coverage=[];daily=a[a.date>=start]
 for k,q in daily.groupby('k'):
  m=obs.get(k,{})
  coverage.append(dict(k=k,days=len(q),verified=len(m),touch=int(q.touch.sum()),touchVerified=int((q.touch&q.date.isin(m)).sum()),candidate=int(q.probe.sum()),candidateVerified=int((q.probe&q.date.isin(m)).sum())))
 pd.DataFrame(coverage).to_csv('v7-coverage.csv',index=False)
 out=dict(results=results,events=sorted(minutes,key=lambda r:(r['date'],r['k']),reverse=True),total=len(daily),verified=sum(r['verified'] for r in coverage),fullBars=sum(r['verified'] for r in coverage)*270,tradedBars=sum(v['n'] for q in obs.values() for v in q.values()),touch=len(events),proxy=int(a.probe.sum()),missing=len(need),missingMature=sum(r['mature'] for r in need))
 Path('v7-study.json').write_text(json.dumps(out,allow_nan=False,ensure_ascii=False,separators=(',',':')))
 print({k:v for k,v in out.items() if k not in ('events','results')})
if __name__=='__main__':build(load7(sys.argv[1]),json.loads(Path(sys.argv[2]).read_text()))
