const DB_NAME="alex_mobile",DB_VERSION=2,ARCHIVE_URL="./data/diretta_nba.json";
let db;
const $=id=>document.getElementById(id),now=()=>new Date().toISOString();
function openDB(){return new Promise((resolve,reject)=>{const req=indexedDB.open(DB_NAME,DB_VERSION);req.onupgradeneeded=()=>{const d=req.result;for(const [n,o] of [["games",{keyPath:"id"}],["logs",{keyPath:"id",autoIncrement:true}],["players",{keyPath:"id"}],["playerStats",{keyPath:"id"}],["meta",{keyPath:"key"}]])if(!d.objectStoreNames.contains(n))d.createObjectStore(n,o)};req.onsuccess=()=>{db=req.result;resolve()};req.onerror=()=>reject(req.error)})}
function tx(store,mode="readonly"){return db.transaction(store,mode).objectStore(store)}
function all(store){return new Promise((ok,no)=>{const r=tx(store).getAll();r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})}
function get(store,id){return new Promise((ok,no)=>{const r=tx(store).get(id);r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)})}
function put(store,value){return new Promise((ok,no)=>{const r=tx(store,"readwrite").put(value);r.onsuccess=()=>ok();r.onerror=()=>no(r.error)})}
async function log(message){await put("logs",{time:now(),message})}
function esc(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function money(v){return v==null?"—":Number(v).toFixed(2)}
function implied(v){return Number(v)>1?(100/Number(v)).toFixed(1)+"%":"—"}
function fixtureKey(g){return [g.date,String(g.home||"").toLowerCase(),String(g.away||"").toLowerCase()].join("|")}
function uniqueGames(rows){const map=new Map();for(const g of rows){const key=fixtureKey(g),old=map.get(key);if(!old||String(g.id).length>String(old.id).length||g.source==="Diretta.it")map.set(key,g)}return [...map.values()]}
async function syncArchive(){
 const status=$("syncStatus"),button=$("syncButton");if(button)button.disabled=true;if(status)status.textContent="Scarico l'archivio Diretta.it e le quote Bet365…";
 try{
  const res=await fetch(ARCHIVE_URL+"?v="+Date.now(),{cache:"no-store"});
  if(!res.ok)throw Error("Archivio non raggiungibile: HTTP "+res.status);
  const payload=await res.json();if(!Array.isArray(payload.games))throw Error("Formato archivio non valido.");
  let added=0,updated=0;
  for(const remote of payload.games){
   if(!remote.id||!remote.home||!remote.away||!remote.date)continue;
   const id=String(remote.id),old=await get("games",id);
   const merged={...old,...remote,id,created:old?.created||now(),updated:now()};
   await put("games",merged);old?updated++:added++;
  }
  await put("meta",{key:"diretta_archive_sync",value:{updatedAt:payload.updatedAt,period:payload.period}});
  await log(`Sincronizzazione Diretta: ${added} nuove partite, ${updated} aggiornate; quote aggiornate ${payload.lastRun?.bet365QuotesUpdated??0}`);
  if(status)status.textContent=`Sincronizzazione completata · ${added} nuove · ${updated} aggiornate · ${payload.lastRun?.bet365QuotesUpdated??0} partite con quote aggiornate. Archivio: ${new Date(payload.updatedAt).toLocaleString("it-IT")}.`;
  await render();
 }catch(e){if(status)status.textContent="Sincronizzazione non riuscita: "+e.message;else alert("Sincronizzazione non riuscita: "+e.message)}
 finally{if(button)button.disabled=false}
}
function switchPage(page){document.querySelectorAll(".page").forEach(x=>x.classList.toggle("on",x.id===page));document.querySelectorAll(".nav button").forEach(x=>x.classList.toggle("active",x.dataset.page===page));if(page==="archive")render();if(page==="settings")renderLogs();if(page==="home")dashboard()}
async function render(){
 const q=($("search").value||"").toLowerCase(),allRows=uniqueGames(await all("games")).sort((a,b)=>(b.date||"").localeCompare(a.date||""));
 const rows=allRows.filter(g=>(g.home+" "+g.away+" "+g.date).toLowerCase().includes(q));
 $("matchCount").textContent=rows.length+" partite";
 $("matches").innerHTML=rows.slice(0,150).map(g=>{
  const closing=g.closingLine||{},status=g.quoteType==="CURRENT"?"Quote attuali":g.quoteType==="CLOSING_LINE_SALVATA"?"Chiusura salvata":g.quoteType==="CHIUSA_SENZA_SNAPSHOT_PREMATCH"?"Chiusura non acquisita":g.quoteStatus||"Quote non disponibili";
  const line=g.quoteType==="CLOSING_LINE_SALVATA"?closing:g;
  return `<article class="match"><div class="matchhead"><b>${esc(g.away)} @ ${esc(g.home)}</b><span>${esc(g.date)} · ${esc(g.startTime||"")}</span></div><div class="score">${g.score?esc(g.score):esc(g.statusText||"In programma")}</div><div class="market"><div><small>ML Casa</small><b>${money(line.moneylineHome)}</b><small>${implied(line.moneylineHome)}</small></div><div><small>ML Trasferta</small><b>${money(line.moneylineAway)}</b><small>${implied(line.moneylineAway)}</small></div><div><small>Totale</small><b>${line.totalLine??"—"}</b><small>Over ${money(line.overOdds)}</small></div><div><small>Under</small><b>${money(line.underOdds)}</b><small>Bet365</small></div></div><div class="foot">${esc(status)} · ${esc(g.quoteCapturedAt?new Date(g.quoteCapturedAt).toLocaleString("it-IT"):"nessun timestamp quote")}</div><details><summary>Storico quote (${(g.quoteHistory||[]).length})</summary>${(g.quoteHistory||[]).slice().reverse().map(h=>`<div class="history">${new Date(h.capturedAt).toLocaleString("it-IT")} · 1 ${money(h.moneylineHome)} · 2 ${money(h.moneylineAway)} · Tot ${h.totalLine??"—"} · O ${money(h.overOdds)} / U ${money(h.underOdds)}</div>`).join("")||"Nessuna rilevazione salvata."}</details><div class="foot">ID Diretta: ${esc(g.id)}</div></article>`;
 }).join("")||'<p class="empty">Nessuna partita nell’archivio. Premi “Sincronizza”.</p>';
 await dashboard();
}
async function dashboard(){
 const rows=uniqueGames(await all("games")),withOdds=rows.filter(g=>g.moneylineHome||g.moneylineAway||g.overOdds||g.underOdds).length;
 $("nGames").textContent=rows.length;$("nOdds").textContent=withOdds;
 $("nUpcoming").textContent=rows.filter(g=>g.statusText!=="Conclusa"&&new Date(g.startTimeUtc||g.date)>new Date()).length;
 const meta=await get("meta","diretta_archive_sync");$("lastSync").textContent=meta?.value?.updatedAt?new Date(meta.value.updatedAt).toLocaleString("it-IT"):"Mai";
}
async function renderLogs(){const logs=(await all("logs")).sort((a,b)=>b.time.localeCompare(a.time));$("logs").innerHTML=logs.slice(0,40).map(x=>`<p>${new Date(x.time).toLocaleString("it-IT")} · ${esc(x.message)}</p>`).join("")||"Nessuna operazione."}
async function backup(){const data={database:DB_NAME,version:DB_VERSION,games:await all("games"),players:await all("players"),playerStats:await all("playerStats"),logs:await all("logs"),meta:await all("meta")};const a=document.createElement("a"),u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));a.href=u;a.download="ALEX_backup_completo.json";a.click();URL.revokeObjectURL(u)}
async function restore(e){try{const d=JSON.parse(await e.target.files[0].text());for(const s of ["games","players","playerStats","logs","meta"])for(const x of d[s]||[])await put(s,x);alert("Backup ripristinato senza cancellare i dati esistenti.");await render()}catch(err){alert("Backup non valido: "+err.message)}e.target.value=""}
openDB().then(async()=>{await render();if("serviceWorker"in navigator)navigator.serviceWorker.register("./sw.js").catch(()=>{})}).catch(e=>alert("Errore database: "+e.message));
