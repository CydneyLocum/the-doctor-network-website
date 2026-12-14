#!/usr/bin/env python3
"""Builds doctor-to-australia.html, the sales page for The Australia Roadmap for Doctors online course.

    python3 scripts/build_course_sales_page.py

Design: "Option 2, plans first" (Dec 2026). The page styles come from scripts/course_page/source.css,
scoped under .o2 by scope_css.py and written to assets/course-page.css, so they can't touch the site
header and footer. The shell (header, footer, analytics) comes from about.html.

The buy buttons point at the four Stripe payment links below. The 1:1 call switch swaps each plan between
its course-only link and its course + call link. The course content itself is never in this repo.
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "course_page"))
from build_job_pages import SITE, read, write, set_head, e  # noqa: E402
import scope_css  # noqa: E402

FNAME = "doctor-to-australia.html"
CSS_OUT = "assets/course-page.css"
BUY_COURSE = "https://buy.stripe.com/5kQ28sdnm4zX4q39da9sk00"          # specialist course, A$149
BUY_CALL = "https://buy.stripe.com/eVqdRa2II0jHg8Lahe9sk01"            # specialist course + call, A$449
BUY_GEN_COURSE = "https://buy.stripe.com/eVqaEYgzy3vT3lZahe9sk02"      # non-specialist course, A$99
BUY_GEN_CALL = "https://buy.stripe.com/7sY4gA2II0jH8Gj7529sk03"        # non-specialist course + call, A$399
PRICE_COURSE, PRICE_CALL, PRICE_GEN_COURSE, PRICE_GEN_CALL = 149, 449, 99, 399
LIVE = True
SOON = "mailto:hello@thedoctornetwork.com.au?subject=Doctor%20to%20Australia%20course"
CHECKED = "December 2026"

FAQ = [
    ("Is the information up to date?", f"Every rule, fee and timeframe was checked against official sources in {CHECKED}, each module links to them, and the course shows the date we last checked. We review the whole course every 6 months, and update it sooner when a rule changes."),
    ("Is this migration or legal advice?", "No. The course is general information only. It explains how the system works, but it isn’t migration, legal, tax or financial advice. For advice about your own visa, speak to a registered migration agent."),
    ("Does buying the course mean you’ll find me a job?", "No. The course is completely separate from our recruitment service. We’re paid by employers, never by doctors, so you never pay us to find you a job. If you’d like help finding a role, you can join the Network for free."),
    ("What happens on the 1:1 pathway call?", "A 45-minute Google Meet call with The Doctor Network. We look at your qualifications and experience, the registration pathway you’re likely on, the kinds of roles and locations that suit you, and a realistic timeline. You pick a time in our booking calendar, shown in your own time zone."),
    ("Does the course help with AMC exam preparation?", "Yes. The non-specialist version has a full module on how the AMC multiple-choice and clinical exams work, how to book them, the MCQ blueprint, a 3, 6 or 9-month study plan and the free official resources. It isn’t a question bank."),
    ("Can I get a refund?", "We don’t offer refunds if you change your mind, because you get the whole course the moment you buy. You’re still protected by the Australian Consumer Law: if the course has a problem or isn’t as described, email hello@thedoctornetwork.com.au and we’ll fix it or refund you, as the law requires."),
]

MODS = [
    ("Is Australia right for you?", "Where the work is, what it pays, and metro versus regional life."),
    ("Medical registration pathways", "Expedited specialist, specialist, competent authority and standard pathways, and which one is yours."),
    ("College assessment, or AMC exams", "Specialists: how the colleges assess you. Not yet a specialist: the AMC exams and hospital jobs."),
    ("Your paperwork", "Primary source verification, English test scores, good standing and criminal history checks, and Ahpra’s fees."),
    ("Visas", "How employer-sponsored visas work, what they cost and the road to permanent residency."),
    ("Medicare and where you can work", "The 10-year moratorium, DPA and DWS, provider numbers and how to shorten the 10 years."),
    ("Landing the job", "The three checks for every role, an Australian-style CV, interviews and sponsorship."),
    ("Before day one", "Credentialing, police and Working with Children Checks, immunisation and indemnity."),
    ("Money", "Tax file number, employee or contractor, super and banking."),
    ("The move", "Health cover, housing, schools, driving and your first 30 days."),
]
# Word for word from the course (module-4 checklist), shown on the laptop illustration.
CHK = ["Open AMC and ECFMG (EPIC) portfolios and request verification", "Book your English test, or confirm your exemption",
       "List every regulator you’ve been registered with", "List every country you’ve lived in for 6+ months as an adult",
       "Get passport and qualification copies certified correctly", "Within 3 months of applying: good standing and criminal history checks"]

SPRITE = """<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
<symbol id="i-check" viewBox="0 0 24 24"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></symbol>
<symbol id="i-lock" viewBox="0 0 24 24"><rect x="5" y="10.5" width="14" height="10" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M8.5 10.5V8a3.5 3.5 0 017 0v2.5" fill="none" stroke="currentColor" stroke-width="1.8"/></symbol>
<symbol id="i-mail" viewBox="0 0 24 24"><rect x="3.5" y="5.5" width="17" height="13" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M4.5 7l7.5 6 7.5-6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></symbol>
<symbol id="i-cal" viewBox="0 0 24 24"><rect x="4" y="5.5" width="16" height="14.5" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></symbol>
<symbol id="i-coin" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M14.8 9.4c-.5-.9-1.6-1.5-2.8-1.5-1.6 0-2.8.8-2.8 2.1 0 2.9 5.8 1.5 5.8 4.3 0 1.3-1.3 2.1-3 2.1-1.3 0-2.5-.6-3-1.6M12 6.2v1.6M12 16.4v1.4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></symbol>
<symbol id="i-steth" viewBox="0 0 24 24"><path d="M4 3h2M12 3h2M5 3v5a4 4 0 008 0V3M9 12v2.5a5 5 0 0010 0V12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><circle cx="19" cy="10" r="2" fill="none" stroke="currentColor" stroke-width="1.8"/></symbol>
<symbol id="i-cap" viewBox="0 0 24 24"><path d="M2.5 9L12 4.5 21.5 9 12 13.5z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M6.5 11v5c1.6 1.6 3.4 2.4 5.5 2.4s3.9-.8 5.5-2.4v-5M21.5 9v5.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></symbol>
</defs></svg>"""

CK = '<svg width="12" height="12" viewBox="0 0 24 24"><path d="M5 12.5l4.2 4.2L19 7" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def ic(name, style=""):
    st = f' style="{style}"' if style else ""
    return f'<svg class="ic"{st} aria-hidden="true"><use href="#i-{name}"/></svg>'


def laptop():
    side = ""
    for i, (t, _) in enumerate(MODS):
        cls = "dn" if i < 3 else "ac" if i == 3 else ""
        num = CK if i < 3 else str(i + 1)
        side += f'<li class="{cls}"><span class="n">{num}</span>{e("College assessment" if i == 2 else t)}</li>'
    checks = ""
    for i, c in enumerate(CHK):
        on = " on" if i < 2 else ""
        tick = ic("check") if i < 2 else ""
        checks += f'<div class="ck{on}"><span class="bx">{tick}</span><span>{e(c)}</span></div>'
    app = ('<div class="top"><span class="t">The Australia Roadmap for Doctors<i>/</i>Specialist course</span>'
           '<span class="prog">Module 4 of 10 <span class="bar"><i></i></span></span></div>'
           f'<div class="body"><div class="side"><h6>Your roadmap</h6><ol>{side}</ol></div>'
           '<div class="main"><div class="k">Module 4</div><h5>Your paperwork</h5>'
           f'<span class="chipg">{ic("check")}Checked against official sources · {CHECKED}</span>'
           '<p>Most delays come from paperwork, not from exams. Start on these documents as soon as you decide to move. '
           'Several of them expire after 3 months, so the order matters.</p>'
           f'<div class="card"><h6>Checklist <span>2 of 6 done</span></h6>{checks}</div></div></div>')
    return ('<div class="mac" role="img" aria-label="Illustration: the course Module 4 checklist on a laptop">'
            f'<div class="lid"><div class="scr"><div class="app">{app}</div></div></div><div class="base"></div></div>')


def main():
    url = f"{SITE}/{FNAME}"
    title = "The Australia Roadmap for Doctors: Online Course for Overseas-Trained Doctors | The Doctor Network"
    desc = ("The complete online course for overseas-trained doctors moving to Australia: registration pathways, "
            "Medicare, visas, finding a job and the move. From A$99.")[:158]
    h = set_head(read("about.html"), title, desc, url, og_type="website")
    h = re.sub(r'<div class="radar-banner" id="radarBanner">.*?</script>', "", h, count=1, flags=re.S)
    h = re.sub(r'<meta name="robots"[^>]*>', "", h)
    if not LIVE:
        h = h.replace("</head>", '<meta name="robots" content="noindex, nofollow"></head>', 1)
    # Page styles, and the header's join button demoted to an outline button on this page only.
    css = ("/* Generated by scripts/build_course_sales_page.py from scripts/course_page/source.css */\n"
           + scope_css.build(os.path.join(HERE, "course_page", "source.css"))
          + "\n.o2{background:#fff}\n.o2 .mbar a.btn{flex:none}\n.o2 .faq{max-width:none;margin:0}\n.o2 .plan .cbx{border-top:1px solid var(--line);margin:20px 0 6px}\n@media(max-width:760px){.back-to-top{display:none!important}.o2 .plan-box{grid-template-columns:minmax(0,1fr)}}\n.o2 .plan{min-width:0}\n.o2 .sec.lead{padding:40px 0 56px;background:#fff}.o2 .leadbox{display:grid;grid-template-columns:1.1fr 1fr;gap:40px;align-items:center;background:var(--paper2);border-radius:24px;padding:40px}.o2 #o2Lead{display:grid;gap:12px}.o2 #o2Lead label{display:grid;gap:6px;font-weight:700;font-size:14px;color:var(--ink)}.o2 #o2Lead input,.o2 #o2Lead select{font:500 16px/1.2 var(--text);padding:12px 14px;border:1.5px solid rgba(20,35,40,.2);border-radius:12px;background:#fff;color:var(--ink);width:100%}.o2 #o2Lead input:focus,.o2 #o2Lead select:focus{outline:3px solid rgba(201,64,31,.35);border-color:#c9401f}.o2 #o2Lead .nm2{display:grid;grid-template-columns:1fr 1fr;gap:12px}.o2 #o2Lead .hp{position:absolute;left:-9999px}.o2 #o2Lead .st{margin:0;min-height:1em;font-size:14px;color:#c9401f}.o2 #o2Lead .sm{margin:0;font-size:13px;color:var(--muted)}.o2 .leadbox .done h3{margin:0 0 8px}.o2 .mbar.hide-lead{display:none!important}@media(max-width:860px){.o2 .leadbox{grid-template-columns:1fr;gap:20px;padding:24px}}\n.o2 .o2-hero{padding-top:48px}\n@media(max-width:760px){.o2 .o2-hero{padding-top:32px}}\n.o2 .plan .btn{white-space:normal;height:auto;min-height:50px;padding:13px 20px;line-height:1.3;text-align:center}\n.o2 .plan .cbx .t{min-width:0}\n@media(min-width:761px){@supports(grid-template-rows:subgrid){.o2 .plan{display:grid;grid-template-rows:subgrid;grid-row:span 9;align-content:start}.o2 .plan>*{min-width:0}.o2 .plan .who{min-height:0}}}\n.o2 .hero-pts{list-style:none;margin:26px auto 0;padding:0;display:flex;flex-wrap:wrap;justify-content:center;gap:10px 28px}\n.o2 .hero-pts li{display:flex;align-items:center;gap:8px;font-weight:700;font-size:16px;color:var(--ink)}\n.o2 .hero-pts svg{width:22px;height:22px;flex:none;padding:4px;border-radius:50%;background:var(--coral);color:#142328;box-sizing:border-box;stroke-width:3}\n@media(max-width:760px){.o2 .hero-pts{flex-direction:column;align-items:flex-start;width:fit-content;gap:10px;margin-top:22px}.o2 .hero-pts li{font-size:15.5px;text-align:left}}\n.o2 .seg2 button{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;padding:10px 8px;line-height:1.25;cursor:pointer}\n.o2 .seg2 button b{font-weight:700;font-size:14px}\n.o2 .seg2 button .pr{font-weight:800;font-size:16px}\n.o2 .seg2 button[aria-pressed=true]{background:var(--coral);color:#142328;box-shadow:0 2px 8px rgba(247,103,71,.35)}\n@media(max-width:760px){.o2 .kicker-pill{background:none;padding:0}.o2 .kicker-pill i{font-size:13px;padding:6px 14px}}\n")
    write(CSS_OUT, css)
    # Version the stylesheet by its content so browsers never keep an old copy after a change.
    ver = hashlib.md5(css.encode()).hexdigest()[:8]
    h = h.replace("</head>", f'<link rel="stylesheet" href="{CSS_OUT}?v={ver}"></head>', 1)
    h = h.replace('class="button coral nav-cta"', 'class="button outline nav-cta"', 1)

    terms = "Including GST · instant access by email · no change‑of‑mind refunds; your Australian Consumer Law rights apply"
    hero = ('<section class="o2-hero"><div class="w">'
            '<span class="kicker-pill"><i>Online course</i><span class="x">The Australia Roadmap for Doctors</span></span>'
            '<h1 class="d1">Move to Australia as a doctor, one step at a time</h1>'
            '<p class="lead">Give yourself the best start. Know every step, cost and document before you apply, in 10 plain‑English modules. '
            'Pick the version for where you are in your career.</p>'
            '<ul class="hero-pts">'
            + "".join(f'<li><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg>{t}</li>' for t in (
                'Know your pathway before you invest', 'Every step in the right order', 'Checklists so nothing gets missed'))
            + '</ul></div></section>')

    plans = ('<section class="plans" aria-labelledby="pl-h"><div class="w"><h2 class="sr" id="pl-h">Versions and prices</h2>'
             f'<div class="seg2" role="group" aria-label="Show version"><button type="button" data-pick="spec" aria-pressed="true"><b>Specialist</b><span class="pr" data-bind="pspec">A${PRICE_COURSE}</span></button>'
             f'<button type="button" data-pick="gen" aria-pressed="false"><b>Not a specialist yet</b><span class="pr" data-bind="pgen">A${PRICE_GEN_COURSE}</span></button></div>'
             '<div class="plan-box" data-active="spec" data-watch>'
             '<div class="plan" data-v="spec" id="specialists">'
             f'<span class="nm">{ic("steth", "width:18px;height:18px")}Specialist</span><h3>Specialist course</h3>'
             '<p class="who">For doctors who’ve finished specialist training in any specialty, from anaesthetics, surgery and medicine to psychiatry and general practice.</p>'
             '<button class="cbx" type="button" role="checkbox" aria-checked="false" data-callcb="spec">'
             f'<span class="bx">{ic("check")}</span><span class="t">Add a 45-minute 1:1 call'
             '<small>Your likely pathway, roles, locations and timeline, on Google Meet</small></span><span class="v">+ A$300</span></button>'
             f'<div class="pr"><b data-bind="pspec">A${PRICE_COURSE}</b><span data-bind="withspec">one payment</span></div>'
             f'<a class="btn block" href="{BUY_COURSE}" data-buy="course" data-plan="spec" data-bind="bspec">Buy the specialist course, A${PRICE_COURSE}</a>'
             f'<p class="terms1">{terms}</p><h4>What’s included</h4><ul class="cl">'
             f'<li class="diff">{ic("check")}Module 3: college assessment and the Expedited Specialist pathway</li>'
             f'<li>{ic("check")}The other 9 modules, each ending with a checklist</li>'
             f'<li>{ic("check")}Timeline, budget planner and country notes</li>'
             f'<li>{ic("check")}Links to every official source, with the date we last checked</li></ul></div>'
             '<div class="plan" data-v="gen" id="non-specialists">'
             f'<span class="nm">{ic("cap", "width:18px;height:18px")}Not a specialist yet</span><h3>Non‑specialist course</h3>'
             '<p class="who">For hospital doctors, registrars and medical officers who haven’t finished specialist training.</p>'
             '<button class="cbx" type="button" role="checkbox" aria-checked="false" data-callcb="gen">'
             f'<span class="bx">{ic("check")}</span><span class="t">Add a 45-minute 1:1 call'
             '<small>Your likely pathway, roles, locations and timeline, on Google Meet</small></span><span class="v">+ A$300</span></button>'
             f'<div class="pr"><b data-bind="pgen">A${PRICE_GEN_COURSE}</b><span data-bind="withgen">one payment</span></div>'
             f'<a class="btn block" href="{BUY_GEN_COURSE}" data-buy="gen_course" data-plan="gen" data-bind="bgen">Buy the non-specialist course, A${PRICE_GEN_COURSE}</a>'
             f'<p class="terms1">{terms}</p><h4>What’s included</h4><ul class="cl">'
             f'<li class="diff">{ic("check")}Module 3: the AMC exams, workplace-based assessment and hospital jobs</li>'
             f'<li class="diff">{ic("check")}Extra: AMC exam preparation, with a 3, 6 or 9‑month study plan</li>'
             f'<li class="diff">{ic("check")}Extra: becoming a GP or specialist</li>'
             f'<li>{ic("check")}The other 9 modules, each ending with a checklist</li>'
             f'<li>{ic("check")}Timeline, budget planner, country notes and official links</li></ul></div></div>'
             '<div class="trustrow">'
             f'<span>{ic("coin")}Prices in AUD, including GST</span><span>{ic("mail")}Instant access by email, on any device</span>'
             f'<span>{ic("lock")}Secure payment by Stripe</span><span>{ic("cal")}Reviewed every 6 months</span></div>'
             '<p class="center free">Not ready to buy? <a class="lnk" href="#free-checklist" data-ev="free_checklist_click" data-label="course_page_jump">Get the free checklist first</a></p>'
             '</div></section>')

    # Free checklist sign-up, right on the course page, so visitors who aren't ready to buy can still get the
    # checklist and the 5-email series (course-lead edge function, same as the free-checklist page).
    lead = ('<section class="sec lead" id="free-checklist" aria-labelledby="lead-h"><div class="w"><div class="leadbox">'
            '<div><span class="kicker-pill"><i>Free</i><span class="x">Not ready to buy?</span></span>'
            '<h2 class="d2" id="lead-h" style="margin-top:14px">Get the free checklist first</h2>'
            '<p class="lead">Every step of the move in the right order, from registration to your first 30 days. We email it to you straight away.</p></div>'
            '<form id="o2Lead" novalidate>'
            '<div class="nm2"><label>First name<input name="name" required autocomplete="given-name"></label><label>Surname<input name="surname" required autocomplete="family-name"></label></div>'
            '<label>Email<input name="email" type="email" required autocomplete="email"></label>'
            '<label>Where are you at?<select name="track"><option value="specialist">Specialist (any specialty)</option><option value="general" selected>Not a specialist yet</option></select></label>'
            '<label>Where did you train?<input name="country" placeholder="e.g. India, UK, Nigeria" autocomplete="country-name"></label>'
            '<label class="hp" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>'
            '<button class="btn block" type="submit">Email me the checklist</button>'
            '<p class="st" role="status" aria-live="polite"></p>'
            '<p class="sm">We&rsquo;ll also send a few short tips emails over two weeks. Unsubscribe any time. <a class="lnk" href="privacy">Privacy policy</a></p>'
            '</form>'
            '<div class="done" hidden><h3>Check your inbox</h3><p>Your checklist is on its way. It can take a minute or two, so check your spam folder if it doesn&rsquo;t arrive.</p>'
            '<a class="btn" href="your-checklist">Open the checklist now</a></div>'
            '</div></div></section>')
    lead_js = ('<script>(function(){var f=document.getElementById("o2Lead");if(!f)return;'
               'var bar=document.querySelector(".o2 .mbar"),box=document.getElementById("free-checklist");'
               'if(bar&&box&&"IntersectionObserver" in window){new IntersectionObserver(function(es){es.forEach(function(en){bar.classList.toggle("hide-lead",en.isIntersecting);});},{threshold:0}).observe(box);}'
               'var st=f.querySelector(".st"),go=f.querySelector("button");'
               'f.addEventListener("submit",function(ev){ev.preventDefault();var d=new FormData(f);var email=String(d.get("email")||"").trim(),nm=String(d.get("name")||"").trim(),sn=String(d.get("surname")||"").trim();'
               'if(!nm||!sn){st.textContent="Please add your first name and surname.";return;}'
               'if(!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(email)){st.textContent="That email address doesn\'t look quite right. Could you check it?";return;}'
               'go.disabled=true;st.textContent="Sending\u2026";'
               'fetch("https://vgavcmazlmgflyqlmbns.supabase.co/functions/v1/course-lead",{method:"POST",headers:{"Content-Type":"application/json"},'
               'body:JSON.stringify({action:"signup",name:nm+" "+sn,email:email,track:d.get("track"),country:d.get("country"),website:d.get("website"),source:("course page: "+location.href).slice(0,120)})})'
               '.then(function(r){return r.json().then(function(j){return {ok:r.ok,j:j}})}).then(function(x){'
               'if(!x.ok){st.textContent=(x.j&&x.j.error)||"Sorry, something went wrong. Please try again in a moment.";go.disabled=false;return;}'
               'f.hidden=true;f.parentNode.querySelector(".done").hidden=false;'
               'if(window.gtag)gtag("event","generate_lead",{lead_type:"dta_checklist",track:d.get("track"),placement:"course_page"});'
               '}).catch(function(){st.textContent="Sorry, something went wrong. Please try again in a moment.";go.disabled=false;});});})();</script>')
    show = ('<section class="sec t" aria-labelledby="show-h"><div class="w show"><div>'
            '<h2 class="d2" id="show-h">What you get that a search doesn’t</h2>'
            '<p class="lead">The whole move as one sequence, from choosing a registration pathway to your first 30 days.</p>'
            '<ul class="cl" style="margin-top:30px">'
            f'<li>{ic("check")}<span><b>A checklist for every module,</b> with the steps to take next. Your ticks are saved on your device.</span></li>'
            f'<li>{ic("check")}<span><b>Planning tools:</b> a typical timeline and a budget planner with the main fees in Australian dollars.</span></li>'
            f'<li>{ic("check")}<span><b>Every official source:</b> links to the Medical Board, Ahpra, AMC, college and government pages, with the date we last checked them.</span></li>'
            f'</ul></div>{laptop()}</div></section>')

    rows = []
    for i, (t, d) in enumerate(MODS, 1):
        tag = ' <span class="tag">Differs by version</span>' if i == 3 else ""
        rows.append(f'<div class="mrow"><span class="num">{i:02d}</span><div><h3>{e(t)}{tag}</h3><p>{e(d)}</p></div></div>')
    inside = ('<section class="sec" style="background:#fff" id="inside" aria-labelledby="inside-h"><div class="w">'
              '<div class="sec-h"><h2 class="d2" id="inside-h">What’s inside</h2><p class="lead">Ten modules, from deciding to move to your first 30 days.</p></div>'
              f'<div class="mods2"><div>{"".join(rows[:5])}</div><div>{"".join(rows[5:])}</div></div></div></section>')

    yes = f'{ic("check")}<span class="sr">Included</span>'
    no = '<span class="na">Not included</span>'

    def tr(label, a, b, diff=False):
        cls = ' class="diff"' if diff else ""
        return f'<tr{cls}><th scope="row">{label}</th><td class="c-spec">{a}</td><td class="c-gen">{b}</td></tr>'

    def grp(name):
        return f'<tbody><tr class="grp"><th colspan="3" scope="rowgroup">{name}</th></tr>'
    cmp = ('<section class="sec t" id="compare" aria-labelledby="cmp2-h"><div class="w">'
           '<div class="sec-h center" style="margin-inline:auto"><h2 class="d2" id="cmp2-h">Compare the versions</h2>'
           '<p class="lead">Nine of the ten modules are the same. Rows that differ are highlighted.</p></div>'
           f'<div class="seg2" role="group" aria-label="Show version in the table"><button type="button" data-pick="spec" aria-pressed="true">Specialist · A${PRICE_COURSE}</button>'
           f'<button type="button" data-pick="gen" aria-pressed="false">Not a specialist yet · A${PRICE_GEN_COURSE}</button></div>'
           '<div class="ctw" data-active="spec"><table class="ctable"><caption class="sr">Specialist and non-specialist versions compared</caption>'
           '<thead><tr><th scope="col"><span class="sr">Feature</span></th>'
           f'<th scope="col" class="c-spec"><span class="h">Specialist</span><span class="p">A${PRICE_COURSE}, one payment</span><a class="btn sm" href="{BUY_COURSE}" data-buy="course">Buy specialist, A${PRICE_COURSE}</a></th>'
           f'<th scope="col" class="c-gen"><span class="h">Not a specialist yet</span><span class="p">A${PRICE_GEN_COURSE}, one payment</span><a class="btn sm" href="{BUY_GEN_COURSE}" data-buy="gen_course">Buy non‑specialist, A${PRICE_GEN_COURSE}</a></th></tr></thead>'
           + grp("Modules")
           + tr("Modules 1, 2 and 4 to 10", yes, yes)
           + tr("Module 3", "College assessment and the Expedited Specialist pathway", "AMC exams, workplace-based assessment and hospital jobs", True)
           + tr("AMC exam preparation", no, yes, True)
           + tr("Becoming a GP or specialist", no, yes, True)
           + "</tbody>" + grp("Tools")
           + tr("A checklist after every module", yes, yes)
           + tr("Timeline and budget planner", yes, yes)
           + tr("Country notes: UK, Ireland, NZ, India, South Africa and more", yes, yes)
           + tr("Links to every official source, dated", yes, yes)
           + "</tbody>" + grp("Access")
           + tr("Instant access by email, on any device", yes, yes)
           + tr("45-minute 1:1 pathway call", "Optional, +A$300", "Optional, +A$300")
           + "</tbody></table></div></div></section>")

    who = ('<section class="sec t" aria-labelledby="who-h"><div class="w">'
           '<div class="sec-h"><p class="eyebrow">Who it’s from</p><h2 class="d2" id="who-h" style="margin-top:14px">Written by recruiters who place overseas‑trained doctors</h2></div>'
           '<div class="facts3">'
           '<div><b>Over 10 years of recruitment</b><p>We’re an Australian medical recruitment agency. We help overseas-trained doctors through registration and visas, and into work.</p></div>'
           '<div><b>Separate from recruitment</b><p>Our recruitment service is free for doctors: employers pay us. The course is separate, and buying it doesn’t guarantee a role.</p></div>'
           '<div><b>General information, not advice</b><p>It isn’t migration, legal, tax or financial advice. For your own visa, speak to a registered migration agent.</p></div>'
           '</div></div></section>')

    faq_items = "".join(f'<details data-faq="{i}"><summary>{e(q)}</summary><p>{e(a)}</p></details>' for i, (q, a) in enumerate(FAQ, 1))
    faq = ('<section class="sec" style="background:#fff" aria-labelledby="faq2-h"><div class="w faq2">'
           '<div class="h"><h2 class="d2" id="faq2-h">Questions before you buy</h2>'
           '<p>Anything else? Email <a class="lnk" href="mailto:hello@thedoctornetwork.com.au">hello@thedoctornetwork.com.au</a></p></div>'
           f'<div class="faq">{faq_items}</div></div></section>')

    fine = ('<div class="fine"><div class="w">'
            '<p>Prices are in Australian dollars and include any GST. In most countries, checkout shows the price in your local currency. Payment is handled securely by Stripe. '
            'Because you get instant access to everything, we don\'t offer refunds for change of mind. This doesn\'t affect your rights under the Australian Consumer Law, '
            'including a fix or refund if the course has a problem or isn\'t as described.</p>'
            '<p>The Australia Roadmap for Doctors is general information only, current at the date shown in each module. It isn\'t migration, legal, tax or financial advice. '
            'Rules change often, so always check the official sources linked in the course. For advice about your own visa, speak to a registered migration agent. '
            'Buying the course is separate from our recruitment service and doesn\'t guarantee a role.</p></div></div>')

    mbar = (f'<div class="mbar"><div><b data-bind="course">Specialist course</b><span><span data-bind="total">A${PRICE_COURSE}</span> · including GST</span></div>'
            f'<a class="btn sm" href="{BUY_COURSE}" data-buy="course" data-bind="mbuy">Buy, A${PRICE_COURSE}</a></div>')

    cfg = {"spec": {"course": "Specialist course", "price": PRICE_COURSE, "call": PRICE_CALL,
                    "url": BUY_COURSE, "callUrl": BUY_CALL, "kind": "course", "callKind": "course_call"},
           "gen": {"course": "Non-specialist course", "price": PRICE_GEN_COURSE, "call": PRICE_GEN_CALL,
                   "url": BUY_GEN_COURSE, "callUrl": BUY_GEN_CALL, "kind": "gen_course", "callKind": "gen_course_call"}}
    vals = {"course": PRICE_COURSE, "course_call": PRICE_CALL, "gen_course": PRICE_GEN_COURSE, "gen_course_call": PRICE_GEN_CALL}
    js = ("<script>(function(){var V=" + json.dumps(cfg) + ",VAL=" + json.dumps(vals) + """;
