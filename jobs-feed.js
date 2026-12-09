/* Daily public job feed + dashboard market pulse. */
(() => {
 const host=document.querySelector("#jobs .page-heading"); if(!host)return;
 const panel=document.createElement("section"); panel.className="feed-panel";
 panel.innerHTML='<div class="feed-head"><div><div class="section-kicker">DAILY JOB FEED</div><h2>Fresh remote opportunities</h2><p>Daily cached listings from Remotive, Remote OK, and Jobicy. Import roles into your tracker only after reviewing the original employer listing.</p></div><div class="feed-toolbar"><button class="ghost" id="feedRefresh" type="button">↻ Refresh listings</button><a class="feed-run" href="https://github.com/abdallarabee94/international-job-tracker/actions/workflows/fetch-jobs.yml" target="_blank" rel="noopener">Run new source scan ↗</a></div></div><div class="feed-meta" id="feedMeta">Loading cached listings…</div><div class="feed-filters"><input id="feedSearch" type="search" placeholder="Search title, company, skill…"><select id="feedFit"><option value="all">All feed listings</option><option value="qualified">Meets all saved criteria</option><option value="verify">Needs verification</option></select></div><div class="feed-list" id="feedList"><div class="feed-empty">Loading job feed…</div></div><p class="feed-foot">Imported listings are saved only in this browser. Confirm details on the original listing before applying. Sources: <a href="https://remotive.com/remote-jobs" target="_blank" rel="noopener">Remotive</a> · <a href="https://remoteok.com" target="_blank" rel="noopener">Remote OK</a> · <a href="https://jobicy.com/remote-jobs" target="_blank" rel="noopener">Jobicy</a>.</p>';
 host.insertAdjacentElement("afterend",panel);
 const overview=document.querySelector("#overview .target-strip");
 if(overview){
  const pulse=document.createElement("section");pulse.className="market-pulse";
  pulse.innerHTML='<div class="market-pulse-head"><div><div class="section-kicker">SEARCH INTELLIGENCE</div><h2>Search activity</h2><p>Live status from the latest published job feed and employer scan.</p></div><button class="text-btn" type="button" id="pulseOpenJobs">Explore opportunities ↗</button></div><div class="market-pulse-grid"><article><span>Public listings</span><b id="pulseJobs">—</b><small>Latest cached feed</small></article><article><span>Companies scanned</span><b id="pulseCompanies">—</b><small>Employer directory scan</small></article><article><span>ATS boards found</span><b id="pulseBoards">—</b><small>Career systems discovered</small></article><article><span>ATS jobs imported</span><b id="pulseAtsJobs">—</b><small>Direct ATS job records</small></article></div><div class="market-pulse-foot" id="pulseFreshness">Loading source status…</div>';
  overview.insertAdjacentElement("afterend",pulse);
  document.getElementById("pulseOpenJobs").addEventListener("click",()=>document.querySelector('[data-page="jobs"]')?.click());
 }
 let records=[]; const $=s=>panel.querySelector(s);
 const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
 const qualifies=j=>j.work==="Fully remote"&&["Egypt accepted","Worldwide"].includes(j.eligibility)&&Number(j.salary_monthly_usd)>=600;
 function render(){
  const q=($("#feedSearch").value||"").toLowerCase(),fit=$("#feedFit").value;
  const shown=records.filter(j=>(!q||[j.title,j.company,j.location,(j.tags||[]).join(" ")].join(" ").toLowerCase().includes(q))&&(fit==="all"||(fit==="qualified"?qualifies(j):!qualifies(j)))).slice(0,100);
  $("#feedMeta").textContent=shown.length+" shown · "+records.length+" listings in cached feed";
  $("#feedList").innerHTML=shown.length?shown.map(j=>{
   const good=qualifies(j),added=localStorage.getItem("careeros.imported."+j.id)==="1";
   const pay=j.salary_monthly_usd?"$"+Number(j.salary_monthly_usd).toLocaleString()+"/mo (normalized)":(j.salary_text||"Salary not published / not normalized");
   const date=j.published_at?new Date(j.published_at).toLocaleDateString():"Date not supplied";
   return '<article class="feed-job"><div class="feed-job-title"><b>'+esc(j.title)+'</b><span class="feed-badge '+(good?"good":"review")+'">'+(good?"Meets saved criteria":"Needs verification")+'</span></div><div class="feed-company">'+esc(j.company)+' · '+esc(j.location)+'</div><div class="feed-details"><span>Salary: '+esc(pay)+'</span><span>Published: '+esc(date)+'</span><span>Source: '+esc(j.source)+'</span></div><div class="feed-note">Egypt eligibility: '+esc(j.eligibility)+' · Work: '+esc(j.work)+'</div><div class="feed-actions"><a href="'+esc(j.url)+'" target="_blank" rel="noopener">View original listing ↗</a><button class="primary feed-import" data-import="'+esc(j.id)+'" '+(added?"disabled":"")+'>'+(added?"Added to tracker":"＋ Add to tracker")+'</button></div></article>';
  }).join(""):'<div class="feed-empty">No listings match these filters. Try another keyword or refresh later.</div>';
 }
 async function load(){
  const button=$("#feedRefresh");
  button.disabled=true;button.textContent="↻ Refreshing…";
  $("#feedMeta").textContent="Fetching the latest published feed…";
  try{
   const r=await fetch("https://raw.githubusercontent.com/abdallarabee94/international-job-tracker/main/data/jobs.json?ts="+Date.now(),{cache:"no-store"});
   if(!r.ok)throw new Error("Could not reach the published job feed (HTTP "+r.status+")");
   const data=await r.json();
   if(!Array.isArray(data.jobs))throw new Error("The published feed has an unexpected format");
   records=data.jobs;
   $("#feedMeta").textContent=(data.job_count??records.length)+" listings · Last source scan: "+(data.fetched_at?new Date(data.fetched_at).toLocaleString():"not yet refreshed")+" · "+(data.errors?.length||0)+" source errors · Refreshed just now";
   const pulseSet=(id,value)=>{const el=document.getElementById(id);if(el)el.textContent=value;};
   pulseSet("pulseJobs",String(data.job_count??records.length));
   pulseSet("pulseFreshness","Feed updated: "+(data.fetched_at?new Date(data.fetched_at).toLocaleString():"timestamp unavailable")+" · "+(data.errors?.length||0)+" upstream feed errors");
   render();
  }catch(e){
   $("#feedMeta").textContent="Refresh failed: "+e.message;
   $("#feedList").innerHTML='<div class="feed-empty">Could not refresh the public feed. Check your connection and try again. You can also run a new source scan from GitHub Actions.</div>';
  }finally{button.disabled=false;button.textContent="↻ Refresh listings";}
 }
 $("#feedRefresh").addEventListener("click",load);$("#feedSearch").addEventListener("input",render);$("#feedFit").addEventListener("change",render);
 $("#feedList").addEventListener("click",e=>{const b=e.target.closest("[data-import]");if(!b)return;const job=records.find(x=>x.id===b.dataset.import);if(!job)return;window.dispatchEvent(new CustomEvent("careeros:import-job",{detail:job}));localStorage.setItem("careeros.imported."+job.id,"1");render();});
 load();
 // Show real ATS discovery health separately from the daily public feed.
 const sourceHost=document.querySelector("#sources .source-callout");
 if(sourceHost){
  const health=document.createElement("section");health.className="source-health panel";
  health.innerHTML='<div class="section-kicker">AUTOMATED SOURCE MONITOR</div><h2>Company ATS scan status</h2><p class="source-health-sub">Weekly discovery of public employer career boards. Workday sites are recorded for manual review when automated access is blocked.</p><div class="source-health-grid"><div><b id="atsCompanies">—</b><small>Companies scanned</small></div><div><b id="atsBoards">—</b><small>ATS boards found</small></div><div><b id="atsJobs">—</b><small>Jobs imported from ATS</small></div><div><b id="atsErrors">—</b><small>Scan issues / blocked boards</small></div></div><p id="atsUpdated" class="source-health-meta">Loading scan status…</p><p id="atsProviders" class="source-health-meta"></p><div class="source-health-links"><a href="https://github.com/abdallarabee94/international-job-tracker/actions/workflows/scan-company-ats.yml" target="_blank" rel="noopener">Run company ATS scan ↗</a><a href="https://github.com/abdallarabee94/international-job-tracker/actions/workflows/fetch-jobs.yml" target="_blank" rel="noopener">Run daily feed refresh ↗</a></div>';
  sourceHost.insertAdjacentElement("afterend",health);
  const set=(id,value)=>{const el=document.getElementById(id);if(el)el.textContent=value;};
  Promise.all([
   fetch("data/ats_jobs.json?ts="+Date.now(),{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("ATS status unavailable");return r.json()}),
   fetch("data/jobs.json?ts="+Date.now(),{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("Job feed unavailable");return r.json()})
  ]).then(([ats,jobs])=>{
   const boards=Array.isArray(ats.discovered_boards)?ats.discovered_boards:[];
   const providers=boards.reduce((a,b)=>(a[b.provider]=(a[b.provider]||0)+1,a),{});
   const scanIssues=(ats.scan_errors||[]).length,blocked=(ats.api_errors||[]).length;
   set("atsCompanies",String(ats.companies_scanned??"—"));
   set("atsBoards",String(ats.ats_boards_discovered??boards.length));
   set("atsJobs",String(ats.jobs_found??(ats.jobs||[]).length));
   set("atsErrors",String(scanIssues+blocked));
   set("pulseCompanies",String(ats.companies_scanned??"—"));
   set("pulseBoards",String(ats.ats_boards_discovered??boards.length));
   set("pulseAtsJobs",String(ats.jobs_found??(ats.jobs||[]).length));
   set("atsUpdated","Last ATS scan: "+(ats.fetched_at?new Date(ats.fetched_at).toLocaleString():"not available")+" · Daily feed: "+(jobs.job_count??(jobs.jobs||[]).length)+" listings · "+((jobs.errors||[]).length)+" feed errors");
   set("atsProviders",Object.keys(providers).length?"Providers: "+Object.entries(providers).map(([name,count])=>name+" "+count).join(" · "):"No ATS providers detected yet.");
  }).catch(error=>{set("atsUpdated",error.message);set("atsProviders","The daily job feed remains available separately when its file loads.");});
 }
})();


