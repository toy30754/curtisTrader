# 每日美股報告

靜態網站：首頁列出 `reports/` 裡的每日報告，新到舊排列。

## 發布新報告

1. 新增 `reports/YYYY-MM-DD.html`。同一天若已有檔案，改用 `reports/YYYY-MM-DD-HHMMSS.html`。
2. 報告請包含 `<title>`；建議加上 `<meta name="description" content="…">`。沒有 description 時，首頁會改用預設摘要。
3. 提交並推送到 `main`。只需新增報告檔，不必手改 `index.html`。
4. GitHub Actions 會自動重建首頁，並在報告頁加上「← 返回文章列表」。請確認儲存庫的 Actions 具有寫入權限。

本機預覽可執行：`python3 scripts/build_index.py`

## Cloudflare Pages

連結此 GitHub 儲存庫後，使用下列設定：

| 項目 | 值 |
| --- | --- |
| 正式分支 | `main` |
| Framework preset | None |
| Build command | 留空 |
| Build output directory | `/` |
| Root directory | 留空（儲存庫根目錄） |

不必新增 Wrangler 設定。部署完成後，之後只要 `main` 有新提交就會自動再部署。

## 若改用 Workers Builds

Worker 名稱：`curtistrader`  
Build command：留空  
Deploy command：`npx wrangler deploy --name curtistrader --compatibility-date 2026-12-30 --assets .`
