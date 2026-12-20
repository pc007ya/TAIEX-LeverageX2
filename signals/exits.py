"""Re-evaluate exits on V6 only. Require both training years after stressed costs."""
from risk import *
def scan(y):
 rows=[];book={}
 for yr in [2024,2025,2026]:
  z=y[y.date.str.startswith(str(yr)) & y.exit.notna() & (y.exit<str(yr)+'1231') & y.valid & (y.breadth<50)&(y.r5>15)&(y.borrow>0)&y.big.notna()].copy()
  z['score']=0.
  for tp,sl,h in itertools.product([3,4,5,7,10],[2,3,4,5,7],[1,2,3,5]):
   u=chosen_trades(fills(y,z,tp,sl,h),0,-100)
   days=(pd.to_datetime(u.exit)-pd.to_datetime(u.entry)).dt.days+1
   book[f"{tp}-{sl}-{h}-{yr}"]=[[round(g,7),int(d)] for g,d in zip(u.gross,days)]
   stress=u.net-.1*(2-u.gross/100)-7*days/365
   if yr==2026 and (tp,sl,h)==(4,7,3):assert len(u)==60 and abs(u.net.mean()+.14533)<.00001
   rows.append(dict(year=yr,tp=tp,sl=sl,h=h,stressNet=stress.mean(),**stats2(u)))
 Path("exit-paths.json").write_text(json.dumps(book,separators=(",",":")))
 grid=pd.DataFrame(rows).drop(columns=['stress'])
 grid.to_csv('exit-sensitivity.csv',index=False,float_format='%.5f')
 a=grid[grid.year<2026].groupby(['tp','sl','h']).min(numeric_only=True)
 m=a[(a.n>=30)&(a.dates>=15)&(a.months>=5)]
 print('eligible',len(m),'both net positive',sum(m['mean']>0),'both stress positive',sum(m.stressNet>0))
 print(m.sort_values('stressNet',ascending=False).head(3).round(3))
 best=m.stressNet.idxmax()
 q=grid.set_index(['tp','sl','h']).sort_index()
 print(q.loc[best].round(4).to_string())
 print('positive all 3',sum(q.groupby(level=[0,1,2])['mean'].min()>0))
if __name__=='__main__':scan(raw(sys.argv[1]))
