// Old ".html" addresses: GitHub Pages can't send real 301 redirects, so send visitors to the clean URL here.
// (Each page's canonical tag already tells Google the clean URL is the real one.)
(function(){
  try{
    if(!/(^|\.)thedoctornetwork\.com\.au$/.test(location.hostname)) return;
    var p=location.pathname;
    if(!/\.html$/.test(p)) return;
    p=p.replace(/\.html$/,'').replace(/(^|\/)index$/,'$1');
    location.replace((p||'/')+location.search+location.hash);
  }catch(e){}
})();


const CONFIG = window.TDN_CONFIG || {};
const API_URL = CONFIG.APPS_SCRIPT_URL || "";
const API_CONFIGURED = API_URL && !API_URL.includes("PASTE_YOUR_");

const mb=document.querySelector('.menu-button'), mn=document.querySelector('.mobile-nav');
if(mb&&mn){mb.addEventListener('click',()=>{const open=mn.classList.toggle('open');mb.setAttribute('aria-expanded',String(open));mb.textContent=open?'×':'☰';});}

// Jobs Radar announcement banner — dismiss persists per browser
const radarBanner=document.getElementById('radarBanner');
if(radarBanner){
  const closeBtn=radarBanner.querySelector('.radar-banner-close');
  if(closeBtn) closeBtn.addEventListener('click',()=>{
    radarBanner.classList.add('dismissed');
    try{localStorage.setItem('radarBannerDismissed','1');}catch(e){}
  });
}

function esc(value){
  return String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#039;'}[ch]));
}

async function fileToBase64(file){
  return new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onload=()=>resolve(String(reader.result).split(',')[1] || '');
    reader.onerror=reject;
    reader.readAsDataURL(file);
  });
}

document.querySelectorAll('.demo-form').forEach(form=>{
  form.addEventListener('submit', async e=>{
    e.preventDefault();
    const status=form.querySelector('.form-status');
    const button=form.querySelector('button[type="submit"]');
    const original=button ? button.textContent : '';
    const hp=form.querySelector('[name="website"]');

    if(hp && hp.value) return; // honeypot

    if(!API_CONFIGURED){
      if(status){
        status.textContent='This form is ready, but the Google Apps Script URL still needs to be added in assets/config.js before launch.';
        status.className='form-status error';
      }
      return;
    }

    try{
      if(button){button.disabled=true;button.textContent='Sending…';}
      if(status){status.textContent='';status.className='form-status';}

      const data=new FormData(form);
      const payload=new URLSearchParams();
      payload.set('action','form');
      payload.set('formType',form.dataset.formType || 'website_enquiry');
      payload.set('pageUrl',window.location.href);
      payload.set('submittedAt',new Date().toISOString());

      for(const [key,value] of data.entries()){
        if(value instanceof File){
          if(value && value.size){
            if(value.size > 5 * 1024 * 1024){
              throw new Error('Please upload a CV smaller than 5 MB.');
            }
            payload.set('cvName',value.name);
            payload.set('cvType',value.type || 'application/octet-stream');
            payload.set('cvBase64',await fileToBase64(value));
          }
        } else {
          payload.set(key,value);
        }
      }

      // Copy every enquiry into the TDN CRM as well (doesn't hold up or affect the normal submission).
      try{
        fetch('https://vgavcmazlmgflyqlmbns.supabase.co/functions/v1/website-lead',{
          method:'POST',headers:{'Content-Type':'application/json'},
          body:JSON.stringify(Object.fromEntries(payload.entries()))
        }).catch(()=>{});
      }catch(_){}

      const response=await fetch(API_URL,{
        method:'POST',
        headers:{'Content-Type':'application/x-www-form-urlencoded;charset=UTF-8'},
        body:payload.toString(),
        redirect:'follow'
      });

      const result=await response.json();
      if(!result.ok) throw new Error(result.error || 'Your enquiry could not be sent.');

      form.reset();
      if(typeof gtag==='function'){
        gtag('event','generate_lead',{form_type:form.dataset.formType||'website_enquiry',page_path:location.pathname});
      }
      if(status){
        status.textContent='Thanks! Your enquiry has been sent.';
        status.className='form-status success';
      }
      if(button) button.textContent='Sent ✓';

      setTimeout(()=>{
        if(button){button.disabled=false;button.textContent=original;}
      },3500);

    } catch(err){
      if(status){
        status.textContent=err.message || 'Something went wrong. Please try again.';
        status.className='form-status error';
      }
      if(button){button.disabled=false;button.textContent=original;}
    }
  });
});

// ---------------------------------------------------------------------------
// Jobs data. Live from the jobs sheet when it can be reached; otherwise read
// from the job tiles already baked into the Jobs page (rebuilt every 3 hours).
// ---------------------------------------------------------------------------
let JOB_PAGES={};
async function loadJobPages(){
  try{
    const r=await fetch('job-pages.json?_=' + Math.floor(Date.now()/600000));
    if(r.ok) JOB_PAGES=await r.json();
  }catch(e){}
}
function jobLink(job){
  const page=JOB_PAGES[String(job.jobId||'').trim()];
  return page && page.page ? page.page.replace(/\.html$/,'') : 'opportunity?id=' + encodeURIComponent(job.jobId || '');
}

