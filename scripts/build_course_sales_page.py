#!/usr/bin/env python3
"""Builds doctor-to-australia.html, the sales page for The Australia Roadmap for Doctors online course.

    python3 scripts/build_course_sales_page.py

The page shell (header, footer, analytics) comes from about.html. The buy buttons point at the Stripe
payment links below. The course content itself is never in this repo: it is served to paid buyers only,
from Supabase, by course.html. The short preview on this page is copied word for word from the course
(module-1 and module-4 in the course_modules table): update it here if those modules change.

Layout (Option A, Dec 2026): hero -> snapshot -> what's inside -> preview -> what you get -> who we are ->
compare versions -> prices and buy -> free checklist and guides -> FAQ -> where a job fits -> disclaimer.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_job_pages import SITE, read, write, set_head, e  # noqa: E402

FNAME = "doctor-to-australia.html"
# Two versions: specialist (GPs, psychiatrists, other specialists) and non-specialist. Each has a course-only
# option and a course + 1:1 call option. The Stripe webhook maps each payment link to the right course.
BUY_COURSE = "https://buy.stripe.com/5kQ28sdnm4zX4q39da9sk00"          # specialist course, A$149
BUY_CALL = "https://buy.stripe.com/eVqdRa2II0jHg8Lahe9sk01"            # specialist course + call, A$449
BUY_GEN_COURSE = "https://buy.stripe.com/eVqaEYgzy3vT3lZahe9sk02"      # non-specialist course, A$99
BUY_GEN_CALL = "https://buy.stripe.com/7sY4gA2II0jH8Gj7529sk03"        # non-specialist course + call, A$399
PRICE_COURSE, PRICE_CALL, PRICE_GEN_COURSE, PRICE_GEN_CALL = "149", "449", "99", "399"
BUY_LINKS = (BUY_COURSE, BUY_CALL, BUY_GEN_COURSE, BUY_GEN_CALL)
# Set LIVE = True once test purchases have worked. Until then the page is hidden from Google and shows "launching soon".
LIVE = True
SOON = "mailto:hello@thedoctornetwork.com.au?subject=Doctor%20to%20Australia%20course"
CHECKED = "December 2026"   # date of the last full check against official sources

# Acronyms are spelled out the first time they appear on the page (this list comes first after the hero).
MODULES = [
    ("Is Australia right for you?", "Where the work is, what it pays, metro versus regional.", None),
    ("Registration pathways", "Expedited, specialist, competent authority or standard: which one is yours.", None),
    ("College assessment, or the AMC exams", "Specialists: how the colleges assess you. Non-specialists: the Australian Medical Council (AMC) exams and hospital jobs.", "Differs by version"),
    ("Your paperwork", "Verification, English test scores, good standing and Ahpra fees.", None),
    ("Visas", "Employer-sponsored visas, costs and the road to permanent residency.", None),
    ("Medicare and where you can work", "The 10-year rule, where you can bill Medicare, and how to shorten it.", None),
    ("Landing the job", "The three checks for every role, your CV and interviews.", None),
    ("Before day one", "Credentialing, police checks, immunisation and indemnity.", None),
    ("Money", "Tax file number, employee or contractor, super and banking.", None),
    ("The move", "Health cover, housing, schools, driving and your first 30 days.", None),
]

FAQ = [
    ("Is the information up to date?", f"Every rule, fee and timeframe was checked against official sources in {CHECKED}, each module links to them, and the course shows the date we last checked. We review the whole course every 6 months, and update it sooner when a rule changes. Registration and visa rules change often, so always check the official sources before you act."),
    ("Is this migration or legal advice?", "No. The course is general information only. It explains how the system works, but it isn't migration, legal, tax or financial advice. For advice about your own visa, speak to a registered migration agent."),
    ("Does buying the course mean you'll find me a job?", "No. The course is completely separate from our recruitment service. We're paid by employers, never by doctors, so you never pay us to find you a job. If you'd like help finding a role, you can join the Network for free."),
    ("What happens on the 1:1 pathway call?", "A 45-minute Google Meet call with The Doctor Network. We look at your qualifications and experience, the registration pathway you're likely on, the kinds of roles and locations that suit you, and a realistic timeline. You pick a time in our booking calendar, which shows times in your own time zone. Visa questions are best taken to a registered migration agent."),
    ("Does the course help with AMC exam preparation?", "Yes, the non-specialist version has a full module on it: how the AMC multiple-choice (MCQ) and clinical exams work, how to book them, the MCQ blueprint, a 3, 6 or 9-month study plan, the free official resources, and where overseas doctors most often lose marks. It isn't a question bank, so you'll still revise the medicine itself, but it makes sure your study goes to the right places."),
    ("Does the course cover becoming a GP or specialist?", "Yes. The non-specialist version has a module on the GP training programs open to overseas doctors (Australian General Practice Training, the Remote Vocational Training Scheme, the RACGP Fellowship Support Program and the Australian College of Rural and Remote Medicine's Independent Pathway), how specialist college training works, and how to use your first years in Australia to get there."),
    ("Can I get a refund?", "We don't offer refunds if you change your mind, because you get the whole course the moment you buy. You're still protected by the Australian Consumer Law: if the course has a problem or isn't as described, email hello@thedoctornetwork.com.au and we'll fix it or refund you, as the law requires. If you can't get in, or something in the course isn't clear for your situation, tell us and we'll sort it out."),
]

# Word for word from the course (module-1 opening, module-4 opening and checklist).
PREVIEW_M1 = ("Australia needs doctors, especially GPs and psychiatrists, and most of the need is outside the big cities. "
              "If you're open to regional work, you'll have far more choice and a faster route to practising.")
PREVIEW_M4 = ("Most delays come from paperwork, not from exams. Start on these documents as soon as you decide to move. "
              "Several of them expire after 3 months, so the order matters.")
PREVIEW_CHECKLIST = [
    "Open AMC and ECFMG (EPIC) portfolios and request verification",
    "Book your English test, or confirm your exemption",
    "List every regulator you've been registered with",
    "List every country you've lived in for 6+ months as an adult",
    "Get passport and qualification copies certified correctly",
    "Within 3 months of applying: certificates of good standing and criminal history checks",
]

# Page-only styles. The site coral (#f76747) with white text is 3.01:1, below the 4.5:1 WCAG AA minimum,
# so buttons on this page use a deeper coral (#c9401f, 4.96:1).
STYLE = """<style>
.cs .button.coral{background:#c9401f;box-shadow:0 10px 22px rgba(201,64,31,.25)}
.cs .button.coral:hover{background:#b83a1a}
.cs .hero-actions{align-items:center}
.cs .hero-actions .text-link{margin-left:6px}
.cs-snap{display:flex;flex-wrap:wrap;gap:10px 12px;list-style:none;margin:0;padding:0}
.cs-snap li{background:#fff;border:1px solid var(--line);border-radius:999px;padding:8px 16px;font-weight:700;font-size:15px;color:var(--ink)}
.cs-badge{display:inline-block;font-size:12px;font-weight:800;letter-spacing:.02em;text-transform:uppercase;background:var(--ink);color:#fff;border-radius:999px;padding:3px 10px;margin-bottom:10px}
.cs-preview{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.cs-preview .feature-card{padding:28px}
.cs-check{list-style:none;padding:0;margin:0}
.cs-check li{padding:8px 0 8px 32px;position:relative;border-bottom:1px solid var(--line)}
.cs-check li:before{content:"";position:absolute;left:0;top:10px;width:18px;height:18px;border:2px solid var(--ink-2);border-radius:4px}
.cs-quote{border-left:4px solid #c9401f;padding-left:16px;color:var(--ink)}
.cs-table-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid var(--line);border-radius:14px;background:#fff}
.cs-table{border-collapse:collapse;width:100%;min-width:560px;font-size:16px}
.cs-table th,.cs-table td{text-align:left;vertical-align:top;padding:14px 16px;border-bottom:1px solid var(--line)}
.cs-table thead th{font-family:var(--head);font-size:17px;background:#f7f6f1}
.cs-table tbody th{font-weight:700;color:var(--ink-2);width:24%}
.cs-table tr:last-child th,.cs-table tr:last-child td{border-bottom:0}
.cs-rules li{margin-bottom:8px}
.cs-after{display:grid;grid-template-columns:repeat(3,1fr);gap:20px;margin-top:26px}
.cs-after .feature-card{padding:24px}
.cs #jobs p{margin:0 0 12px}
.cs-buy-note{color:var(--muted);font-size:15px;margin:10px 0 0}
@media (max-width:760px){.cs-preview,.cs-after{grid-template-columns:1fr}}
.vp{margin-top:30px;border:1px solid var(--line);border-radius:18px;background:#fff;padding:28px}
.vp h3{margin:0 0 4px}
.vp .vp-sub{color:var(--muted);margin:0 0 18px;font-size:15px}
.vp-q{font-weight:700;font-size:18px;color:var(--ink);margin:0 0 14px}
.vp-opts{display:flex;flex-wrap:wrap;gap:10px}
.vp-opts button{font:inherit;font-weight:700;font-size:15px;border:1.5px solid rgba(20,35,40,.28);background:#fff;color:var(--ink);border-radius:999px;padding:11px 20px;cursor:pointer}
.vp-opts button:hover{border-color:var(--ink)}
.vp-res{background:#f7f6f1;border-radius:14px;padding:22px}
.vp-res .vp-tag{font-size:13px;font-weight:800;text-transform:uppercase;letter-spacing:.03em;color:var(--muted)}
.vp-res h4{font-family:var(--head);font-size:24px;margin:4px 0 8px}
.vp-res p{margin:0 0 16px}
.vp-back{font:inherit;background:none;border:0;color:var(--ink-2);text-decoration:underline;cursor:pointer;padding:0;margin-top:14px;font-size:14px}
.vp-step{display:none}.vp-step.on{display:block}
.nc{display:grid;grid-template-columns:repeat(5,1fr);gap:14px}
.nc-c{background:#fff;border:1px solid var(--line);border-radius:18px;padding:22px 18px;display:flex;flex-direction:column}
.nc-n{font-family:var(--head);font-size:44px;font-weight:800;line-height:1;color:#c9401f;margin-bottom:12px}
.nc-c h3{font-family:var(--head);font-size:17px;line-height:1.25;margin:0 0 8px}
.nc-c p{font-size:14px;color:var(--ink-2);margin:0;line-height:1.45}
.nc-c.diff{background:var(--ink);border-color:var(--ink)}.nc-c.diff h3{color:#fff}.nc-c.diff p{color:rgba(255,255,255,.85)}.nc-c.diff .nc-n{color:#ff9a7f}
.nc-tag{font-size:11px;font-weight:800;text-transform:uppercase;letter-spacing:.04em;color:#ff9a7f;margin-bottom:6px}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.mc{display:none}
.mc-c{background:#fff;border:1px solid var(--line);border-radius:18px;padding:20px;margin-bottom:14px}
.mc-c h3{font-family:var(--head);font-size:20px;margin:0 0 6px}
.mc-c ul{list-style:none;margin:0;padding:0}
.mc-c li{padding:12px 0;border-top:1px solid var(--line);font-size:15px;line-height:1.45}
.mc-c li:first-child{border-top:0}
.mc-l{display:block;font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);margin-bottom:3px}
@media(max-width:1000px){.nc{grid-template-columns:repeat(2,1fr)}}
@media(max-width:700px){.cs-table-wrap{display:none}.mc{display:block}}
.cs .section{padding:60px 0}
.cs .section-heading{margin-bottom:28px}
@media(max-width:860px){.cs .section{padding:44px 0}.cs .section-heading{margin-bottom:22px}}
.cs .vp{background:var(--ink);border-color:var(--ink);color:#fff}
.cs .vp h3,.cs .vp .vp-q{color:#fff}
.cs .vp .vp-sub{color:rgba(255,255,255,.75)}
.cs .vp-opts button{background:#fff;border-color:#fff;color:var(--ink)}
.cs .vp-opts button:hover{background:#ffe4dc;border-color:#ff9a7f}
.cs .vp-res{background:#fff;color:var(--ink)}
.cs .vp-res h4{color:var(--ink)}
.cs .vp-back{color:rgba(255,255,255,.85)}
</style>"""


def main():
    url = f"{SITE}/{FNAME}"
    title = "The Australia Roadmap for Doctors: Online Course for Overseas-Trained Doctors | The Doctor Network"
    desc = ("The complete online course for overseas-trained doctors moving to Australia: registration pathways, "
            "Medicare, visas, finding a job and the move. From A$99.")[:158]
    h = set_head(read("about.html"), title, desc, url, og_type="website")
    # No Jobs Radar banner on the course sales page (Cydney, 10 Dec 2026)
    h = re.sub(r'<div class="radar-banner" id="radarBanner">.*?</script>', "", h, count=1, flags=re.S)
    h = re.sub(r'<meta name="robots"[^>]*>', "", h)
    if not LIVE:
        h = h.replace("</head>", '<meta name="robots" content="noindex, nofollow"></head>', 1)
    h = h.replace("</head>", STYLE + "</head>", 1)

    # 1. Hero
    hero = ('<section class="page-hero" data-section="hero"><div class="shell"><div class="kicker">The Australia Roadmap for Doctors · For overseas-trained doctors</div>'
            '<h1>Your complete guide to working as a doctor in Australia.</h1>'
            '<p>One online course in two versions, for specialists and for non-specialists. Registration, Medicare, visas, '
            'finding your first job and the move itself, in 10 plain-English modules checked against the official sources.</p>'
            '<div class="hero-actions"><a class="button coral" href="#compare" data-ev="cta_click" data-label="hero_compare">Compare versions and prices ↓</a></div></div></section>')

    # 2. Snapshot
    snap_items = ["Online, on any device", "10 modules with checklists", f"From A${PRICE_GEN_COURSE}", "Instant access after you pay",
                  f"Checked against official sources, {CHECKED}", "General information, not migration advice"]
    snap = ('<section class="section" style="padding-top:28px;padding-bottom:28px" aria-label="Course at a glance"><div class="shell">'
            '<ul class="cs-snap">' + "".join(f"<li>{e(x)}</li>" for x in snap_items) + '</ul></div></section>')

    # 3. What's inside
    def mod(i, t, d, badge):
        tag = f'<div class="nc-tag">{e(badge)}</div>' if badge else ""
        return (f'<article class="nc-c{" diff" if badge else ""}"><div class="nc-n" aria-hidden="true">{i:02d}</div>{tag}'
                f'<h3><span class="sr-only">Module {i}: </span>{e(t)}</h3><p>{e(d)}</p></article>')
    mods = "".join(mod(i, t, d, b) for i, (t, d, b) in enumerate(MODULES, 1))
    inside = ('<section class="section white" id="inside" data-section="inside" style="scroll-margin-top:90px"><div class="shell"><div class="section-heading"><div class="kicker">What\'s inside</div>'
              '<h2>Ten modules, from deciding to move to your first 30 days.</h2>'
              '<p>Both versions share nine modules. Only Module 3 is different, and the non-specialist version adds two extra modules.</p></div>'
              f'<div class="nc">{mods}</div>'
              '<p style="margin-top:24px">Every module ends with a checklist. Plus a timeline, a budget planner, country notes and links to every official source.</p></div></section>')

    # 4. Preview
    chk = "".join(f"<li>{e(x)}</li>" for x in PREVIEW_CHECKLIST)
    preview = ('<section class="section" id="preview" data-section="preview"><div class="shell"><div class="section-heading"><div class="kicker">See inside</div>'
               '<h2>A short preview, word for word from the course.</h2></div>'
               '<div class="cs-preview">'
               f'<article class="feature-card"><h3>From Module 1: Is Australia right for you?</h3><p class="cs-quote">{e(PREVIEW_M1)}</p>'
               f'<h3 style="margin-top:22px">From Module 4: Your paperwork</h3><p class="cs-quote">{e(PREVIEW_M4)}</p></article>'
               f'<article class="feature-card"><h3>The Module 4 checklist</h3><ul class="cs-check">{chk}</ul>'
               '<p style="margin-top:14px;color:var(--muted);font-size:15px">In the course you can tick these off, and your ticks are saved on your device.</p></article>'
               '</div></div></section>')

    # 5. What you get that a search doesn't (facts only)
    gets = [
        ("Everything in order", "The whole move as one sequence, from choosing a pathway to your first 30 days, so you do things in the right order. Several documents expire after 3 months, so the order matters."),
        ("A checklist for every module", "Each module ends with the steps to take next."),
        ("Planning tools", "A typical timeline and a budget planner with the main fees in Australian dollars."),
        ("Every official source", "Each module links to the Medical Board, Ahpra, AMC, college and government pages it draws on, and the course shows the date we last checked them."),
    ]
    get_html = ('<section class="section white" data-section="what_you_get"><div class="shell"><div class="section-heading"><div class="kicker">Why a course</div>'
                '<h2>What you get that a search doesn\'t.</h2></div><div class="feature-grid">' +
                "".join(f'<article class="feature-card"><h3>{e(t)}</h3><p>{e(d)}</p></article>' for t, d in gets) +
                '</div></div></section>')

    # 6. Who we are
    who = ('<section class="section" data-section="who"><div class="shell content-grid"><div><div class="kicker">Who it\'s from</div>'
           '<h2>Written by The Doctor Network.</h2>'
           '<p>We\'re an Australian medical recruitment agency with over 10 years of Australian recruitment experience. '
           'We help overseas-trained doctors through the registration and visa process and into work in Australia.</p>'
           '<p>So we know where people get stuck: the paperwork that expires, the Medicare rule nobody mentions, the job that can\'t supervise you.</p></div>'
           '<div><h2>Who it\'s for</h2>'
           '<p><strong>GPs:</strong> billing splits, DPA locations and whether you can use the fast-track pathway (UK, Irish and New Zealand GPs often can).</p>'
           '<p><strong>Psychiatrists:</strong> RANZCP assessment or the fast track for UK MRCPsych holders, and where the demand is.</p>'
           '<p><strong>Other specialists:</strong> your college assessment, supervision and where to look for work.</p>'
           '<p><strong>Non-specialists:</strong> hospital doctors, registrars and medical officers, with the AMC exams, exam preparation and how hospital recruitment works.</p></div></div></section>')

    # 7. Compare the two versions
    rows = [
        ("Who it's for", "<strong>You've finished specialist training</strong>, including GP training, and hold your specialist qualification",
         "<strong>You haven't finished specialist training</strong>: hospital doctors, registrars and medical officers"),
        ("Module 3", "<strong>Specialist college assessment</strong> (RANZCP, RACGP and the other colleges)",
         "<strong>AMC exams, workplace-based assessment and hospital jobs</strong>"),
        ("Extra modules", "None", "<strong>AMC exam preparation</strong> (3, 6 or 9-month study plan) and <strong>becoming a GP or specialist</strong>"),
        ("Modules 1, 2 and 4 to 10", "Same in both versions", "Same in both versions"),
        ("Course only", f"<strong>A${PRICE_COURSE}</strong>", f"<strong>A${PRICE_GEN_COURSE}</strong>"),
        ("Course + 1:1 call", f"<strong>A${PRICE_CALL}</strong>", f"<strong>A${PRICE_GEN_CALL}</strong>"),
    ]
    def vcard(title, col):
        items = "".join(f'<li><span class="mc-l">{e(r[0])}</span>{r[col]}</li>' for r in rows)
        return f'<article class="mc-c"><h3>{e(title)}</h3><ul>{items}</ul></article>'
    mcards = '<div class="mc">' + vcard("Specialist version", 1) + vcard("Non-specialist version", 2) + '</div>'
    trs = "".join(f'<tr><th scope="row">{e(r)}</th><td>{a}</td><td>{b}</td></tr>' for r, a, b in rows)
    compare = ('<section class="section white" id="compare" data-section="compare" style="scroll-margin-top:90px"><div class="shell"><div class="section-heading"><div class="kicker">Compare</div>'
               '<h2>Which version is yours?</h2><p>Differences are in bold.</p></div>'
               '<div class="cs-table-wrap"><table class="cs-table"><caption class="sr-only" style="position:absolute;left:-9999px">Specialist and non-specialist versions compared</caption>'
               '<thead><tr><th scope="col"></th><th scope="col">Specialist version</th><th scope="col">Non-specialist version</th></tr></thead>'
               f'<tbody>{trs}</tbody></table></div>' + mcards +
               '<div class="vp" id="picker"><h3>Not sure which version? Answer one or two questions.</h3><p class="vp-sub">Takes about 10 seconds.</p><div class="vp-step on" data-step="q1"><p class="vp-q">Have you finished specialist training (including GP training) and hold your specialist qualification?</p><div class="vp-opts"><button data-go="q2" data-a="q1_yes">Yes, I\'ve finished</button><button data-go="gen" data-a="q1_training">No, I\'m still training</button><button data-go="gen" data-a="q1_no">No, I\'m not a specialist</button><button data-go="unsure" data-a="q1_unsure">I\'m not sure</button></div></div><div class="vp-step" data-step="q2"><p class="vp-q">Has an Australian college already assessed you as "not comparable"?</p><div class="vp-opts"><button data-go="spec" data-a="q2_no">No, or not assessed yet</button><button data-go="gen" data-a="q2_yes">Yes, "not comparable"</button></div><button class="vp-back" data-go="q1">← Back</button></div><div class="vp-step" data-step="spec"><div class="vp-res"><div class="vp-tag">Your version</div><h4>The specialist course</h4><p>Module 3 covers college assessment and the fast track. This is right even if your qualification isn\'t on the fast-track list.</p><div class="hero-actions"><a class="button coral" href="#specialists" data-ev="picker_result" data-label="specialist">See specialist prices ↓</a></div></div><button class="vp-back" data-go="q1">← Start again</button></div><div class="vp-step" data-step="gen"><div class="vp-res"><div class="vp-tag">Your version</div><h4>The non-specialist course</h4><p>Module 3 covers the AMC exams and hospital jobs, plus extra modules on AMC exam preparation and becoming a GP or specialist.</p><div class="hero-actions"><a class="button coral" href="#non-specialists" data-ev="picker_result" data-label="non_specialist">See non-specialist prices ↓</a></div></div><button class="vp-back" data-go="q1">← Start again</button></div><div class="vp-step" data-step="unsure"><div class="vp-res"><div class="vp-tag">Let\'s check together</div><h4>Email us before you buy</h4><p>Tell us your qualification and where you trained, and we\'ll tell you which version fits.</p><div class="hero-actions"><a class="button outline" href="mailto:hello@thedoctornetwork.com.au?subject=Which%20course%20version%3F" data-ev="picker_result" data-label="unsure_email">Email us →</a></div></div><button class="vp-back" data-go="q1">← Start again</button></div></div>'
               '</div></section>')

    # 8. Prices and buy
    def card(name, price, points, href, kind, label, primary):
        li = "".join(f"<li>{e(p)}</li>" for p in points)
        cls = "button coral" if primary else "button outline"
        return (f'<article class="feature-card" style="padding:32px"><h3>{e(name)}</h3>'
                f'<p style="font-family:var(--head);font-size:40px;font-weight:800;color:var(--ink);margin:6px 0 14px">A${price}</p>'
                f'<ul style="margin:0 0 22px;padding-left:20px;color:var(--ink-2)">{li}</ul>'
                f'<a class="{cls}" href="{href}" data-buy="{kind}">{e(label)} →</a></article>')
    def group(gid, title, sub, cards):
        return (f'<h3 id="{gid}" style="margin:34px 0 6px;scroll-margin-top:110px">{e(title)}</h3><p style="color:var(--ink-2);margin:0 0 18px">{e(sub)}</p>'
                f'<div class="spec-links">{cards}</div>')
    call_points = ["45-minute video call with The Doctor Network", "Your likely pathway, roles, locations and timeline",
                   "Pick a time in our booking calendar, shown in your time zone"]
    after = [
        ("Instant access", "Straight after you pay, we email you a private link to your course."),
        ("Any device", "It works on your phone, tablet or computer. Get a fresh link any time from the course page, using the email you paid with."),
        ("Kept up to date", "We review the course every 6 months, and sooner when a rule changes. The course shows the date we last checked."),
    ]
    pricing = ('<section class="section" id="pricing" data-section="pricing"><div class="shell"><div class="section-heading"><div class="kicker">Prices</div>'
               '<h2>One payment. Yours to keep.</h2></div>' +
               group("specialists", "Specialist version", "For GPs, psychiatrists and other specialists who've finished specialist training.",
                     card("Specialist course", PRICE_COURSE,
                          ["All 10 modules and checklists, with specialist college assessment", "Timeline, budget planner and country notes",
                           "Links to every official source"], BUY_COURSE, "course", f"Buy the specialist course, A${PRICE_COURSE}", True) +
                     card("Specialist course + 1:1 call", PRICE_CALL,
                          ["Everything in the specialist course"] + call_points, BUY_CALL, "course_call",
                          f"Buy the specialist course + call, A${PRICE_CALL}", False)) +
               group("non-specialists", "Non-specialist version", "For hospital doctors, registrars and medical officers who haven't finished specialist training.",
                     card("Non-specialist course", PRICE_GEN_COURSE,
                          ["All 10 modules and checklists, with AMC exams and hospital jobs", "AMC exam preparation: study plan, MCQ blueprint and clinical exam tips",
                           "Becoming a GP or specialist", "Timeline, budget planner and country notes", "Links to every official source"],
                          BUY_GEN_COURSE, "gen_course", f"Buy the non-specialist course, A${PRICE_GEN_COURSE}", True) +
                     card("Non-specialist course + 1:1 call", PRICE_GEN_CALL,
                          ["Everything in the non-specialist course"] + call_points, BUY_GEN_CALL, "gen_course_call",
                          f"Buy the non-specialist course + call, A${PRICE_GEN_CALL}", False)) +
               '<div class="cs-after">' + "".join(f'<article class="feature-card"><h3>{e(t)}</h3><p>{e(d)}</p></article>' for t, d in after) + '</div>'
               '<p style="margin-top:22px;color:var(--muted);font-size:15px">Prices are in Australian dollars and include any GST (goods and services tax). '
               'In most countries, checkout shows the price in your local currency. Payment is handled securely by Stripe. '
               '<strong>Because you get instant access to everything, we don\'t offer refunds for change of mind.</strong> This doesn\'t affect your rights under the Australian Consumer Law, including a fix or refund if the course has a problem or isn\'t as described.</p>'
               '<p class="cs-buy-note">Already bought it? <a class="text-link" href="course">Open your course →</a></p></div></section>')

    # 9. Free checklist and country guides
    countries = [("uk", "UK"), ("ireland", "Ireland"), ("new-zealand", "New Zealand"), ("south-africa", "South Africa"),
                 ("india", "India"), ("nigeria", "Nigeria"), ("the-philippines", "Philippines")]
    articles = [("ahpra-english-test-requirements-doctors-2026", "Ahpra English test scores 2026"),
                ("expedited-specialist-pathway-australia", "The Expedited Specialist pathway explained"),
                ("how-to-prepare-for-the-amc-exam", "How to prepare for the AMC exam"),
                ("how-to-become-a-gp-in-australia", "How to become a GP in Australia"),
                ("doctor-salary-in-australia", "Doctor salary in Australia")]
    free = ('<section class="section white" data-section="free"><div class="shell">'
            '<div class="feature-card" style="padding:26px"><h3 style="margin-top:0">Not quite ready to buy?</h3>'
            '<p>Start with our free checklist: every step of the move, in the right order. We\'ll email it to you straight away.</p>'
            '<a class="button outline" href="free-checklist" data-ev="free_checklist_click" data-label="course_page">Get the free checklist →</a></div>'
            '<div class="section-heading" style="margin-top:40px"><div class="kicker">Free guides</div><h2>Moving from your country.</h2></div><div class="spec-pills">' +
            "".join(f'<a class="pill hub-link" href="moving-to-australia-as-a-doctor-from-{c}" data-ev="country_guide_click" data-label="{c}">{n}</a>' for c, n in countries) +
            '</div><p style="margin-top:18px">' +
            "<br>".join(f'<a class="text-link" href="{s}" data-ev="cta_click" data-label="guide_{s}">{e(t)} →</a>' for s, t in articles) +
            '</p></div></section>')

    # 10. FAQ
    faq_html = "".join(f'<details data-faq="{i}"><summary>{e(q)}</summary><p>{e(a)}</p></details>' for i, (q, a) in enumerate(FAQ, 1))
    faq = (f'<section class="section" data-section="faq"><div class="shell faq-grid"><div><div class="kicker">Questions</div><h2>Good to know.</h2>'
           f'<p>Anything else? Email <a class="text-link" href="mailto:hello@thedoctornetwork.com.au">hello@thedoctornetwork.com.au</a>.</p></div>'
           f'<div class="faq left">{faq_html}</div></div></section>')

    # 11. Where a job fits
    jobs = ('<section class="section white" id="jobs" data-section="jobs"><div class="shell"><div class="feature-card" style="padding:32px">'
            '<div class="kicker">Jobs</div><h2 style="margin-top:6px">Where a job fits in your process.</h2>'
            '<p><strong>Specialists:</strong> you\'ll usually need a job offer before your registration can be approved, because your supervised practice is tied to a specific role and supervisor. '
            'Your first job will almost always be a permanent role with an employer who can sponsor your visa.</p>'
            '<p><strong>Non-specialists:</strong> jobs come later. On the standard pathway, most hospitals won\'t interview you until you\'ve passed the AMC MCQ exam.</p>'
            '<p>Whenever you\'re ready, join the Network for free and we\'ll show you roles that fit your pathway. We\'re paid by employers, never by doctors, and this is separate from the course.</p>'
            '<div class="hero-actions"><a class="button outline" href="join" data-ev="jobs_exit_click" data-label="join">Join the Network →</a>'
            '<a class="text-link" href="opportunities?type=Permanent" data-ev="jobs_exit_click" data-label="permanent_roles">See permanent roles</a></div>'
            '</div></div></section>')

    disclaimer = ('<section class="section"><div class="shell"><p style="color:var(--muted);font-size:14px;max-width:820px">'
                  'The Australia Roadmap for Doctors is general information only, current at the date shown in each module. It isn\'t migration, legal, tax or financial advice. '
                  'Rules change often, so always check the official sources linked in the course. For advice about your own visa, speak to a registered migration agent. '
                  'Buying the course is separate from our recruitment service and doesn\'t guarantee a role.</p></div></section>')

    # Tracking: begin_checkout on buy buttons; cta_click and friends on [data-ev]; section_view once per section; faq_open.
    vals = f'{{course:{PRICE_COURSE},course_call:{PRICE_CALL},gen_course:{PRICE_GEN_COURSE},gen_course_call:{PRICE_GEN_CALL}}}'
    track = ('<script>(function(){var r=document.getElementById("picker");r.addEventListener("click",function(ev){var b=ev.target.closest("button[data-go]");if(!b)return;r.querySelectorAll(".vp-step").forEach(function(s){s.classList.toggle("on",s.dataset.step===b.dataset.go)});if(b.dataset.a&&window.gtag)gtag("event","picker_answer",{answer:b.dataset.a});});})();</script><script>(function(){function g(){if(window.gtag)gtag.apply(null,arguments);}'
             'document.addEventListener("click",function(ev){var a=ev.target.closest("[data-buy]");'
             'if(a){g("event","begin_checkout",{currency:"AUD",value:(' + vals + ')[a.dataset.buy]||0,'
             'items:[{item_id:a.dataset.buy,item_name:"Australia Roadmap "+a.dataset.buy}]});return;}'
             'var t=ev.target.closest("[data-ev]");if(t)g("event",t.dataset.ev,{label:t.dataset.label||"",link_url:t.getAttribute("href")||""});});'
             'document.querySelectorAll("details[data-faq]").forEach(function(d){d.addEventListener("toggle",function(){'
             'if(d.open)g("event","faq_open",{label:d.querySelector("summary").textContent});});});'
             'if("IntersectionObserver" in window){var io=new IntersectionObserver(function(es){es.forEach(function(x){'
             'if(x.isIntersecting){g("event","section_view",{section:x.target.dataset.section});io.unobserve(x.target);}});},{threshold:0.4});'
             'document.querySelectorAll("[data-section]").forEach(function(s){io.observe(s);});}})();</script>')

    main = (f'<div class="cs">{hero}{inside}{preview}{get_html}{who}{compare}{pricing}{free}{faq}{jobs}{disclaimer}</div>' + track)
    h = re.sub(r"<main>.*?</main>", lambda m: "<main>" + main + "</main>", h, count=1, flags=re.S)

    course_ld = {"@context": "https://schema.org", "@type": "Course", "name": "The Australia Roadmap for Doctors",
                 "description": desc, "url": url, "inLanguage": "en-AU",
                 "provider": {"@type": "Organization", "name": "The Doctor Network", "sameAs": SITE + "/"},
                 "offers": [{"@type": "Offer", "category": "Paid", "price": p, "priceCurrency": "AUD", "url": url}
                            for p in (PRICE_GEN_COURSE, PRICE_COURSE, PRICE_GEN_CALL, PRICE_CALL)],
                 "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "Online", "courseWorkload": "PT3H"}}
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}
    ld = "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (course_ld, faq_ld))
    h = h.replace("</head>", ld + "</head>", 1)
    if not LIVE:
        for link in BUY_LINKS:
            h = h.replace(link, SOON)
        h = re.sub(r'(data-buy="[^"]+">)[^<]*', r"\1Launching soon: email us →", h)
    write(FNAME, h)
    print("built", FNAME)


if __name__ == "__main__":
    main()
