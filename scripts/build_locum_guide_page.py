#!/usr/bin/env python3
"""Builds locum-doctor-guide.html, the landing page for the free Locum-Ready Guide.

    python3 scripts/build_locum_guide_page.py

The form posts to the Supabase function "locum-guide", which emails the PDF (kept in a private
storage bucket, never on this site), adds the doctor to Resend and notifies Cydney.
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_job_pages import SITE, read, write, set_head, e  # noqa: E402
from cleanurls import clean  # noqa: E402

FNAME = "locum-doctor-guide.html"
URL = f"{SITE}/locum-doctor-guide"
API = "https://vgavcmazlmgflyqlmbns.supabase.co/functions/v1/locum-guide"
TITLE = "Free Locum Doctor Guide: Get Set Up for Locum Work | The Doctor Network"
DESC = ("Starting locum work in Australia? Our free guide covers your Medicare provider number, prescriber number, "
        "ABN, tax, insurance and credentialing, step by step.")
COVER = "assets/locum-ready-guide-cover.jpg"

STEPS = [
    ("Registration and professional basics", "Ahpra, indemnity, CPD and referees."),
    ("Set up your business", "ABN, structure, bank account and GST."),
    ("Medicare and prescribing", "How to get your Medicare provider number and prescriber number, plus PRODA and HPOS."),
    ("Tax and super", "Putting tax aside, PAYG instalments, the PSI rules and personal super."),
    ("Protect yourself", "Income protection and what to check in a contract."),
    ("Your credentialing pack", "Every document hospitals ask for."),
    ("Get paid", "Rates, invoices and timesheets."),
]


def main():
    h = set_head(read("about.html"), TITLE, DESC, URL, og_type="website")
    h = re.sub(r"<title>.*?</title>", f"<title>{e(TITLE)}</title>", h, count=1, flags=re.S)

    form = (
        '<form class="form-card" id="guideForm" novalidate><div class="form-grid">'
        '<div class="field"><label for="gfFirst">First name</label><input id="gfFirst" name="first_name" required autocomplete="given-name"></div>'
        '<div class="field"><label for="gfLast">Last name</label><input id="gfLast" name="last_name" required autocomplete="family-name"></div>'
        '<div class="field full"><label for="gfEmail">Email</label><input id="gfEmail" name="email" type="email" required autocomplete="email"></div>'
        '<div class="field"><label for="gfRole">Role</label><select id="gfRole" name="role" required><option value="" selected disabled>Choose one</option>'
        '<option>Consultant</option><option>Registrar</option><option>GP</option><option>Other</option></select></div>'
        '<div class="field"><label for="gfSpec">Specialty</label><select id="gfSpec" name="specialty" required><option value="" selected disabled>Choose one</option>'
        '<option>Psychiatry</option><option>General practice</option><option>Other</option></select></div>'
        '<div class="field full"><label class="check-row"><input type="checkbox" name="job_emails" value="yes"> <span>Send me job opportunities from The Doctor Network</span></label></div>'
        '<div class="hp-field" aria-hidden="true"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div>'
        '<div class="field full"><button class="button coral" type="submit" id="gfGo">Send me the guide</button>'
        '<p class="form-status" role="status" aria-live="polite" id="gfStatus"></p>'
        '<p style="color:var(--muted);font-size:13px;margin:10px 0 0">We&rsquo;ll email the guide to you. See our <a class="text-link" href="privacy.html">privacy policy</a>.</p></div>'
        '</div></form>'
        '<div class="form-card" id="guideDone" hidden role="status"><h2 style="font-size:26px;margin:0 0 8px">Done! Check your inbox. Your guide is on its way.</h2>'
        '<p style="margin:0"><a class="text-link" href="opportunities.html">Browse current jobs &rarr;</a></p></div>'
    )

    hero = (
        '<section class="page-hero"><div class="shell content-grid"><div>'
        '<div class="kicker">Free guide for doctors</div>'
        '<h1>The free guide to starting locum work as a doctor</h1>'
        '<p>Moving from a salaried role into locum, VMO or contractor work? This guide walks you through everything a locum doctor needs to set up, '
        'from your ABN and Medicare provider number to tax, insurance and credentialing. It is written in plain English, so you can start locum work with the paperwork sorted.</p>'
        '<p>Whether you&rsquo;re a GP looking at locum work or a locum psychiatrist, this guide gets you set up.</p>'
        '</div><div id="get-the-guide">' + form + '</div></div></section>'
    )

    steps = "".join(
        f'<li class="guide-step"><h3>{e(t)}</h3><p>{e(d)}</p></li>' for t, d in STEPS)
    inside = (
        '<section class="section white"><div class="shell guide-inside"><div>'
        '<div class="section-heading"><div class="kicker">What&rsquo;s inside</div><h2>Seven steps to being locum-ready.</h2></div>'
        f'<ol class="guide-steps">{steps}</ol></div>'
        '<div class="guide-cover-wrap">'
        f'<img class="guide-cover" src="{COVER}" alt="Free locum doctor guide by The Doctor Network" width="800" height="1133" loading="lazy">'
        '<p class="guide-cover-note">Prefer us to handle the paperwork? <a class="text-link" href="/#why">We do credentialing, provider number forms and onboarding for every doctor we place.</a></p>'
        '<p><a class="button coral" href="#get-the-guide">Send me the guide</a></p>'
        '</div></div></section>'
        '<section class="section"><div class="shell"><p style="color:var(--muted);font-size:14px;max-width:820px;margin:0">'
        'General information only, not legal, tax or financial advice. Speak to your accountant, lawyer and indemnity insurer about your own situation.</p></div></section>'
    )

    script = (
        '<script>(function(){var f=document.getElementById("guideForm");if(!f)return;var st=document.getElementById("gfStatus"),go=document.getElementById("gfGo");'
        'var p=new URLSearchParams(location.search);var src=["utm_source","utm_medium","utm_campaign"].map(function(k){return p.get(k)}).filter(Boolean).join(" / ")||document.referrer||"website";'
        'f.addEventListener("submit",function(ev){ev.preventDefault();var d=new FormData(f);var email=String(d.get("email")||"").trim();'
        'var fn=String(d.get("first_name")||"").trim(),ln=String(d.get("last_name")||"").trim();st.className="form-status error";'
        'if(!fn||!ln){st.textContent="Please add your first and last name.";return;}'
        'if(!/^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$/.test(email)){st.textContent="That email address doesn\'t look quite right. Could you check it?";return;}'
        'if(!d.get("role")||!d.get("specialty")){st.textContent="Please choose your role and specialty.";return;}'
        'go.disabled=true;st.className="form-status";st.textContent="Sending…";'
        f'fetch("{API}",{{method:"POST",headers:{{"Content-Type":"application/json"}},body:JSON.stringify({{action:"signup",first_name:fn,last_name:ln,email:email,role:d.get("role"),specialty:d.get("specialty"),job_emails:d.get("job_emails")==="yes",website:d.get("website"),source:String(src).slice(0,120)}})}})'
        '.then(function(r){return r.json().then(function(j){return {ok:r.ok,j:j}})}).then(function(x){'
        'if(!x.ok){st.className="form-status error";st.textContent=(x.j&&x.j.error)||"Sorry, something went wrong. Please try again in a moment.";go.disabled=false;return;}'
        'f.hidden=true;var done=document.getElementById("guideDone");done.hidden=false;done.scrollIntoView({block:"center",behavior:"smooth"});'
        'if(window.gtag)gtag("event","generate_lead",{lead_type:"locum_ready_guide",role:d.get("role"),specialty:d.get("specialty")});'
        '}).catch(function(){st.className="form-status error";st.textContent="Sorry, something went wrong. Please try again in a moment.";go.disabled=false;});});})();</script>'
    )

    h = re.sub(r"<main>.*?</main>", lambda m: "<main>" + hero + inside + script + "</main>", h, count=1, flags=re.S)
    h = re.sub(r'styles\.css\?v=\d+', 'styles.css?v=20261218', h)
    h = re.sub(r'site\.js\?v=\d+', 'site.js?v=20261218', h)
    write(FNAME, clean(h))
    print("built", FNAME)


if __name__ == "__main__":
    main()
