"""Separate sensitivity, never use discounted costs to qualify a strategy."""
from risk import *
def run():
 z=pd.read_csv('chips-trades.csv',dtype={'entry':str,'exit':str})
 out=[]
 for (year,f),q in z.groupby(['year','group']):
  for plan,fee,slip,apr in [('base',1,.10,3),('commission50',.5,.10,3),('commission50_slip5bp',.5,.05,3),('stress',1,.2,10)]:
   cost=.3+(.1425*fee+slip)*(2-q.gross/100)+apr*((pd.to_datetime(q.exit)-pd.to_datetime(q.entry)).dt.days+1)/365
   m=q.gross-cost
   if plan=='base':assert (q.net-m).abs().max()<.00002
   blocks=m.groupby(q.entry.str[:6]).agg(['size','sum']).values
   boot=blocks[np.random.default_rng(56).integers(0,len(blocks),(5000,len(blocks)))].sum(1)
   lo,hi=np.percentile(boot[:,1]/boot[:,0],[2.5,97.5])
   out.append(dict(year=year,condition=f,plan=plan,n=len(q),dates=q.entry.nunique(),months=len(blocks),win=100*(m>0).mean(),gross=q.gross.mean(),cost=cost.mean(),net=m.mean(),low=lo,high=hi,flat=q.flat.sum(),no_flat=m[~q.flat].mean(),worst=m.min()))
 r=pd.DataFrame(out);r.to_csv('friction.csv',index=False,float_format='%.5f')
 print(r[r.condition=='borrow'].round(3).to_string(index=False))
if __name__=='__main__':run()
