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
