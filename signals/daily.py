"""Increment the close-only panel. Run from signals/. No broker integration."""
from risk import *
import v7,v8
import csv,io,time,os
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from urllib.request import Request,urlopen
BASE='https://www.twse.com.tw/rwd/zh/'
TDCC='https://opendata.tdcc.com.tw/getOD.ashx?id=1-5'
C='date o h l c v m s f t d factor sold idx loan big w1 pct'.split()
def read(f):return json.loads(Path(f).read_text())
def save(f,obj):
 p=Path(f);tmp=p.with_suffix('.tmp')
 tmp.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':')));tmp.replace(p)
def fetch(url):
 for i in range(3):
  try:
   with urlopen(Request(url,headers={'User-Agent':'Mozilla/5.0 TW76-research/2'}),timeout=25) as f:
    s=f.read().decode('utf-8-sig')
    if s.lstrip().startswith('<'):raise ValueError('unexpected response')
    return s
  except Exception:
   if i==2:raise
   time.sleep(4+i*5)
def query(path):
 time.sleep(1.1)
 return json.loads(fetch(BASE+path+'&response=json'))
def num(x):return float(str(x).replace(',','').strip())
def roc(x):
 y,m,d=x.split('/');return f'{int(y)+1911:04}{int(m):02}{int(d):02}'
def calendar(j,month):
 rows={roc(r[0]):num(r[4]) for r in j.get('data',[])}
 if not rows:
  if '沒有符合' in j.get('stat',''):return {}
  raise ValueError('missing FMTQIK')
 if any(d[:6]!=month or v<=0 for d,v in rows.items()):raise ValueError('calendar mismatch')
 return rows
def parse_week(body):
 book={}
 for r in csv.reader(io.StringIO(body)):
  if len(r)>=6 and r[1].strip() in names and r[2].strip()=='15':
   d,k,v=r[0].strip(),r[1].strip(),num(r[5])
   if not 0<=v<=100 or len(d)!=8 or not d.isdigit():raise ValueError('TDCC')
   book.setdefault(d,{})[k]=v
 if not book or len(book[max(book)])!=len(names):raise ValueError('incomplete TDCC')
 return max(book),book[max(book)]
def add_week(s,d,book,available):
 if d<=s['weeklyDate'] or d>available:return
 for k in names:s['weeks'][k]=(s['weeks'][k]+[[d,book[k],available]])[-9:]
 s['weeklyDate']=d
def week(s,k,d,signal=True):
 a=[(dt,v) for dt,v,when in s['weeks'][k] if not signal or (dt<d and when<=d)]
 if not a:return [None]*3
 dt,v=a[-1]
 def diff(n):
  if len(a)<=n or (pd.Timestamp(dt)-pd.Timestamp(a[-n-1][0])).days>7*n+5:return None
  return round(v-a[-n-1][1],4)
 if signal and (pd.Timestamp(d)-pd.Timestamp(dt)).days>12:return [None]*3
 return [diff(4),diff(1),v]
def table(j,kind,d):
 if j.get('date')!=d:raise ValueError('wrong session '+kind)
 if kind=='P':j=next(t for t in j['tables'] if '收盤價' in t.get('fields',[]))
 if kind=='M':j=j['tables'][-1]
 rows={r[0].strip():r for r in j['data'] if r[0].strip() in names}
 if len(rows)<65:raise ValueError('incomplete report '+kind)
 return rows
def actions(j,d):
 if j.get('stat')!='OK' and '沒有符合' not in j.get('stat',''):raise ValueError('ex rights')
 return {r[1].strip():num(r[3])/num(r[4]) for r in j.get('data',[]) if r[1].strip() in names and r[11].split(',')[-1]==d}
def reports(d):
 paths={'P':'afterTrading/MI_INDEX?date='+d+'&type=ALLBUT0999','I':'fund/T86?date='+d+'&selectType=ALLBUT0999','M':'marginTrading/MI_MARGN?date='+d+'&selectType=ALL','L':'lending/TWT72U?date='+d,'S':'marginTrading/TWT93U?date='+d}
 return {k:table(query(v),k,d) for k,v in paths.items()},actions(query('exRight/TWT49U?startDate='+d[:6]+'01&endDate='+d),d)
