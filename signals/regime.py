from risk import *
def add(a):
 a=a.copy()
 a['indexBias']=100*(a.idx/a.groupby('k').idx.transform(lambda x:x.rolling(20).mean())-1)
 return a
def rules(a):
 for m in ['indexBias','breadth','market']:
  for s in ['b5','r5','b20']:
   name=m+'_'+s
   yield name,(a[m]< (50 if m=='breadth' else 0)) & (a[s]>dict(b5=6,r5=15,b20=10)[s])
def evaluate(a,year,only=None):
 q=a[a.valid&a.date.str.startswith(str(year))&a.exit.notna()&(a.exit<str(year)+'1231')].copy()
 q['score']=0.
 groups=dict(rules(q));q=q[np.logical_or.reduce([x.values for x in groups.values()])]
 out=[]
 for tp,sl,h in itertools.product([4,7,10],[3,5,7],[3,5]):
  if only and (tp,sl,h)!=only[1:]:continue
  z=fills(a,q,tp,sl,h)
  for name,flag in groups.items():
   if only and name!=only[0]:continue
   g=chosen_trades(z[flag.loc[z.index]],0,-100)
   if only:return g
   out.append(dict(name=name,tp=tp,sl=sl,h=h,year=year,**stats2(g)))
 return pd.DataFrame(out)
def run(a):
 a=add(a)
 grid=pd.concat([evaluate(a,k) for k in [2024,2025]])
 grid.to_csv('regimes.csv',index=False,float_format='%.5f')
 rows=[]
 for params,g in grid.groupby(['name','tp','sl','h']):
  if min(g.dates)<20 or min(g.n)<30 or min(g.months)<5:continue
  objective=.6*g['mean'].min()+.4*g['mean'].mean()+.025*(g.win.min()-50)
  rows.append((objective,params,g['mean'].tolist(),g.win.tolist()))
 print(sorted(rows,reverse=True)[:3])
 pick=max(rows)[1];print('selected',pick)
 trades=[]
 for year in [2024,2025,2026]:
  u=evaluate(a,year,pick)
  trades.append(u.assign(year=year))
  print(year,stats2(u))
  if year==2026:print(u.groupby(u.entry.str[:6]).net.agg(['size','mean']))
 allrows=pd.concat(trades);allrows.to_csv('regime-trades.csv',index=False,float_format='%.5f')
 Path('regime.json').write_text(json.dumps(dict(params=pick,results=[stats2(z) for z in trades]),default=float))
if __name__=='__main__':run(raw(sys.argv[1]))
