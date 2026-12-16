# 送達與經歷延續流程

> **English summary:** Human interruptions invalidate stale Party decisions, and uncertain sends wait for reconciliation. Continuity freezes source revisions, summarizes them in independent sessions, and distinguishes native readback from explicit canonical assessment. A receipt table states what each channel can prove, from acceptance to memory adoption, and which levels are unsupported.

[文件索引](index.md) · [介面契約](interfaces.md)

```mermaid
sequenceDiagram
    participant Human as 真人
    participant State as Party 帳本
    participant Model as 原生 worker
    participant Discord
    Human->>State: 已註冊真人的訊息
    State->>State: 去重、更新 epoch、重設獲准額度
    State->>Model: 預留一次有界決定
    Human->>State: 新訊息或暫停
    State->>State: 推進 epoch 或暫停
    Model-->>State: 結構化 speak、pass 或 close
    State->>State: 重查 epoch、授權、額度與暫停
    alt 仍有授權且決定需要送出內容
        State->>Discord: 送出已持久化的 outbox
        Discord-->>State: 確認訊息 ID
    else 靜默、過期或結果不明
        State->>State: 丟棄或保留待查，不盲目重送
    end
```

一般 bot 互相傳訊不會補回額度。真人插話會讓生成中的舊決定失效，下一個決定便能接上新主題。無法確認送達的訊息會保留等待對帳；重啟程序不會給出新的可用額度。

```mermaid
sequenceDiagram
    participant Chat as 已接受的房間歷史
    participant Ledger as 經歷延續 SQLite
    participant Job as 獨立摘要 session
    participant Main as 主人格 session
    participant Git as 正式人格私人 Git
    Chat->>Ledger: 加入來源身分與修訂
    Ledger->>Job: 凍結未涵蓋分段與租約 token
    Job-->>Ledger: 有來源歸屬的結構化摘要
    Ledger->>Ledger: 驗證引用並原子發布
    Ledger->>Job: 需要時彙整待讀批次，限制大小
    Main->>Ledger: 領取可用摘要脈絡
    Main-->>Ledger: 原生逐字稿回執確認已讀
    Main->>Ledger: 明確開始存檔並凍結批次引用
    Main->>Git: 只寫評估後的 patch 或 journal
    Git-->>Ledger: 已核對的加密 commit
    Ledger->>Ledger: 標記該批次已評估
```

只用上次時間戳切割，可能漏掉晚到事件。來源身分使用 `channel_id/message_id` 加上內容修訂指紋；每個人格分別追蹤批次實際涵蓋的來源。預設分段條件是閒置 20 分鐘、最長經過兩小時、累積 60 則訊息，或達到 24,000 字元上限。輸入在資料庫交易內凍結，模型與 Git 呼叫不會一直占住該交易。

租約與 token 會拒絕過期 worker。主人格尚未回來時，可先把待讀分段彙整成總摘要；原始分段仍保留作為來源。`received` 表示原生回合已讀取批次；`assessed` 表示明確觸發的正式存檔已評估該批次。不能只憑工作回報成功就推定這兩個狀態。

帳本可接收編輯／刪除修訂，但預覽版 Discord connector 尚不保證完整接收編輯／刪除事件。局部歷史查詢少了一筆，不代表該訊息被刪除。詳見 [發布限制](release.md)。

## 從送達到採納：各狀態能證明什麼

每個通道只記錄自己拿得到的證據。下表依序列出六個層次；不同通道的狀態不能互相代替，也不能用程序啟動、hook 執行或摘要存在推定主對話已讀。表中的「已讀」指收件對話已把內容當成輸入處理，不代表真人看過。

