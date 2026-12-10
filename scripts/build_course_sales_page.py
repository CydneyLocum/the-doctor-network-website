#!/usr/bin/env python3
"""Builds doctor-to-australia.html, the sales page for The Australia Roadmap for Doctors online course.

    python3 scripts/build_course_sales_page.py

The page shell (header, footer, analytics) comes from about.html. The buy buttons point at the Stripe
payment links below. The course content itself is never in this repo: it is served to paid buyers only,
from Supabase, by course.html.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_job_pages import SITE, read, write, set_head, e  # noqa: E402

FNAME = "doctor-to-australia.html"
# Two courses: specialist (GPs, psychiatrists, other specialists) and non-specialist. Each has a course-only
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

MODULES = [
    ("Is Australia right for you?", "Where the work is, what it pays, and metro versus regional life."),
    ("Medical registration pathways", "Expedited specialist, specialist, competent authority and standard pathways, which one is yours, and limited registration and area of need explained."),
    ("Specialist college assessment, or AMC exams and hospital jobs", "Specialist course: how RANZCP, RACGP and the other colleges assess overseas specialists. Non-specialist course: the AMC exams, workplace-based assessment and how hospitals recruit, plus an AMC exam preparation module with a 3, 6 or 9-month study plan, hospital doctor pay by state, and a module on becoming a GP or specialist."),
    ("Your paperwork", "Primary source verification, the April 2026 English test scores, good standing and criminal history checks, and Ahpra's fees."),
    ("Visas", "How employer-sponsored visas work, what they cost and the road to permanent residency."),
    ("Medicare and where you can work", "The 10-year moratorium, DPA and DWS, provider numbers and how to shorten the 10 years."),
    ("Landing the job", "The three checks for every role, an Australian-style CV, interviews and sponsorship."),
    ("Before day one", "Credentialing, police and Working with Children Checks, immunisation and indemnity."),
    ("Money", "Tax file number, employee or contractor, super and banking."),
    ("The move", "Health cover, housing, schools, driving and your first 30 days."),
]

FAQ = [
    ("Who is this course for?", "Overseas-trained doctors at any level who want to work in Australia. There are two versions: one for specialists (including GPs and psychiatrists) and one for non-specialists, such as hospital doctors, registrars and medical officers."),
    ("Which course is right for me?", "Choose the specialist course if you've finished specialist training at home, including GP training. Choose the non-specialist course if you haven't. The two share most modules. Module 3 is different: specialists get college assessment, non-specialists get the AMC exams and hospital jobs, plus a module on AMC exam preparation. Not sure? Email us before you buy."),
    ("How do I get access?", "Straight after you pay, we email you a private link to your course. It works on any device, and you can get a fresh link any time from the course page using the email you paid with."),
    ("Is the information up to date?", "Every rule, fee and timeframe was checked against official sources in December 2026, and each module links to them. We update the course when the rules change. Registration and visa rules change often, so always check the official sources before you act."),
    ("Is this migration or legal advice?", "It isn't, but it'll help you understand how it all works. The course is general information only. It explains how the system works, but it isn't migration, legal, tax or financial advice. For advice about your own visa, speak to a registered migration agent."),
    ("Does buying the course mean you'll find me a job?", "Unfortunately not. The course is completely separate from our recruitment service. We're paid by employers, never by doctors, so you never pay us to find you a job. If you'd like help finding a role, you can join the Network for free."),
    ("What happens on the 1:1 pathway call?", "A 45-minute Google Meet call with The Doctor Network. We look at your qualifications and experience, the registration pathway you're likely on, the kinds of roles and locations that suit you, and a realistic timeline. Visa questions are best taken to a registered migration agent."),
    ("Does the course help with AMC exam preparation?", "Yes, the non-specialist course has a full module on it: how the AMC MCQ and clinical exam work, how to book them, the MCQ blueprint, a 3, 6 or 9-month study plan, the free official resources, and where overseas doctors most often lose marks. It isn't a question bank, so you'll still revise the medicine itself, but it makes sure your study goes to the right places."),
    ("Does the course cover becoming a GP or specialist?", "Yes. The non-specialist course has a module on the GP training programs open to overseas doctors (AGPT, RVTS, the RACGP Fellowship Support Program and ACRRM's Independent Pathway), how specialist college training works, and how to use your first years in Australia to get there. Already a GP or specialist at home? The specialist course covers college assessment and the fast track."),
    ("Can I get a refund?", "We don't offer refunds if you change your mind, because you get the whole course the moment you buy. You're still protected by the Australian Consumer Law: if the course has a problem or isn't as described, email hello@thedoctornetwork.com.au and we'll fix it or refund you, as the law requires. If you can't get in, or something in the course isn't clear for your situation, tell us and we'll sort it out."),
]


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

    buy = (f'<a class="button coral" href="#specialists">Specialists: from A${PRICE_COURSE} →</a>'
           f'<a class="button outline" href="#non-specialists">Non-specialists: from A${PRICE_GEN_COURSE}</a>')
    hero = (f'<section class="page-hero"><div class="shell"><div class="kicker">The Australia Roadmap for Doctors · For overseas-trained doctors</div>'
            f'<h1>Your complete guide to working as a doctor in Australia.</h1>'
            f'<p>Registration, Medicare, visas, finding your first job and the move itself, in 10 plain-English modules. '
            f'Written by Australian medical recruiters and checked against the official sources.</p>'
            f'<div class="hero-actions">{buy}</div></div></section>')

    mods = "".join(f'<article class="feature-card"><h3>Module {i}: {e(t)}</h3><p>{e(d)}</p></article>'
                   for i, (t, d) in enumerate(MODULES, 1))
    inside = (f'<section class="section white"><div class="shell"><div class="section-heading"><div class="kicker">What\'s inside</div>'
              f'<h2>Ten modules, from deciding to move to your first 30 days.</h2></div>'
              f'<div class="feature-grid">{mods}</div>'
              f'<p style="margin-top:24px">Every module ends with a checklist, so you always know your next step. Plus a timeline, a budget planner, '
              f'notes for doctors from the UK, Ireland, NZ, India, South Africa and more, and links to every official source.</p></div></section>')

    who = ('<section class="section"><div class="shell content-grid"><div><div class="kicker">Who it\'s for</div>'
           '<h2>Built for the doctors we help every week.</h2>'
           '<p><strong>GPs:</strong> billing splits, DPA locations and whether you can use the new fast-track pathway (UK, Irish and NZ GPs often can).</p>'
           '<p><strong>Psychiatrists:</strong> RANZCP assessment or the fast track for UK MRCPsych holders, and where the demand is.</p>'
           '<p><strong>Other specialists:</strong> your college assessment, supervision and where to look for work.</p>'
           '<p><strong>Non-specialists:</strong> hospital doctors, registrars and medical officers get their own, lower-priced course, with the AMC exams, an AMC exam preparation module and study plan, workplace-based assessment and how hospital recruitment works.</p></div>'
           '<div><h2>Why from us?</h2><p>The Doctor Network is an Australian medical recruitment agency. We place overseas-trained doctors into Australian roles, '
           'so we know where people get stuck: the paperwork that expires, the Medicare rule nobody mentions, the job that can\'t supervise you.</p>'
           '<p>Pay and job numbers in the course come from the live roles on our own jobs board.</p></div></div></section>')

    perm = ('<section class="section white" id="permanent-roles"><div class="shell"><div class="feature-card" style="padding:32px">'
            '<div class="kicker">Open permanent roles</div>'
            '<h2 style="margin-top:6px">Start with a permanent role.</h2>'
            '<p>If you\'re coming to Australia on a work visa, your first job will almost always be a permanent role with an employer '
            'who can sponsor you. Locum work usually comes later, once you have full working rights. Doctors from New Zealand, '
            'or with full working rights already, can do either.</p>'
            '<p>Here are the permanent roles we\'re recruiting for right now, updated every week.</p>'
            '<div class="hero-actions"><a class="button coral" href="opportunities?type=Permanent">See permanent roles →</a></div>'
            '</div></div></section>')
    def card(name, price, points, href, kind, primary):
        li = "".join(f"<li>{e(p)}</li>" for p in points)
        cls = "button coral" if primary else "button outline"
        return (f'<article class="feature-card" style="padding:32px"><h3>{e(name)}</h3>'
                f'<p style="font-family:var(--head);font-size:40px;font-weight:800;color:var(--ink);margin:6px 0 14px">A${price}</p>'
                f'<ul style="margin:0 0 22px;padding-left:20px;color:var(--ink-2)">{li}</ul>'
                f'<a class="{cls}" href="{href}" data-buy="{kind}">Buy now →</a></article>')
    def group(gid, title, sub, cards):
        return (f'<h3 id="{gid}" style="margin:34px 0 6px;scroll-margin-top:110px">{e(title)}</h3><p style="color:var(--ink-2);margin:0 0 18px">{e(sub)}</p>'
                f'<div class="spec-links">{cards}</div>')
    pricing = ('<section class="section white" id="pricing"><div class="shell"><div class="section-heading"><div class="kicker">Pricing</div>'
               '<h2>Two courses. One payment. Yours to keep.</h2></div>' +
               group("specialists", "For specialists", "GPs, psychiatrists and other specialists who've finished specialist training.",
                     card("Specialist course", PRICE_COURSE,
                          ["All 10 modules and checklists, with specialist college assessment", "Timeline, budget planner and country notes",
                           "Links to every official source", "Updates when the rules change"], BUY_COURSE, "course", True) +
                     card("Specialist course + 1:1 pathway call", PRICE_CALL,
                          ["Everything in the specialist course", "45-minute video call with The Doctor Network",
                           "Your likely pathway, roles, locations and timeline", "Book a time that suits you"], BUY_CALL, "course_call", False)) +
               group("non-specialists", "For non-specialists", "Hospital doctors, registrars and medical officers who haven't finished specialist training.",
                     card("Non-specialist course", PRICE_GEN_COURSE,
                          ["All 10 modules and checklists, with AMC exams and hospital jobs", "AMC exam preparation: study plan, MCQ blueprint and clinical exam tips", "Becoming a GP or specialist: AGPT, RVTS, FSP and college training", "Timeline, budget planner and country notes",
                           "Links to every official source", "Updates when the rules change"], BUY_GEN_COURSE, "gen_course", True) +
                     card("Non-specialist course + 1:1 pathway call", PRICE_GEN_CALL,
                          ["Everything in the non-specialist course", "45-minute video call with The Doctor Network",
                           "Your likely pathway, roles, locations and timeline", "Book a time that suits you"], BUY_GEN_CALL, "gen_course_call", False)) +
               '<p style="margin-top:20px;color:var(--muted);font-size:15px">Prices in Australian dollars and include any GST. Payment is handled securely by Stripe. '
               '<strong>Because you get instant access to everything, we don\'t offer refunds for change of mind.</strong> This doesn\'t affect your rights under the Australian Consumer Law, including a fix or refund if the course has a problem or isn\'t as described.</p>'
               '<p style="color:var(--muted);font-size:15px">Already bought it? <a class="text-link" href="course.html">Open your course →</a></p>'
               '<div class="feature-card" style="padding:26px;margin-top:26px"><h3 style="margin-top:0">Not quite ready to commit?</h3>'
               '<p>Start with our free checklist: every step of the move, in the right order. We\'ll email it to you straight away.</p>'
               '<a class="button outline" href="free-checklist.html">Get the free checklist →</a></div></div></section>')

    faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in FAQ)
    faq = (f'<section class="section"><div class="shell faq-grid"><div><div class="kicker">Questions</div><h2>Good to know.</h2>'
           f'<p>Anything else? Email <a class="text-link" href="mailto:hello@thedoctornetwork.com.au">hello@thedoctornetwork.com.au</a>.</p></div>'
           f'<div class="faq left">{faq_html}</div></div></section>')
    disclaimer = ('<section class="section white"><div class="shell"><p style="color:var(--muted);font-size:14px;max-width:820px">'
                  'The Australia Roadmap for Doctors is general information only, current at the date shown in each module. It isn\'t migration, legal, tax or financial advice. '
                  'Rules change often, so always check the official sources linked in the course. For advice about your own visa, speak to a registered migration agent. '
                  'Buying the course is separate from our recruitment service and doesn\'t guarantee a role.</p></div></section>')

    track = ('<script>document.addEventListener("click",function(ev){var a=ev.target.closest("[data-buy]");'
             'if(a&&window.gtag)gtag("event","begin_checkout",{currency:"AUD",value:({course:' + PRICE_COURSE + ',course_call:' + PRICE_CALL + ',gen_course:' + PRICE_GEN_COURSE + ',gen_course_call:' + PRICE_GEN_CALL + '})[a.dataset.buy]||0'
             ',items:[{item_id:a.dataset.buy,item_name:"Australia Roadmap "+a.dataset.buy}]});});</script>')
    countries = [("uk", "UK"), ("ireland", "Ireland"), ("new-zealand", "New Zealand"), ("south-africa", "South Africa"),
                 ("india", "India"), ("nigeria", "Nigeria"), ("the-philippines", "Philippines")]
    guides = ('<section class="section white"><div class="shell"><div class="section-heading"><div class="kicker">Free guides</div>'
              '<h2>Moving from your country.</h2></div><div class="spec-pills">' +
              "".join(f'<a class="pill hub-link" href="moving-to-australia-as-a-doctor-from-{c}.html">{n}</a>' for c, n in countries) +
              '</div><p style="margin-top:18px"><a class="text-link" href="ahpra-english-test-requirements-doctors-2026.html">AHPRA English test scores 2026 →</a><br>'
              '<a class="text-link" href="expedited-specialist-pathway-australia.html">The Expedited Specialist pathway explained →</a><br><a class="text-link" href="how-to-prepare-for-the-amc-exam.html">How to prepare for the AMC exam →</a><br><a class="text-link" href="how-to-become-a-gp-in-australia.html">How to become a GP in Australia →</a><br><a class="text-link" href="doctor-salary-in-australia.html">Doctor salary in Australia →</a></p></div></section>')
    main = hero + inside + who + perm + pricing + guides + faq + disclaimer + track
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
        h = h.replace("Buy now →", "Launching soon: email us →")
    write(FNAME, h)
    print("built", FNAME)


if __name__ == "__main__":
    main()
