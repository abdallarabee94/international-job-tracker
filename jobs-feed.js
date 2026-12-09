/* Public feed viewer: import listings locally only after user action. */
(() => {
 const host=document.querySelector("#jobs .page-heading"); if(!host)return;
 const panel=document.createElement("section"); panel.className="feed-panel";
 panel.innerHTML='<div class="feed-head"><div><div class="section-kicker">LIVE DISCOVERY FEED</div><h2>Fresh remote opportunities</h2><p>Daily public listings from Remotive, Remote OK, and Jobicy. Refresh loads the latest published cache; run a new source scan from GitHub Actions.</p></div><div class="feed-toolbar"><button class="ghost" id="feedRefresh" type="button">↻ Refresh listings</button><a class="feed-run" href="https://github.com/abdallarabee94/international-job-tracker/actions/workflows/fetch-jobs.yml" target="_blank" rel="noopener">Run new source scan ↗</a></div></div><div class="feed-meta" id="feedMeta">Loading cached listings…</div><div class="feed-filters"><input id="feedSearch" type="search" placeholder="Search title, company, skill…"><select id="feedFit"><option value="all">All feed listings</option><option value="qualified">Meets all saved criteria</option><option value="verify">Needs verification</option></select></div><div class="feed-list" id="feedList"><div class="feed-empty">Loading job feed…</div></div><p class="feed-foot">Imported listings are saved only in this browser. Confirm details on the original listing before applying. Sources: <a href="https://remotive.com/remote-jobs" target="_blank" rel="noopener">Remotive</a> · <a href="https://remoteok.com" target="_blank" rel="noopener">Remote OK</a> · <a href="https://jobicy.com/remote-jobs" target="_blank" rel="noopener">Jobicy</a>.</p>';
 host.insertAdjacentElement("afterend",panel);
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
   render();
  }catch(e){
   $("#feedMeta").textContent="Refresh failed: "+e.message;
   $("#feedList").innerHTML='<div class="feed-empty">Could not refresh the public feed. Check your connection and try again. You can also run a new source scan from GitHub Actions.</div>';
  }finally{button.disabled=false;button.textContent="↻ Refresh listings";}
 }
 $("#feedRefresh").addEventListener("click",load);$("#feedSearch").addEventListener("input",render);$("#feedFit").addEventListener("change",render);
 $("#feedList").addEventListener("click",e=>{const b=e.target.closest("[data-import]");if(!b)return;const job=records.find(x=>x.id===b.dataset.import);if(!job)return;window.dispatchEvent(new CustomEvent("careeros:import-job",{detail:job}));localStorage.setItem("careeros.imported."+job.id,"1");render();});
 load();
})();
