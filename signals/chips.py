"""Fixed V3 exits, including the control. No fitting on 2026."""
from regime import *
def compare(a):
 rows=[];trades=[]
 for year in (2024,2025,2026):
  x=a[(a.date.str.startswith(str(year))) & a.valid & (a.exit<str(year)+'1231') & a.exit.notna() & (a.breadth<50) & (a.r5>15)].copy()
  x['score']=0.
  q=fills(a,x,4,7,3)
  ok=x.borrow.notna() & x.big.notna()
  b=x.borrow>0;w=x.big<0
  for title,mask in [('base',ok),('borrow',ok&b),('sell',ok&w),('either',ok&(b|w)),('both',ok&b&w),('intraday',ok)]:
   tr=chosen_trades((q if title!='intraday' else fills(a,x,4,7,1))[mask],0,-100)
   rows.append(dict(year=year,filter=title,**stats2(tr)))
   trades.append(tr.assign(group=title,year=year))
   print(year,title,len(tr),tr.entry.nunique(),round((tr.net>0).mean()*100,2),round(tr.net.mean(),3),round(tr.net.min(),3))
 pd.DataFrame(rows).to_csv('chips.csv',index=False,float_format='%.5f')
 pd.concat(trades).to_csv('chips-trades.csv',index=False,float_format='%.5f')
if __name__=='__main__':compare(raw(sys.argv[1]))
