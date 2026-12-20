from regime import *
def guard(a):
 a=add(a)
 g=pd.read_csv('regimes.csv')
 ok=[]
 for params,q in g.groupby(['name','tp','sl','h']):
  if len(q)==2 and q['mean'].min()>0 and q.dates.min()>=20 and q.n.min()>=30 and q.months.min()>=5:ok.append(params)
 print('passed',ok)
 if len(ok)!=1:raise ValueError('review training gate')
 trades=[];res=[]
 for yr in [2024,2025,2026]:
  z=evaluate(a,yr,ok[0]);trades.append(z.assign(year=yr));res.append(stats2(z));print(yr,res[-1])
 print(z.groupby(z.entry.str[:6]).net.agg(['size','mean']))
 pd.concat(trades).to_csv('guard-trades.csv',index=False,float_format='%.5f')
 Path('guard.json').write_text(json.dumps({'params':ok[0],'results':res},default=float))
if __name__=='__main__':guard(raw(sys.argv[1]))