def advance(s,d,idx,tables,ex):
 if d<=s['date']:raise ValueError('duplicate session')
 fresh={}
 for k in names:
  def val(t,i,b=1):
   if k not in tables[t]:return None
   return num(tables[t][k][i])/b
  if k not in tables['P'] or not val('P',2):continue
  o,h,l,c=[val('P',i) for i in range(5,9)]
  factor=ex.get(k,1.)
  if not (0<l<=min(o,c)<=max(o,c)<=h and .89<=c*factor/s['bars'][k][-1][4]<=1.11):
   raise ValueError('review price or corporate action '+k)
  fresh[k]=[d,o,h,l,c,val('P',2,1000),val('M',6),val('M',12),*[val('I',i,1000) for i in [4,10,11]],factor,val('S',12,1000),idx,val('L',5,1000),*week(s,k,d)]
 if len(fresh)<70:raise ValueError('insufficient valid closes')
 for k,row in fresh.items():
  s['bars'][k]=(s['bars'][k]+[row])[-85:]
  t=tables['P'][k]
  try:pe=num(t[15])
  except (ValueError,IndexError):pe=0
  s['pe8'][k]={a:b for a,b in s['pe8'][k].items() if a>=s['bars'][k][0][0]}
  if np.isfinite(pe) and pe>0:s['pe8'][k][d]=pe
  s['money'][k][d]=[int(num(t[4])),int(num(t[2]))]
  s['money'][k]={a:b for a,b in s['money'][k].items() if a>=s['bars'][k][0][0]}
 s['date']=d
def rnd(v,n=2):return None if pd.isna(v) or not np.isfinite(v) else round(float(v),n)
def score(r,cols,fit):
 a=r[cols].to_numpy(float)
 if not np.isfinite(a).all():return None
 v=fit['b']+np.dot(np.clip((a-fit['mean'])/fit['std'],-3,3),fit['w'])
 return rnd(np.interp(v,fit['q'],np.linspace(0,100,1001)),3)
def chip_rates(x,money):
 # Balance deltas use the starting balance. Signed flows use the traded volume.
 def ratio(a,b):
  if pd.isna(a) or pd.isna(b) or not np.isfinite(a) or not np.isfinite(b) or b<=0:return None
  return rnd(100*a/b,4)
 def change(col,n):
  if len(x)<=n:return None
  prev=x[col].iloc[-n-1]
  return ratio(x[col].iloc[-1]-prev,prev)
 shares=[money.get(dt,[None,None])[1] for dt in x.date.tail(5)]
 lots=sum(shares)/1000 if len(shares)==5 and all(v is not None and v>0 for v in shares) else None
 return dict(mgPct=change('m',5),soldPct=change('sold',5),sold60Pct=change('sold',60),
             loan5Pct=change('loan',5),loan60Pct=change('loan',60),
             fPct=ratio(x.f.tail(5).sum(min_count=5),lots),
             t5Pct=ratio(x.t.tail(5).sum(min_count=5),lots))
def panel(s):
 model=read('scales.json');ridge=read('risk.json')['fit']
 xs={k:extra(features(pd.DataFrame(b,columns=C).assign(k=k))) for k,b in s['bars'].items() if b[-1][0]==s['date']}
 breadth=100*np.mean([x.b20.iloc[-1]>0 for x in xs.values()])
 rows={}
 for k in names:
  if k not in xs:rows[k]={'halt':True};continue
  x=xs[k];r=x.iloc[-1].copy();r['breadth']=breadth
  recent=x.tail(6).query('new')
  last=None if recent.empty else recent.iloc[-1]
  low=None if last is None else last.xl*r.c/r.xc
  ma=r.c/(1+r.b5/100)
  big,w1,pct=week(s,k,s['date'],False)
  scores={a:score(r,F,b) if r.near or a=='long' else None for a,b in model.items()}
  def delta(f,n):return rnd(x[f].diff(n).iloc[-1])
  rows[k]=dict(c=rnd(r.c),rsi=rnd(r.rsi,1),vol=rnd(r.vr),bias=rnd(r.b5),gap=rnd(r.dist),ma=rnd(ma),low=rnd(low),
   t=None if last is None else last.date,weak=None if last is None else bool(last.pos<=100/3),
   broken=None if low is None else int(r.c<low)+int(r.c<ma),f=rnd(x.f.tail(5).sum(min_count=5)),t5=rnd(x.t.tail(5).sum(min_count=5)),
   mg=delta('m',5),sold=delta('sold',5),sale=rnd(r.sold),loan=rnd(r.loan),loan5=delta('loan',5),loan60=delta('loan',60),sold60=delta('sold',60),
   pct=pct,w1=w1,big=big,r5=rnd(r.r5),ridge=score(r,B,ridge) if r.near else None,
   regime=bool(breadth<50 and r.r5>15 and r[F].notna().all()),watch=bool(pd.notna(r.big) and pd.notna(r.borrow) and r.borrow>0 and breadth<50 and r.r5>15 and r[F].notna().all()),**scores)
  rows[k].update(chip_rates(x,s['money'][k]))
  rows[k].update(v7.liveinfo(s['bars'][k],s['money'][k],s['minutes'][k]))
 return dict(cut=s['date'],weekly=s['weeklyDate'],breadth=rnd(breadth),count=len(xs),rows=rows)
