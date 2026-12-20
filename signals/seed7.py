"""Preserve existing V6 ledger. Supply daily.csv, minute summary json."""
import daily as d
import v7
import csv,sys
def seed(daily,observed):
    s=d.read('state.json')
    obs=d.read(observed)
    s['money']={k:{} for k in d.names}
    s['minutes']={k:{**obs.get(k,{}),**s.get('minutes',{}).get(k,{})} for k in d.names}
    with open(daily) as f:
        for r in csv.DictReader(f):
            k=r['k'];day=r['date']
            if k in s['bars'] and s['bars'][k][0][0]<=day<=s['date'] and r['shares'] and r['cash']:
                s['money'][k][day]=[int(float(r['cash'])),int(float(r['shares']))]
    p=d.panel(s)
    with open('forward.csv') as f:log=list(csv.DictReader(f))
    d.track(s,p,log);v7.forward7(s,p);d.publish(s,p,log)
    print('verified',sum(bool(r['minute7']) for r in p['rows'].values()))
if __name__=='__main__':seed(*sys.argv[1:])