/* Employer-direct vacancies from the company ATS scan */
(() => {
 const host=document.querySelector("#jobs .page-heading");
 if(!host)return;
 const panel=document.createElement("section");
 panel.className="ats-feed-panel";
 panel.innerHTML='<div class="feed-head"><div><div class="section-kicker">EMPLOYER-DIRECT ATS FEED</div><h2>Vacancies from company career systems</h2><p>Listings discovered from official Greenhouse, Lever, Ashby, SmartRecruiters and Workable boards. Other career systems remain available as direct source links.</p></div><a class="feed-run" href="https://github.com/abdallarabee94/international-job-tracker/actions/workflows/scan-company-ats.yml" target="_blank" rel="noopener">Run company scan ↗</a></div><div class="feed-meta" id="atsFeedMeta">Loading employer-direct listings…</div><div class="feed-filters"><input id="atsFeedSearch" type="search" placeholder="Search company, job title, skill…"><select id="atsFeedFit"><option value="all">All ATS matches</option><option value="qualified">Meets all saved criteria</option><option value="verify">Needs verification</option></select></div><div class="feed-list" id="atsFeedList"><div class="feed-empty">Loading ATS listings…</div></div><p class="feed-foot">Qualified means fully remote, Egypt / worldwide eligible, and published compensation of at least USD 600/month. No applications are submitted automatically.</p>';
 host.insertAdjacentElement("afterend",panel);
 let records=[],boards=[];
 const escATS=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
 const qualifiedATS=j=>j.work==="Fully remote"&&["Egypt accepted","Worldwide"].includes(j.eligibility)&&Number(j.salary_monthly_usd)>=600;
 const search=panel.querySelector("#atsFeedSearch"),fit=panel.querySelector("#atsFeedFit"),list=panel.querySelector("#atsFeedList"),meta=panel.querySelector("#atsFeedMeta");
 function render(){
  const q=(search.value||"").toLowerCase(),f=fit.value;
  const shown=records.filter(j=>(!q||[j.title,j.company,j.location,j.description_excerpt].join(" ").toLowerCase().includes(q))&&(f==="all"||(f==="qualified"?qualifiedATS(j):!qualifiedATS(j)))).slice(0,100);
  meta.textContent=shown.length+" shown · "+records.length+" ATS matches · "+boards.length+" boards discovered";
  list.innerHTML=shown.length?shown.map(j=>{
   const good=qualifiedATS(j),added=localStorage.getItem("careeros.ats.imported."+j.id)==="1";
   const pay=j.salary_monthly_usd?"$"+Number(j.salary_monthly_usd).toLocaleString()+"/mo (normalized)":(j.salary_text||"Salary not published / not normalized");
   return '<article class="feed-job"><div class="feed-job-title"><b>'+escATS(j.title)+'</b><span class="feed-badge '+(good?"good":"review")+'">'+(good?"Meets saved criteria":"Needs verification")+'</span></div><div class="feed-company">'+escATS(j.company)+' · '+escATS(j.location)+'</div><div class="feed-details"><span>Salary: '+escATS(pay)+'</span><span>Provider: '+escATS(j.source)+'</span><span>Published: '+escATS(j.published_at||"Not supplied")+'</span></div><div class="feed-note">Egypt eligibility: '+escATS(j.eligibility)+' · Work: '+escATS(j.work)+'</div><div class="feed-actions"><a href="'+escATS(j.url)+'" target="_blank" rel="noopener">View original employer listing ↗</a><button class="primary" data-ats-import="'+escATS(j.id)+'" '+(added?"disabled":"")+'>'+(added?"Added to tracker":"＋ Add to tracker")+'</button></div></article>';
  }).join(""):'<div class="feed-empty">No matching employer ATS vacancies were returned by the latest scan. Use the discovered company career boards to review vacancies directly.</div>';
 }
 fetch("data/ats_jobs.json?ts="+Date.now(),{cache:"no-store"}).then(r=>{if(!r.ok)throw Error("ATS scan data unavailable");return r.json()}).then(data=>{
  records=Array.isArray(data.jobs)?data.jobs:[];boards=Array.isArray(data.discovered_boards)?data.discovered_boards:[];
  meta.textContent=records.length+" ATS matches · "+boards.length+" boards discovered · Last scan: "+(data.fetched_at?new Date(data.fetched_at).toLocaleString():"unknown");
  render();
  const companyHost=document.querySelector("#companylist");
  if(companyHost){
   const addLinks=()=>{
    companyHost.querySelectorAll(".directory-company").forEach(card=>{
     if(card.dataset.atsLinked==="1")return;
     const name=card.querySelector("b")?.textContent?.trim();if(!name)return;
     const board=boards.find(x=>String(x.company||"").toLowerCase()===name.toLowerCase());if(!board)return;
     let url="";
     if(board.provider==="Greenhouse")url="https://job-boards.greenhouse.io/"+board.board;
     else if(board.provider==="Lever")url="https://jobs"+(board.region==="eu"?".eu":"")+".lever.co/"+board.board;
     else if(board.provider==="Ashby")url="https://jobs.ashbyhq.com/"+board.board;
     else if(board.provider==="SmartRecruiters")url="https://careers.smartrecruiters.com/"+board.board;
     else if(board.provider==="Workable")url="https://apply.workable.com/"+board.board;
     else if(board.provider==="Workday"){const p=board.board.split("|");url="https://"+p[0]+"."+p[1]+".myworkdayjobs.com/"+p[2];}
     else if(board.provider==="SAP SuccessFactors")url="https://"+board.board;
     if(!url)return;
     const actions=card.querySelector(".company-card-actions");if(!actions)return;
     const a=document.createElement("a");a.href=url;a.target="_blank";a.rel="noopener noreferrer";a.className="company-search-link";a.textContent="Discovered "+board.provider+" board ↗";actions.appendChild(a);card.dataset.atsLinked="1";
    });
   };
   new MutationObserver(addLinks).observe(companyHost,{childList:true,subtree:true});addLinks();
  }
 }).catch(error=>{meta.textContent=error.message;list.innerHTML='<div class="feed-empty">Employer ATS scan data is temporarily unavailable.</div>';});
 search.addEventListener("input",render);fit.addEventListener("change",render);
 list.addEventListener("click",e=>{
  const b=e.target.closest("[data-ats-import]");if(!b)return;
  const job=records.find(x=>x.id===b.dataset.atsImport);if(!job)return;
  window.dispatchEvent(new CustomEvent("careeros:import-job",{detail:job}));
  localStorage.setItem("careeros.ats.imported."+job.id,"1");render();
 });
})();
