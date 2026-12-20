"""V5. Preplaced sell limit after a broad pullback. No fill on touch only."""
from regime import *
def run_limit(a,yr,settings=None):
 z=a[a.valid & a.date.str.startswith(str(yr)) & a.exit.notna() & (a.exit<=str(yr)+'1231')].copy()
 z['score']=0.
 pool=[]
 for rule,mask in rules(z):
  if settings and rule!=settings[0]:continue
  for limit in [3,6]:
   if settings and limit!=settings[1]:continue
   u=z[mask];i=u.index+1
   u=u[(a.xh.values[i]>u.xc*(1+limit/100))&(a.xh.values[i]!=a.xl.values[i])]
   if u.empty:continue
   # On a mid-session entry the low could have occurred before the fill.
   # The close is the only guaranteed later print. Use a pessimistic high.
   i=u.index+1
   y=a.copy()
   y.loc[i,'xo']=np.maximum(a.xo.values[i],u.xc.values*(1+limit/100))
   intraday=y.xo.loc[i]>a.xo.loc[i]
   j=i[intraday]
   y.loc[j,'xl']=a.xc.loc[j]
   y.loc[i,'o']=y.xo.loc[i]*a.c.loc[i]/a.xc.loc[i]
   for tp,sl,h in itertools.product([4,8],[3,6],[1,3]):
    if settings and (tp,sl,h)!=settings[2:]:continue
    w=chosen_trades(fills(y,u,tp,sl,h),0,-100)
    if settings:return w
    pool.append(dict(rule=rule,limit=limit,tp=tp,sl=sl,h=h,year=yr,**stats2(w)))
 return pd.DataFrame(pool)
if __name__=='__main__':
 a=add(raw(sys.argv[1]))
 grid=pd.concat([run_limit(a,y) for y in [2024,2025]])
 grid.to_csv('limits.csv',index=False,float_format='%.5f')
 options=[]
 for key,g in grid.groupby(['rule','limit','tp','sl','h']):
  if len(g)<2 or g.dates.min()<20 or g.n.min()<30 or g.months.min()<5:continue
  options.append((g['mean'].min(),key))
 print('eligible',len(options),sorted(options,reverse=True)[:4])
 if options:
  key=max(options)[1]
  trades=[]
  for year in [2024,2025,2026]:
   z=run_limit(a,year,key);trades.append(z.assign(year=year));print(year,stats2(z))
  pd.concat(trades).to_csv('limit-trades.csv',index=False,float_format='%.5f')
  Path('limit.json').write_text(json.dumps(dict(params=key,results=[stats2(z) for z in trades]),default=float))
