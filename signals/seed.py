"""Initialise from the historical panel, weeks, and TWT72U + TWT93U cross-check."""
from daily import *
def seed(path,weeks,loans):
 a=raw(path);w=pd.read_csv(weeks,dtype={'k':str,'when':str})
 mirrors=pd.read_csv(loans,dtype={'k':str,'date':str}).rename(columns={'sold':'cross'})
 a=a.merge(mirrors,on=['k','date'],how='left',validate='one_to_one')
 assert not ((a.sold-a.cross).abs()>.01).any()
 # Next-day references fill only historical displays. Never fit on these.
 a['display']=a.sold.fillna(a.cross)
 old=read('snapshot.json')
 scales={}
 for t,m in old['train'].items():
  u=a[a.valid&(a.end<'20260101')&((t=='long')|a.near)]
  assert len(u)==m['n']
  z=m['b']+np.clip((u[F].to_numpy()-m['mean'])/m['std'],-3,3)@m['w']
  scales[t]={**m,'q':np.quantile(z,np.arange(1001)/1000).round(10).tolist()}
 save('scales.json',scales)
 s=dict(date='20261218',columns=C,weeklyDate='20261218',weeks={},bars={})
 files={};profile=[];cov=[]
 for k,x in a.groupby('k',sort=False):
  x=x.reset_index(drop=True)
  s['bars'][k]=json.loads(x[C].tail(85).to_json(orient='values',double_precision=10))
  s['weeks'][k]=[[r.when,r.pct,r.when] for r in w[w.k==k].tail(9).itertuples()]
  f=old['rows'][k]['file']
  if f not in files:files[f]=read(f)
  q=files[f][k]
  assert len(x)==len(q)
  for b,z in zip(x.itertuples(),q):
   assert int(b.date)==z[0]
   z[8:]=[rnd(b.borrow),rnd(b.big),rnd(b.loan,3),rnd(b.display,3),rnd(b.pct)]
  for d,i,_,drop,_ in old['rows'][k]['hist']:
   if i>=60 and i+60<len(q):
    q1=x.iloc[i-60:i+61].copy()
    q1['day']=range(-60,61);q1['group']=drop;profile.append(q1[['day','group','borrow','big','loan','display','pct']])
  g=x[x.date>=start]
  cov.append(dict(k=k,days=len(g),**g[['loan','display','sold','borrow','pct','big']].count().to_dict()))
 for f,q in files.items():save(f,q)
 v=pd.DataFrame(cov);v.to_csv('coverage.csv',index=False);print(v.sum(numeric_only=True))
 pd.concat(profile).groupby(['group','day']).agg(['median','count']).to_csv('chips-profile.csv',float_format='%.4f')
 p=panel(s);log=[];track(s,p,log);publish(s,p,log)
 print(p['rows']['2395'],p['breadth'],log)
if __name__=='__main__':seed(*sys.argv[1:])
