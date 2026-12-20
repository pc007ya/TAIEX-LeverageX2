"""From signals/, pass daily CSV with cash and shares, PE file and public bar directory."""
from study7 import load7,trial,stats,clean,names,start,np,pd,Path,sys,json
import v7,v8
def read8(daily,pe,folder):
    a=load7(daily)
    pe=pd.read_csv(pe,dtype={'date':str,'k':str})
    a=a.merge(pe,on=['k','date'],how='left',validate='one_to_one')
    z=[v8.features8(x) for k,x in a.groupby('k',sort=False)]
    a=pd.concat([a,pd.concat(z,ignore_index=True)],axis=1)
    for n in [15,5]:
        values={}
        for k,x in a.groupby('k',sort=False):
            file=Path(folder)/f'{k}.{n}'
            if not file.exists():continue
            book=v7.decode(file.read_text())
            for r in x[x.date.isin(book)].itertuples():
                try:values[r.Index]=v8.intraday(book[r.date],n,[r.o,r.h,r.l,r.c])
                except ValueError:continue
        a['ok'+str(n)]=pd.Series(values,dtype='boolean')
    return a
def run8(a,eligible,model,mode):
    held={};rows=[]
    for i in a.index[eligible]:
        k,d=a.k.iat[i],a.date.iat[i]
        if held.get(k,'')>d:continue
        assert a.k.iat[i+3]==k
        route=[(a.date.iat[j],a.xo.iat[j],a.xh.iat[j],a.xl.iat[j],a.xc.iat[j]) for j in range(i+1,i+4)]
        legs=v7.trades(route,mode)
        row=dict(model=model,mode=mode,k=k,date=d,entry=route[0][0],price=a.o.iat[i+1],exit=max(t['exit'] for t in legs))
        for j,t in enumerate(legs,1):
            for f in ['exit','why','net','ratio']:row[f+str(j)]=t[f]
        for f in ['net','gross','cost','stress']:row[f]=sum(t[f] for t in legs)/2
        row['flat']=any(v[2]==v[3] for v in route if v[0]<=row['exit'])
        held[k]=row['exit'];rows.append(row)
    return rows
def build8(a):
    y=a[a.date>=start].copy()
    y['weak8']=y.daily8&(y.breadth<50)
    y['tf15']=y.daily8&y.ok15.fillna(False)
    y['both']=y.tf15&y.ok5.fillna(False)
    y['complete']=y.ok15.notna()&y.ok5.notna()
    print('total,lines,ready,daily,tf15,both',len(y),y.anchorVW.count(),y.score8.count(),y.daily8.sum(),y.tf15.sum(),y.both.sum())
    cov={}
    for col in ['ok15','ok5','complete']:
        m=y[col].notna() if col!='complete' else y.complete
        q=y[m]
        cov[col]=[len(q),q.date.min(),q.date.max(),int(q.daily8.sum()),int((q.daily8&q.mature).sum()),q.k.nunique(),q.date.nunique()]
    print(cov)
    print(y[y.daily8&y.complete][['date','k','ok15','ok5','mature']].to_string(index=False)[:1000])
    res={};tr=[];rolling=[]
    can=(a.k==a.k.shift(-3))&(a.date>=start)
    masks=['base','probe','daily8','weak8','tf15','both']
    for f in masks:
        res[f]={}
        for mode in ['single','take','split']:
            mask=y[f].reindex(a.index,fill_value=False)
            rows=run8(a,a.mature&mask,f,mode)
            full=run8(a,can&mask,f,mode)
            rolling.extend(full)
            tr+=rows
            res[f][mode]={yr:stats(pd.DataFrame([r for r in rows if r['date'].startswith(yr)])) for yr in ['','2024','2025','2026']}
            res[f][mode]['full']=stats(pd.DataFrame(full))
            res[f][mode]['recent']=stats(pd.DataFrame([r for r in full if r['date']>=cov['ok15'][1]]))
            print(f,mode,res[f][mode]['full'],flush=True)
    z=pd.DataFrame(tr)
    old=pd.read_csv('v7-trades.csv',dtype={'date':str,'entry':str,'k':str,'exit':str})
    for key,models in [('base',['V6','V6_TP','V6_SPLIT']),('probe',['CHIP_FIXED','CHIP_TP','CHIP_SPLIT'])]:
        for mode,oldname in zip(['single','take','split'],models):
            new=z[(z.model==key)&(z['mode']==mode)];prev=old[old.model==oldname]
            matched=new.merge(prev,on=['k','date','entry','exit'])
            assert len(matched)==len(prev)==len(new) and (matched.net_x-matched.net_y).abs().max()<1e-5
    fields=['k','date','c',*v8.COSTS,'anchorDay','anchorType','dev8','pe','peRank','lastWeek','rsi','vr','upper','ft8','mg8','sold8','big','week8','day8','chip8','score8','breadth','ok15','ok5','mature']
    columns='model k date entry price exit why1 exit1 ratio1 net1 why2 exit2 ratio2 net2 gross cost net stress flat'.split()
    for suffix,t in [('aligned',z),('full',pd.DataFrame(rolling))]:
        for mode,b in t.groupby('mode'):
            b[columns].to_csv('v8-'+suffix+'-'+mode+'.csv',index=False,float_format='%.6f')
    y.loc[y.daily8,fields].sort_values(['date','k']).to_csv('v8-events.csv',index=False,float_format='%.5f')
    coverage=[]
    for k,q in y.groupby('k'):
        coverage.append([k,len(q),q.anchorVW.count(),q.score8.count(),q.daily8.sum(),q.ok15.count(),q.ok5.count(),(q.daily8&q.complete).sum()])
    pd.DataFrame(coverage,columns=['k','sessions','fiveCosts','scored','dailySignals','verified15','verified5','signalBothChecked']).to_csv('v8-coverage.csv',index=False)
    # Split the five-cost history into small groups, fetched lazily for each chart.
    manifest={}
    for j in range(0,len(names),8):
        path=f'v8-lines{j//8}.json';chunk={}
        for k in list(names)[j:j+8]:
            q=y[y.k==k]
            chunk[k]=json.loads(q[['date','c',*v8.COSTS,'anchorDay','anchorType','score8',*masks]].to_json(orient='values',double_precision=3))
            manifest[k]=path
        Path(path).write_text(json.dumps(chunk,separators=(',',':'),allow_nan=False))
    out=dict(res=res,files=manifest,total=len(y),coverage=cov,lines=int(y.anchorVW.count()),ready=int(y.score8.count()),pe=int(y.peRank.count()),events=int(y.daily8.sum()),mature=int((y.daily8&y.mature).sum()))
    Path('v8-study.json').write_text(json.dumps(out,separators=(',',':'),allow_nan=False))
    s=json.loads(Path('state.json').read_text());s['pe8']={};s['tf8']={}
    for k,x in y.groupby('k'):
        s['pe8'][k]={r.date:clean(r.pe) for r in x.tail(85).itertuples() if pd.notna(r.pe)}
        for r in x[x.daily8].itertuples():
            s['tf8'].setdefault(r.date,{})[k]={n:bool(f) for n,f in [('15',r.ok15),('5',r.ok5)] if pd.notna(f)}
    Path('state.json').write_text(json.dumps(s,separators=(',',':'),ensure_ascii=False,allow_nan=False))
if __name__=='__main__':build8(read8(*sys.argv[1:]))
