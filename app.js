const KEY="careeros.jobs.v1",THEME="careeros.theme.v1",STATUSES=["Saved","Ready to apply","Applied","Interview","Offer","Rejected","Not a fit"];let jobs=[];try{jobs=JSON.parse(localStorage.getItem(KEY)||"[]")}catch{jobs=[]}let companyDirectory=[];const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));const qualified=j=>j.work==="Fully remote"&&["Egypt accepted","Worldwide"].includes(j.eligibility)&&Number(j.salary)>=600;const verified=j=>j.work!=="Unverified"&&j.eligibility!=="Unverified"&&j.salary!=="";function toast(t){$("#toast").textContent=t;$("#toast").classList.add("show");setTimeout(()=>$("#toast").classList.remove("show"),2200)}function persist(){localStorage.setItem(KEY,JSON.stringify(jobs));render()}function switchPage(p){$$(".page").forEach(x=>x.classList.toggle("active",x.id===p));$$(".nav").forEach(x=>x.classList.toggle("active",x.dataset.page===p));$("#crumb").textContent=({"overview":"Overview","jobs":"Job discovery","applications":"Applications","cvs":"CV Manager","companies":"Companies","sources":"Job sources","settings":"Search preferences"})[p]||"Overview";location.hash=p}function openModal(){$("#shade").classList.add("open")}function closeModal(){$("#shade").classList.remove("open");$("#jobform").reset()}function stats(){$("#total").textContent=jobs.length;$("#ready").textContent=jobs.filter(qualified).length;$("#sent").textContent=jobs.filter(j=>["Applied","Interview","Offer"].includes(j.status)).length;$("#interviews").textContent=jobs.filter(j=>["Interview","Offer"].includes(j.status)).length;$("#pipeline").innerHTML=STATUSES.slice(0,5).map(s=>{let n=jobs.filter(j=>j.status===s).length;return '<div class="pipelineitem"><span>'+s+'</span><b>'+n+'</b></div><div class="track"><i style="width:'+(jobs.length?n/jobs.length*100:0)+'%"></i></div>'}).join("")}function recent(){$("#recent").innerHTML=jobs.length?[...jobs].sort((a,b)=>b.created-a.created).slice(0,5).map(j=>'<div class="pipelineitem"><span><b>'+esc(j.title)+'</b><br><small>'+esc(j.company)+'</small></span><span>'+(qualified(j)?'<i class="pill good">Qualified</i>':'<i class="pill warn">Verify</i>')+'</span></div>').join(""):'<div class="empty"><div class="empty-icon">⌕</div><b>Your pipeline starts here</b><p>Add a genuine job listing to begin tracking your search.</p><button class="outline" id="addEmpty">＋ Add first opportunity</button></div>';const b=$("#addEmpty");if(b)b.onclick=openModal}function table(){let q=($("#search")?.value||"").toLowerCase(),s=$("#filterStatus")?.value||"",f=$("#filterFit")?.value||"";let list=jobs.filter(j=>(!q||[j.title,j.company,j.location,j.notes].join(" ").toLowerCase().includes(q))&&(!s||j.status===s)&&(!f||(f==="yes"?qualified(j):!qualified(j))));$("#count").textContent=list.length+" opportunities";$("#rows").innerHTML=list.length?list.map(j=>'<tr><td><b>'+esc(j.title)+'</b><small>'+esc(j.company)+'</small></td><td>'+esc(j.location||"—")+'</td><td>'+(j.salary?"$"+Number(j.salary).toLocaleString():"—")+'/mo</td><td><span class="pill '+(qualified(j)?"good":"warn")+'">'+(qualified(j)?"Qualified":verified(j)?"Not qualified":"Unverified")+'</span></td><td><select class="status" data-status="'+esc(j.id)+'">'+STATUSES.map(x=>'<option '+(j.status===x?"selected":"")+'>'+x+'</option>').join("")+'</select></td><td><button class="status" data-delete="'+esc(j.id)+'">Delete</button> '+(j.url?'<a href="'+esc(j.url)+'" target="_blank" rel="noopener noreferrer">Open ↗</a>':"")+'</td></tr>').join(""):'<tr><td colspan="6" style="text-align:center;padding:40px">No matching opportunities yet.</td></tr>'}function board(){$("#board").innerHTML=["Saved","Ready to apply","Applied","Interview","Offer","Rejected"].map(s=>'<div class="boardcol"><h3>'+s+'　·　'+jobs.filter(j=>j.status===s).length+'</h3>'+jobs.filter(j=>j.status===s).map(j=>'<div class="boardcard"><b>'+esc(j.title)+'</b><small>'+esc(j.company)+' · '+(j.salary?"$"+j.salary+"/mo":"Salary unlisted")+'</small>'+(j.url?'<small><a href="'+esc(j.url)+'" target="_blank" rel="noopener noreferrer">Open listing ↗</a></small>':"")+'</div>').join("")+'</div>').join("")}function companies(){const box=$("#companylist");if(!box)return;const q=($("#companySearch")?.value||"").trim().toLowerCase(),country=$("#companyCountry")?.value||"",sector=$("#companySector")?.value||"";const counts={};jobs.forEach(j=>{const k=String(j.company||"").toLowerCase();counts[k]=(counts[k]||0)+1});const list=companyDirectory.filter(c=>(!country||c.country===country)&&(!sector||c.sector===sector)&&(!q||(c.name+" "+c.country+" "+(c.sector||"")).toLowerCase().includes(q)));const total=$("#companyTotal");if(total)total.textContent=companyDirectory.length;const meta=$("#companySearchMeta");if(meta)meta.textContent="Showing "+list.length+" of "+companyDirectory.length+" companies";box.innerHTML=list.length?list.map(c=>{const query=encodeURIComponent('"'+c.name+'" jobs (site:job-boards.greenhouse.io OR site:jobs.lever.co OR site:jobs.ashbyhq.com)');const searchUrl="https://www.google.com/search?q="+query;return '<article class="company directory-company"><div class="company-card-top"><span class="company-index">#'+c.id+'</span><span class="company-country">'+esc(c.country)+'</span></div><b>'+esc(c.name)+'</b>'+(c.sector?'<small class="company-sector">'+esc(c.sector)+'</small>':'')+'<small>'+(counts[c.name.toLowerCase()]||0)+' tracked opportunities in your tracker</small><div class="company-card-actions"><a href="'+esc(c.careersUrl)+'" target="_blank" rel="noopener noreferrer">Official careers page ↗</a><a class="company-search-link" href="'+esc(searchUrl)+'" target="_blank" rel="noopener noreferrer">Search ATS vacancies ↗</a></div></article>'}).join(""):'<div class="panel company-empty">No companies match your search.</div>';}const sources=[["Greenhouse","Employer ATS","Direct company job boards; search individual employers.","https://job-boards.greenhouse.io/","G"],["Lever","Employer ATS","Direct hiring pages for companies using Lever.","https://jobs.lever.co/","L"],["Ashby","Employer ATS","Startup and technology company career pages.","https://jobs.ashbyhq.com/","A"],["We Work Remotely","Remote job board","Remote-first listings across multiple job categories.","https://weworkremotely.com/","W"],["Remote OK","Remote job board","Remote roles; verify country eligibility on each listing.","https://remoteok.com/","R"],["Jobicy","Remote job API","Public remote listings with structured location and salary fields.","https://jobicy.com/jobs-rss-feed","J"],["Wellfound","Startup jobs","Startup roles; check remote country restrictions carefully.","https://wellfound.com/jobs","W"],["Remotive","Remote job board","Remote roles across support, operations, and tech.","https://remotive.com/remote-jobs","R"],["LinkedIn Jobs","Job marketplace","Broad global search and company-posted vacancies.","https://www.linkedin.com/jobs/","in"],["Indeed","Job marketplace","Country-specific and remote job listings.","https://www.indeed.com/","I"],["Dynamite Jobs","Remote job board","Remote-first roles across operations and customer support.","https://dynamitejobs.com/","D"],["Working Nomads","Remote job board","Curated remote opportunities across several fields.","https://www.workingnomads.com/jobs","N"]];function renderSources(){$("#sourceGrid").innerHTML=sources.map(([n,cat,desc,url,mark])=>'<article class="source-card"><div class="source-top"><div class="source-logo">'+esc(mark)+'</div><div><b>'+esc(n)+'</b><small style="display:block;color:var(--muted);font-size:9px;margin-top:3px">'+esc(cat)+'</small></div></div><p>'+esc(desc)+'</p><a href="'+url+'" target="_blank" rel="noopener noreferrer">Visit source ↗</a></article>').join("")}function render(){stats();recent();table();board();companies()}function exportCSV(){let cols=["title","company","location","salary","work","eligibility","status","url","notes"];let csv=[cols.join(","),...jobs.map(j=>cols.map(k=>'"'+String(j[k]??"").replace(/"/g,'""')+'"').join(","))].join("\n");let a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\ufeff"+csv],{type:"text/csv;charset=utf-8"}));a.download="careeros-job-tracker.csv";a.click();URL.revokeObjectURL(a.href)}$("#jobform").addEventListener("submit",e=>{e.preventDefault();let j=Object.fromEntries(new FormData(e.currentTarget));j.id=crypto.randomUUID?.()||String(Date.now());j.salary=j.salary?Number(j.salary):"";j.created=Date.now();jobs.unshift(j);persist();closeModal();toast("Opportunity saved")});["addTop","addJobs","addEmpty"].forEach(id=>{let el=$("#"+id);if(el)el.onclick=openModal});$("#close").onclick=closeModal;$("#cancel").onclick=closeModal;$("#shade").onclick=e=>{if(e.target.id==="shade")closeModal()};$("#export").onclick=exportCSV;const refreshApp=$("#refreshApp");if(refreshApp)refreshApp.onclick=()=>{refreshApp.disabled=true;refreshApp.textContent="↻ Refreshing…";location.reload()};$("#themeToggle").onclick=()=>{document.body.classList.toggle("light");localStorage.setItem(THEME,document.body.classList.contains("light")?"light":"dark");$("#themeToggle").textContent=document.body.classList.contains("light")?"☾":"☼"};if(localStorage.getItem(THEME)==="light"){document.body.classList.add("light");$("#themeToggle").textContent="☾"}["search","filterStatus","filterFit"].forEach(id=>$("#"+id).addEventListener("input",table));document.addEventListener("click",e=>{let n=e.target.closest("[data-page]");if(n)switchPage(n.dataset.page);let g=e.target.closest("[data-goto]");if(g)switchPage(g.dataset.goto);let d=e.target.closest("[data-delete]");if(d&&confirm("Delete this saved opportunity?")){jobs=jobs.filter(j=>j.id!==d.dataset.delete);persist();toast("Deleted")}});document.addEventListener("change",e=>{let s=e.target.closest("[data-status]");if(s){let j=jobs.find(x=>x.id===s.dataset.status);if(j){j.status=s.value;persist();document.dispatchEvent(new Event("careeros:jobs-updated"));toast("Status updated")}}});$("#date").textContent=new Intl.DateTimeFormat("en",{month:"short",day:"numeric",year:"numeric"}).format(new Date());renderSources();fetch("data/companies.json",{cache:"no-store"}).then(r=>{if(!r.ok)throw new Error("Company directory unavailable");return r.json()}).then(data=>{companyDirectory=Array.isArray(data.companies)?data.companies:[];const select=$("#companyCountry");if(select){const current=select.value;select.innerHTML='<option value="">All countries</option>'+[...new Set(companyDirectory.map(c=>c.country))].map(c=>'<option value="'+esc(c)+'">'+esc(c)+'</option>').join("");select.value=current;let sec=$("#companySector");if(!sec){sec=document.createElement("select");sec.id="companySector";select.insertAdjacentElement("afterend",sec);sec.addEventListener("change",companies);}sec.innerHTML='<option value="">All sectors</option>'+[...new Set(companyDirectory.map(c=>c.sector).filter(Boolean))].sort().map(c=>'<option value="'+esc(c)+'">'+esc(c)+'</option>').join("");}companies()}).catch(()=>{const box=$("#companylist");if(box)box.innerHTML='<div class="panel">Could not load the company directory. Refresh the page and try again.</div>'});$("#companySearch")?.addEventListener("input",companies);$("#companyCountry")?.addEventListener("change",companies);let page=(location.hash||"#overview").slice(1);switchPage(["overview","jobs","applications","cvs","companies","sources","settings"].includes(page)?page:"overview");render();


/* Stable bilingual interface and accent customization */
(()=>{
 const LK="careeros.language.v1", CK="careeros.accent.v1";
 const $=s=>document.querySelector(s);
 const words={"CV Manager":"إدارة السير الذاتية","CAREER DOCUMENT LIBRARY":"مكتبة المستندات المهنية","Keep multiple CVs and tailor a truthful version for every opportunity.":"احتفظ بعدة سير ذاتية وجهّز نسخة مناسبة وصادقة لكل فرصة.","MULTI-CV WORKSPACE":"مساحة متعددة السير الذاتية","Your experience, presented for each role.":"اعرض خبراتك بالطريقة الأنسب لكل وظيفة.","Upload multiple CVs":"ارفع عدة سير ذاتية","Add PDF, DOCX, or TXT files. Files are stored in this browser on this device.":"أضف ملفات PDF أو DOCX أو TXT. تُحفظ الملفات في هذا المتصفح وعلى هذا الجهاز.","Choose CV files":"اختيار ملفات السيرة الذاتية","PDF · DOCX · TXT · Multiple files supported":"يدعم PDF وDOCX وTXT ورفع عدة ملفات","No CVs uploaded yet.":"لم ترفع أي سيرة ذاتية بعد.","JOB-SPECIFIC VERSION":"نسخة مخصصة لوظيفة","Tailor a CV for a job":"خصص سيرة ذاتية لوظيفة","Target opportunity":"الوظيفة المستهدفة","Choose a saved job…":"اختر وظيفة محفوظة…","Starting CV":"السيرة الذاتية الأساسية","Choose a CV…":"اختر سيرة ذاتية…","Version name":"اسم النسخة","CV content / editable draft":"محتوى السيرة الذاتية / مسودة قابلة للتعديل","Load selected CV text":"تحميل نص السيرة المختارة","Save tailored version":"حفظ النسخة المخصصة","TAILORED VERSIONS":"النسخ المخصصة","Versions linked to opportunities":"نسخ مرتبطة بالوظائف","No tailored CV versions yet.":"لا توجد نسخ مخصصة بعد.",
 "WORKSPACE":"مساحة العمل","Overview":"نظرة عامة","Job discovery":"اكتشاف الوظائف","Applications":"طلبات التوظيف","Companies":"الشركات","Job sources":"مصادر الوظائف","Search preferences":"تفضيلات البحث","Workspace":"مساحة العمل","YOUR SEARCH TARGET":"هدف البحث","Remote · $600+ / month":"عن بُعد · 600$+ شهريًا","Egypt eligible":"مصر مؤهلة","Career workspace":"مساحة المسار المهني","Egypt · Worldwide search":"مصر · بحث عالمي","YOUR CAREER COMMAND CENTER":"مركز إدارة مسارك المهني","Make your next move":"ابدأ خطوتك المهنية التالية","Find the right opportunity, stay organized, and move forward with confidence.":"اعثر على الفرصة المناسبة، ونظّم طلباتك، وتقدم بثقة.","Your target profile":"ملفك المستهدف","Fully remote":"عن بُعد بالكامل","Published salary ≥ $600/month":"راتب معلن لا يقل عن 600$ شهريًا","Global search":"بحث عالمي","ACTIVE":"نشط","Total opportunities":"إجمالي الفرص","Qualified roles":"الوظائف المطابقة","Applications sent":"طلبات التقديم المرسلة","Interviews":"المقابلات","Saved in your tracker":"محفوظة في متابعتك","Meet all target conditions":"تستوفي جميع الشروط","Applied and beyond":"تم التقديم وما بعده","Interview or offer stage":"مرحلة مقابلة أو عرض","LATEST ACTIVITY":"أحدث النشاطات","Recent opportunities":"أحدث الفرص","Your latest saved roles at a glance.":"آخر الوظائف التي حفظتها.","View all opportunities ↗":"عرض كل الفرص ↗","Your pipeline starts here":"تبدأ رحلتك من هنا","Add a genuine job listing to begin tracking your search.":"أضف إعلان وظيفة حقيقيًا لبدء متابعة بحثك.","＋ Add first opportunity":"＋ أضف أول وظيفة","APPLICATION TRACKING":"متابعة التقديمات","Pipeline overview":"نظرة عامة على مراحل التقديم","Keep every next step visible.":"تابع كل خطوة قادمة.","Quality over quantity":"الجودة أهم من الكمية","OPPORTUNITY DATABASE":"قاعدة بيانات الفرص","Job discovery.":"اكتشاف الوظائف.","Collect, qualify, and prioritize opportunities that fit your target profile.":"اجمع الفرص المناسبة، وتحقق منها، ورتب أولوياتك.","＋ Add opportunity":"＋ أضف فرصة","Search job title, company, location...":"ابحث بالمسمى الوظيفي أو الشركة أو الموقع...","All statuses":"كل الحالات","All eligibility":"كل مستويات الأهلية","Qualified only":"المؤهلة فقط","Needs verification / not qualified":"تحتاج تحقق / غير مؤهلة","POSITION":"المسمى الوظيفي","LOCATION":"الموقع","MONTHLY PAY":"الراتب الشهري","FIT CHECK":"مدى المطابقة","STAGE":"المرحلة","ACTIONS":"الإجراءات","Qualification is based on verified listing details.":"يعتمد التقييم على تفاصيل إعلان تم التحقق منها.","YOUR APPLICATION JOURNEY":"رحلة التقديم","A clear view of every opportunity you have pursued.":"عرض واضح لكل فرصة تقدمت إليها.","EMPLOYER DIRECTORY":"دليل الشركات","Employers represented in your saved opportunities.":"الشركات الموجودة في فرصك المحفوظة.","DISCOVERY NETWORK":"شبكة البحث","Start with employer-direct listings and remote-first job boards.":"ابدأ بإعلانات الشركات المباشرة ومنصات الوظائف عن بُعد.","Source directory — connected public job feeds":"دليل المصادر — ليس محرك جلب تلقائيًا حتى الآن","WORKSPACE CONFIGURATION":"إعدادات مساحة العمل","Your saved criteria for finding the right next role.":"معاييرك المحفوظة للعثور على الوظيفة المناسبة.","APPEARANCE & LANGUAGE":"المظهر واللغة","Personalize your workspace":"خصص مساحة العمل","Interface language":"لغة الواجهة","Accent color":"اللون الأساسي","Choose a language and accent color. Your preferences are saved on this device.":"اختر اللغة واللون الأساسي. سيتم حفظ تفضيلاتك على هذا الجهاز.","TARGET OPPORTUNITY PROFILE":"ملف الوظيفة المستهدفة","Candidate preferences":"تفضيلات المرشح","Candidate location":"موقع المرشح","Egypt":"مصر","Work arrangement":"نظام العمل","Fully remote only":"عن بُعد بالكامل فقط","Location eligibility":"الدول المؤهلة","Egypt explicitly accepted or worldwide including Egypt":"قبول مصر صراحة أو عمل عالمي يشمل مصر","Minimum compensation":"الحد الأدنى للراتب","Verified / published · USD 600 per month":"موثق / معلن · 600 دولار شهريًا","Target roles":"المسميات المستهدفة","Verification policy":"سياسة التحقق","OPPORTUNITY DETAILS":"تفاصيل الفرصة","Add an opportunity":"إضافة فرصة","Job title *":"المسمى الوظيفي *","Company *":"الشركة *","Location":"الموقع","Monthly salary (USD)":"الراتب الشهري (دولار)","Status":"الحالة","Original listing URL":"رابط الإعلان الأصلي","Egypt eligibility":"أهلية مصر","Notes":"ملاحظات","Cancel":"إلغاء","Save opportunity":"حفظ الفرصة","Export":"تصدير","Delete":"حذف","Saved":"محفوظة","Ready to apply":"جاهزة للتقديم","Applied":"تم التقديم","Interview":"مقابلة","Offer":"عرض عمل","Rejected":"مرفوضة","Not a fit":"غير مناسبة","Egypt accepted":"مصر مقبولة","Worldwide":"عالمي","Not eligible":"غير مؤهل","Hybrid":"هجين","On-site":"من مقر العمل","Unverified":"غير متحقق منه","Qualified":"مؤهلة","Verify":"تحقق","Not qualified":"غير مؤهلة","Salary unlisted":"الراتب غير معلن","No matching opportunities yet.":"لا توجد فرص مطابقة حاليًا.","Company profiles appear here after you add opportunities.":"ستظهر الشركات هنا بعد إضافة فرص."
 };
 Object.assign(words,{"Preview / Print":"عرض PDF","Print / Save PDF":"تنزيل PDF","application submitted":"طلب تقديم مُرسل","applications submitted":"طلبات تقديم مُرسلة","Files stay in this browser on this device.":"تظل الملفات محفوظة في هذا المتصفح وعلى هذا الجهاز.","20 MB each":"20 ميجابايت لكل ملف","Export text backup":"تصدير نسخة احتياطية نصية","Import backup":"استيراد نسخة احتياطية","Your CV library is stored locally in this browser.":"مكتبة السير الذاتية محفوظة محليًا في هذا المتصفح.","Loading CV library…":"جارٍ تحميل مكتبة السير الذاتية…","Original":"الأصل","Use":"استخدم","Save tailored version":"حفظ النسخة المخصصة","Update tailored version":"تحديث النسخة المخصصة","New version":"نسخة جديدة","Loading saved CVs…":"جارٍ تحميل السير الذاتية المحفوظة…",
  "↻ Refresh":"↻ تحديث","↻ Refresh listings":"↻ تحديث الوظائف","↻ Refreshing…":"↻ جاري التحديث…",
  "Run new source scan ↗":"تشغيل بحث جديد ↗","Fresh remote opportunities":"وظائف عن بُعد جديدة",
  "Refresh loads the latest published cache; run a new source scan from GitHub Actions.":"زر التحديث يجلب أحدث بيانات منشورة؛ ويمكن تشغيل بحث جديد من GitHub Actions.",
  "Refreshing…":"جاري التحديث…",
  "Print / Save PDF":"طباعة / حفظ PDF",
  "SEARCH INTELLIGENCE":"مؤشرات البحث","Search activity":"نشاط البحث","Live status from the latest published job feed and employer scan.":"الحالة من آخر تغذية وظائف منشورة وفحص للشركات.","Public listings":"إعلانات عامة","Latest cached feed":"آخر تغذية محفوظة","Companies scanned":"الشركات التي تم فحصها","Employer directory scan":"فحص دليل الشركات","ATS boards found":"لوحات ATS المكتشفة","Career systems discovered":"أنظمة التوظيف المكتشفة","ATS jobs imported":"وظائف مستوردة من ATS","Direct ATS job records":"إعلانات مستوردة مباشرة من أنظمة الشركات","Loading source status…":"جارٍ تحميل حالة المصادر…","Explore opportunities ↗":"استكشف الوظائف ↗","Preview / Print":"معاينة / طباعة",
  "AUTOMATED SOURCE MONITOR":"مراقبة مصادر الوظائف الآلية","Company ATS scan status":"حالة فحص أنظمة التوظيف بالشركات","Weekly discovery of public employer career boards. Workday sites are recorded for manual review when automated access is blocked.":"اكتشاف أسبوعي لصفحات التوظيف العامة للشركات. تُسجل صفحات Workday للمراجعة اليدوية عند تعذر الوصول الآلي.","Companies scanned":"عدد الشركات التي تم فحصها","ATS boards found":"لوحات التوظيف المكتشفة","Jobs imported from ATS":"وظائف مستوردة من أنظمة الشركات","Scan issues / blocked boards":"مشكلات الفحص / اللوحات المحجوبة","Loading scan status…":"جارٍ تحميل حالة الفحص…","No ATS providers detected yet.":"لم يتم اكتشاف مزودي ATS بعد.","Connected job discovery network":"شبكة بحث وظائف متصلة","Daily public job feeds are refreshed automatically. Company ATS boards are scanned separately each week. Every listing still requires employer-level verification of Egypt eligibility, remote status, salary, and freshness.":"يتم تحديث مصادر الوظائف العامة يوميًا تلقائيًا، وفحص لوحات الشركات أسبوعيًا بشكل منفصل. يظل كل إعلان بحاجة للتحقق من قبول مصر والعمل عن بُعد والراتب وحداثة الإعلان.","Run company ATS scan ↗":"تشغيل فحص أنظمة الشركات ↗","Run daily feed refresh ↗":"تشغيل تحديث الوظائف اليومي ↗",
   "New today":"جديدة اليوم","Strong / possible match":"تطابق قوي / محتمل","Sort: best match":"ترتيب: الأعلى تطابقًا","Sort: newest posted":"ترتيب: الأحدث نشرًا","Sort: highest salary":"ترتيب: الأعلى راتبًا","New":"جديدة","Why this score?":"ليه التقييم ده؟","Strengths":"نقاط القوة","Weaknesses":"نقاط الضعف","Missing skills":"مهارات ناقصة","Not qualified because":"غير مؤهلة بسبب","Qualified today":"المؤهلة اليوم","Remote · Egypt · $600+/mo":"عن بُعد · مصر · 600$+ شهريًا","New since last scan":"جديدة منذ آخر فحص","First seen in latest scan":"ظهرت لأول مرة في آخر فحص","Strong Match":"تطابق قوي","Possible Match":"تطابق محتمل","Weak Match":"تطابق ضعيف","Scanned daily at 08:00 Cairo time from Remotive, Remote OK, Jobicy, and employer career boards.":"يتم الفحص يوميًا الساعة 8:00 صباحًا بتوقيت القاهرة من Remotive وRemote OK وJobicy وصفحات توظيف الشركات."
 });
 let lang=localStorage.getItem(LK)==="ar"?"ar":"en";
 let accent=localStorage.getItem(CK)||"#8175f5";
 const originals=new WeakMap();
 function walkTranslate(root=document.body){
  const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);
  let n;
  while((n=walker.nextNode())){
   if(n.parentElement?.closest("#languageToggle"))continue;
   if(!originals.has(n))originals.set(n,n.nodeValue);
   const source=originals.get(n).trim();
   if(!source)continue;
   const translated=words[source];
   const next=lang==="ar"?(translated||source):source;
   if(n.nodeValue!==next)n.nodeValue=next;
  }
  root.querySelectorAll?.("input[placeholder],textarea[placeholder]").forEach(el=>{
   if(!el.dataset.enPlaceholder)el.dataset.enPlaceholder=el.placeholder;
   el.placeholder=lang==="ar"?(words[el.dataset.enPlaceholder]||el.dataset.enPlaceholder):el.dataset.enPlaceholder;
  });
 }
 function updateLanguage(next){
  lang=next==="ar"?"ar":"en";
  localStorage.setItem(LK,lang);
  document.documentElement.lang=lang;
  document.documentElement.dir=lang==="ar"?"rtl":"ltr";
  document.body.classList.toggle("rtl",lang==="ar");
  walkTranslate();
  const toggle=$("#languageToggle");
  if(toggle)toggle.textContent=lang==="ar"?"English":"عربي";
  const select=$("#languageSelect");if(select)select.value=lang;
  const date=$("#date");if(date)date.textContent=new Intl.DateTimeFormat(lang==="ar"?"ar-EG":"en",{month:"short",day:"numeric",year:"numeric"}).format(new Date());
 }
 function mix(hex,r){const v=parseInt(hex.slice(1),16),a=[v>>16,(v>>8)&255,v&255].map(x=>Math.round(x+(255-x)*r));return "#"+a.map(x=>x.toString(16).padStart(2,"0")).join("")}
 function updateAccent(value){
  if(!/^#[0-9a-f]{6}$/i.test(value))return;
  accent=value;localStorage.setItem(CK,value);
  document.documentElement.style.setProperty("--accent",value);
  document.documentElement.style.setProperty("--accent2",mix(value,.27));
  const picker=$("#accentPicker");if(picker)picker.value=value;
  document.querySelectorAll(".swatches [data-color]").forEach(b=>b.classList.toggle("selected",b.dataset.color.toLowerCase()===value.toLowerCase()));
 }
 const toggle=$("#languageToggle");
 if(toggle)toggle.onclick=()=>updateLanguage(lang==="ar"?"en":"ar");
 const select=$("#languageSelect");
 if(select)select.onchange=e=>updateLanguage(e.target.value);
 const picker=$("#accentPicker");
 if(picker)picker.oninput=e=>updateAccent(e.target.value);
 const swatches=$("#accentSwatches");
 if(swatches)swatches.onclick=e=>{const b=e.target.closest("[data-color]");if(b)updateAccent(b.dataset.color)};
 const palette=$("#paletteToggle");
 if(palette)palette.onclick=()=>{switchPage("settings");if(picker){picker.focus();picker.click()}};
 const observer=new MutationObserver(records=>records.forEach(record=>{
  if(record.type==="childList")record.addedNodes.forEach(node=>{if(node.nodeType===1)walkTranslate(node);else if(node.nodeType===3){if(!originals.has(node))originals.set(node,node.nodeValue);const src=originals.get(node).trim();if(lang==="ar"&&words[src])node.nodeValue=words[src]}});
  else if(record.type==="characterData"){if(!originals.has(record.target))originals.set(record.target,record.target.nodeValue);const src=originals.get(record.target).trim();const next=lang==="ar"?(words[src]||src):src;if(record.target.nodeValue!==next)record.target.nodeValue=next}
 }));
 observer.observe(document.body,{subtree:true,childList:true,characterData:true});
 updateAccent(accent);
 updateLanguage(lang);
})();


/* Multi-CV library: PDF preview/print and application usage tracking */
(function(){
 const DB_NAME='careeros.cv-library.v1',byId=id=>document.getElementById(id);
 let db=null,items=[],editingVersionId=null;
 const MAX_FILE_SIZE=20*1024*1024,submittedStatuses=['Applied','Interview','Offer','Rejected'];
 const makeId=()=>crypto.randomUUID?crypto.randomUUID():String(Date.now())+'-'+Math.random().toString(36).slice(2);
 const safe=value=>String(value==null?'':value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const download=(blob,name)=>{const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1200);};
 function openDB(){return new Promise((resolve,reject)=>{const req=indexedDB.open(DB_NAME,1);req.onupgradeneeded=()=>{if(!req.result.objectStoreNames.contains('items'))req.result.createObjectStore('items',{keyPath:'id'});};req.onsuccess=()=>{db=req.result;resolve();};req.onerror=()=>reject(req.error||new Error('Could not open local CV storage'));req.onblocked=()=>reject(new Error('Close other CareerOS tabs and reload.'));});}
 function request(method,value){return new Promise((resolve,reject)=>{const tx=db.transaction('items',method==='getAll'||method==='get'?'readonly':'readwrite'),os=tx.objectStore('items'),req=value===undefined?os[method]():os[method](value);req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error||new Error('CV storage request failed'));tx.onerror=()=>reject(tx.error||new Error('CV storage transaction failed'));});}
 const allItems=()=>request('getAll'),saveItem=item=>request('put',item),deleteItem=id=>request('delete',id);
 async function extractText(file){
  const name=file.name.toLowerCase(),buffer=await file.arrayBuffer();
  if(name.endsWith('.txt'))return new TextDecoder('utf-8').decode(buffer).replace(/^\uFEFF/,'').trim();
  if(name.endsWith('.pdf')){
   if(!window.pdfjsLib)throw new Error('PDF reader did not load. Check your connection and reload.');
   window.pdfjsLib.GlobalWorkerOptions.workerSrc='https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
   const pdf=await window.pdfjsLib.getDocument({data:new Uint8Array(buffer)}).promise,parts=[];
   for(let pageNo=1;pageNo<=pdf.numPages;pageNo++){const page=await pdf.getPage(pageNo),content=await page.getTextContent();parts.push(content.items.map(x=>x.str).join(' '));}
   return parts.join('\n\n').trim();
  }
  if(name.endsWith('.docx')){
   if(!window.mammoth)throw new Error('DOCX reader did not load. Check your connection and reload.');
   const result=await window.mammoth.extractRawText({arrayBuffer:buffer});return (result.value||'').trim();
  }
  throw new Error('Unsupported file type. Use PDF, DOCX, or TXT.');
 }
 function usageCount(cvId){return jobs.filter(j=>j.cvVersionId===cvId&&submittedStatuses.includes(j.status)).length;}
 function baseUsageCount(baseId){const versions=new Set(items.filter(x=>x.kind==='tailored'&&x.baseId===baseId).map(x=>x.id));return jobs.filter(j=>versions.has(j.cvVersionId)&&submittedStatuses.includes(j.status)).length;}
 function printableHtml(item){
  const title=safe(item.name||'Curriculum Vitae'),raw=String(item.text||'').replace(/\r\n?/g,'\n');
  const blocks=raw.split(/\n{2,}/).map(part=>'<p>'+safe(part).replace(/\n/g,'<br>')+'</p>').join('');
  return '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+'</title><style>@page{size:A4;margin:18mm 17mm}*{box-sizing:border-box}body{font-family:Arial,Helvetica,sans-serif;color:#202433;font-size:10.5pt;line-height:1.48;max-width:780px;margin:32px auto;padding:0 22px}h1{font-size:19pt;margin:0 0 18px;padding-bottom:10px;border-bottom:2px solid #5b55c8;color:#24264a}p{margin:0 0 10px;overflow-wrap:anywhere}.toolbar{position:sticky;top:0;background:#fff;padding:12px 0;border-bottom:1px solid #ddd;margin-bottom:22px;display:flex;gap:10px}button{border:0;border-radius:7px;background:#5149bb;color:#fff;padding:10px 16px;font-size:14px;cursor:pointer}.note{font-size:12px;color:#626779}@media print{body{margin:0;padding:0}.toolbar,.note{display:none}}</style></head><body><div class="toolbar"><button onclick="window.print()">Print / Save as PDF</button><span class="note">Choose Save as PDF in the print destination.</span></div><h1>'+title+'</h1>'+blocks+'</body></html>';
 }
 function preview(item){
  if(item.blob&&(/pdf/i.test(item.type||'')||/\.pdf$/i.test(item.fileName||''))){
   const url=URL.createObjectURL(item.blob),win=window.open(url,'_blank');
   if(!win){URL.revokeObjectURL(url);toast('Allow pop-ups to preview this PDF.');return;}
   setTimeout(()=>URL.revokeObjectURL(url),60000);return;
  }
  if(!item.text){toast(item.extractError||'No readable text is available to create a PDF preview.');return;}
  const win=window.open('','_blank');if(!win){toast('Allow pop-ups to open the PDF-ready preview.');return;}
  win.document.open();win.document.write(printableHtml(item));win.document.close();
 }
 function fillSelects(){
  const jobSelect=byId('cvJob'),baseSelect=byId('cvBase');if(!jobSelect||!baseSelect)return;
  const oldJob=jobSelect.value,oldBase=baseSelect.value;
  jobSelect.innerHTML='<option value="">Choose a saved job…</option>'+jobs.map(j=>'<option value="'+safe(j.id)+'">'+safe(j.title)+' — '+safe(j.company)+'</option>').join('');
  baseSelect.innerHTML='<option value="">Choose a CV…</option>'+items.filter(x=>x.kind==='base').map(x=>'<option value="'+safe(x.id)+'">'+safe(x.name)+' ('+safe(x.fileName)+')</option>').join('');
  jobSelect.value=oldJob;baseSelect.value=oldBase;
 }
 function render(){
  const library=byId('cvLibrary'),versionsBox=byId('cvVersions');if(!library||!versionsBox)return;
  const bases=items.filter(x=>x.kind==='base'),versions=items.filter(x=>x.kind==='tailored').sort((a,b)=>(b.updated||b.created)-(a.updated||a.created));
  const summary=byId('cvSummary');if(summary)summary.textContent=bases.length+' original CVs · '+versions.length+' tailored versions';
  library.innerHTML=bases.length?bases.map(x=>'<div class="cv-file"><div class="cv-file-icon">'+safe((x.fileName||'CV').split('.').pop().toUpperCase())+'</div><div class="cv-file-info"><b>'+safe(x.name)+'</b><small>'+safe(x.fileName||'Restored text backup')+' · '+(x.size?Math.round(x.size/1024)+' KB · ':'')+(x.text?x.text.length.toLocaleString()+' extracted characters':safe(x.extractError||'Text extraction unavailable'))+'</small></div><div class="cv-file-actions"><button class="ghost" data-cv-preview="'+safe(x.id)+'">Preview / Print</button>'+(x.blob?'<button class="ghost" data-cv-original="'+safe(x.id)+'">Original</button>':'')+'<button class="ghost" data-cv-load="'+safe(x.id)+'">Use</button><button class="cv-remove" data-cv-delete="'+safe(x.id)+'" title="Delete">×</button></div></div>').join(''):'<div class="empty">No CVs uploaded yet.</div>';
  versionsBox.innerHTML=versions.length?versions.map(v=>{const job=jobs.find(j=>j.id===v.jobId),base=items.find(x=>x.id===v.baseId),count=usageCount(v.id);return '<div class="cv-version"><div class="cv-version-main"><b>'+safe(v.name)+'</b><small>'+safe(job?job.title+' · '+job.company:'Job not found')+' · Base: '+safe(base?base.name:'Unavailable')+'</small><span class="cv-usage-count">'+count+' application'+(count===1?'':'s')+' submitted</span></div><div class="cv-version-actions"><button class="ghost" data-cv-preview="'+safe(v.id)+'">Preview / Print</button><button class="ghost" data-cv-open="'+safe(v.id)+'">Edit</button><button class="ghost" data-cv-download="'+safe(v.id)+'">Print / Save PDF</button><button class="cv-remove" data-cv-delete="'+safe(v.id)+'">×</button></div></div>';}).join(''):'<div class="empty">No tailored CV versions yet.</div>';
  fillSelects();
 }
 async function reload(){items=await allItems();render();}
 const fileInput=byId('cvFiles');
 if(fileInput)fileInput.addEventListener('change',async event=>{
  const files=Array.from(event.target.files||[]);event.target.value='';if(!files.length)return;
  const progress=byId('cvProgress');let done=0,added=0,errors=[];
  if(progress)progress.textContent='Preparing '+files.length+' file(s)…';
  for(const file of files){
   if(!/\.(pdf|docx|txt)$/i.test(file.name)){errors.push(file.name+': unsupported format');continue;}
   if(file.size>MAX_FILE_SIZE){errors.push(file.name+': exceeds 20 MB');continue;}
   const item={id:makeId(),kind:'base',name:file.name.replace(/\.[^.]+$/,''),fileName:file.name,size:file.size,type:file.type,blob:file,text:'',created:Date.now()};
   try{item.text=await extractText(file);item.extractedAt=Date.now();if(!item.text)item.extractError='No selectable text found; scanned PDF may require OCR.';}
   catch(error){item.extractError=error.message||'Text extraction failed.';}
   try{await saveItem(item);added++;}catch(error){errors.push(file.name+': '+(error.message||'could not save'));}
   done++;if(progress)progress.textContent='Processed '+done+' / '+files.length+' file(s)…';
  }
  await reload();if(progress)progress.textContent=added+' CV file(s) saved.'+(errors.length?' '+errors.length+' issue(s).':'');
  toast(added+' CV file(s) saved'+(errors.length?' · '+errors.length+' issue(s)':''));
 });
 const baseSelect=byId('cvBase');
 if(baseSelect)baseSelect.addEventListener('change',()=>{
  const item=items.find(x=>x.id===baseSelect.value);if(!item)return;
  if(!editingVersionId)byId('cvVersionName').value=item.name+' — tailored';
  if(item.text)byId('cvDraft').value=item.text;
 });
 const loadButton=byId('cvLoad');
 if(loadButton)loadButton.addEventListener('click',()=>{
  const item=items.find(x=>x.id===byId('cvBase').value);if(!item){toast('Choose a starting CV first');return;}
  if(item.text){byId('cvDraft').value=item.text;toast('CV text loaded');}else toast(item.extractError||'No extracted text available.');
 });
 const saveButton=byId('cvSave');
 if(saveButton)saveButton.addEventListener('click',async()=>{
  const job=jobs.find(x=>x.id===byId('cvJob').value),base=items.find(x=>x.id===byId('cvBase').value),draft=byId('cvDraft').value.trim();
  if(!job||!base||!draft){toast('Choose a job, a base CV, and enter CV text');return;}
  const existing=editingVersionId?items.find(x=>x.id===editingVersionId):null;
  const version={...(existing||{}),id:existing?existing.id:makeId(),kind:'tailored',name:byId('cvVersionName').value.trim()||base.name+' — '+job.title,jobId:job.id,baseId:base.id,text:draft,created:existing?existing.created:Date.now(),updated:Date.now()};
  try{await saveItem(version);if(existing&&existing.jobId!==job.id){const previous=jobs.find(x=>x.id===existing.jobId);if(previous&&previous.cvVersionId===existing.id)delete previous.cvVersionId;}job.cvVersionId=version.id;localStorage.setItem(KEY,JSON.stringify(jobs));editingVersionId=null;saveButton.textContent='Save tailored version';await reload();toast(existing?'Tailored CV updated':'Tailored CV saved and linked to this job');}
  catch(error){toast('Could not save CV: '+(error.message||'storage error'));}
 });
 const resetButton=byId('cvReset');if(resetButton)resetButton.addEventListener('click',()=>{editingVersionId=null;byId('cvJob').value='';byId('cvBase').value='';byId('cvVersionName').value='';byId('cvDraft').value='';saveButton.textContent='Save tailored version';toast('Ready for a new tailored CV');});
 const backupButton=byId('cvBackup'),backupInput=byId('cvBackupFile'),importButton=byId('cvImportBackup');
 if(importButton&&backupInput)importButton.addEventListener('click',()=>backupInput.click());
 if(backupButton)backupButton.addEventListener('click',()=>{const backup={format:'CareerOS-CV-Backup',version:1,exportedAt:new Date().toISOString(),items:items.map(x=>({id:x.id,kind:x.kind,name:x.name,fileName:x.fileName||'',size:x.size||0,type:x.type||'',text:x.text||'',extractError:x.extractError||'',jobId:x.jobId||'',baseId:x.baseId||'',created:x.created||Date.now(),updated:x.updated||null}))};download(new Blob([JSON.stringify(backup,null,2)],{type:'application/json'}),'careeros-cv-backup.json');toast('CV text backup exported');});
 if(backupInput)backupInput.addEventListener('change',async event=>{const file=event.target.files?.[0];event.target.value='';if(!file)return;try{const data=JSON.parse(await file.text());if(data.format!=='CareerOS-CV-Backup'||!Array.isArray(data.items))throw new Error('This is not a CareerOS CV backup.');let count=0;for(const raw of data.items){if(!raw||!['base','tailored'].includes(raw.kind)||typeof raw.text!=='string')continue;const prior=items.find(x=>x.id===raw.id);await saveItem({...raw,blob:prior?.blob||null});count++;}await reload();toast(count+' CV backup item(s) restored. Original binary files are not included in text backups.');}catch(error){toast('Backup import failed: '+(error.message||'invalid file'));}});
 document.addEventListener('click',async event=>{
  const previewButton=event.target.closest('[data-cv-preview]');if(previewButton){const item=items.find(x=>x.id===previewButton.dataset.cvPreview);if(item)preview(item);}
  const load=event.target.closest('[data-cv-load]');if(load){const item=items.find(x=>x.id===load.dataset.cvLoad);if(item){byId('cvBase').value=item.id;byId('cvJob').value='';editingVersionId=null;saveButton.textContent='Save tailored version';byId('cvVersionName').value=item.name+' — tailored';if(item.text){byId('cvDraft').value=item.text;toast('CV text loaded into editor');}else toast(item.extractError||'No extracted text available.');}}
  const original=event.target.closest('[data-cv-original]');if(original){const item=items.find(x=>x.id===original.dataset.cvOriginal);if(item?.blob)download(item.blob,item.fileName||item.name);}
  const remove=event.target.closest('[data-cv-delete]');if(remove){const item=items.find(x=>x.id===remove.dataset.cvDelete);if(!item)return;const linked=item.kind==='base'?items.filter(x=>x.kind==='tailored'&&x.baseId===item.id):[],prompt=linked.length?'This CV is used by '+linked.length+' tailored version(s). Delete it and those versions?':'Delete this CV item?';if(confirm(prompt)){try{for(const v of linked){await deleteItem(v.id);const j=jobs.find(x=>x.id===v.jobId);if(j?.cvVersionId===v.id)delete j.cvVersionId;}await deleteItem(item.id);if(item.kind==='tailored'){const j=jobs.find(x=>x.id===item.jobId);if(j?.cvVersionId===item.id)delete j.cvVersionId;}localStorage.setItem(KEY,JSON.stringify(jobs));if(editingVersionId===item.id)editingVersionId=null;await reload();toast('CV item deleted');}catch(error){toast('Delete failed: '+(error.message||'storage error'));}}}
  const open=event.target.closest('[data-cv-open]');if(open){const v=items.find(x=>x.id===open.dataset.cvOpen);if(v){editingVersionId=v.id;byId('cvJob').value=v.jobId;byId('cvBase').value=v.baseId;byId('cvVersionName').value=v.name;byId('cvDraft').value=v.text;saveButton.textContent='Update tailored version';switchPage('cvs');}}
  const downloadVersion=event.target.closest('[data-cv-download]');if(downloadVersion){const v=items.find(x=>x.id===downloadVersion.dataset.cvDownload);if(v)preview(v);}
 });
 document.querySelector('[data-page="cvs"]')?.addEventListener('click',fillSelects);
 document.addEventListener('careeros:jobs-updated',render);
 openDB().then(reload).catch(error=>{const progress=byId('cvProgress');if(progress)progress.textContent=error.message||'Local CV storage is unavailable.';toast('CV storage unavailable. Check browser storage permissions.');});
})();

/* Import public-feed listings into the browser-local tracker only after user action. */
window.addEventListener("careeros:import-job", event => {
 const item=event.detail||{},sourceId=String(item.id||"");
 if(!item.url||jobs.some(j=>j.url===item.url||(sourceId&&j.sourceId===sourceId))){toast("This listing is already in your tracker");return;}
 jobs.unshift({
  id:crypto.randomUUID?.()||String(Date.now()),sourceId,title:item.title||"Untitled role",
  company:item.company||"Unknown company",location:item.location||"Remote",
  salary:item.salary_monthly_usd?Number(item.salary_monthly_usd):"",
  work:item.work||"Unverified",eligibility:item.eligibility||"Unverified",
  status:"Saved",url:item.url,source:item.source||"",
  publishedAt:item.published_at||"",created:Date.now(),
  notes:["Imported from "+(item.source||"public job feed"),"Published salary: "+(item.salary_text||"not supplied"),item.description_excerpt||""].filter(Boolean).join(" · ")
 });
 persist();document.dispatchEvent(new Event("careeros:jobs-updated"));toast("Listing added to your tracker");switchPage("jobs");
});