// "19/10/2026" -> "19 Oct 2026"; other text ("ASAP", "Ongoing", "Feb 2027") is shown as written.
function niceDate(v){
  const s=String(v||'').trim();
  const m=s.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
  if(!m) return s;
  const months=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  const mo=months[parseInt(m[2],10)-1];
  return mo ? `${parseInt(m[1],10)} ${mo} ${m[3]}` : s;
}
function dateRange(job){
  const start=niceDate(job.startDate), end=niceDate(job.endDate);
  if(start && !end && !/^\d{1,2}\/\d{1,2}\/\d{4}$/.test(String(job.startDate||'').trim())) return `Start: ${start}`;
  if(start && end) return `${start} – ${end}`;
  if(start) return `From ${start}`;
  if(end) return `Until ${end}`;
  return '';
}
function subOf(job){
  const v=String(job.subSpecialty || job.subspecialty || '').trim();
  return v.toLowerCase()===String(job.specialty||'').trim().toLowerCase() ? '' : v;
}

// '$2750 per day' / '$2700 - $2900 per day' -> midpoint dollars (same rule as the pay-rates page)
function dayRate(v){
  const s=String(v||'').toLowerCase().replace(/,/g,'');
  if(!s.includes('day')) return null;
  const n=(s.match(/\d+(?:\.\d+)?/g)||[]).map(Number).filter(x=>x>=500&&x<=10000);
  if(!n.length) return null;
  return n.length>=2 ? (n[0]+n[1])/2 : n[0];
}
const money=n=>'$'+Math.round(n).toLocaleString('en-AU');
const prettyRate=v=>String(v||'').replace(/\$(\d{4,})(?!\d)/g,(m,n)=>'$'+Number(n).toLocaleString('en-AU'));

function fromApi(j){
  const sub=subOf(j), specialty=String(j.specialty||'').trim(), location=String(j.location||'').trim();
  return {
    title:j.positionTitle||'Medical opportunity', specialty, sub, location,
    state:String(j.state||'').trim(), type:String(j.employmentType||'').trim(), sector:String(j.sector||'').trim(),
    summary:j.shortSummary||'', dates:dateRange(j), rate:String(j.salaryRate||'').trim(), link:jobLink(j)
  };
}
function fromCard(el){
  const text=s=>(el.querySelector(s)?.textContent||'').trim();
  const pills=[...el.querySelectorAll('.pills .pill')].map(p=>p.textContent.trim());
  const metaEl=el.querySelector('.job-meta');
  const meta=metaEl ? [...metaEl.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent).join('').trim() : '';
  const parts=meta.split(' · ');
  const d=el.dataset;
  return {
    title:text('h3'), specialty:d.specialty||'', sub:('subspecialty' in d) ? d.subspecialty : (parts.length>1?parts[0]:''),
    location:parts.length>1?parts.slice(1).join(' · '):meta,
    state:d.state||'', type:d.type||pills[0]||'', sector:d.sector||pills[1]||'',
    summary:text('p'), dates:text('.job-dates'), rate:text('.job-rate'),
    link:el.querySelector('a')?.getAttribute('href')||'opportunities'
  };
}

// GP roles come from the GP Jobs Board sheets; the builder lists them in gp-job-pages.json.
async function loadGpJobs(){
  try{
    const r=await fetch('gp-job-pages.json?_=' + Math.floor(Date.now()/600000));
    if(!r.ok) return [];
    const d=await r.json();
    return Object.values(d).filter(g=>g && g.page && g.state && g.kind).map(g=>({
      title:`${g.kind==='Locum or permanent'?'Locum or permanent':g.kind} ${g.gp||'GP'}`, specialty:'GP', sub:'', location:g.suburb||'', state:g.state,
      type:g.kind, sector:'', summary:g.summary||'', dates:'', rate:'', link:g.page
    }));
  }catch(e){ return []; }
}

let jobsPromise;
function getJobs(){
  if(jobsPromise) return jobsPromise;
  jobsPromise=(async()=>{
    const [tdn,gp]=await Promise.all([getTdnJobs(),loadGpJobs()]);
    return tdn.concat(gp);
  })();
  return jobsPromise;
}
function getTdnJobs(){
  return (async()=>{
    if(API_CONFIGURED){
      try{
        const ctrl=new AbortController(); const timer=setTimeout(()=>ctrl.abort(),9000);
        const response=await fetch(API_URL + '?action=jobs&_=' + Date.now(), {redirect:'follow',signal:ctrl.signal});
        clearTimeout(timer);
        const result=await response.json();
        if(result.ok && Array.isArray(result.jobs) && result.jobs.length){
          await loadJobPages();
          return result.jobs.map(fromApi);
        }
      }catch(e){}
    }
    try{
      let root=document.getElementById('jobsGrid');
      if(!root){
        const html=await (await fetch('opportunities.html')).text();
        root=new DOMParser().parseFromString(html,'text/html').getElementById('jobsGrid');
      }
      return root ? [...root.querySelectorAll('.job-card')].map(fromCard) : [];
    }catch(e){ return []; }
  })();
}