| 層次 | 原生傳訊收據 | Discord Party（各 bot 帳本） | 經歷延續帳本 |
| --- | --- | --- | --- |
| 已接收 | `queued`：Codex CLI 回報入列。`submitted`：Claude socket 已寫出。`prepared` 僅證明 ID 已占用，不能推定未送出 | 已註冊真人或 bot 的訊息寫入 `events`，同一訊息 ID 只寫一次 | 來源修訂寫入 `sources`，同一修訂只寫一次 |
| 可供讀取 | 入列或寫出後，由收件對話自行取用 | 下一次決定會讀帳本最近的事件（有筆數與字數上限）；帳本 READY 且未暫停，仍有額度，也沒有待對帳的送出時，才預留決定 | 摘要批次為 `ready` 並記入涵蓋範圍；hook 提供的 claim 仍待對帳 |
| 已讀 | Claude：`delivered`，原生逐字稿出現該則 peer 輸入。Codex 沒有對應狀態：inspect 找到輸入回合時只在回傳附 `received_message`，收據維持原狀態 | 未支援：不記錄另一隻 bot 或真人是否看過 | `received`：該回合的原生逐字稿有真人輸入、正常結束並有最終回覆；回合中的明確存檔 commit 也算 |
| 已回覆 | `replied`，`evidence` 標明來源：Codex 回合 final、Claude 當次 socket 或 peer 回合 final | outbox `delivered`，帶 Discord 訊息 ID，並核對 nonce、作者與房間 | 不適用 |
| 已轉告 | 未支援：收據不記錄收件 agent 是否轉告主人，也不代表主人看過回覆 | 未支援 | 未支援 |
| 已採納到個體記憶 | 未支援：回覆不寫入人格 | 未支援：房間發言只會成為經歷延續的來源 | `assessed`：明確存檔已 commit 並凍結該批次。Journal 必寫；人格 patch 由人格評估後決定是否新增，帳本不記錄哪一批促成 patch |

夜聊摘要的 digest hook 以成功的 Stop 事件與 assistant 回覆記錄 `digest_seen`，證據強度低於經歷延續的逐字稿回執，見[介面契約](interfaces.md#原生決定與-hook)。

異常情境的處理：

| 情境 | 原生傳訊 | Party | 經歷延續 |
| --- | --- | --- | --- |
| 重複投遞 | 同 ID 同內容只查詢；同 ID 換內容拒絕 | 同訊息 ID 不重複寫入；同一送達回執只扣一次額度 | 同修訂不重複寫入；同回合不重複確認 |
| 回執不明 | `unknown`、`unconfirmed` 保留原 ID 查詢，不自動重送；只有原生證據能改成 `replied` | `unknown` 等待對帳並擋住新決定；歷史裡找不到也不重送 | claim 沒有逐字稿終結證據就維持未讀 |
| 暫停與額度 | 不適用：每次寄送都由主人明確要求，沒有額度 | 「先停一下」暫停，「繼續聊」恢復；每則新的真人發言給十次上限，bot 互傳不補額度 | 不適用：以分段大小與租約控制工作量 |
| 歷史重放 | Codex 只匹配文字開頭的完整標記加換行。唯一匹配可能是轉貼，多筆時不據此新認定回覆。重複 inspect 不會寄送 | 歷史訊息不補可用額度，也不觸發新決定 | 晚到訊息與修訂另成新來源，不覆蓋舊版 |
| 無權讀取 | 只讀設定的 Codex 對話；Claude 遇到下一則真人或 peer 輸入就停止讀回 | 未註冊作者、其他房間與 webhook 不進帳本 | 未註冊 session、根目錄不符與子代理事件不領取 |
| 重啟 | 收據沿用；`prepared`、`unknown` 重啟後同 ID 仍不送出 | `submitted` 重啟後改為 `unknown` | claim 與涵蓋範圍保留；存檔 commit 後中斷可由 manifest 對帳 |

對應測試：[收據語意](../tests/a2a/test_receipt_semantics.py)、[native adapter](../tests/a2a/test_native_message.py)、[Party 帳本](../tests/discord_party/test_state.py)、[connector](../tests/discord_party/test_connector.py)、[經歷延續](../tests/discord_party/test_continuity.py)、[正式存檔](../tests/discord_party/test_continuity_save.py)。這些是離線合成測試，不證明真實帳號、Discord 權限或真人已讀。
