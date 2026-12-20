from evalstudy import *
import hashlib
def dump(name,x):
 Path(name).write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')))
def fmt(n):return '—' if n is None or pd.isna(n) else f'{n:.2f}'
def table(cols,rows):
 return '\n| '+' | '.join(cols)+' |\n|'+'---|'*len(cols)+'\n'+''.join('| '+' | '.join(str(z) for z in row)+' |\n' for row in rows)+'\n'
def block(q):
 # Resample calendar months as groups, retaining contemporaneous and repeated signals.
 rng=np.random.default_rng(28)
 z=q.groupby(q.date.str[:6]).short.agg(['sum','size']).values
 a=z[rng.integers(0,len(z),(4000,len(z)))].sum(1)
 return list(np.percentile(a[:,0]/a[:,1],[2.5,97.5]))
def exittrial(q):
 ret=[];unknown=0
 for r in q.itertuples():
  x=book[r.k];i=r.age;p=x.xo.iloc[i+1]
  for b in x.iloc[i+1:i+6].itertuples():
   sl,tp=p*770/752,p*723/752
   if b.xo>=sl or b.xo<=tp:exit=b.xo;break
   if b.xh>=sl and b.xl<=tp:unknown+=1
   if b.xh>=sl:exit=sl;break
   if b.xl<=tp:exit=tp;break
  else:exit=b.xc
  ret.append((1-exit/p)*100-.785-3*((pd.Timestamp(b.date)-pd.Timestamp(x.date.iloc[i+1])).days+1)/365)
 return [len(ret),unknown,fmt(100*np.mean(np.array(ret)>0)),fmt(np.mean(ret))]
W=test[test.pwarn>=90]
s0=trade(test,'short',0);s1=trade(test,'short',chosen['short']);l1=trade(test,'long',chosen['long'])
v1=trade(validation,'short',chosen['short'])
print('base / cut',stats(s0),stats(s1),block(s1),chosen,exittrial(s1))
perf=[];ledger=[]
for yr,q in [(2025,validation),(2026,test)]:
 for side in ['short','long']:
  for level in levels:
   u=trade(q,side,level);m=stats(u,side)
   perf.append([yr,side,level,len(u),*[fmt(z) for z in m[1:5]],int(u.blocked.sum())])
   if level==chosen[side]:
    order=u[['k','date','exit','p'+side,'gross',side,'blocked']].copy()
    order['entry']=u.index.map(lambda i:y.loc[i+1,'date'])
    order['side']=side;order.columns=['code','signal','exit','score','stock_return_pct','net_pct','flat_bar','entry','side']
    ledger.append(order)