function jobCard(m){
  const search=esc(`${m.title} ${m.specialty} ${m.sub} ${m.location} ${m.state}`.toLowerCase());
  const lead=m.sub||m.specialty;
  return `<article class="job-card" data-search="${search}" data-specialty="${esc(m.specialty)}" data-subspecialty="${esc(m.sub)}" data-state="${esc(m.state)}" data-type="${esc(m.type)}" data-sector="${esc(m.sector)}">
    <div class="pills">${m.type?`<span class="pill">${esc(m.type)}</span>`:''}${m.sector?`<span class="pill">${esc(m.sector)}</span>`:''}</div>
    <h3>${esc(m.title)}</h3>
    <p>${esc(m.summary)}</p>
    <div class="job-meta">${esc(lead)}${lead&&m.location?' · ':''}${esc(m.location)}${m.dates?`<div class="job-dates">${esc(m.dates)}</div>`:''}${m.rate?`<div class="job-rate">${esc(prettyRate(m.rate))}</div>`:''}</div>
    <a class="text-link" href="${esc(m.link)}">View job</a>
  </article>`;
}

const SPECIALTY_ORDER=['Psychiatry','GP','Radiography'];
const bySpecialtyOrder=(a,b)=>{const i=SPECIALTY_ORDER.indexOf(a),k=SPECIALTY_ORDER.indexOf(b);return (i<0?99:i)-(k<0?99:k)||a.localeCompare(b);};
const BOTH='Locum or permanent';
const typeOk=(m,t)=>!t || m.type===t || m.type===BOTH && (t==='Locum'||t==='Permanent');

function matches(m,f){
  return (!f.q || `${m.title} ${m.specialty} ${m.sub} ${m.location} ${m.state}`.toLowerCase().includes(f.q))
    && (!f.specialty || m.specialty===f.specialty)
    && (!f.sub || m.sub===f.sub)
    && (!f.state || m.state===f.state)
    && typeOk(m,f.type)
    && (!f.sector || m.sector===f.sector);
}
function sorted(list,sort){
  if(sort!=='rate') return list;
  return [...list].sort((a,b)=>(dayRate(b.rate)||0)-(dayRate(a.rate)||0));
}
const uniq=values=>[...new Set(values.filter(Boolean))].sort((a,b)=>a.localeCompare(b));
function fillSelect(el, values, firstLabel, current, order){
  if(!el) return;
  el.innerHTML=`<option value="">${firstLabel}</option>`+uniq(values).sort(order||((a,b)=>a.localeCompare(b))).map(v=>`<option${v===current?' selected':''}>${esc(v)}</option>`).join('');
}
function jobsUrl(f){
  const p=new URLSearchParams();
  Object.entries(f).forEach(([k,v])=>{ if(v) p.set(k,v); });
  const s=p.toString();
  return 'opportunities' + (s ? '?' + s : '');
}

// ----- Jobs page: search, filters, sort, shareable filter links -----
async function loadJobsPage(){
  const grid=document.getElementById('jobsGrid');
  if(!grid) return;
  const status=document.getElementById('jobsStatus');
  const jobs=await getJobs();
  if(!jobs.length){
    grid.innerHTML='';
    if(status) status.innerHTML='There are no public opportunities listed right now. <a class="text-link" href="join">Join the Network</a>';
    return;
  }
  const $=id=>document.getElementById(id);
  const params=new URLSearchParams(location.search);
  const start={q:params.get('q')||'',specialty:params.get('specialty')||'',sub:params.get('sub')||'',state:(params.get('state')||'').toUpperCase(),type:params.get('type')||'',sector:params.get('sector')||''};
  if($('search')) $('search').value=start.q;
  fillSelect($('specialty'),jobs.map(j=>j.specialty),'All specialties',start.specialty,bySpecialtyOrder);
  const refreshSubs=(keep)=>{
    const sp=$('specialty')?.value||'';
    const subs=jobs.filter(j=>!sp||j.specialty===sp).map(j=>j.sub);
    fillSelect($('subspecialty'),subs,'All sub-specialties',keep);
    if($('subspecialty')) $('subspecialty').hidden=!subs.some(Boolean);
  };
  refreshSubs(start.sub);
  fillSelect($('state'),jobs.map(j=>j.state),'All states',start.state);
  fillSelect($('type'),jobs.map(j=>j.type).filter(t=>t!==BOTH),'Permanent / Locum',start.type);
  fillSelect($('sector'),jobs.map(j=>j.sector),'Private / Public',start.sector);

  const bar=document.querySelector('.filter-bar');
  if(bar && !$('sort')){
    bar.insertAdjacentHTML('beforeend','<select id="sort" aria-label="Sort"><option value="">Newest first</option><option value="rate">Highest day rate</option></select><button type="button" class="filter-reset" id="filterReset" hidden>Clear filters</button>');
  }
  const PAGE=30; let limit=PAGE;
  const more=document.createElement('div'); more.className='load-more';
  more.innerHTML='<button type="button" class="button outline">Show more jobs</button>';
  grid.after(more);
  more.firstChild.addEventListener('click',()=>{limit+=PAGE;render();});

  function current(){
    return {q:($('search')?.value||'').toLowerCase().trim(),specialty:$('specialty')?.value||'',sub:$('subspecialty')?.value||'',state:$('state')?.value||'',type:$('type')?.value||'',sector:$('sector')?.value||''};
  }
  function render(){
    const f=current();
    const list=sorted(jobs.filter(j=>matches(j,f)),$('sort')?.value);
    grid.innerHTML=list.slice(0,limit).map(jobCard).join('');
    more.hidden=list.length<=limit;
    const active=Object.values(f).some(Boolean);
    if($('filterReset')) $('filterReset').hidden=!active;
    if(status) status.textContent=list.length ? `${list.length} current opportunit${list.length===1?'y':'ies'}${active?' match your filters':''}` : 'No current opportunities match those filters.';
    try{ history.replaceState(null,'',jobsUrl(f).replace(/^opportunities/,location.pathname)); }catch(e){}
  }
  $('specialty')?.addEventListener('input',()=>refreshSubs(''));
  ['search','specialty','subspecialty','state','type','sector','sort'].forEach(id=>$(id)?.addEventListener('input',()=>{limit=PAGE;render();}));
  $('filterReset')?.addEventListener('click',()=>{
    ['search','specialty','subspecialty','state','type','sector'].forEach(id=>{ if($(id)) $(id).value=''; });
    refreshSubs('');
    limit=PAGE; render();
  });
  render();
}

