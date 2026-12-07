#!/usr/bin/env python3
"""Builds the free lead magnet for The Australia Roadmap for Doctors course.

    python3 scripts/build_course_checklist.py

free-checklist.html  The sign-up page (Google Ads and the course sales page send people here). The form posts to the
                     Supabase function course-lead, which saves the lead, adds them to the CRM and starts a 5-email series.
your-checklist.html  The checklist itself, linked from email 1. Not in the sitemap and hidden from Google.

The page shell (header, footer, analytics) comes from about.html.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_job_pages import SITE, read, write, set_head, e  # noqa: E402

API = "https://vgavcmazlmgflyqlmbns.supabase.co/functions/v1/course-lead"

CHECKLIST = [
    ("1. Decide", "6 to 12 months before", [
        "List the states and regions you're open to. Regional roles give you far more choice",
        "Talk it through with your family: schools, your partner's work, distance from home",
        "Focus on permanent roles with an employer who will sponsor your visa",
    ]),
    ("2. Find your registration pathway", "Straight away", [
        "Specialists: check if your qualification is on the Medical Board's Expedited Specialist (fast-track) list",
        "Specialists not on the list: read your college's international specialist pages and plan for college assessment",
        "Trained in the UK, Ireland, Canada, the US or NZ? Check if you qualify for the Competent Authority pathway",
        "Everyone else: plan for the Standard pathway and book the AMC MCQ exam",
    ]),
    ("3. Start the paperwork that takes longest", "Straight away", [
        "Open an AMC portfolio and request primary source verification of your degree",
        "Open a MyIntealth account and EPIC portfolio with ECFMG",
        "Book your English test (IELTS, OET, PTE or TOEFL), or confirm you're exempt",
        "Get your passport and qualifications certified correctly, with certified translations if needed",
    ]),
    ("4. Find the right first job", "6 to 9 months before", [
        "Update your CV to the Australian format: 2 to 4 pages, exact dates, no photo",
        "Line up two or three recent clinical referees",
        "Check every role for supervision, location (Medicare rules) and visa sponsorship",
        "Get your job offer in writing, including supervision and sponsorship",
    ]),
    ("5. Register and get your visa", "3 to 6 months before", [
        "Order certificates of good standing from every regulator you've been registered with (valid for 3 months)",
        "Order international police checks for every country you've lived in for 6+ months (valid for 3 months)",
        "Lodge your Ahpra application at least 3 months before your start date",
        "Your employer lodges sponsorship and nomination, then you apply for your visa",
        "Book visa health checks with an approved panel clinic",
    ]),
    ("6. Medicare and your provider number", "Before you start", [
        "Check whether your role is in a DPA (GPs) or DWS (specialists) area if you'll bill Medicare",
        "Ask your employer to help apply for your Medicare provider number before day one",
    ]),
    ("7. Before you fly", "1 to 2 months before", [
        "Arrange health cover for your visa (Overseas Visitors Health Cover, unless you're covered another way)",
        "Book short-term accommodation for your first few weeks",
        "Finish credentialing with your employer: immunisation records, police and Working with Children Checks",
        "Confirm your medical indemnity cover",
    ]),
    ("8. Your first 30 days", "After you land", [
        "Apply for a tax file number (TFN) and open an Australian bank account",
        "Set up your superannuation fund",
        "Attend orientation and meet your supervisor",
        "Check when to swap your overseas driver's licence for a local one",
        "Explore schools and longer-term housing",
    ]),
]


def shell(title, desc, url, robots=None):
    h = set_head(read("about.html"), title, desc, url, og_type="website")
    h = re.sub(r'<meta name="robots"[^>]*>', "", h)
    if robots:
        h = h.replace("</head>", f'<meta name="robots" content="{robots}"></head>', 1)
    return h


def put_main(h, main):
    return re.sub(r"<main>.*?</main>", lambda m: "<main>" + main + "</main>", h, count=1, flags=re.S)


def signup_page():
    fname = "free-checklist.html"
    url = f"{SITE}/{fname}"
    h = shell("Free Checklist: Moving to Australia as a Doctor | The Doctor Network",
              "A free step-by-step checklist for overseas-trained doctors moving to Australia: registration, paperwork, "
              "your first job, visas, Medicare and your first 30 days.", url)
    inside = "".join(f'<article class="feature-card" style="padding:22px"><div class="kicker" style="margin-bottom:4px">{e(when)}</div>'
                     f'<h3 style="margin:0 0 6px">{e(t)}</h3><p style="margin:0;color:var(--muted)">{len(items)} steps</p></article>'
                     for t, when, items in CHECKLIST)
    form = (
        '<form class="form-card" id="leadForm" novalidate><div class="form-grid">'
        '<div class="field"><label for="lfName">First name</label><input id="lfName" name="first_name" required autocomplete="given-name"></div>'
        '<div class="field"><label for="lfLast">Last name</label><input id="lfLast" name="last_name" required autocomplete="family-name"></div>'
        '<div class="field"><label for="lfEmail">Email</label><input id="lfEmail" name="email" type="email" required autocomplete="email"></div>'
        '<div class="field"><label for="lfTrack">Where are you at?</label><select id="lfTrack" name="track">'
        '<option value="specialist">Specialist or GP</option><option value="general">Not a specialist yet</option></select></div>'
        '<div class="field"><label for="lfCountry">Where did you train?</label><input id="lfCountry" name="country" placeholder="e.g. UK, India, South Africa" autocomplete="country-name"></div>'
        '<div class="hp-field" aria-hidden="true"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div>'
        '<div class="field full"><button class="button coral" type="submit" id="lfGo">Email me the checklist →</button>'
        '<p class="form-status" role="status" aria-live="polite" id="lfStatus"></p>'
        '<p style="color:var(--muted);font-size:13px;margin:10px 0 0">We\'ll also send you a few short emails with tips over the next two weeks. '
        'Unsubscribe any time. See our <a class="text-link" href="privacy.html">privacy policy</a>.</p></div>'
        '</div></form>'
        '<div class="form-card" id="leadDone" hidden style="text-align:left"><h3 style="margin-top:0">Check your inbox ✉️</h3>'
        '<p>Your checklist is on its way. It can take a minute or two, so check your spam folder if it doesn\'t arrive.</p>'
        '<p><a class="button coral" href="your-checklist.html">Open the checklist now →</a></p></div>'
    )
    main = (
        '<section class="page-hero"><div class="shell content-grid"><div>'
        '<div class="kicker">Free checklist for overseas doctors</div>'
        '<h1>Moving to Australia as a doctor? Start here.</h1>'
        '<p>Every step of the move in one checklist, in the right order: registration, the paperwork that expires, '
        'finding a first job that can sponsor you, Medicare and your first 30 days.</p>'
        f'</div><div>{form}</div></div></section>'
        '<section class="section white"><div class="shell"><div class="section-heading"><div class="kicker">What\'s inside</div>'
        f'<h2>{sum(len(i) for _, _, i in CHECKLIST)} steps in 8 stages, from deciding to move to your first 30 days.</h2></div>'
        f'<div class="feature-grid">{inside}</div></div></section>'
        '<section class="section"><div class="shell"><p style="color:var(--muted);font-size:14px;max-width:820px">'
        'General information only, not migration, legal, tax or financial advice. For advice about your own visa, speak to a registered migration agent.</p>'
        '<p style="font-size:15px">Want the full step-by-step guide? <a class="text-link" href="doctor-to-australia.html">See The Australia Roadmap for Doctors →</a></p>'
        '</div></section>'
    )
    script = ('<script>(function(){var f=document.getElementById("leadForm");if(!f)return;var st=document.getElementById("lfStatus"),go=document.getElementById("lfGo");'
              'var p=new URLSearchParams(location.search);var src=["utm_source","utm_medium","utm_campaign"].map(function(k){return p.get(k)}).filter(Boolean).join(" / ")||document.referrer||"website";'
              'f.addEventListener("submit",function(ev){ev.preventDefault();var d=new FormData(f);var email=String(d.get("email")||"").trim();'
              'var fn=String(d.get("first_name")||"").trim(),ln=String(d.get("last_name")||"").trim();if(!fn||!ln){st.textContent="Please add your first and last name.";return;}'
              'if(!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(email)){st.textContent="That email address doesn\'t look quite right. Could you check it?";return;}'
              'go.disabled=true;st.textContent="Sending…";'
              f'fetch("{API}",{{method:"POST",headers:{{"Content-Type":"application/json"}},body:JSON.stringify({{action:"signup",name:fn+" "+ln,email:email,track:d.get("track"),country:d.get("country"),website:d.get("website"),source:String(src).slice(0,120)}})}})'
              '.then(function(r){return r.json().then(function(j){return {ok:r.ok,j:j}})}).then(function(x){'
              'if(!x.ok){st.textContent=(x.j&&x.j.error)||"Sorry, something went wrong. Please try again in a moment.";go.disabled=false;return;}'
              'f.hidden=true;document.getElementById("leadDone").hidden=false;'
              'if(window.gtag)gtag("event","generate_lead",{lead_type:"dta_checklist",track:d.get("track")});'
              '}).catch(function(){st.textContent="Sorry, something went wrong. Please try again in a moment.";go.disabled=false;});});})();</script>')
    h = put_main(h, main + script)
    write(fname, h)
    print("built", fname)


def checklist_page():
    fname = "your-checklist.html"
    url = f"{SITE}/{fname}"
    h = shell("Your Checklist: Moving to Australia as a Doctor | The Doctor Network",
              "Your step-by-step checklist for moving to Australia as an overseas-trained doctor.", url, robots="noindex, nofollow")
    groups = []
    k = 0
    for title, when, items in CHECKLIST:
        lis = []
        for it in items:
            lis.append(f'<li><label><input type="checkbox" data-k="{k}"> <span>{e(it)}</span></label></li>')
            k += 1
        groups.append(f'<article class="feature-card" style="padding:26px"><div class="kicker" style="margin-bottom:4px">{e(when)}</div>'
                      f'<h3 style="margin-top:0">{e(title)}</h3><ul class="dta-check">{"".join(lis)}</ul></article>')
    css = ('<style>.dta-check{list-style:none;margin:0;padding:0}.dta-check li{margin:0 0 10px}.dta-check label{display:flex;gap:10px;align-items:flex-start;cursor:pointer;line-height:1.5}'
           '.dta-check input{margin-top:4px;width:18px;height:18px;accent-color:var(--coral);flex:none}.dta-check li.on span{color:var(--muted);text-decoration:line-through}'
           '.dta-grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}@media(max-width:800px){.dta-grid{grid-template-columns:1fr}}'
           '@media print{.radar-banner,header,footer,.no-print{display:none!important}.feature-card{break-inside:avoid;box-shadow:none;border:1px solid #ccc}}</style>')
    main = (
        css +
        '<section class="page-hero"><div class="shell"><div class="kicker">Your free checklist</div>'
        '<h1>Moving to Australia as a doctor</h1>'
        f'<p>{k} steps, in the order that saves you the most time. Tick them off as you go: your ticks are saved on this device.</p>'
        '<div class="hero-actions no-print"><button class="button coral" type="button" onclick="window.print()">Print or save as PDF</button>'
        '<span id="dtaProgress" style="align-self:center;font-weight:700"></span></div></div></section>'
        f'<section class="section white"><div class="shell"><div class="dta-grid">{"".join(groups)}</div>'
        '<div class="feature-card no-print" style="padding:30px;margin-top:26px;background:var(--cream,#F6F3EE)">'
        '<h3 style="margin-top:0">Want every step explained?</h3>'
        '<p><strong>The Australia Roadmap for Doctors</strong> walks you through each of these steps in plain English, with the fees, timeframes and official links, '
        'written by Australian medical recruiters. From A$99.</p>'
        '<p><a class="button coral" href="doctor-to-australia.html">See the course →</a> <a class="button outline" href="join.html">Talk to us about roles</a></p></div>'
        '<p style="color:var(--muted);font-size:14px;margin-top:24px">General information only, current as at December 2026. It isn\'t migration, legal, tax or financial advice. '
        'Rules change often, so always check the official sources.</p></div></section>'
    )
    script = ('<script>(function(){var K="dta_checklist_v1",s={};try{s=JSON.parse(localStorage.getItem(K)||"{}")}catch(e){}'
              'var bs=document.querySelectorAll(".dta-check input"),pr=document.getElementById("dtaProgress");'
              'function upd(){var n=0;bs.forEach(function(b){if(b.checked)n++;b.closest("li").classList.toggle("on",b.checked)});pr.textContent=n+" of "+bs.length+" done";}'
              'bs.forEach(function(b){b.checked=!!s[b.dataset.k];b.addEventListener("change",function(){s[b.dataset.k]=b.checked;try{localStorage.setItem(K,JSON.stringify(s))}catch(e){}upd();});});upd();})();</script>')
    h = put_main(h, main + script)
    write(fname, h)
    print("built", fname)


if __name__ == "__main__":
    signup_page()
    checklist_page()
