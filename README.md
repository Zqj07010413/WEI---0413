# CARE EXPO｜全球醫療與長照展覽情報站

手機／桌機響應式展覽網站，主題涵蓋輔具、長照、遠距醫療、智慧醫療及綜合醫療。

## 專案內容
- `index.html`, `styles.css`, `app.js`：前端網站、搜尋、地區／分類／狀態／日期篩選
- `seed-events.json`：已核對官方頁面的基本展覽資料
- `supabase/schema.sql`：雲端資料庫、公開唯讀權限
- `scripts/sync_exhibitions.py`：讀取官方網頁 Schema.org Event JSON-LD 或 RSS/Atom
- `.github/workflows/sync.yml`：每日自動排程
- `config.js`：前端 Supabase 連線設定

## 已核對的官方展覽資料
1. ATLife 2027：2027-05-13 至 2027-05-16，台灣台北。官方網站：https://www.chanchao.com.tw/ATLife/
2. Medical Taiwan 2027：2027-07-08 至 2027-07-10，台灣台北。官方網站：https://www.medicaltaiwan.com.tw/zh-tw/menu/089055A5365EB33CD0636733C6861689/info.html
3. World Health Expo Dubai 2027：2027-01-25 至 2027-01-28，阿拉伯聯合大公國杜拜。官方網站：https://www.worldhealthexpo.com/events/healthcare/dubai/
4. REHACARE International 2027：2027-09-15 至 2027-09-18，德國杜塞道夫。官方網站：https://www.rehacare.com/
5. MEDICA 2027：2027-11-15 至 2027-11-18，德國杜塞道夫。官方網站：https://www.medica-tradefair.com/
6. COMPAMED 2027：2027-11-15 至 2027-11-18，德國杜塞道夫。官方網站：https://www.compamed-tradefair.com/

以上日期以目前查到的官方公告為依據；若主辦單位變更，應以官方最新公告為準。

## 自動更新的運作方式與限制
排程每日執行，對設定的官方來源讀取 Schema.org `Event` JSON-LD 或 RSS/Atom，並以來源 ID + 活動 ID 去重後寫入資料庫。新擷取的資料預設 `draft` + `needs_review`，避免日期或活動類型判斷錯誤後直接公開。管理者核對後，可在 Supabase 將 `publication_status` 設為 `published`，並將 `verification_status` 設為 `official_verified`。

**重要限制：** 不存在一個完整、免費、合法且涵蓋全球所有醫療展覽的單一公開資料 API。不同主辦單位的網站格式不同，部分不提供 RSS/API/結構化活動日期。此專案不會猜日期，也不會把新聞稿發布日當成展期。要擴大來源，需要逐站確認授權與頁面格式，必要時增加專用 adapter。自動排程已具備，但「全世界所有展覽自動完整收錄」無法在沒有來源授權、API 金鑰及網站端部署的情況下保證。

## 上線部署（需由網站擁有者完成帳號授權）
### A. 建立 Supabase
1. 建立 Supabase 專案：https://supabase.com/
2. SQL Editor 執行 `supabase/schema.sql`
3. Project Settings → API 取得 Project URL、anon/public key、service_role key。

### B. 設定網站前端
編輯 `config.js`，填入 Project URL 與 anon/public key。`service_role` 僅供 GitHub Actions Secret 使用，絕不可寫進前端。

### C. 設定官方資料來源
1. 將 `scripts/sources.example.json` 複製成 `scripts/sources.json`。
2. 每個來源設定唯一 `id`、官方活動列表 URL、地區、國家、城市、主題分類。
3. 只有提供 RSS/Atom 的來源才填 `feed_url`；其餘填 `url`，程式會嘗試擷取 Schema.org Event JSON-LD。
4. 對未提供 JSON-LD 的官方網站，請新增專用 parser；需遵守網站使用條款及 robots.txt。
5. 新資料預設草稿，確認日期、場地、官方網址後再發布。只有來源設定 `auto_publish: true` 且來源本身提供標準 Event 日期欄位時，才會自動公開；請只對已確認可靠的主辦單位官方來源啟用。

### D. 啟用每日同步
將專案推送至 GitHub → Repository Settings → Secrets and variables → Actions，新增：
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`

GitHub Actions 每日 UTC 01:17（台灣時間約 09:17）執行，亦可在 Actions 手動觸發。

### E. 發布前端
可使用 GitHub Pages、Netlify 或 Vercel 部署靜態網站。確保 `config.js` 已設定 Supabase URL 與 anon key，並啟用 HTTPS。

## 資安與維護
- 不把 service_role key 放前端或公開 repository。
- 啟用 Supabase RLS；訪客僅可讀取 published 資料。
- 為來源設定錯誤通知、定期檢查過期／重複資料。
- 官方網站改版時需更新擷取器。
- 建議管理者定期抽查日期、場地及官方網址。