// ----- Homepage: role finder, live roles card, pay snapshot -----
const STATE_ORDER=['NSW','VIC','QLD','WA','SA','TAS','NT','ACT'];
const byStateOrder=(a,b)=>{const i=STATE_ORDER.indexOf(a),k=STATE_ORDER.indexOf(b);return (i<0?99:i)-(k<0?99:k)||a.localeCompare(b);};

async function loadHomeJobs(){
  const grid=document.getElementById('homeJobsGrid');
  if(!grid) return;
  const status=document.getElementById('homeJobsStatus');
  const jobs=await getJobs();
  if(!jobs.length){
    if(status) status.textContent=grid.querySelector('.job-card') ? '' : 'No public opportunities are listed right now.';
    return;
  }
  const controls=document.getElementById('finderControls');
  const specEl=document.getElementById('finderSpecialties');
  const statesEl=document.getElementById('finderStates');
  const typesEl=document.getElementById('finderTypes');
  const subSel=document.getElementById('finderSub');
  const sortSel=document.getElementById('finderSort');
  const allLink=document.getElementById('finderAll');
  const f={specialty:'',state:'',type:'',sub:''};
  const chip=(group,val,label)=>`<button type="button" class="chip" data-group="${group}" data-value="${esc(val)}" aria-pressed="${val===''}">${esc(label)} <small></small></button>`;
  const types=uniq(jobs.map(j=>j.type).filter(t=>t!==BOTH));

  if(controls && statesEl){
    if(specEl) specEl.innerHTML=chip('specialty','','All specialties')+uniq(jobs.map(j=>j.specialty)).sort(bySpecialtyOrder).map(x=>chip('specialty',x,x)).join('');
    statesEl.innerHTML=chip('state','','All states')+uniq(jobs.map(j=>j.state)).sort(byStateOrder).map(x=>chip('state',x,x)).join('');
    if(typesEl) typesEl.innerHTML=types.length>1 ? chip('type','','Locum and permanent')+types.map(x=>chip('type',x,x)).join('') : '';
    controls.hidden=false;
    controls.addEventListener('click',e=>{
      const b=e.target.closest('.chip'); if(!b) return;
      f[b.dataset.group]=b.dataset.value;
      if(b.dataset.group==='specialty') f.sub='';
      render();
    });
    subSel?.addEventListener('input',()=>{f.sub=subSel.value;render();});
    sortSel?.addEventListener('input',render);
  }
  // chips show how many roles each choice would give with the other filters applied; choices with none are hidden
  function syncChips(){
    controls?.querySelectorAll('.chip').forEach(c=>{
      const g=c.dataset.group, v=c.dataset.value;
      const n=jobs.filter(j=>matches(j,{...f,[g]:v,...(g==='specialty'?{sub:''}:{})})).length;
      c.setAttribute('aria-pressed',String(f[g]===v));
      c.querySelector('small').textContent=n;
      c.hidden=n===0 && f[g]!==v;
    });
    if(subSel){
      const subs=jobs.filter(j=>!f.specialty||j.specialty===f.specialty).map(j=>j.sub);
      fillSelect(subSel,subs,'All sub-specialties',f.sub);
      subSel.hidden=!subs.some(Boolean);
    }
  }
  function render(){
    syncChips();
    const list=sorted(jobs.filter(j=>matches(j,f)),sortSel?.value);
    grid.innerHTML=list.slice(0,grid.classList.contains('swipe-track')?12:6).map(jobCard).join('');
    const kind=[f.sub||f.specialty,f.type&&f.type.toLowerCase()].filter(Boolean).join(' ');
    const place=f.state?` in ${f.state}`:'';
    const noun=n=>`${kind?kind+' ':''}role${n===1?'':'s'}${place}`;
    if(status) status.textContent=list.length
      ? (list.length>6?`Showing 6 of ${list.length} ${noun(list.length)}`:`${list.length} ${noun(list.length)}`)
      : 'Nothing on the board matches that right now. Join the network and we\'ll let you know when something does.';
    if(allLink){
      allLink.textContent=list.length&&list.length<jobs.length ? `See all ${list.length} matching jobs` : `View all ${jobs.length} jobs`;
      allLink.href=jobsUrl(f);
    }
  }
  render();
  liveCard(jobs);
  paySnapshot(jobs);
}

