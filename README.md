# 每日美股報告

靜態網站：首頁列出 `reports/` 裡的每日報告，新到舊排列。

## 發布新報告

1. 新增 `reports/YYYY-MM-DD.html`。同一天若已有檔案，改用 `reports/YYYY-MM-DD-HHMMSS.html`。
2. 報告請包含 `<title>`；建議加上 `<meta name="description" content="…">`。沒有 description 時，首頁會改用預設摘要。
3. 提交並推送到 `main`。只需新增報告檔，不必手改 `index.html`。
4. Cloudflare Workers Builds 會執行 `npx wrangler deploy`。Wrangler 會先重建 `dist/`，掃描全部報告、產生首頁，並在報告頁加上「← 返回文章列表」。

本機預覽：`python3 scripts/build_index.py --out dist --inject-back-links`

## Cloudflare Workers Builds

Worker 名稱：`curtistrader`  
正式分支：`main`  
Build command：留空  
Deploy command：`npx wrangler deploy`

`wrangler.toml` 已設定 `name = "curtistrader"`，並以 `./dist` 作為靜態資源目錄。不必改儀表板設定。

## 若改用 Cloudflare Pages

正式分支 `main`，Build command 填 `python3 scripts/build_index.py --out dist --inject-back-links`，Build output directory 填 `dist`。
