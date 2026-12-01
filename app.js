const $=id=>document.getElementById(id);
const cfg=window.APP_CONFIG||{};
let events=[];
const categories=["輔具","長照","遠距醫療","智慧醫療","綜合醫療"];
function esc(v=""){return String(v).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function dateStatus(e){
 const today=new Date().toLocaleDateString("en-CA",{timeZone:"Asia/Taipei"});
 if(e.end_date<today)return ["ended","已結束"];
 if(e.start_date<=today&&e.end_date>=today)return ["ongoing","展覽中"];
 return ["upcoming","即將舉辦"];
}
function fmtDate(d){if(!d)return "日期待確認";const [y,m,day]=d.split("-");return `${y}/${m}/${day}`}
function card(e){
 const [status,label]=dateStatus(e);
 return `<article class="card">
  <div class="tags"><span class="tag">${esc(e.region||"國際")}</span><span class="tag">${esc(e.category||"綜合醫療")}</span><span class="tag status ${status}">${label}</span></div>
  <h3>${esc(e.title)}</h3>
  <div class="meta">📅 ${fmtDate(e.start_date)} – ${fmtDate(e.end_date)}<br>📍 ${esc([e.country,e.city,e.venue].filter(Boolean).join("・")||"地點請見官方公告")}</div>
  <p class="description">${esc(e.description||"請至主辦單位官方網站查看詳細資訊。")}</p>
  <div class="card-bottom"><span class="source-state">${e.verification_status==="official_verified"?"✓ 官方資料已核對":"來源資料待確認"}</span><a href="${esc(e.official_url||e.source_url||"#")}" target="_blank" rel="noopener noreferrer">官方展覽資訊 ↗</a></div>
 </article>`;
}
function render(){
 const q=$("keyword").value.trim().toLocaleLowerCase();
 const region=$("region").value,category=$("category").value,status=$("status").value;
 const from=$("from-date").value,to=$("to-date").value;
 const rows=events.filter(e=>{
  const st=dateStatus(e)[0],search=[e.title,e.country,e.city,e.venue,e.description].join(" ").toLocaleLowerCase();
  return (!q||search.includes(q))&&(!region||e.region===region)&&(!category||e.category===category)&&(!status||st===status)&&(!from||e.end_date>=from)&&(!to||e.start_date<=to);
 }).sort((a,b)=>a.start_date.localeCompare(b.start_date));
 $("cards").innerHTML=rows.length?rows.map(card).join(""):`<div class="empty"><strong>沒有符合條件的展覽</strong><br>請調整搜尋或篩選條件。</div>`;
 $("result-count").textContent=`找到 ${rows.length} 筆展覽`;
 $("stat-total").textContent=events.length;
 $("stat-upcoming").textContent=events.filter(e=>dateStatus(e)[0]==="upcoming").length;
 $("stat-domestic").textContent=events.filter(e=>e.region==="國內").length;
}
async function load(){
 $("year").textContent=new Date().getFullYear();
 if(cfg.SUPABASE_URL&&!cfg.SUPABASE_URL.includes("YOUR_")&&cfg.SUPABASE_ANON_KEY&&!cfg.SUPABASE_ANON_KEY.includes("YOUR_")&&window.supabase){
  try{
   const db=window.supabase.createClient(cfg.SUPABASE_URL,cfg.SUPABASE_ANON_KEY);
   const {data,error}=await db.from("exhibitions").select("*").eq("publication_status","published").order("start_date",{ascending:true});
   if(error)throw error;
   events=data||[];
   $("sync-status").textContent="✓ 已連接自動更新資料庫";
   $("sync-detail").textContent="資料庫資料｜每日自動同步";
  }catch(err){console.error(err);await loadSeed("資料庫連線失敗，顯示已核對的基本資料");}
 }else await loadSeed("展示模式｜尚未設定雲端資料庫");
 render();
}
async function loadSeed(message){
 try{const r=await fetch("seed-events.json");if(!r.ok)throw new Error("seed missing");events=await r.json();}
 catch(e){events=[]}
 $("sync-status").textContent=message;
 $("sync-detail").textContent="正式自動更新需完成部署設定";
}
["keyword","region","category","status","from-date","to-date"].forEach(id=>$(id).addEventListener(id==="keyword"?"input":"change",render));
$("reset").addEventListener("click",()=>{["keyword","region","category","status","from-date","to-date"].forEach(id=>$(id).value="");render()});
load();