function liveCard(jobs){
  const card=document.getElementById('liveCard');
  if(!card) return;
  card.querySelector('[data-live-count]').textContent=`${jobs.length} roles open right now`;
  const slot=card.querySelector('.live-role');
  const picks=jobs.slice(0,6); let i=0;
  const paint=()=>{
    const m=picks[i%picks.length]; i++;
    slot.innerHTML=`<strong>${esc(m.title)}</strong><span>${esc([m.sub||m.specialty,m.location].filter(Boolean).join(', '))}</span><span>${m.rate?`<b>${esc(prettyRate(m.rate))}</b>`:esc(m.dates)}</span>`;
    slot.href=m.link;
    slot.style.opacity=1;
  };
  const show=()=>{ slot.style.opacity=0; setTimeout(paint,150); };
  paint(); card.hidden=false;
  if(picks.length>1 && !window.matchMedia('(prefers-reduced-motion: reduce)').matches){
    const MS=3000;
    let timer=setInterval(show,MS);
    card.addEventListener('mouseenter',()=>clearInterval(timer));
    card.addEventListener('mouseleave',()=>{timer=setInterval(show,MS);});
  }
}

// Median consultant locum day rate by state, worked out from the same live roles
function paySnapshot(jobs){
  const section=document.getElementById('paySection');
  const bars=document.getElementById('payBars');
  if(!section || !bars) return;
  const junior=/registrar|trainee|medical officer|cmo|resident|junior/i;
  const rows=jobs.filter(j=>/psychiatr/i.test(j.specialty) && !junior.test(j.title))
    .map(j=>({state:j.state,rate:dayRate(j.rate)})).filter(r=>r.rate && r.state);
  if(rows.length<5) return;
  const median=xs=>{xs=[...xs].sort((a,b)=>a-b);const n=xs.length;return n%2?xs[(n-1)/2]:(xs[n/2-1]+xs[n/2])/2;};
  const all=rows.map(r=>r.rate);
  const lo=Math.min(...all)-150, hi=Math.max(...all)+150;
  const pos=v=>((v-lo)/(hi-lo)*100).toFixed(1)+'%';
  const states=uniq(rows.map(r=>r.state)).sort(byStateOrder);
  bars.innerHTML=states.map(s=>{
    const xs=rows.filter(r=>r.state===s).map(r=>r.rate);
    const mn=Math.min(...xs), mx=Math.max(...xs), md=median(xs);
    const known=STATE_ORDER.includes(s);
    const inner=`<span class="st">${esc(s)}</span><span class="pay-track"><span class="pay-range" style="left:${pos(mn)};width:max(6px,calc(${pos(mx)} - ${pos(mn)}))"></span><span class="pay-median" style="left:${pos(md)}"></span></span><span class="val">${money(md)}<small>${xs.length} role${xs.length===1?'':'s'}</small></span>`;
    return known ? `<a class="pay-row" href="locum-psychiatrist-jobs-${s.toLowerCase()}" aria-label="${esc(s)}: median ${money(md)} per day across ${xs.length} roles">${inner}</a>` : `<div class="pay-row">${inner}</div>`;
  }).join('');
  const set=(id,v)=>{const el=document.getElementById(id); if(el) el.textContent=v;};
  set('payMedian',money(median(all)));
  set('payCount',`${rows.length} consultant locum roles`);
  set('payRange',`${money(Math.min(...all))} to ${money(Math.max(...all))}`);
  section.hidden=false;
}
function setHeadTag(selector,attrs,key,value){
  let el=document.head.querySelector(selector);
  if(!el){
    el=document.createElement(attrs.rel?'link':'meta');
    Object.entries(attrs).forEach(([k,v])=>el.setAttribute(k,v));
    document.head.appendChild(el);
  }
  el.setAttribute(key,value);
}

