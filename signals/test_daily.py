import unittest
from daily import *
class TestDaily(unittest.TestCase):
 def test_dates(self):
  self.assertEqual(calendar({'data':[['115/12/18','','','','38,437.38']]},'202612'),{'20261218':38437.38})
  with self.assertRaises(ValueError):calendar({'data':[['115/12/18','','','','38,437.38']]},'202611')
  with self.assertRaises(ValueError):advance({'date':'20261218'},'20261218',0,{}, {})
  with self.assertRaises(ValueError):table({'date':'20261217'},'L','20261218')
 def test_week(self):
  txt=''.join('20261218,'+k+' ,15,1,2,76.11\n' for k in names)
  self.assertEqual(parse_week(txt)[1]['2395'],76.11)
  s={'weeks':{'2395':[['20261211',76.38,'20261211'],['20261218',76.11,'20261220']]}}
  self.assertEqual(week(s,'2395','20261218')[-1],76.38)
  self.assertEqual(week(s,'2395','20261221')[1],-.27)
  self.assertIsNone(week(s,'2395','20270120')[-1])
 def test_forward(self):
  p={'rows':{'2395':{'watch':True}}}
  z={'date':'20261218','bars':{'2395':[]}};log=[]
  track(z,p,log);track(z,p,log);self.assertEqual(len(log),1)
  z['date']='20261221';z['bars']['2395']=[['20261221',100,108,95,97]]
  track(z,p,log);self.assertEqual(log[0]['status'],'SL')
  self.assertAlmostEqual(log[0]['net'],-7-.5425-.2425*1.07-3/365,4)
  z['date']='20261222';z['bars']['2395'].append(['20261222',100,104,99,101])
  track(z,p,log);self.assertEqual(log[1]['status'],'OPEN')
  z['date']='20261223';z['bars']['2395'].append(['20261223',111,112,110,110,0,0,0,0,0,0,1])
  track(z,p,log);self.assertEqual(log[1]['status'],'GAP_SL')
  self.assertLess(log[1]['net'],-11)
 def test_history(self):
  s=read('state.json');p=read('current.json')
  self.assertEqual(s['columns'],C);self.assertEqual(p['cut'],s['date'])
  self.assertEqual(set(names),set(p['rows']))
  for k,b in s['bars'].items():
   self.assertEqual(len(b),85);self.assertEqual(len({r[0] for r in b}),85)
   self.assertTrue(all(len(r)==len(C) for r in b))
   if b[-1][0]==p['cut']:self.assertEqual(b[-1][4],p['rows'][k]['c'])
  x=pd.read_csv('chips-trades.csv');q=x[(x.year==2026)&(x.group=='borrow')]
  self.assertEqual(len(q),60);self.assertAlmostEqual((q.net>0).mean(),.7)
  self.assertLess(q.net.mean(),0)

class TestV7(unittest.TestCase):
 def test_order(self):
  def minute(i,c):return (i,c,c,c,c,1)
  q=[minute(i,c) for i,c in enumerate([110,95,102.4,94]+[94]*266)]
  x=v7.scan(q,(110,110,94,94),110)
  self.assertEqual((x['firstOpen'],x['everTest'],x['fail'],x['ok']),('09:01','09:02','09:03',True))
  q[4]=minute(4,106)
  x=v7.scan(q,(110,110,94,94),110)
  self.assertFalse(x['ok']);self.assertEqual(x['invalid'],'09:04')
  with self.assertRaises(ValueError):v7.scan(q[:-1],(110,110,94,94),110)
  with self.assertRaises(ValueError):v7.scan(q,(110,110,94,99),110)
 def test_leg_cost_and_gap(self):
  r=v7.trades([('20261217',100,104,95,102),('20261218',112,113,103,108)],'split')
  self.assertEqual([z['why'] for z in r],['SL','GAP_SL'])
  self.assertAlmostEqual(r[1]['net'],-12-.5425-.2425*1.12-6/365)
  self.assertIsNone(v7.chip(-1,2,1,None))
 def test_v7_coverage(self):
  a=read('v7-study.json')
  self.assertEqual(a['results']['V6']['']['n'],153)
  self.assertEqual(a['results']['CHIP_SPLIT']['']['n'],45)
  self.assertEqual(a['results']['V7'][''],{'n':0})
  self.assertEqual((a['verified'],a['missingMature']),(228,46))