pd.concat(ledger).sort_values(['signal','code']).round(5).to_csv('trades.csv',index=False)
w.to_csv('waves.csv',index=False)
for i in range(0,len(names),8):
 keys=list(names)[i:i+8]
 dump('series%02d.json'%(i//8),{k:raw[k] for k in keys})
 for k in keys:lines[k]['file']='series%02d.json'%(i//8)
for k,r in lines.items():
 r['hist']=[[e['date'],e['i'],e['price'],int(e['drop']),e['lead']] for e in waves if e['k']==k]
 r['pending']=[b.date for b in book[k].tail(10).itertuples() if b.new and book[k].xh.iloc[b.age+1:].max()<=b.xh or b.new and b.left==0]
 r['testN']=int(sum(s1.k==k));r['testWin']=rr(100*(s1[s1.k==k].short>0).mean(),1)
 r['testMean']=rr(s1[s1.k==k].short.mean(),2)
dump('snapshot.json',dict(rows=lines,order=list(names),chosen=chosen,cut='2026-12-18',waves=len(w),full=len(full),train=coef,features=Z,performance=perf))
def window(k,i):
 x=book[k];s=x.iloc[i-60:i+61].copy();s.index=range(-60,61)
 s['move']=(s.xc/s.xc.loc[0]-1)*100;s['relret']=s.move-(s.idx/s.idx.loc[0]-1)*100
 return s[['move','relret','rsi','vr','b5','ff','tt','mg','borrow','big']]
series={};profile=[];comp=[]
for flag in [True,False]:
 g=full[full['drop']==flag];t=pd.concat([window(r.k,r.i) for r in g.itertuples()])
 p=t.groupby(level=0).median();n=t.groupby(level=0).count()
 for j in [-60,-20,-10,-5,-3,-1,0,1,3,5,10,20,40,60]:
  profile.append(['急跌' if flag else '其餘',j,*[fmt(v) for v in p.loc[j]],n.loc[j,'borrow'],n.loc[j,'big']])
 for j in [-5,-1,0,5,20,60]:
  comp.append(['急跌' if flag else '其餘',j,*[fmt(p.loc[j,v]) for v in ['move','relret','rsi','vr','ff','tt','mg']]])
 series[str(int(flag))]=p['move'].round(3).tolist()
print(comp)
dump('profile.json',series)
tcols=['組別','日','股價%','超額pp','RSI6','量比','乖離5%','外資','投信','融資','借賣','千張4週pp','借賣N','千張N']
yearly=[]
for yr,df in [('2025',v),('2026',y)]:
 q=df[df.valid&df.near&df.date.str.startswith(yr)&(df.end<=yr+'1231')&df.end.notna()]
 for l in [0,90,95]:
  z=q[q.pwarn>=l];yearly.append([yr,l,len(z),int(z.warn.sum()),fmt(z.warn.mean()*100),fmt(100*z.warn.sum()/q.warn.sum())])
lead=w[(w.date>='20260101')&w['drop']].lead
print('lead',len(lead),lead.notna().sum(),lead.median(),yearly)
sub=s1[~s1.blocked]
grouped=[]
for group,u in [('全部',s1),('剔除進出一價日',sub),('同時預警',trade(W,'short',chosen['short'])),('多加0.5百分點成本',s1.assign(short=s1.short-.5))]+list(s1.groupby(s1.date.str.slice(0,6))):
 grouped.append([group,len(u),*[fmt(v) for v in stats(u)[1:5]]])
per=[]
for k,r in lines.items():
 q=w[w.k==k]
 rows=s1[s1.k==k]
 per.append([k,r['name'],r['start'],r['n'],len(q),len(full[full.k==k]),int(q['drop'].sum()),len(rows),fmt(r['testWin']),fmt(r['testMean']),fmt(r['warn']),fmt(r['short']),fmt(r['long'])])
def summary():
 base=stats(s0);m=stats(s1);test_ci=block(s1)
 return f"""# 多空訊號邏輯、權重與資料範圍

[開啟橫軸個股燈號](https://pc007ya.github.io/TAIEX-LeverageX2/signals/) · [每波高點 CSV](waves.csv) · [進出場紀錄 CSV](trades.csv) · [模型與參數](snapshot.json)

**資料日 2026-12-18，固定研究快照。** 研究重點是分開檢驗提前預警與交易。2026 年相同近高區條件下，篩選使五日空單勝率由 {fmt(base[1])}% 變為 {fmt(m[1])}%，平均淨報酬由 {fmt(base[2])}% 變為 {fmt(m[2])}%。平均仍為負，空方燈號僅供觀察。2025 年調參期的篩選也未改善平均淨報酬，沒有跨年穩定證據。

## 一、範圍與價格處理

- 固定採 2026-12-18 上市市值前百，以證交所發行股數乘收盤價排序，排除金融、中租與近 60 日年化波動低於 30% 者。沿用既有 76 檔，未按歷年成分重建。選股存在期末存活偏差及波動篩選偏差，無法當成當時可投資的全市場績效。
- 2023-12-19 至 2026-12-18 共 727 個大盤交易日，54,150 筆股票日線。從 2023-08-01 取得暖機資料共 61,098 筆。停牌與未上市日不補值，日序按各股實際交易日。上市前資料不倒填。
- 價格以除權息前收盤除以參考價連乘，休市順延下一交易日。國巨 2025-08-25 一拆四、康霈 2025-07-21 一拆十，群創 2024-08-26 減資以 (14.55−1.2)/0.88 銜接。上述變更與緯穎 2026-09-02 大幅除權後，量比暫停 20 日，五日籌碼變動暫停 5 日。調整價比率是近似總報酬，未模擬每次權息的實際補償。
- 來源為 [富邦證券行情](https://fubon-ebrokerdj.fbs.com.tw/z/BCD/czkc1.djbcd?a=2330&b=D&c=1000) 的日開高低收、成交張、融資融券和三類法人整張資料。[證交所收盤行情](https://www.twse.com.tw/zh/trading/historical/mi-index.html) 在含暖機 594 日的 44,224 筆重疊期四價一致。12/18 另核對 76 檔融資、外資、投信與交易所，整張取整有差異。大盤為 [FinMind](https://finmind.github.io/tutor/TaiwanMarket/Technical/) 的 TAIEX 價格指數。[除權息](https://www.twse.com.tw/rwd/zh/exRight/TWT49U?startDate=20240101&endDate=20241231&response=json)。
- [借券賣出餘額](https://www.twse.com.tw/zh/trading/margin/twt93u.html) 來自證交所近 61 日及 [FinMind](https://finmind.github.io/tutor/TaiwanMarket/Chip/) 可用的 43 檔長期資料。集保逾千張以 [歷史週資料](https://cyclesinvest.com/tdcc_holders.php?stock=2395) 自 2025-07-18 起算四週差，延後一個交易日，期末對照 [集保](https://www.tdcc.com.tw/portal/zh/smWeb/qryStock)。兩項只列於剖面，各期樣本不一，未投入訓練。融券與借券賣出分開。康霈借賣資料不足，當前燈號留空。

## 二、每一波的定義與交叉分析

盤中高點嚴格超過之前 20 日最高，且後十日沒有更高價，才記為波峰 T。後十日任一收盤低於或等於 T 盤中高價的 90% 即標「急跌」。其餘波峰可能晚於十日才修正。這個定義排除未創 20 日新高的次級反彈。後十日未走完者一律不列確認樣本。

共 {len(w)} 波，{int(w['drop'].sum())} 波急跌。{len(full)} 波具有完整 121 日，包含 {int(full['drop'].sum())} 波急跌。另有 {int((w.pre<60).sum())} 波前段不足、{int((w.post<60).sum())} 波後段不足，保留實際觀察值，排除於組間中位數比較。時間窗可能重疊，同日多股受共同行情影響。

表內為完整窗口的逐項中位數。股價以 T **收盤** 歸零，負日為該日前價格相對 T 的差異。超額為個股減加權同一基準報酬。外資、投信是五日淨買張數除五日成交張數，融資、借賣是五日餘額變動除五日成交張數，均為 %。千張採四週占比增減百分點。借賣及千張的 N 為各列可用筆數。
""" + table(tcols,profile)
def analysis():
 ci=block(s1); m=stats(s1)
 p=summary()+f"""
高點前一天，急跌組的 RSI6 中位數 76.55、量比 1.35，其他組為 71.86、1.21。較明顯的差別還包括外資五日淨買占量較低（4.99% 對 8.33%），融資五日變動占量偏高（+0.24% 對 −0.30%）。兩組當時外資都仍是淨買，不能用賣超當必要條件。高點日前五天 RSI 幾乎相同。這些是事後對齊的敘述，無法直接拿來判斷今天是 T−1。

## 三、如何提前預警

每日收盤獨立計算訊號。當收盤距含當日的 20 日最高價不超過 8%，才評估預警及空方，兩者各有模型。預警的目標為未來 1 至 5 日有沒有一個上述急跌波峰，當天見頂不算提前。為等待第 5 日之後的十日結果，每年尾端預留 15 日。預警分數達訓練分數第 90 百分位亮黃燈。這是固定研究門檻，95 只看敏感性。
"""
 p+=table(['年','門檻','股日','命中股日','精確率%','正例股日召回%'],yearly)
 p+=f"""
2026 年在結果已完整的 {len(lead)} 個急跌事件中，{int(lead.notna().sum())} 個在 T−5 至 T−1 之間出現過至少一次警報，命中者最早警報中位提前 {int(lead.median())} 日。這是逐波覆蓋率，涵蓋年內確認的波峰，年初只採 2026 年內訊號。上表逐日計算，單一事件可對應多日，且要求訊號後完整 15 日。2,379 個警報股日只有 698 個命中，誤報 {2379-698} 個。兩種分母不可互換。最新警示沒有拿未來行情補驗。

## 四、訓練、權重及燈號

三個分開的 L2 邏輯迴歸，C=0.03。第一輪從 2023-12-19 起，留足 15 個交易日且標籤成熟於 2024 年底前，2025 驗證。多空分別從 70、80、90、95 百分位選驗證期至少 100 筆且平均淨報酬最高者。空方即使最佳門檻仍虧損，故僅列研究。第二輪依相同方式訓練到 2025 年底，固定門檻評估 2026 年，不以 2026 年挑門檻。此為歷史時間切分，未經真實前瞻交易。2026 年評估與 12/18 看板使用相同模型。

對每個特徵用訓練平均及樣本標準差轉 Z 值，截至 ±3。原始分數為截距加下表係數乘各 Z 值的總和。顯示值為訓練分數小於或等於當前分數的百分比，**不是勝率**。正係數提高對應目標分數。欄位彼此相關，係數不代表因果。完整數值見 snapshot.json 的 train，模型可由 model.py 重算。
"""
 p+=table(['模型','訓練股日','最後訊號日','正例%','門檻'],[[n,coef[t]['n'],coef[t]['end'],fmt(100*coef[t]['share']),chosen.get(t,90)] for t,n in [('warn','預警'),('short','空方'),('long','多方')]])
 p+=table(['標準化特徵','預警','空方','多方'],[[z]+[f"{coef[t]['b'] if i<0 else coef[t]['w'][i]:+.5f}" for t in ['warn','short','long']] for i,z in enumerate(['截距']+Z,-1)])
 p+="""
- RSI6 採 Wilder 平滑，乖離為收盤除均線減一。波動採 20 日報酬樣本標準差，不年化。量比為當日除前 20 日均量，收盤位置及上影以日振幅為分母。振幅與跳空以調整前一日收盤為分母。市場廣度採有月線的名單成員。
- 暖色代表多方分數達 95，綠色代表空方研究達 90，黃色代表風險或分歧。預警與多方同亮代表短線仍有上漲動能但也可能接近波峰。兩者時間與目標不同，保留衝突。灰色為中性、未達門檻或超出適用範圍，缺資料用破折號。
- 個別指標燈只說明方向，未重複加分。近六日最後一次創高日收在振幅下三分之一列弱收，當前以收盤對照該日低點、最新五日線。這裡不另要求低於 VWAP。RSI6 ≥80、五日乖離 ≥10%、量比 ≥1.5 標記偏熱或放量。法人正負看五日淨買，融資、借賣及大戶為增減提示。分歧、預警、過熱皆不等同空方進場。

## 五、可交易性檢驗

收盤訊號後次日開盤進，第五個交易日收盤出。每股每方向分開模擬，持有期間不重複開單，出場當晚可再產生訊號。基準組使用相同日程，空方只要求位於近高區，多方不設近高限制。各組起始日會因篩選而不同。兩個方向不能相加為投資組合。單位為每筆占進場名目的百分比。

淨報酬 = 方向 × 股票還原報酬 − 0.785 個百分點 − 空單借券成本。成本假設包含單邊手續費 0.1425%、賣出稅 0.3%、單邊滑價 0.1%，按初始名目估算。借券年費假設 3% 按含首尾曆日 / 365，實際費率依券源而異。[證交所費稅](https://accessibility.twse.com.tw/zh/about/company/guide.html) · [借券費](https://www.twse.com.tw/zh/products/sbl/qa.html)。保留一價日理論成交並另做敏感性比較，不事先偷看出場日剔除失敗案例。未驗證逐筆券源、限空、追繳、強制回補、成交排隊與資金容量。
"""
 p+=table(['年份','方向','門檻','筆數','勝率%','平均%','中位%','最差%','進出一價筆數'],perf)
 p+=f"""
### 空方檢查

2026 年空方獲利 {int((s1.short>0).sum())} 筆，獲利交易平均 {fmt(s1.loc[s1.short>0,'short'].mean())}%，其餘平均 {fmt(s1.loc[s1.short<=0,'short'].mean())}%。對訊號月份為單位有放回重抽 4,000 次，平均報酬的 2.5 到 97.5 百分位為 {fmt(ci[0])}% 到 {fmt(ci[1])}%。月份數少，不能據此確認穩定獲利。勝率提高仍不足以抵銷單筆虧損。

沿用先前研華第一段的相對距離（停損 770/752，停利 723/752），檢查同一批進場，最長五日。跳空越界以開盤計，同日雙觸採先停損，時間提早退出也不額外開倉。這是事後壓力測試，沒有用來調整分數。
"""
 p+=table(['期間','筆數','雙觸','勝率%','平均淨報酬%'],[['2025',*exittrial(v1)],['2026',*exittrial(s1)]])
 p+=table(['分組或訊號月','筆數','勝率%','平均%','中位%','最差%'],grouped)
 p+="""
## 六、逐股樣本、交易及最新分數

最右三欄為訓練分位，分母是訓練股日。勝率及均值針對 2026 年空方測試，少量交易不可外推。波峰與急跌為三年全期。
"""
 p+=table(['代號','股票','首日','日數','波峰','完整','急跌','空筆數','勝率%','均值%','預警','空','多'],per)
 p+="""
## 七、檔案及重算

- waves.csv 保留每波代號、日期、序號、急跌、盤中高價、RSI6、十日最低收盤相對盤高%、最早提前日、前後可用日數，以及各日相對 T 收盤的還原報酬%。lead 只記錄 2026 年觸發，其他留空。
- trades.csv 為 2025 驗證、2026 測試的兩方向選定門檻交易，含進出日期、分數、股票原方向報酬、淨報酬及一價標記。個股路徑存於 series00 至 series09 的 JSON，分組按需載入。各列依序為日期、以期末為 100 的還原收盤指數、加權、RSI6、量比、外資與投信五日淨量比、融資與借賣五日變動量比、千張四週百分點變動。
- 本頁是靜態研究快照，無即時報價或自動交易。資料表與腳本同版。使用 Python、pandas 2.2.3、scikit-learn 1.8.0、NumPy 與 threadpoolctl。在 signals 目錄執行 `python build.py 路徑/matrix.csv`。輸入需自行從上述來源備妥，未散布原始券商資料。依 universe.json 排序後逐股按日遞增，k 代號、date 用 YYYYMMDD、o h l c 原始四價、v 成交張、m 融資張、s 融券張、f t d 外資投信自營整張淨買、factor 當日除權息銜接倍數（一般為 1）、sold 借券賣出餘額張、big 落後一期交易日的千張四週百分點變動、idx 加權收盤。不可把未知資料填 0。
"""
 return p
Path('README.md').write_text(analysis())