async function loadJobDetail(){
  const title=document.getElementById('jobTitle');
  if(!title) return;
  const id=new URLSearchParams(location.search).get('id');
  if(!id){
    title.textContent='We couldn’t find this role';
    return;
  }
  try{
    if(!API_CONFIGURED) throw new Error('Integration not configured');
    const response=await fetch(API_URL + '?action=job&id=' + encodeURIComponent(id) + '&_=' + Date.now(),{redirect:'follow'});
    const result=await response.json();
    if(!result.ok || !result.job) throw new Error('Opportunity not found');
    const j=result.job;

    document.title=`${j.positionTitle || 'Opportunity'} | The Doctor Network`;
    title.textContent=j.positionTitle || 'Medical opportunity';
    document.getElementById('jobSummary').textContent=j.shortSummary || '';
    document.getElementById('jobPills').innerHTML=[j.employmentType,j.sector,subOf(j),j.location].filter(Boolean).map(x=>`<span class="pill">${esc(x)}</span>`).join('');
    document.getElementById('enquiryJobId').value=j.jobId || '';
    document.getElementById('enquiryJobTitle').value=j.positionTitle || '';

    const detail=document.getElementById('jobDetail');
    const parts=[];
    if(j.overview) parts.push(`<h2>Overview</h2><p>${esc(j.overview).replace(/\n/g,'<br>')}</p>`);
    if(j.roleDetails) parts.push(`<h3>Role details</h3><p>${esc(j.roleDetails).replace(/\n/g,'<br>')}</p>`);
    if(j.whyConsiderIt) parts.push(`<h3>Why consider the opportunity</h3><p>${esc(j.whyConsiderIt).replace(/\n/g,'<br>')}</p>`);
    if(j.locationInformation) parts.push(`<h3>Location</h3><p>${esc(j.locationInformation).replace(/\n/g,'<br>')}</p>`);
    const range=dateRange(j);
    if(j.salaryRate || range) parts.push(`<div class="job-detail-meta">${range?`<span class="pill">${esc(range)}</span> `:''}${j.salaryRate?`<span class="pill">${esc(j.salaryRate)}</span>`:''}</div>`);
    detail.innerHTML=parts.join('') || '<p>Further details are available in a confidential conversation.</p>';

    // SEO: page-specific description, canonical and share tags
    const pageUrl='https://thedoctornetwork.com.au/opportunity?id='+encodeURIComponent(j.jobId || id);
    const metaDesc=(j.shortSummary || `${j.positionTitle || 'Medical opportunity'} in ${[j.location,j.state].filter(Boolean).join(', ')}`).slice(0,155);
    setHeadTag('meta[name="description"]',{name:'description'},'content',metaDesc);
    setHeadTag('link[rel="canonical"]',{rel:'canonical'},'href',pageUrl);
    setHeadTag('meta[property="og:url"]',{property:'og:url'},'content',pageUrl);
    setHeadTag('meta[property="og:title"]',{property:'og:title'},'content',document.title);
    setHeadTag('meta[property="og:description"]',{property:'og:description'},'content',metaDesc);

    // Google for Jobs structured data (requires title, description, datePosted, hiringOrganization, jobLocation)
    const htmlBlock=(label,text)=>text?`<p><strong>${esc(label)}</strong></p><p>${esc(text).replace(/\n/g,'<br>')}</p>`:'';
    const fullDescription=[
      j.shortSummary?`<p>${esc(j.shortSummary)}</p>`:'',
      htmlBlock('Overview',j.overview),
      htmlBlock('Role details',j.roleDetails),
      htmlBlock('Why consider the opportunity',j.whyConsiderIt),
      htmlBlock('Location',j.locationInformation),
      htmlBlock('Dates',dateRange(j)),
      htmlBlock('Salary / rate',j.salaryRate)
    ].join('') || esc(j.positionTitle || '');
    const typeText=String(j.employmentType || '').toLowerCase();
    const empType=[];
    if(typeText.includes('perm')) empType.push('FULL_TIME');
    if(typeText.includes('locum') || typeText.includes('temp') || typeText.includes('contract')) empType.push('TEMPORARY','CONTRACTOR');
    if(typeText.includes('part')) empType.push('PART_TIME');
    const isoDate=v=>{
      if(!v) return '';
      const au=String(v).trim().match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/); // DD/MM/YYYY from the sheet
      if(au) return `${au[3]}-${au[2].padStart(2,'0')}-${au[1].padStart(2,'0')}`;
      const d=new Date(v); return isNaN(d) ? '' : d.toISOString().slice(0,10);
    };
    const posted=isoDate(j.dateAdded) || isoDate(j.lastUpdated);
    const orgName=(j.organisationDisplay && j.organisationDisplay!=='Confidential') ? j.organisationDisplay : 'The Doctor Network';

    const schema={
      "@context":"https://schema.org",
      "@type":"JobPosting",
      "title":j.positionTitle || '',
      "description":fullDescription,
      "identifier":{"@type":"PropertyValue","name":"The Doctor Network","value":j.jobId || ''},
      "hiringOrganization":{"@type":"Organization","name":orgName,"sameAs":"https://thedoctornetwork.com.au/","logo":"https://thedoctornetwork.com.au/assets/logo-square.png"},
      "jobLocation":{"@type":"Place","address":{"@type":"PostalAddress","addressLocality":j.location || '',"addressRegion":j.state || '',"addressCountry":"AU"}},
      "directApply":true,
      "url":pageUrl
    };
    if(posted) schema.datePosted=posted;
    if(empType.length) schema.employmentType=[...new Set(empType)];
    if(subOf(j) || j.specialty) schema.occupationalCategory=subOf(j) || j.specialty;
    const salaryMatch=String(j.salaryRate||'').replace(/,/g,'').match(/\d+(\.\d+)?/);
    const salaryNum=salaryMatch?parseFloat(salaryMatch[0]):0;
    if(salaryNum){
      const s=String(j.salaryRate).toLowerCase();
      const unit=(s.includes('hour')||s.includes('/hr')||/\bph\b/.test(s))?'HOUR':s.includes('day')?'DAY':s.includes('week')?'WEEK':(salaryNum>10000?'YEAR':'');
      if(unit) schema.baseSalary={"@type":"MonetaryAmount","currency":"AUD","value":{"@type":"QuantitativeValue","value":salaryNum,"unitText":unit}};
    }
    const script=document.createElement('script');
    script.type='application/ld+json';
    script.textContent=JSON.stringify(schema);
    document.head.appendChild(script);
  }catch(err){
    title.textContent='We couldn’t find this role';
    document.getElementById('jobSummary').textContent='This role may have closed or is no longer published. You can still join the network for future opportunities.';
    document.getElementById('jobDetail').innerHTML='<a class="button coral" href="join">Join the Network</a>';
  }
}

loadJobsPage();
loadHomeJobs();
loadJobDetail();

