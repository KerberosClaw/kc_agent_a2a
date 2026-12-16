# 文件索引

> **English summary:** Start here to find architecture, installation, operations, contracts, privacy, and verification guides. Technical pages use Traditional Chinese prose with English summaries; code remains the authority for behavior.

[English README](../README.md) · [正體中文 README](../README_zh.md)

這裡是維護交接的入口。行為以程式碼為準，文件說明契約與操作後果。各頁使用 Markdown、repo 相對連結及 Mermaid 圖表；技術文件以正體中文為正文，開頭附英文摘要，獨立英文 README 除外。

| 想了解的事 | 閱讀文件 |
| --- | --- |
| 元件如何組成系統 | [架構](architecture.md)與[流程](flows.md) |
| 如何傳訊與移轉舊紙條 | [原生傳訊](native-messaging.md)、[移轉](native-migration.md) |
| 哪個狀態能證明送達、已讀、回覆或採納 | [送達到採納對照](flows.md#從送達到採納各狀態能證明什麼) |
| 如何安裝隔離的預覽環境 | [安裝](installation.md) |
| 如何操作、停止、診斷及復原 | [維運](operations.md)與[選用故障通知](watchdog.md) |
| 如何按需查生活資料、自己的相處史與夜聊 | [共享脈絡](context.md) |
| 哪些地方呼叫模型、model／effort 從哪裡來 | [模型呼叫盤點](model-calls.md) |
| SQLite 結構與產物由誰管理 | [資料模型](data-model.md)與[schema 附錄](schema.md) |
| 如何整合 client 或 hook | [介面契約](interfaces.md) |
| 如何接上原始人格／poke 專案 | [整合](integration.md) |
| 隱私與模型能力的邊界 | [隱私](privacy.md)與[安全問題回報](../SECURITY.md) |
| 如何重現驗證 | [測試](testing.md) |
| 預覽版提供哪些能力與承諾 | [發布範圍](release.md)、[版本紀錄](../CHANGELOG.md) |
| 如何參與開發 | [貢獻指引](../CONTRIBUTING.md)、[agent 維護指引](../AGENTS.md) |

新維護 session 先讀本頁、受影響的契約，再讀實作與測試。新增文件時，同時更新入口與返回連結。Runtime 檔案、對話逐字稿、原始人格包、憑證及本機審查證據都不屬於本庫。
