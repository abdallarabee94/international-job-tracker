/* One application per job. The same posting is recognised by link or by company + title, whatever CV is used. */
(root => {
 const norm=v=>String(v??"").toLowerCase().normalize("NFKD").replace(/[^\p{L}\p{N}]+/gu," ").trim();
 const words=v=>norm(v).split(" ").filter(Boolean);
 const COMPANY_NOISE=new Set(["inc","llc","ltd","limited","gmbh","corp","corporation","co","plc","bv","sa","ag"]);
 const TITLE_NOISE=new Set(["remote","fully","worldwide","global","anywhere","full","time","job","role","the","a","of","in","and","for"]);
 // Tracking parameters are dropped, but a job id kept in the query string is part of the address.
 const link=v=>{
  try{const u=new URL(String(v||""));const id=["gh_jid","jk","jobId","job_id","id"].map(k=>u.searchParams.get(k)&&k+"="+u.searchParams.get(k)).filter(Boolean).join("&");
   const path=u.pathname.replace(/\/(apply|application)?\/?$/i,"");
   return path.length<2&&!id?"":(u.hostname.replace(/^www\./,"")+path+(id?"?"+id:"")).toLowerCase();
  }catch{return "";}
 };
 const company=v=>words(v).filter(w=>!COMPANY_NOISE.has(w));
 const title=v=>words(v).filter(w=>!TITLE_NOISE.has(w));
 const sameCompany=(a,b)=>{const x=company(a),y=company(b);if(!x.length||!y.length)return false;const n=Math.min(x.length,y.length);return x.slice(0,n).join(" ")===y.slice(0,n).join(" ");};
 const links=j=>[j.url,j.applyUrl,...(j.urls||[])].map(link).filter(Boolean);
 // "same" = this posting; "similar" = same company and a close title, for a person to check.
 function compare(a,b){
  const la=links(a);if(la.length&&links(b).some(x=>la.includes(x)))return "same";
  if(!sameCompany(a.company,b.company))return "";
  const x=new Set(title(a.title)),y=new Set(title(b.title));if(!x.size||!y.size)return "";
  const shared=[...x].filter(w=>y.has(w)).length,all=new Set([...x,...y]).size;
  return shared===all?"same":shared/all>=0.6?"similar":"";
 }
 function find(job,list){
  let similar=null;
  for(const other of list){const r=compare(job,other);if(r==="same")return {match:"same",record:other};if(r==="similar"&&!similar)similar={match:"similar",record:other};}
  return similar;
 }
 function parseLedger(text){
  const data=JSON.parse(text);
  if(data.format!=="CareerOS-Applied-Ledger"||!Array.isArray(data.entries))throw new Error("This is not a shared application ledger file.");
  const entries=data.entries.filter(e=>e&&typeof e.company==="string"&&typeof e.title==="string"&&["applied","claimed"].includes(e.state));
  return {generatedAt:String(data.generatedAt||""),entries};
 }
 root.CareerOSDuplicates={link,compare,find,parseLedger};
})(globalThis);

(() => {
 if(typeof document==="undefined")return;
 const LEDGER_KEY="careeros.ledger.v1",{find,parseLedger}=globalThis.CareerOSDuplicates;
 const SENT=new Set(["Applied","Assessment","Interview","Offer","Rejected","Withdrawn"]);
 let ledger={generatedAt:"",entries:[]};
 try{ledger=JSON.parse(localStorage.getItem(LEDGER_KEY))||ledger;}catch{}
 const describe=r=>[r.company,r.title].join(" — ")+(r.appliedDate||r.applicationDate?" · "+(r.appliedDate||r.applicationDate):"")+(r.by?" · "+r.by:"")+(r.cv?" · "+r.cv:"");
 const sentHere=exceptId=>jobs.filter(j=>j.id!==exceptId&&SENT.has(j.status));
 const guard={
  // Was this job already applied to, here or in the shared ledger?
  applied:(job,exceptId)=>{
   const here=find(job,sentHere(exceptId)),shared=find(job,ledger.entries);
   return [here,shared].find(x=>x?.match==="same")||here||shared;
  },
  tracked:job=>find(job,jobs),
  describe
 };
 window.careerosGuard=guard;

 const host=document.querySelector("#applications .page-heading");
 if(host){
  const panel=document.createElement("section");panel.className="panel ledger-panel";
  panel.innerHTML='<div><h2>Shared application ledger</h2><p>One application per job, even with a different CV. Import the ledger file to see jobs already applied to by you, Claude or Instinct. It stays in this browser.</p><p class="hint" id="ledgerMeta"></p></div><button class="ghost" type="button" id="ledgerImport">Import ledger file</button><input type="file" id="ledgerFile" accept=".json,application/json" hidden>';
  host.insertAdjacentElement("afterend",panel);
  const input=panel.querySelector("#ledgerFile"),meta=panel.querySelector("#ledgerMeta");
  const showMeta=()=>{meta.textContent=ledger.entries.length?ledger.entries.length+" · "+(ledger.generatedAt?new Date(ledger.generatedAt).toLocaleString():"—"):"No ledger imported yet.";};
  panel.querySelector("#ledgerImport").addEventListener("click",()=>input.click());
  input.addEventListener("change",async()=>{
   const file=input.files?.[0];input.value="";if(!file)return;
   try{ledger=parseLedger(await file.text());localStorage.setItem(LEDGER_KEY,JSON.stringify(ledger));showMeta();document.dispatchEvent(new Event("careeros:ledger-updated"));toast("Ledger imported");}
   catch(error){toast("Import failed: "+(error.message||"invalid file"));}
  });
  showMeta();
 }

 // Adding a job by hand: stop the same posting, ask about a similar one. Runs before the form's own handler.
 document.addEventListener("submit",e=>{
  if(e.target.id!=="jobform")return;
  const job=Object.fromEntries(new FormData(e.target)),applied=guard.applied(job),tracked=guard.tracked(job);
  const same=[applied,tracked].find(x=>x?.match==="same"),similar=applied||tracked;
  if(same){e.preventDefault();e.stopPropagation();alert((same===applied?"Already applied: ":"Already in your tracker: ")+describe(same.record));}
  else if(similar&&!confirm("Similar job found: "+describe(similar.record)+"\n\nIs yours a different job?")){e.preventDefault();e.stopPropagation();}
 },true);
})();