// ----- JOBS OFFLINE switch (temporary). Set to false to bring jobs back; also remove the JOBS OFFLINE block in styles.css and GPJobsBoard/index.html -----
const JOBS_OFFLINE=false;
(function(){
  if(!JOBS_OFFLINE) return;
  document.documentElement.classList.add('jobs-offline');
  const page=(location.pathname.split('/').pop()||'').replace(/\.html$/,'');
  if(!/^(job-|gpjob-|gp-jobs-|locum-psychiatrist-jobs-|opportunit(y|ies)$)|psychiatry-jobs$/.test(page)) return;
  const robots=document.querySelector('meta[name="robots"]')||document.head.appendChild(Object.assign(document.createElement('meta'),{name:'robots'}));
  robots.content='noindex, follow';
  const main=document.querySelector('main'); if(!main) return;
  main.insertAdjacentHTML('afterbegin','<section class="jobs-offline-note"><div class="shell"><h1>Our jobs board is temporarily offline</h1><p>We&rsquo;re still placing doctors. Tell us what you&rsquo;re looking for and we&rsquo;ll be in touch about roles that fit.</p><div class="hero-actions"><a class="button coral" href="join">Join the network</a><a class="button outline" href="contact">Contact us</a></div></div></section>');
})();

// ----- Navigation: real dropdowns + current-page marker (added here so every page gets them) -----
(function(){
  const menus={
    'doctors':[
      ['doctors','For doctors','How the network works for you'],
      ['opportunities','Psychiatry jobs','Locum and permanent roles, all states'],
      ['GPJobsBoard/','GP Jobs Board','Locum, float and permanent GP roles'],
      ['jobs-radar','Jobs Radar','Roles that fit, sent to you weekly'],
      ['locum-psychiatrist-pay-rates','Locum pay rates','What psychiatrists are being offered now'],
      ['doctor-to-australia','Overseas doctors','Your step-by-step course for moving to Australia'],
      ['launch-your-practice','Launch your practice','One flat-fee package for private practice'],
      ['join','Join the Network','You don’t need to be actively looking']
    ],
    'organisations':[
      ['organisations','How we help','Targeted search, quality over volume'],
      ['psychiatry-recruitment','Psychiatry recruitment','Locum, permanent and leadership roles'],
      ['gp-recruitment','GP recruitment','Locums, float cover and permanent GPs'],
      ['find-a-doctor','Find a Doctor','Send us the brief']
    ]
  };
  if(JOBS_OFFLINE){ const off=['opportunities','GPJobsBoard/']; for(const k in menus) menus[k]=menus[k].filter(([h])=>!off.includes(h)); }
  const here=(location.pathname.split('/').pop()||'').replace(/\.html$/,'');
  document.querySelectorAll('.desktop-nav>a').forEach(a=>{
    const href=a.getAttribute('href');
    if(href===here) a.classList.add('is-current');
    const items=menus[href];
    if(!items) return;
    const wrap=document.createElement('div'); wrap.className='nav-item';
    a.replaceWith(wrap); wrap.appendChild(a);
    a.setAttribute('aria-haspopup','true');
    wrap.insertAdjacentHTML('beforeend','<div class="nav-menu"><div class="nav-menu-inner">'+items.map(([h,t,d])=>`<a href="${h}">${t}<small>${d}</small></a>`).join('')+'</div></div>');
    if(items.some(([h])=>h===here)) a.classList.add('is-current');
    wrap.addEventListener('keydown',e=>{ if(e.key==='Escape'){ a.focus(); document.activeElement.blur(); } });
  });
  // Mobile menu: list the same sub-pages under each main link
  document.querySelectorAll('.mobile-nav>a:not(.button)').forEach(a=>{
    const items=menus[a.getAttribute('href')];
    if(!items) return;
    a.classList.add('has-sub');
    a.insertAdjacentHTML('afterend','<div class="mobile-sub">'+items.slice(1).map(([h,t])=>`<a href="${h}"${h===here?' class="is-current"':''}>${t}</a>`).join('')+'</div>');
  });
})();

// ----- Tabs / switches: <div data-tabs="scopeId"> buttons[data-tab] show [data-panel] inside the scope -----
document.querySelectorAll('[data-tabs]').forEach(group=>{
  const tabs=[...group.querySelectorAll('[data-tab]')];
  const scope=document.getElementById(group.dataset.tabs);
  if(!scope) return;
  const select=tab=>{
    tabs.forEach(t=>{t.setAttribute('aria-selected',String(t===tab));t.tabIndex=t===tab?0:-1;});
    scope.querySelectorAll('[data-panel]').forEach(p=>{p.hidden=p.dataset.panel!==tab.dataset.tab;});
  };
  tabs.forEach((t,i)=>{
    t.addEventListener('click',()=>select(t));
    t.addEventListener('keydown',e=>{
      if(e.key!=='ArrowRight'&&e.key!=='ArrowLeft') return;
      const next=tabs[(i+(e.key==='ArrowRight'?1:tabs.length-1))%tabs.length];
      next.focus(); select(next);
    });
  });
});

// ----- Sideways scrollers with previous / next buttons -----
document.querySelectorAll('[data-scroll]').forEach(btns=>{
  const track=document.getElementById(btns.dataset.scroll);
  if(!track) return;
  btns.querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>{
    const step=(track.firstElementChild?.getBoundingClientRect().width||320)+20;
    track.scrollBy({left:b.dataset.dir==='prev'?-step:step,behavior:'smooth'});
  }));
});

// ----- Scroll reveal -----
function initReveals(root=document){
  const els=[...root.querySelectorAll('.reveal:not(.in-view)')];
  if(!els.length) return;
  if('IntersectionObserver' in window){
    const observer=new IntersectionObserver(entries=>{
      entries.forEach(entry=>{
        if(entry.isIntersecting){entry.target.classList.add('in-view');observer.unobserve(entry.target);}
      });
    },{threshold:.08});
    els.forEach(el=>observer.observe(el));
  }else{
    els.forEach(el=>el.classList.add('in-view'));
  }
}
initReveals();

