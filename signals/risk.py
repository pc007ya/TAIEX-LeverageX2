"""Short-side research. Fit with matured outcomes. Keep validation and test separate."""
from model import *
import itertools
from sklearn.linear_model import Ridge
B=F+['borrow','big','w1','r1','high5','ext','turn']
NB=Z+['借賣五日增減量比%','千張四週pp','千張一週pp','日報酬%','近五日新高天數','RSI超過70幅度','弱收×量比']
def extra(x):
 x=x.copy()
 x['r1']=x.xc.pct_change()*100
 x['high5']=x.new.rolling(5).sum()
 x['ext']=(x.rsi-70).clip(lower=0)
 x['turn']=(100-x.pos)/100*x.vr
 return x
def raw(path):
 a=dataset(path)
 a=pd.concat([extra(q) for _,q in a.groupby('k',sort=False)])
 a['ok']=a.valid & a.near & a[B].notna().all(axis=1)
 return a
def fit2(a,yr):
 cut=str(yr)+'0101'
 m=a.ok&(a.end<cut)
 u=a[m]
 mu=u[B].mean();sd=u[B].std()
 X=((a[B]-mu)/sd).clip(-3,3).fillna(0)
 y=u.short.clip(-12,12)
 clf=Ridge(alpha=len(u)*.10).fit(X[m],y)
 r=clf.predict(X);z=np.sort(r[m])
 score=np.searchsorted(z,r,side='right')*100/len(z)
 return pd.Series(score,index=a.index).where(a.ok),dict(b=float(clf.intercept_),w=clf.coef_.tolist(),mean=mu.tolist(),std=sd.tolist(),q=np.quantile(z,np.arange(1001)/1000).tolist(),n=int(m.sum()),end=u.date.max())
def sample(a,year):
 sc,params=fit2(a,year)
 x=a[a.ok & a.date.str.startswith(str(year)) & (a.exit<=str(year)+'1231') & a.exit.notna()].copy()
 x['score']=sc[x.index]
 return x,params
def fills(a,x,tp,sl,h):
 # A single-priced covering day is flagged, not silently removed.
 ix=x.index.to_numpy()
 p=a.xo.to_numpy()[ix+1]
 left=np.ones(len(ix),bool)
 out=np.zeros(len(ix));days=np.zeros(len(ix),int)
 why=np.full(len(ix),'TIME',dtype='U6')
 amb=np.zeros(len(ix),bool);flat=np.zeros(len(ix),bool)
 for j in range(1,h+1):
  op,hi,lo,c=[a[k].to_numpy()[ix+j]/p for k in ['xo','xh','xl','xc']]
  flat |= left & (hi==lo)
  for cond,val,label in [(op>=1+sl/100,op,'GAP_SL'),(op<=1-tp/100,op,'GAP_TP')]:
   hit=left & cond;why[hit]=label;out[hit]=val[hit];days[hit]=j;left[hit]=False
  amb |= left & (hi>=1+sl/100) & (lo<=1-tp/100)
  for cond,val,label in [(hi>=1+sl/100,1+sl/100,'SL'),(lo<=1-tp/100,1-tp/100,'TP')]:
   hit=left & cond;why[hit]=label;out[hit]=val;days[hit]=j;left[hit]=False
  out[left]=c[left];days[left]=j
 t=a.date.to_numpy()
 entry=t[ix+1];exit=t[ix+days]
 delay=(pd.to_datetime(exit)-pd.to_datetime(entry)).days.to_numpy()+1
 gross=100*(1-out)
 enter=a['o'].to_numpy()[ix+1]
 cost=.1425+.3+.1+(.1425+.1)*out+3*delay/365
 return x[['k','date','score']].assign(entry=entry,exit=exit,hold=days,price=enter,cover_adj=enter*out,openGap=100*(p/x.xc.to_numpy()-1),gross=gross,cost=cost,net=gross-cost,why=why,amb=amb,flat=flat)
def chosen_trades(q,level,gap):
 z=q[(q.score>=level)&(q.openGap>=gap)]
 active={};keep=[]
 for i,k,d,e in z[['k','date','exit']].itertuples():
  if active.get(k,'')>d:continue
  active[k]=e;keep.append(i)
 return z.loc[keep].copy()
def stats2(z):
 n=len(z);m=z.net;mo=z.groupby(z.entry.str[:6]).net.mean()
 return dict(n=n,win=float((m>0).mean()*100),mean=m.mean(),median=m.median(),stress=m.mean()-.5,worst=m.min(),pf=m[m>0].sum()/max(.001,-m[m<0].sum()),positive=int((mo>0).sum()),months=len(mo),avgmo=mo.mean(),duals=int(z.amb.sum()),one=int(z.flat.sum()),dates=z.entry.nunique())
def simulate(path):
 a=raw(path);v,vc=sample(a,2025);t,tc=sample(a,2026)
 trials=[]
 for tp,sl,h in itertools.product([3,5,8],[2,4,6],[2,5]):
  z=fills(a,v,tp,sl,h)
  for level,gap in itertools.product([0,75,90],[-100,1.5,3]):
   trades=chosen_trades(z,level,gap)
   trials.append(dict(tp=tp,sl=sl,h=h,level=level,gap=gap,**stats2(trades)))
 grid=pd.DataFrame(trials)
 qualified=grid.query('n>=80 and dates>=40 and months>=9 and level>0').copy()
 qualified['objective']=qualified.avgmo*.50+qualified['mean']*.50+.025*(qualified.win-50)
 ch=qualified.sort_values('objective',ascending=False).iloc[0]
 config={k:int(ch[k]) if k!='gap' else float(ch[k]) for k in ['tp','sl','h','level','gap']}
 print('selected solely by validation',config)
 print(qualified.sort_values('objective',ascending=False).head(4).round(3).to_string(index=False))
 grid.to_csv('grid.csv',index=False,float_format='%.5f')
 outs=[];summary=[]
 for year,q in [(2025,v),(2026,t)]:
  r=fills(a,q,config['tp'],config['sl'],config['h'])
  for label,lev,gap in [('plain',0,-100),('entry',0,config['gap']),('model',config['level'],config['gap'])]:
   z=chosen_trades(r,lev,gap);stat=stats2(z)
   print(year,label,str({k:round(float(v),3) for k,v in stat.items()}))
   summary.append(dict(year=year,label=label,**stat))
   if label=='model':outs.append(z.assign(year=year))
 out=pd.concat(outs)
 out.to_csv('risk-trades.csv',index=False,float_format='%.5f')
 z=outs[-1]
 m=z.groupby(z.entry.str[:6]).net.agg(['size','sum','mean']).values
 boot=m[np.random.default_rng(24).integers(0,len(m),(5000,len(m)))].sum(1)
 ci=np.percentile(boot[:,1]/boot[:,0],[2.5,97.5]).tolist()
 detail={'config':config,'summary':summary,'ci':ci,'fit':tc,'features':B,'labels':NB,'cut':'20261218'}
 Path('risk.json').write_text(json.dumps(detail,ensure_ascii=False,allow_nan=False))
 print('ci',ci)
 print(z.groupby(z.entry.str[:6]).net.agg(['size','mean']).round(2))
 return a,detail
if __name__=='__main__':simulate(sys.argv[1])
