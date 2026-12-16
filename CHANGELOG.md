# 版本紀錄

> **English summary:** The initial MIT technical preview provides notes, bounded night chat, two-bot Party, and experience continuity. Subsequent documentation corrections do not change the runtime or the original release tag.

[文件索引](docs/index.md)

## v0.3.0-alpha.1

Phase 1 改為原生傳訊：既有 Codex queue 與實驗 Claude peer adapter、通用對象設定、自動 request ID、去重／回覆查詢及明確舊紙條移轉。拆出夜聊角色常數與 continuity 原生歷史 reader，保留夜聊／Party 行為。原生傳訊不安裝 hook；即時脈絡交接不在此次範圍。

## 未發布

- 新增[送達到採納對照](docs/flows.md#從送達到採納各狀態能證明什麼)，分開列出原生傳訊、Party 與經歷延續各狀態能證明的層次，標明已轉告、主人已讀與記憶採納哪些未支援。
- 新增收據語意回歸測試：Codex 入列、輸入回合與回覆分開，傳輸前停止的收據重跑不補送，重啟後同 ID 不重送。程式行為不變。
- Codex 入列改用設定的 `codex_home`（子程序的 `CODEX_HOME`／`CODEX_SQLITE_HOME`），不再沿用寄件端環境，避免身分檢查與入列落在不同的資料目錄。
- Continuity helper 拒絕存檔時附上固定原因字串，人格能自行修正；其他例外仍只印類別名稱。
- 補上 helper 不能用時的手動存檔備案說明。

## 0.2 發布後文件補充（2026-09-26）

- 新增[模型呼叫盤點](docs/model-calls.md)，說明設定來源、背景工作及快取／額度的邊界。
- 補上沒有回覆的診斷順序、原生 CLI／結構化格式相容、日期與查詢脈絡、空接力抑制及人工隱私驗收。
- 修正 Party action 列舉與共享脈絡的呼叫次數描述；程式、設定及既有發布標籤不變。

## 0.2.0-alpha.1

- Party 改為按需呼叫唯讀 MCP，搜尋已核准人物／生活圈與經審查的生活、相處資料。
- 既有 continuity worker 整理共同日記和各自 journal；保留來源引用、版本與各人格邊界。
- 同場夜聊增加共同 recap，保留各自署名觀點；未同步發布外部 Poke adapter。
- 簡短回覆、真人要求展開時放寬，抑制重複／無新資訊接力，改善即時搜尋和夜聊日期選擇。
- 強化摘要 JSON 解析、夜聊拒絕回應的有限恢復；新增可選 macOS watchdog 與外部通知器契約。
- 保留公開版固定槽位、可設定模型、外部 runtime、離線示範與選用資料來源。
- 補齊[啟用流程](docs/context.md)、[維運](docs/watchdog.md)、[發布驗證](docs/verification-v0.2.md)與回歸測試。

## 0.1 發布後文件修正（2026-09-12）

- 技術文件改為英文摘要搭配正體中文正文，保留獨立英／中文 README。
- 維護與貢獻指引補上語系規則。程式、設定、SQL 與既有發布標籤不變。

## 0.1.0-alpha.1

首次以 MIT 授權公開機制原始碼的技術預覽版：紙條、有限額度的夜聊、雙 bot Discord Party、增量經歷讀回，以及明確觸發的正式人格存檔／核准共享視圖更新。包含虛構設定、離線示範、有交叉連結的 Markdown／Mermaid 文件與離線 CI。

不含真實人格、私人對話歷史、本機部署設定或憑證。真實環境相容性與操作限制見 [發布範圍](docs/release.md)。