# Keep the first observed candidate fixed. Simulate V6 even when live permission is off.
LOG='signal k status entry price tp sl exit cover_adj gross cost net'.split()
def track(s,p,log):
 today=s['date'];active=set()
 for rec in log:
  if rec['status'] not in ('WAIT','OPEN'):continue
  k=rec['k'];b=[r for r in s['bars'][k] if r[0]>rec['signal']]
  if not b:active.add(k);continue
  if b[0][2]==b[0][3]:rec.update(status='NO_FILL');continue
  price=b[0][1];tp=price*.96;sl=price*1.07;fac=1
  rec.update(status='OPEN',entry=b[0][0],price=price,tp=rnd(tp,4),sl=rnd(sl,4))
  for i,row in enumerate(b):
   if i:fac*=row[11]
   o,h,l,c=[v*fac for v in row[1:5]]
   if h==l:continue
   if o>=sl or o<=tp:reason,out=('GAP_SL' if o>=sl else 'GAP_TP'),o
   elif h>=sl:reason,out='SL',sl
   elif l<=tp:reason,out='TP',tp
   elif i>=2:reason,out='TIME',c
   else:continue
   gross=100*(1-out/price);cost=.5425+.2425*out/price+3*((pd.Timestamp(row[0])-pd.Timestamp(b[0][0])).days+1)/365
   rec.update(status=reason,exit=row[0],cover_adj=rnd(out,5),gross=rnd(gross,5),cost=rnd(cost,5),net=rnd(gross-cost,5));break
  if rec['status']=='OPEN':active.add(k)
 if not any(r['signal']==today for r in log):
  events=[dict(signal=today,k=k,status='WAIT') for k,r in p['rows'].items() if r.get('watch') and k not in active]
  log.extend(events or [dict(signal=today,k='',status='NONE')])
 net=[float(r['net']) for r in log if r.get('net') not in [None,'']]
 p['forward']=dict(n=len(net),mean=rnd(np.mean(net)) if net else None,win=rnd(100*np.mean(np.array(net)>0)) if net else None)
def publish(s,p,log):
 with open('forward.csv','w',newline='') as f:
  w=csv.DictWriter(f,LOG,lineterminator='\n');w.writeheader();w.writerows(log)
 save('state.json',s);save('current.json',p)
def run():
 now=datetime.now(ZoneInfo('Asia/Taipei'))
 today=(now-timedelta(days=int(now.hour<15))).strftime('%Y%m%d')
 s=read('state.json')
 with open('forward.csv') as f:log=list(csv.DictReader(f))
 try:add_week(s,*parse_week(fetch(TDCC)),today)
 except Exception as err:print('::warning::TDCC retained: '+str(err))
 dates={}
 if today>s['date'] and pd.bdate_range(pd.Timestamp(s['date'])+pd.Timedelta(days=1),today).size:
  for m in pd.period_range(s['date'],today,freq='M'):
   month=m.strftime('%Y%m')
   dates.update(calendar(query('afterTrading/FMTQIK?date='+month+'01'),month))
  if s['date'] not in dates:raise ValueError('no overlapping session')
 p=None
 for d in sorted(dates):
  if s['date']<d<=today:
   advance(s,d,dates[d],*reports(d))
   v7.update_minute(s,d);p=panel(s);track(s,p,log);v7.forward7(s,p);v8.panel8(s,p,C,features)
 if not p:
  v7.update_minute(s,s['date']);p=panel(s);track(s,p,log);v7.forward7(s,p);v8.panel8(s,p,C,features)
 print('verified V7 sessions',sum(bool(r.get('minute7')) for r in p['rows'].values()))
 print('close',p['cut'],'weekly',p['weekly'],'stocks',p['count'],'forward',p['forward'])
 if (pd.Timestamp(today)-pd.Timestamp(p['weekly'])).days>9:print('::warning::Stale weekly positions')
 publish(s,p,log)
if __name__=='__main__':run()
