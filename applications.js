/* Application management: 12-stage pipeline, full application record, confirmed-submission rule, reports. */
(() => {
 const PRE=["Discovered","Reviewing","Shortlisted","CV Tailored","Ready to apply"];
 const POST=["Applied","Assessment","Interview","Offer"];
 const END=["Rejected","Withdrawn","Closed"];
 const ALL=[...PRE,...POST,...END];
 const SUBMITTED=new Set([...POST,"Rejected","Withdrawn"]); // statuses that imply the application was sent
 const RESPONDED=new Set(["Assessment","Interview","Offer","Rejected"]);
 const LEGACY={"Saved":"Discovered","Not a fit":"Closed"};
 const $=s=>document.querySelector(s);
 const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
 const today=()=>new Date().toISOString().slice(0,10);

 // 1. Switch the shared status list to the 12 stages and migrate saved records once.
 STATUSES.length=0;ALL.forEach(s=>STATUSES.push(s));
 let migrated=false;
 jobs.forEach(j=>{
  if(LEGACY[j.status]){j.status=LEGACY[j.status];migrated=true;}
  if(!ALL.includes(j.status)){j.status="Discovered";migrated=true;}
  if(!j.dateDiscovered){j.dateDiscovered=new Date(j.created||Date.now()).toISOString().slice(0,10);migrated=true;}
  // An older record marked as applied without a confirmation is kept, but flagged.
  if(SUBMITTED.has(j.status)&&!j.confirmation&&!j.confirmationMissing){j.confirmationMissing=true;migrated=true;}
 });
 if(migrated)localStorage.setItem(KEY,JSON.stringify(jobs));

 // Add form: only pre-application stages; a submission is recorded from the details panel with proof.
 const formStatus=document.querySelector('#jobform select[name="status"]');
 if(formStatus)formStatus.innerHTML=PRE.map(s=>"<option>"+s+"</option>").join("");

 // 2. CV list straight from the CV Manager's IndexedDB store (read-only here).
 function cvList(){
  return new Promise(resolve=>{
   try{const req=indexedDB.open("careeros.cv-library.v1",1);
    req.onupgradeneeded=()=>{if(!req.result.objectStoreNames.contains("items"))req.result.createObjectStore("items",{keyPath:"id"});};
    req.onsuccess=()=>{try{const all=req.result.transaction("items","readonly").objectStore("items").getAll();all.onsuccess=()=>resolve(all.result||[]);all.onerror=()=>resolve([]);}catch{resolve([]);}};
    req.onerror=()=>resolve([]);
   }catch{resolve([]);}
  });
 }
 const cvName=(cvs,id)=>{const c=cvs.find(x=>x.id===id);return c?(c.name||c.fileName||"CV"):"";};

 // 3. Details modal.
 const shade=document.createElement("div");shade.className="shade";shade.id="appShade";
 shade.innerHTML='<form class="modal app-modal" id="appForm"><div class="modalhead"><div><div class="eyebrow">APPLICATION RECORD</div><h2 id="appTitle">Application details</h2></div><button type="button" class="x" data-app-close>×</button></div>'+
 '<div class="formgrid">'+
 '<label>Company<input name="company" required></label><label>Job title<input name="title" required></label>'+
 '<label class="wide">Job URL<input name="url" type="url"></label>'+
 '<label>Country / location<input name="location"></label><label>Work type<select name="work"><option>Fully remote</option><option>Hybrid</option><option>On-site</option><option>Unverified</option></select></label>'+
 '<label>Salary (per month)<input name="salary" type="number" min="0"></label><label>Currency<select name="currency"><option>USD</option><option>EUR</option><option>GBP</option><option>AED</option><option>SAR</option><option>EGP</option><option>Other</option></select></label>'+
 '<label>Egypt eligibility<select name="eligibility"><option>Unverified</option><option>Egypt accepted</option><option>Worldwide</option><option>Not eligible</option></select></label><label>Match score<input name="matchScore" type="number" min="0" max="100"></label>'+
 '<label>Date posted<input name="datePosted" type="date"></label><label>Date discovered<input name="dateDiscovered" type="date"></label>'+
 '<label>Status<select name="status">'+ALL.map(s=>"<option>"+s+"</option>").join("")+'</select></label><label>Follow-up date<input name="followUpDate" type="date"></label>'+
 '<label>CV used<select name="cvVersionId"><option value="">— Not chosen —</option></select></label><label>Recruiter / contact<input name="recruiter" placeholder="Name, email or LinkedIn"></label>'+
 '<div class="wide app-proof"><b>Submission proof</b><p>Applied and later stages are saved only with a real confirmation: the date you submitted and what confirms it (confirmation email, ATS receipt, recruiter reply).</p>'+
 '<div class="formgrid"><label>Application date<input name="applicationDate" type="date"></label><label>Confirmation<input name="confirmation" placeholder="e.g. Greenhouse confirmation email, 10 Dec"></label></div></div>'+
 '<label class="wide">Cover letter<textarea name="coverLetter" rows="5" placeholder="Paste the cover letter you actually sent"></textarea></label>'+
 '<label class="wide">Notes<textarea name="notes" rows="3"></textarea></label>'+
 '</div><p class="hint" id="appError"></p><div class="modalactions"><button type="button" class="ghost" data-app-close>Cancel</button><button class="primary">Save application</button></div></form>';
 document.body.appendChild(shade);
 const form=$("#appForm");let editing=null;
 const FIELDS=["company","title","url","location","work","salary","currency","eligibility","matchScore","datePosted","dateDiscovered","status","followUpDate","cvVersionId","recruiter","applicationDate","confirmation","coverLetter","notes"];
 async function openDetails(id,pendingStatus){
  const j=jobs.find(x=>x.id===id);if(!j)return;editing=j;
  const cvs=await cvList();
  form.cvVersionId.innerHTML='<option value="">— Not chosen —</option>'+cvs.map(c=>'<option value="'+esc(c.id)+'">'+esc((c.kind==="tailored"?"Tailored: ":"Original: ")+(c.name||c.fileName||"CV"))+'</option>').join("");
  FIELDS.forEach(f=>{if(form[f])form[f].value=j[f]??"";});
  if(!j.currency)form.currency.value="USD";
  if(!j.datePosted&&j.publishedAt)form.datePosted.value=String(j.publishedAt).slice(0,10);
  if(pendingStatus){form.status.value=pendingStatus;if(!form.applicationDate.value)form.applicationDate.value=today();}
  $("#appTitle").textContent=(j.title||"Application")+" — "+(j.company||"");
  $("#appError").textContent=pendingStatus?"To mark this as “"+pendingStatus+"”, add the application date and what confirms it was sent.":"";
  shade.classList.add("open");
 }
 const close=()=>{shade.classList.remove("open");editing=null;render();};
 shade.addEventListener("click",e=>{if(e.target===shade||e.target.closest("[data-app-close]"))close();});
 form.addEventListener("submit",e=>{
  e.preventDefault();if(!editing)return;
  const data=Object.fromEntries(new FormData(form));
  if(SUBMITTED.has(data.status)&&(!data.applicationDate||!String(data.confirmation||"").trim())){
   $("#appError").textContent="“"+data.status+"” needs an application date and a confirmation. Without proof, keep it at “Ready to apply”.";return;
  }
  const earlier=SUBMITTED.has(data.status)&&!SUBMITTED.has(editing.status)&&window.careerosGuard?.applied(data,editing.id);
  if(earlier?.match==="same"){$("#appError").textContent="Already applied: "+careerosGuard.describe(earlier.record)+". One application per job, even with a different CV.";return;}
  if(earlier&&!confirm("Similar job found: "+careerosGuard.describe(earlier.record)+"\n\nIs yours a different job?"))return;
  FIELDS.forEach(f=>{editing[f]=data[f]??"";});
  editing.salary=data.salary?Number(data.salary):"";
  editing.matchScore=data.matchScore?Number(data.matchScore):"";
  if(SUBMITTED.has(editing.status))delete editing.confirmationMissing;
  (editing.statusHistory=editing.statusHistory||[]).push({status:editing.status,at:new Date().toISOString()});
  editing.updated=Date.now();
  persist();document.dispatchEvent(new Event("careeros:jobs-updated"));toast("Application saved");close();
 });

 // 4. Intercept quick status changes that claim a submission without proof.
 document.addEventListener("change",e=>{
  const s=e.target.closest("[data-status]");if(!s)return;
  const j=jobs.find(x=>x.id===s.dataset.status);if(!j)return;
  if(SUBMITTED.has(s.value)&&!(j.applicationDate&&j.confirmation)){
   e.stopImmediatePropagation();const wanted=s.value;s.value=j.status;openDetails(j.id,wanted);
  }else if(s.value!==j.status){(j.statusHistory=j.statusHistory||[]).push({status:s.value,at:new Date().toISOString()});}
 },true);
 document.addEventListener("click",e=>{const b=e.target.closest("[data-app-open]");if(b)openDetails(b.dataset.appOpen);});

 // Details buttons in the opportunities table.
 const rows=$("#rows");
 const addButtons=()=>rows&&rows.querySelectorAll("[data-delete]").forEach(d=>{
  if(d.previousElementSibling&&d.previousElementSibling.matches("[data-app-open]"))return;
  const b=document.createElement("button");b.type="button";b.className="status";b.dataset.appOpen=d.dataset.delete;b.textContent="Details";d.insertAdjacentElement("beforebegin",b);
 });
 if(rows)new MutationObserver(addButtons).observe(rows,{childList:true});

 // 5. Board with all 12 stages, and dashboard counts that use confirmed submissions only.
 window.board=function(){
  const box=$("#board");if(!box)return;
  box.innerHTML=ALL.map(s=>{const list=jobs.filter(j=>j.status===s);return '<div class="boardcol"><h3>'+esc(s)+'　·　'+list.length+'</h3>'+list.map(j=>'<button type="button" class="boardcard" data-app-open="'+esc(j.id)+'"><b>'+esc(j.title)+'</b><small>'+esc(j.company)+' · '+(j.salary?"$"+esc(j.salary)+"/mo":"Salary unlisted")+'</small>'+(j.followUpDate?'<small>Follow up: '+esc(j.followUpDate)+'</small>':'')+(j.confirmationMissing?'<small class="warn-text">Applied without recorded proof</small>':'')+'</button>').join("")+'</div>';}).join("");
 };
 const isSent=j=>SUBMITTED.has(j.status)&&j.applicationDate&&j.confirmation;
 window.stats=function(){
  $("#total").textContent=jobs.length;
  $("#ready").textContent=jobs.filter(qualified).length;
  $("#sent").textContent=jobs.filter(isSent).length;
  $("#interviews").textContent=jobs.filter(j=>["Interview","Offer"].includes(j.status)).length;
  const stages=["Discovered","Shortlisted","Ready to apply","Applied","Interview","Offer"];
  $("#pipeline").innerHTML=stages.map(s=>{const n=jobs.filter(j=>j.status===s).length;return '<div class="pipelineitem"><span>'+s+'</span><b>'+n+'</b></div><div class="track"><i style="width:'+(jobs.length?n/jobs.length*100:0)+'%"></i></div>'}).join("");
 };

 // 6. CSV export with every application field.
 const exportAll=()=>{
  const cols=["company","title","url","location","work","eligibility","salary","currency","datePosted","dateDiscovered","applicationDate","cvVersionId","status","followUpDate","recruiter","matchScore","confirmation","coverLetter","notes","source"];
  const csv=[cols.join(","),...jobs.map(j=>cols.map(k=>'"'+String(j[k]??"").replace(/"/g,'""')+'"').join(","))].join("\n");
  const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["﻿"+csv],{type:"text/csv;charset=utf-8"}));a.download="careeros-applications-"+today()+".csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
 };
 const exp=$("#export");if(exp)exp.onclick=exportAll;

 // 7. Reports & Analytics page.
 const nav=document.querySelector("nav");
 if(nav&&!nav.querySelector('[data-page="reports"]')){
  const b=document.createElement("button");b.className="nav";b.dataset.page="reports";b.innerHTML="<span>▥</span> Reports";
  nav.querySelector('[data-page="companies"]')?.insertAdjacentElement("afterend",b);
 }
 const main=document.querySelector("#applications")?.parentElement;
 const page=document.createElement("section");page.className="page";page.id="reports";
 page.innerHTML='<div class="page-heading"><div><div class="eyebrow">REPORTS & ANALYTICS</div><h1>Reports<span>.</span></h1><p>Counts come from your saved applications and the latest daily scan. Only applications with a recorded confirmation count as sent.</p></div></div><div class="report-grid" id="reportCards"></div><div class="report-two"><article class="panel"><h2>Follow-ups due</h2><div id="reportFollow"></div></article><article class="panel"><h2>Applications per CV</h2><div id="reportCv"></div></article></div><article class="panel"><h2>Applications per company</h2><div id="reportCompany"></div></article>';
 if(main)main.appendChild(page);
 let scan=null;
 fetch("data/daily_summary.json?ts="+Date.now(),{cache:"no-store"}).then(r=>r.ok?r.json():null).then(d=>{scan=d;renderReports();}).catch(()=>{});
 async function renderReports(){
  const box=$("#reportCards");if(!box)return;
  const sent=jobs.filter(isSent),responded=sent.filter(j=>RESPONDED.has(j.status));
  const due=jobs.filter(j=>j.followUpDate&&j.followUpDate<=today()&&!END.includes(j.status)).sort((a,b)=>a.followUpDate.localeCompare(b.followUpDate));
  const card=(label,value,sub)=>'<article><span>'+esc(label)+'</span><b>'+esc(value)+'</b><small>'+esc(sub)+'</small></article>';
  box.innerHTML=
   card("Jobs in latest scan",scan?scan.total_listings:"—",scan?"Scan "+scan.cairo_date+" "+scan.cairo_time+" Cairo":"Daily summary not published yet")+
   card("Qualified in latest scan",scan?scan.qualified:"—","Remote · Egypt · $600+/mo")+
   card("New in latest scan",scan?scan.new_listings:"—","First seen that day")+
   card("Saved in tracker",jobs.length,"All stages")+
   card("Qualified in tracker",jobs.filter(qualified).length,"Meet all three rules")+
   card("Applications sent",sent.length,"With recorded confirmation")+
   card("Response rate",sent.length?Math.round(responded.length/sent.length*100)+"%":"—",responded.length+" of "+sent.length+" got a reply")+
   card("Interviews",jobs.filter(j=>["Interview","Offer"].includes(j.status)).length,"Interview or offer stage")+
   card("Offers",jobs.filter(j=>j.status==="Offer").length,"Offer stage")+
   card("Follow-ups due",due.length,"Due today or overdue");
  $("#reportFollow").innerHTML=due.length?due.map(j=>'<button type="button" class="report-row" data-app-open="'+esc(j.id)+'"><b>'+esc(j.title)+'</b><span>'+esc(j.company)+' · '+esc(j.status)+' · '+esc(j.followUpDate)+'</span></button>').join(""):'<p class="muted">No follow-ups due.</p>';
  const byCompany={};sent.forEach(j=>{byCompany[j.company]=(byCompany[j.company]||0)+1;});
  const allCompany={};jobs.forEach(j=>{allCompany[j.company]=(allCompany[j.company]||0)+1;});
  const names=Object.keys(allCompany).sort((a,b)=>(byCompany[b]||0)-(byCompany[a]||0)||allCompany[b]-allCompany[a]);
  $("#reportCompany").innerHTML=names.length?'<table class="report-table"><tr><th>Company</th><th>Tracked</th><th>Sent</th></tr>'+names.map(n=>'<tr><td>'+esc(n)+'</td><td>'+allCompany[n]+'</td><td>'+(byCompany[n]||0)+'</td></tr>').join("")+'</table>':'<p class="muted">No applications yet.</p>';
  const cvs=await cvList(),byCv={};sent.forEach(j=>{const k=j.cvVersionId||"";byCv[k]=(byCv[k]||[]).concat(j);});
  const keys=Object.keys(byCv);
  $("#reportCv").innerHTML=keys.length?keys.map(k=>'<div class="report-row"><b>'+esc(k?cvName(cvs,k)||"Deleted CV":"CV not recorded")+' — '+byCv[k].length+'</b><span>'+byCv[k].map(j=>esc(j.company+" · "+j.title)).join("<br>")+'</span></div>').join(""):'<p class="muted">No sent applications yet.</p>';
 }
 document.addEventListener("careeros:jobs-updated",renderReports);
 document.addEventListener("click",e=>{if(e.target.closest('[data-page="reports"]'))renderReports();});

 // Re-render with the new definitions; honour a #reports deep link.
 render();renderReports();
 if(location.hash==="#reports")switchPage("reports");
})();