var $$=function(s){return Array.prototype.slice.call(document.querySelectorAll(s));};
function g(){if(window.gtag)gtag.apply(null,arguments);}
var st={v:'spec',call:{spec:false,gen:false}};
var qv=(location.search.match(/[?&]v=(spec|gen)/)||[])[1];if(qv)st.v=qv;else if(location.hash==='#non-specialists')st.v='gen';
// Links that leave this page open in a new tab, so this page (and the course) is still here when they come back. Checkout stays in this tab.
function nt(a){var h=a.getAttribute('href');if(!h||h.charAt(0)==='#'||/^(mailto|tel|javascript):/i.test(h)||/buy\\.stripe\\.com/.test(h))return;a.target='_blank';a.rel='noopener';}
$$('a[href]').forEach(nt);document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('a[href]');if(a)nt(a);},true);
function m(n){return 'A$'+n;}
function render(){var x=V[st.v],c=st.call[st.v],cs=st.call.spec,cg=st.call.gen;
 $$('[data-bind]').forEach(function(el){var k=el.dataset.bind;
  if(k==='course')el.textContent=x.course;
  if(k==='total')el.textContent=m(c?x.call:x.price);
  if(k==='mbuy')el.textContent='Buy, '+m(c?x.call:x.price);
  if(k==='pspec')el.textContent=m(cs?V.spec.call:V.spec.price);
  if(k==='pgen')el.textContent=m(cg?V.gen.call:V.gen.price);
  if(k==='bspec')el.textContent='Buy the specialist course'+(cs?' and call':'')+', '+m(cs?V.spec.call:V.spec.price);
  if(k==='bgen')el.textContent='Buy the non-specialist course'+(cg?' and call':'')+', '+m(cg?V.gen.call:V.gen.price);
  if(k==='withspec'||k==='withgen'){var on=k==='withspec'?cs:cg;el.textContent='one payment';}});
 $$('a[data-plan]').forEach(function(a){var p=V[a.dataset.plan],on=st.call[a.dataset.plan];a.href=on?p.callUrl:p.url;a.dataset.buy=on?p.callKind:p.kind;});
 var mb=document.querySelector('.o2 .mbar a');if(mb){mb.href=c?x.callUrl:x.url;mb.dataset.buy=c?x.callKind:x.kind;}
 $$('[data-pick]').forEach(function(b){b.setAttribute('aria-pressed',String(b.dataset.pick===st.v));});
 $$('[data-callcb]').forEach(function(b){b.setAttribute('aria-checked',String(st.call[b.dataset.callcb]));});
 $$('[data-active]').forEach(function(b){b.dataset.active=st.v;});}
