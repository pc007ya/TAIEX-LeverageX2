# 模擬單日結

資料只包含模擬部位。三個獨立帳戶從 2026-12-20 各 1,000 萬元開始。金額用新台幣元，日期使用台北當地 YYYY-MM-DD。先讀取最新帳本，再將帳本和新計畫一起提交。禁止改寫已發布的進場計畫。遇並行更新先合併最新變動，不能強制推送。

## ledger.json

- history 依日期升冪，每列為 [日期, A淨值, B淨值, C淨值]，每個交易日僅一列。累積淨值含未實現市值變動並扣除已發生的成本，無法核實填 null，核實後補值。週五週結不多加一列。不得填入目標淨利或虛擬走勢。
- plans 是已發布計畫日期的升冪陣列。reviewed 為最後核對日期。
- holdings 僅保留實際模擬成交後仍持有的部位。每筆為 {strategy,code,name,side,lots,entry,target,stop,opened,deadline,reason}。strategy 使用 A、B、C，side 使用中文方向，lots 是剩餘張數，target 文字列出各剩餘停利價格和張數，deadline 列到期日時間。
- results 保留按原計畫日期、策略和代號識別的成交摘要陣列。每筆為 {plan,strategy,code,status,net,note}。net 是該筆累計已實現淨損益，note 簡述實際進出時間、價量、費用或未成交原因，續抱時更新同一筆，避免重複。pending 為 {strategy,note} 的陣列，列出待核事項，核實後清除。

## plans/YYYY-MM-DD.json

依照首輪計畫格式。date 為進場日，weekEnd 取該週實際最後開市日，reference 為資料日期，outlook 說明隔日方向與風險。rules 可提供各策略當日確認條件文字。carry 可提供各策略前期仍占用的 [多方金額,空方金額]，不含新單。A、B、C 各自的陣列每一列依序為 [代號字串,名稱,類型,前收,張數,進場,第一目標,第二目標或null,停損,個別理由]。類型 D+、D-、W+、W- 對應當沖多、當沖空、週多、週空。張數為 0 表示僅觀察。各策略各自同日同股只能出現一次，前期續抱的股數不再列為新單。三策略都要核對資金、持倉、停損、可交易性。執行 node simulation/verify.mjs 檢查資料與首輪試算。
