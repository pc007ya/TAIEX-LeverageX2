"""Run from signals/ with the documented input matrix. Historical research only."""
import json,sys
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
threadpool_limits(1)
names=json.loads(Path('universe.json').read_text())
start='20231219'
F='rsi b5 b20 b60 r5 r20 dist vol pos vr upper range gap ff tt dd mg ss market rel breadth'.split()
Z='RSI6 五日乖離% 二十日乖離% 六十日乖離% 五日報酬% 二十日報酬% 距20日高% 二十日波動% 收盤位置% 量比 上影比例% 日振幅% 跳空% 外資五日淨量比% 投信五日淨量比% 自營五日淨量比% 融資五日變化量比% 融券五日變化量比% 大盤五日報酬% 五日相對大盤百分點 站上月線家數占比%'.split()
def features(x):
 x=x.copy()
 fac=x.factor.cumprod()
 for v in 'ohlc':x['x'+v]=x[v]*fac
 p=x.xc;diff=p.diff()
 x['rsi']=100*diff.clip(lower=0).ewm(alpha=1/6,adjust=False).mean()/diff.abs().ewm(alpha=1/6,adjust=False).mean()
 for n in [5,20,60]:
  x['b'+str(n)]=100*(p/p.rolling(n).mean()-1)
  x['r'+str(n)]=100*p.pct_change(n)
 x['dist']=100*(p/x.xh.rolling(20).max()-1)
 x['vol']=100*p.pct_change().rolling(20).std()
 rng=x.h-x.l
 x['pos']=((x.c-x.l)/rng).where(rng>0,(diff>0).astype(float))*100
 x['upper']=((x.h-x[['o','c']].max(axis=1))/rng).where(rng>0,0)*100
 x['range']=100*(x.xh-x.xl)/p.shift()
 x['gap']=100*(x.xo/p.shift()-1)
 x['vr']=x.v/x.v.shift().rolling(20).mean()
 vol=x.v.rolling(5).sum()
 for f in ['f','t','d']:x[f*2]=100*x[f].rolling(5).sum()/vol
 for f,out in [('m','mg'),('s','ss'),('sold','borrow')]:x[out]=100*x[f].diff(5)/vol
 x['market']=100*x.idx.pct_change(5);x['rel']=x.r5-x.market
 x['new']=x.xh>x.xh.shift().rolling(20).max()
 future=x.xh.rolling(10).max().shift(-10)
 x['draw']=100*(p.rolling(10).min().shift(-10)/x.xh-1)
 x['peak']=x.new & (future<=x.xh)
 x['drop']=x.peak & (x.draw<=-10+1e-9)
 x['warn']=x['drop'].rolling(5).max().shift(-5)
 # Do not mix share units after a split or a capital reduction.
 change=(x.factor>1.25)|((x.k=='3481')&(x.date=='20240826'))
 x.loc[change.rolling(20,min_periods=1).max()>0,['vr']]=np.nan
 x.loc[change.rolling(5,min_periods=1).max()>0,['mg','ss','ff','tt','dd','borrow']]=np.nan
 x['near']=x.dist>=-8
 x['end']=x.date.shift(-15)
 x['exit']=x.date.shift(-5)
 x['age']=np.arange(len(x));x['left']=len(x)-x.age-1
 x['gross']=100*(p.shift(-5)/x.xo.shift(-1)-1)
 x['blocked']=(rng.shift(-1)==0)|(x.v.shift(-1)<=0)|(rng.shift(-5)==0)|(x.v.shift(-5)<=0)
 days=(pd.to_datetime(x.exit)-pd.to_datetime(x.date.shift(-1))).dt.days+1
 x['short']=-x.gross-.785-days*3/365
 x['long']=x.gross-.785
 return x.replace([np.inf,-np.inf],np.nan)
def dataset(path):
 q=pd.read_csv(path,dtype={'k':str,'date':str})
 assert list(q.k.unique())==list(names) and q.date.max()=='20261218'
 y=pd.concat([features(a.reset_index(drop=True)) for _,a in q.groupby('k',sort=False)],ignore_index=True)
 y['breadth']=100*(y.b20>0).astype(float).where(y.b20.notna()).groupby(y.date).transform('mean')
 y['valid']=y[F].notna().all(axis=1)&(y.date>=start)
 return y
def fit(y,year):
 # Clear all 15 forward sessions from the fit boundary, including trade models.
 cut=str(year)+'0101'
 scores={};coef={};meta={}
 for target in ['warn','short','long']:
  mask=y.valid&(y.end<cut)
  if target!='long':mask&=y.near

  u=y[mask];mu=u[F].mean();std=u[F].std()
  transform=lambda x:((x[F]-mu)/std).clip(-3,3).fillna(0)
  model=LogisticRegression(C=.03,solver='lbfgs',max_iter=500,tol=1e-9).fit(transform(u),u[target]>0)
  raw=model.decision_function(transform(y))
  dist=np.sort(raw[mask])
  scores[target]=np.searchsorted(dist,raw,side='right')*100/len(dist)
  coef[target]=dict(b=model.intercept_[0],w=model.coef_[0].tolist(),mean=mu.tolist(),std=std.tolist(),n=len(u),end=u.date.max(),share=(u[target]>0).mean())
 return y.assign(**{'p'+t:s for t,s in scores.items()}),coef
def trade(q,side,level,extra=0):
 z=q[(q['p'+side]>=level)]
 if side=='short':z=z[z.near]
 active={};keep=[]
 for i,k,t,d in z[['k','date','exit']].itertuples():
  if active.get(k,'')>t:continue
  active[k]=d;keep.append(i)
 return z.loc[keep].copy()
def stats(z,side='short',extra=0):
 a=z[side]-extra
 return [len(a),100*(a>0).mean(),a.mean(),a.median(),a.min(),a.sum()/a.abs().sum() if len(a) else None]
levels=[0,70,80,90,95]
def yearpart(a,yr):
 end=str(yr)+'1231'
 return a[a.valid & (a.date>=str(yr)+'0101') & (a.exit<=end)& a.exit.notna()].copy()
def prepare(path):
 a=dataset(path)
 v,_=fit(a,2025);y,coef=fit(a,2026)
 z=yearpart(v,2025);test=yearpart(y,2026)
 chosen={}
 for side in ['short','long']:
  opt={}
  for l in levels:
   b=trade(z,side,l);s=stats(b,side)
   if l and s[0]>=100:opt[l]=s[2]
  chosen[side]=max(opt,key=opt.get)
 return a,v,y,z,test,coef,chosen
if __name__=='__main__':
 a,v,y,z,test,coef,chosen=prepare(sys.argv[1])
 print('chosen',chosen)
 for s in ['short','long']:
  for l in levels:print(s,l,*[np.round(stats(trade(q,s,l),s)[:5],3) for q in [z,test]])
 for yr,x in [(2025,v),(2026,y)]:
  f=x[x.valid&x.near&x.date.str.startswith(str(yr))&(x.end<=str(yr)+'1231')&x.end.notna()]
  for l in [0,80,90,95]:
   j=f[f.pwarn>=l];print(yr,l,len(j),j.warn.mean(),j.warn.sum(),f.warn.sum())
 print(a[a.date>=start].groupby(a.date.str[:4])[['peak','drop','new','valid']].sum())
 print(y.groupby('k').tail(1).sort_values('pshort').tail(8)[['k','c','dist','pwarn','pshort','plong']])
