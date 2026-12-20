from model import *
import gzip,base64
from collections import Counter
a,v,y,validation,test,coef,chosen=prepare(sys.argv[1])
days=y[y.date>=start];book={};waves=[];lines={};raw={}
# Daily features saved as derived observations, never prices beyond the snapshot.
for k,x in y.groupby('k',sort=False):
 x=x.reset_index(drop=True);book[k]=x
 r=x.iloc[-1]
 path=[]
 def rr(n,d=2):return round(float(n),d) if pd.notna(n) and np.isfinite(n) else None
 for i,b in x[(x.date>=start)&x.peak].iterrows():
  early=x.iloc[max(0,i-5):i]
  early=early[(early.date>='20260101')&early.near&early.valid&(early.pwarn>=90)]
  score=int(i-early.index[0]) if len(early) else None
  e={'k':k,'date':b.date,'i':int(i),'drop':bool(b['drop']),'price':b.h,'rsi':rr(b.rsi),'draw':rr(b.draw),'lead':score,'pre':min(60,i),'post':min(60,len(x)-1-i)}
  for n in [-60,-20,-5,5,20,60]:
   if 0<=i+n<len(x):e[str(n)]=rr(100*(x.xc.iloc[i+n]/b.xc-1))
  waves.append(e)
 for j,b in x.iterrows():
  path.append([int(b.date),rr(b.xc/x.xc.iloc[-1]*100,4),rr(b.idx,2),rr(b.rsi,1),rr(b.vr),rr(b.ff),rr(b.tt),rr(b.mg),rr(b.borrow),rr(b.big)])
 raw[k]=path
 new=x.tail(6).query('new')
 last=None if not len(new) else new.iloc[-1]
 low=None if last is None else last.xl*r.c/r.xc
 ma=r.c/(1+r.b5/100)
 weak=None if last is None else (last.pos<=100/3)
 broken=None if last is None else int(r.c<low)+int(r.c<ma)
 lines[k]=dict(c=rr(r.c),rsi=rr(r.rsi,1),vol=rr(r.vr),bias=rr(r.b5),low=rr(low),ma=rr(ma),t=None if last is None else last.date,weak=None if weak is None else bool(weak),broken=broken,near=bool(r.near),gap=rr(r.dist),f=int(x.f.tail(5).sum()),t5=int(x.t.tail(5).sum()),mg=int(r.m-x.m.iloc[-6]),sold=rr(r.sold-x.sold.iloc[-6]),warn=rr(r.pwarn,3) if r.near else None,short=rr(r.pshort,3) if r.near else None,long=rr(r.plong,3),start=max(x.date.iloc[0],start),n=len(x[x.date>=start]),**dict(zip(['name','cat'],names[k])))
 if k=='6919':lines[k]['sold']=None

w=pd.DataFrame(waves)
full=w[(w.pre==60)&(w.post==60)]
def by_peak(early=False):
 for df,yr in [(v,'2025'),(y,'2026')]:
  z=df[df.valid&df.near&df.date.str.startswith(yr)&(df.end<=yr+'1231')&df.end.notna()]
  f=z[z.pwarn>=90]
  print('pre',yr,len(z),len(f),f.warn.sum(),z.warn.sum(),len(f[f.warn>0].k.unique()))
by_peak()
print('qty',len(w),len(full),w['drop'].sum(),full['drop'].sum(),w.pre.lt(60).sum(),w.post.lt(60).sum())
print('lead',w[(w.date>='20260101')&w['drop']].lead.value_counts(dropna=False))
print('forecast',[(k,l['warn'],l['short'],l['long']) for k,l in lines.items() if (l['warn'] or 0)>=90 or l['long']>=95 or k in ['2395','3443','2345']])
for target in ['long','short']:
 for q in [validation,test]:
  for thresh in [0,chosen[target]]:
   u=trade(q,target,thresh);print(target,thresh,u.date.min(),len(u),u.blocked.sum(),stats(u,target))
print('special',days.groupby('k').date.count().loc[lambda u:u<727])
print('undef',days[days.new&days.draw.isna()].shape)
print('missing',a[a.date>=start][['big','borrow']].count())
print('coeffs',[(t,sorted(zip(F,c['w']),key=lambda z:-abs(z[1]))[:5]) for t,c in coef.items()])
print('short warn combo',stats(trade(test[test.pwarn>=90],'short',90)))
print('by yr',w.groupby(w.date.str[:4])['drop'].agg(['count','sum']))
print('m',[(k,x.loc[x.date>=start,'factor'].gt(1.25).sum()) for k,x in book.items() if x.factor.max()>1.25])
