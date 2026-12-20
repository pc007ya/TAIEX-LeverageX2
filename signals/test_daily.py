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