class TestV8(unittest.TestCase):
 def test_compare8(self):
  r=read('v8-study.json')['res']
  for period,file in [('full','full'),('','aligned')]:
   for mode in ['single','take','split']:
    x=pd.read_csv('v8-'+file+'-'+mode+'.csv')
    for model,t in r.items():
     q=x[x.model==model];v=t[mode][period]
     self.assertEqual(len(q),v['n'])
     if len(q):
      self.assertAlmostEqual(q.net.mean(),v['mean'],4)
      self.assertLess((q.net-(q.net1+q.net2)/2).abs().max(),.00001)
      self.assertTrue((q.stress<q.net).all())
      self.assertTrue((q.date<q.entry).all())
      self.assertTrue((q.groupby('k').exit.shift().fillna(0)<=q.date).all())
  self.assertEqual(r['base']['single']['']['n'],153)
  self.assertEqual(r['probe']['split']['']['n'],45)
  self.assertEqual(r['daily8']['split']['full']['n'],993)
  self.assertEqual(r['both']['split']['full'],{'n':0})
 def test_causal8(self):
  s=read('state.json');k='2395'
  x=features(pd.DataFrame(s['bars'][k],columns=C).assign(k=k))
  x['pe']=x.date.map(s['pe8'][k]);x['cash']=[s['money'][k][a][0] for a in x.date];x['shares']=[s['money'][k][a][1] for a in x.date]
  out=v8.features8(x)
  pd.testing.assert_frame_equal(out.iloc[:80],v8.features8(x.iloc[:80]))
  self.assertAlmostEqual(out.vw5.iloc[-1],x.cash.tail(5).sum()/x.shares.tail(5).sum())
  self.assertTrue((out.anchorDay.dropna()<=x.date.loc[out.anchorDay.notna()]).all())
 def test_cost_directions(self):
  s=read('state.json');k='2395'
  x=features(pd.DataFrame(s['bars'][k],columns=C).assign(k=k))
  x['pe']=x.date.map(s['pe8'][k])
  x['shares']=100;x['cash']=10000;x['factor']=1.0
  x.loc[x.index[-1],'factor']=1.1
  x.loc[x.index[-1],'cash']=10000
  out=v8.features8(x)
  for n,f in zip([5,20,60],['vw5','vw20','vw60x']):
   self.assertTrue(pd.isna(out[f+'Move'].iloc[n-1]))
   self.assertAlmostEqual(out[f+'Move'].iloc[-2],0)
   self.assertAlmostEqual(out[f+'Move'].iloc[-1],10/n)
  x.loc[x.index[-2],'cash']=np.nan
  self.assertTrue(pd.isna(v8.features8(x).vw5Move.iloc[-1]))
 def test_intraday8(self):
  q=[(i,100,100,100,100,1) for i in range(0,270,5)]
  q[-3:]=[(255,95,96,94,95,1),(260,96,100,96,98,1),(265,98,98,97,97,1)]
  self.assertTrue(v8.intraday(q,5,[100,100,94,97]))
  with self.assertRaises(ValueError):v8.intraday(q[:-1],5,[100,100,94,98])
  q[-1]=(265,98,101,98,101,1)
  self.assertFalse(v8.intraday(q,5,[100,101,94,101]))

class TestChipRates(unittest.TestCase):
 def test_units_and_lookback(self):
  x=pd.DataFrame({'date':range(61),'m':[100]*60+[111],'sold':[10]*55+[20]*5+[15],
                  'loan':[200]*60+[120],'f':[1]*61,'t':[-2]*61})
  money={i:[0,20000] for i in range(56,61)}
  self.assertEqual(chip_rates(x,money),dict(mgPct=11,soldPct=-25,sold60Pct=50,
   loan5Pct=-40,loan60Pct=-40,fPct=5,t5Pct=-10))
  x.loc[55,'m']=0;x.loc[55,'loan']=np.nan;x.loc[58,'f']=np.nan
  rates=chip_rates(x,money)
  for name in ('mgPct','loan5Pct','fPct'):self.assertIsNone(rates[name])
  self.assertEqual(rates['loan60Pct'],-40)
  self.assertIsNone(chip_rates(x,{})['t5Pct'])
 def test_all_published_rates(self):
  s=read('state.json');p=read('current.json')
  for k,r in p['rows'].items():
   if r.get('halt'):continue
   rates=chip_rates(pd.DataFrame(s['bars'][k],columns=C),s['money'][k])
   self.assertEqual({key:r[key] for key in rates},rates)