// ----- Header shadow once scrolled; back-to-top button -----
const siteHeader=document.querySelector('.site-header');
if(siteHeader){
  const onScroll=()=>siteHeader.classList.toggle('scrolled', window.scrollY>24);
  onScroll();
  window.addEventListener('scroll',onScroll,{passive:true});
}
(function(){
  const btn=document.createElement('button');
  btn.className='back-to-top';
  btn.type='button';
  btn.setAttribute('aria-label','Back to top');
  btn.innerHTML='&uarr;';
  btn.addEventListener('click',()=>window.scrollTo({top:0,behavior:'smooth'}));
  document.body.appendChild(btn);
  window.addEventListener('scroll',()=>{btn.classList.toggle('visible', window.scrollY>700);},{passive:true});
})();


// ----- Contact form: preselect the enquiry type from ?enquiry=launch (used by the Launch your practice page) -----
(function(){
  try{
    if(new URLSearchParams(location.search).get('enquiry')!=='launch') return;
    const sel=document.querySelector('select[name="enquiryType"]'); if(!sel) return;
    const opt=[...sel.options].find(o=>/launch your practice/i.test(o.textContent)); if(!opt) return;
    sel.value=opt.value||opt.textContent;
    const msg=document.querySelector('textarea[name="message"]');
    if(msg) msg.placeholder='Tell us a little about your practice plans: specialty, location and when you hope to open.';
  }catch(e){}
})();


// ----- Launch your practice page: preselect a package from ?package=launch|grow|complete -----
(function(){
  try{
    const k=new URLSearchParams(location.search).get('package'); if(!k) return;
    const want={launch:'Launch',grow:'Launch + Grow',complete:'Launch + Grow + Support'}[k]; if(!want) return;
    const r=[...document.querySelectorAll('input[name="package"]')].find(i=>i.value===want);
    if(r) r.checked=true;
  }catch(e){}
})();


// ----- Homepage jobs: one card at a time. Swipe, scroll, or use the arrows. No auto-rotation. -----
(function(){
  const wrap=document.getElementById('jobSwipe'); if(!wrap) return;
  const track=wrap.querySelector('.swipe-track'), prev=wrap.querySelector('.prev'), next=wrap.querySelector('.next');
  const count=document.getElementById('swipeCount');
  const cards=()=>[...track.children];
  const index=()=>{ const c=cards(); if(!c.length) return 0; const x=track.scrollLeft+track.clientWidth/2; let best=0,d=1e9; c.forEach((el,i)=>{const m=el.offsetLeft+el.offsetWidth/2, dd=Math.abs(m-x); if(dd<d){d=dd;best=i;}}); return best; };
  const mark=()=>{ const i=index(); cards().forEach((el,k)=>el.classList.toggle('is-current',k===i)); return i; };
  const sync=()=>{ const n=cards().length, i=mark(); prev.disabled=i<=0; next.disabled=i>=n-1; if(count) count.textContent=n?`${i+1} of ${n}`:''; };
  const go=d=>{ const c=cards(), i=Math.max(0,Math.min(c.length-1,index()+d)); if(c[i]) track.scrollTo({left:c[i].offsetLeft-(track.clientWidth-c[i].offsetWidth)/2,behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}); };
  prev.addEventListener('click',()=>go(-1)); next.addEventListener('click',()=>go(1));
  track.addEventListener('keydown',e=>{ if(e.key==='ArrowLeft'){e.preventDefault();go(-1);} if(e.key==='ArrowRight'){e.preventDefault();go(1);} });
  let t, raf; track.addEventListener('scroll',()=>{ cancelAnimationFrame(raf); raf=requestAnimationFrame(mark); clearTimeout(t); t=setTimeout(sync,60); },{passive:true});
  // the smaller cards either side are previews: clicking one brings it into focus instead of opening it
  track.addEventListener('click',e=>{ const card=e.target.closest('.job-card'); if(!card||card.classList.contains('is-current')) return; e.preventDefault(); const c=cards(); go(c.indexOf(card)-index()); },true);
  new MutationObserver(()=>{track.scrollLeft=0;sync();}).observe(track,{childList:true});
  window.addEventListener('resize',sync);
  sync();
})();

/* Why section: three expanding panels */
(function(){
  var wrap=document.getElementById('whyPanels'); if(!wrap) return;
  var panels=[].slice.call(wrap.querySelectorAll('.why-panel'));
  var wide=window.matchMedia('(min-width:1000px)');
  function set(p,open){p.classList.toggle('is-open',open);p.querySelector('.why-panel-head').setAttribute('aria-expanded',open?'true':'false');}
  function only(p){panels.forEach(function(x){set(x,x===p);});}
  panels.forEach(function(p){
    p.addEventListener('mouseenter',function(){if(wide.matches) only(p);});
    p.addEventListener('focusin',function(){if(wide.matches) only(p);});
    p.addEventListener('click',function(e){
      if(wide.matches){only(p);return;}
      if(!e.target.closest('.why-panel-head')) return;
      var open=!p.classList.contains('is-open'); panels.forEach(function(x){set(x,false);}); set(p,open);
    });
  });
  function sync(){if(wide.matches){if(!wrap.querySelector('.is-open')) only(panels[0]);}else{panels.forEach(function(x){set(x,false);});}}
  sync(); wide.addEventListener('change',sync);
})();