document.addEventListener('click',function(e){
 var p=e.target.closest('[data-pick]');if(p){st.v=p.dataset.pick;render();g('event','version_pick',{version:st.v});return;}
 var s=e.target.closest('[data-callcb]');if(s){var pv=s.dataset.callcb;st.call[pv]=!st.call[pv];render();g('event','call_toggle',{version:pv,on:st.call[pv]});return;}
 var a=e.target.closest('[data-buy]');if(a){g('event','begin_checkout',{currency:'AUD',value:VAL[a.dataset.buy]||0,items:[{item_id:a.dataset.buy,item_name:'Australia Roadmap '+a.dataset.buy}]});return;}
 var t=e.target.closest('[data-ev]');if(t)g('event',t.dataset.ev,{label:t.dataset.label||'',link_url:t.getAttribute('href')||''});});
$$('details[data-faq]').forEach(function(d){d.addEventListener('toggle',function(){if(d.open)g('event','faq_open',{label:d.querySelector('summary').textContent});});});
function fit(){$$('.o2 .scr').forEach(function(s){var a=s.querySelector('.app');if(a)a.style.transform='scale('+(s.clientWidth/1000)+')';});}
if('ResizeObserver' in window){var ro=new ResizeObserver(fit);$$('.o2 .scr').forEach(function(s){ro.observe(s);});}fit();
var bar=document.querySelector('.o2 .mbar'),watch=document.querySelector('[data-watch]');
if(bar){bar.inert=true;}
if(bar&&watch&&'IntersectionObserver' in window){new IntersectionObserver(function(es){es.forEach(function(en){var on=!en.isIntersecting&&en.boundingClientRect.top<0;bar.classList.toggle('on',on);bar.inert=!on;});},{threshold:0}).observe(watch);}
render();})();</script>""")

    main_html = f'<div class="o2">{SPRITE}{hero}{plans}{lead}{show}{inside}{who}{faq}{fine}{mbar}</div>' + js + lead_js
    h = re.sub(r"<main>.*?</main>", lambda _m: "<main>" + main_html + "</main>", h, count=1, flags=re.S)

    course_ld = {"@context": "https://schema.org", "@type": "Course", "name": "The Australia Roadmap for Doctors",
                 "description": desc, "url": url, "inLanguage": "en-AU",
                 "provider": {"@type": "Organization", "name": "The Doctor Network", "sameAs": SITE + "/"},
                 "offers": [{"@type": "Offer", "category": "Paid", "price": str(p), "priceCurrency": "AUD", "url": url}
                            for p in (PRICE_GEN_COURSE, PRICE_COURSE, PRICE_GEN_CALL, PRICE_CALL)],
                 "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "Online", "courseWorkload": "PT3H"}}
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    ld = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (course_ld, faq_ld))
    h = h.replace("</head>", ld + "</head>", 1)
    if not LIVE:
        for link in (BUY_COURSE, BUY_CALL, BUY_GEN_COURSE, BUY_GEN_CALL):
            h = h.replace(link, SOON)
    write(FNAME, h)
    print("built", FNAME, "and", CSS_OUT)


if __name__ == "__main__":
    main()
