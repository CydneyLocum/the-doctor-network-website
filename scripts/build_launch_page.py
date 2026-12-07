#!/usr/bin/env python3
"""Builds launch-your-practice.html (flat-fee private practice launch package). Run once; edit the HTML directly after."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_job_pages import SITE, read, write, set_head, e  # noqa: E402

FNAME = "launch-your-practice.html"
url = f"{SITE}/launch-your-practice"
title = "Launch Your Private Practice: One Flat-Fee Package for Doctors | The Doctor Network"
desc = ("Going into private practice? One flat fee covers your website, branding, booking, referral page, "
        "note-taking set-up and the hire of your first reception or practice manager.")[:158]

h = set_head(read("about.html"), title, desc, url, og_type="website")

INCLUDED = [
 ("Your practice website", "A clear, professional site built from a proven template, then tailored to you: who you are, what you treat, how to book and where to find you. Written with AHPRA advertising rules in mind."),
 ("Branding", "A simple, consistent look for your practice: logo, colours and fonts that carry across your website, forms and stationery."),
 ("Online booking and intake", "Patients book online and complete intake forms before their first visit. Set up around your session lengths and the way you work."),
 ("A referral page", "An easy way for GPs and other doctors to refer patients to you, with the right details captured the first time."),
 ("Note-taking and patient records set-up", "Help choosing and setting up the newest note-taking tools and patient record software, including patient consent and where data is stored."),
 ("Your first hire", "We find and place one reception or practice manager for your practice. The search, screening and reference checks are covered by the flat fee."),
 ("Introductions to the right advisers", "A short list of accountants, lawyers and insurers who work with medical practices, so you are not searching from scratch."),
]
cards = "".join(f'<article class="feature-card"><h3>{e(t)}</h3><p>{e(d)}</p></article>' for t, d in INCLUDED)


TIERS = ["Launch", "Launch + Grow", "Complete"]
ROWS = [
 ("Practice website", (1,1,1)),
 ("Branding: logo, colours, fonts", (1,1,1)),
 ("Online booking and intake", (1,1,1)),
 ("Referral page", (1,1,1)),
 ("Note-taking and patient records set-up help", (1,1,1)),
 ("First hire: one reception or practice manager", (1,1,1)),
 ("45-day replacement on your first hire", (1,1,1)),
 ("Introductions to accountant, lawyer and insurer", (1,1,1)),
 ("Local search and Google Business Profile", (0,1,1)),
 ("Referrer email newsletter set-up", (0,1,1)),
 ("Locum cover plan for your leave", (0,1,1)),
 ("Three months of changes and support included", (0,0,1)),
]
TICK = '<span class="tick" aria-label="Included">&#10003;</span>'
DASH = '<span class="dash" aria-label="Not included">&ndash;</span>'
foot = "".join(f'<td><a class="button outline small" href="?package={k}#enquire">Choose {e(t)}</a></td>' for k, t in zip(('launch','grow','complete'), TIERS))
head = "".join(f'<th scope="col">{e(t)}</th>' for t in TIERS)
body = "".join(f'<tr><th scope="row">{e(n)}</th>' + "".join(f"<td>{TICK if v else DASH}</td>" for v in vals) + "</tr>" for n, vals in ROWS)
tiers = ('<section class="section" id="packages"><div class="shell"><div class="section-heading"><div class="kicker">Choose your package</div>'
         '<h2>Pick the level that suits your practice.</h2>'
         '<p>Each package is one flat fee. Monthly hosting and support is quoted with your package.</p></div>'
         f'<div class="tier-wrap"><table class="tier-table"><thead><tr><th scope="col"><span class="sr-only">What is included</span></th>{head}</tr></thead>'
         f'<tbody>{body}</tbody><tfoot><tr><td></td>{foot}</tr></tfoot></table></div>'
         '<div class="hero-actions" style="margin-top:28px"><a class="button coral" href="#enquire">Ask about a package &rarr;</a></div></div></section>')

PKGS = [
 ("launch", "Launch", "Everything you need to open: website, branding, booking and intake, referral page, note-taking and records set-up, your first reception or practice manager hire (with 45-day replacement), and introductions to an accountant, lawyer and insurer."),
 ("grow", "Launch + Grow", "Everything in Launch, plus local search and Google Business Profile, a referrer email newsletter set-up, and a locum cover plan for your leave."),
 ("complete", "Launch + Grow + Support", "Everything in Launch + Grow, plus three months of changes and support included."),
 ("unsure", "Not sure yet", "Tell us about your plans and we will suggest the right one."),
]
radios = "".join(
    f'<label class="pkg-option"><input type="radio" name="package" value="{e(t)}"{" checked" if k=="unsure" else ""}>'
    f'<span class="pkg-body"><strong>{e(t)}</strong><span>{e(d)}</span></span></label>' for k, t, d in PKGS)
enquire = ('<section class="section white" id="enquire"><div class="shell content-grid"><div>'
           '<div class="kicker">Ask about a package</div><h2>Tell us about your practice.</h2>'
           '<p>A few details help us come back with something useful. We will get in touch to talk it through. There is no obligation.</p>'
           '<p style="color:var(--muted);font-size:16px">Prefer to email? <a class="text-link" href="mailto:hello@thedoctornetwork.com.au">hello@thedoctornetwork.com.au</a></p></div>'
           '<form class="form-card demo-form" data-form-type="practice_launch_enquiry"><div class="form-grid">'
           '<div class="field"><label>Name</label><input name="name" required autocomplete="name"></div>'
           '<div class="field"><label>Email</label><input name="email" type="email" required autocomplete="email"></div>'
           '<div class="field"><label>Phone (optional)</label><input name="phone" type="tel" autocomplete="tel"></div>'
           '<div class="field"><label>Your specialty</label><input name="specialty" placeholder="e.g. GP, psychiatry" required></div>'
           '<div class="field"><label>Where will your practice be?</label><input name="practiceLocation" placeholder="Suburb or town, and state" required></div>'
           '<div class="field"><label>When do you hope to open?</label><select name="openingTimeframe"><option>Within 3 months</option><option>3 to 6 months</option><option>6 to 12 months</option><option selected>Just exploring</option></select></div>'
           '<div class="field full"><label id="pkgLabel">Which package are you interested in?</label>'
           f'<div class="pkg-options" role="radiogroup" aria-labelledby="pkgLabel">{radios}</div></div>'
           '<div class="field full"><label>Anything else we should know? (optional)</label><textarea name="message" placeholder="For example: solo or with others, services you plan to offer, anything you want help with first."></textarea></div>'
           '<div class="hp-field" aria-hidden="true"><label>Website<input name="website" tabindex="-1" autocomplete="off"></label></div>'
           '<div class="field full"><p class="form-status" role="status" aria-live="polite"></p><button class="button coral" type="submit">Send enquiry</button></div>'
           '</div></form></div></section>')

hero = ('<section class="page-hero"><div class="shell"><div class="kicker">For doctors opening a private practice</div>'
        '<h1>We set up your private practice. One flat fee.</h1>'
        '<p>Website, branding, online booking, a referral page, note-taking set-up, and your first reception or practice manager hired for you. So you can focus on seeing patients.</p>'
        '<div class="pills" style="margin:6px 0 26px"><span class="pill">One flat fee</span><span class="pill">First hire included</span><span class="pill">45-day replacement</span></div>'
        '<div class="hero-actions"><a class="button coral" href="#enquire">Ask about a package &rarr;</a>'
        '<a class="button outline" href="#packages">Compare packages</a></div></div></section>')

glance = ('<section class="section white"><div class="shell"><div class="section-heading"><div class="kicker">What you get</div>'
          '<h2>Everything between &ldquo;I&rsquo;m doing it&rdquo; and your first patient.</h2></div>'
          '<div class="feature-grid">'
          '<article class="feature-card"><h3>Get found</h3><p>A professional website and a simple brand, so patients and referrers can find and trust you.</p></article>'
          '<article class="feature-card"><h3>Get booked</h3><p>Online booking, intake forms and a referral page, so new patients can reach you without a phone call.</p></article>'
          '<article class="feature-card"><h3>Get set up</h3><p>Help choosing and setting up note-taking and patient record tools, plus introductions to an accountant, lawyer and insurer.</p></article>'
          '<article class="feature-card"><h3>Get staffed</h3><p>We find and place your first reception or practice manager, with a 45-day replacement if it is not the right fit.</p></article>'
          '</div><p style="margin-top:24px;color:var(--muted)">Made for GPs, psychiatrists and other doctors leaving a hospital or group practice, or opening a new site.</p></div></section>')

included = ('<section class="section white" id="included"><div class="shell"><div class="section-heading"><div class="kicker">In more detail</div>'
            '<h2>What is in every package.</h2></div>'
            f'<div class="feature-grid">{cards}</div></div></section>')

how = ('<section class="section"><div class="shell content-grid"><div><div class="kicker">How it works</div>'
       '<h2>Built around you, without starting from scratch.</h2>'
       '<p>We build every practice from the same proven foundations, then add the touches that make it yours: your services, your look, your patients and the way you like to work.</p>'
       '<p>You keep ownership of your website, your data and your patient records.</p></div>'
       '<div class="feature-stack">'
       '<article class="feature-card"><h3>1. We talk it through</h3><p>A short call about your specialty, your plans and what you want to stop doing by hand.</p></article>'
       '<article class="feature-card"><h3>2. We agree what you need</h3><p>A clear list of what is included and any extras you want.</p></article>'
       '<article class="feature-card"><h3>3. We build and recruit</h3><p>Your website and booking get built while we search for your first hire.</p></article>'
       '<article class="feature-card"><h3>4. You open your doors</h3><p>Tested, handed over and ready for your first patients.</p></article></div></div></section>')

extras = ('<section class="section white"><div class="shell content-grid"><div><div class="kicker">Need more?</div>'
          '<h2>Add what your practice needs as it grows.</h2>'
          '<p>Extra staff, locum cover for your leave, associate doctors, local search help and ongoing changes can all be added. We will quote these separately.</p></div>'
          '<div><h2>What we do not do.</h2>'
          '<p>We do not give legal, tax or financial advice, and we do not find or fit out premises. We will introduce you to people who do.</p></div></div></section>')

note = ('<section class="section"><div class="shell policy"><p style="color:var(--muted);font-size:15px">Clinical software, AI scribes and patient records '
        'come with privacy and professional obligations, including the Privacy Act, your indemnity insurer and AHPRA guidance. We help you set tools up well, '
        'but you should confirm your own obligations with your advisers.</p></div></section>')

closing = ('<section class="closing"><div class="shell"><div><h2>Planning your own practice?</h2>'
           '<p>Tell us what you are thinking about, even if it is early. We will tell you honestly what is included and what it costs.</p></div>'
           '<div class="closing-actions"><a class="button light" href="#enquire">Ask about the package</a>'
           '<a class="button ghost" href="join">Join the Network</a>'
           '<a class="closing-mail" href="mailto:hello@thedoctornetwork.com.au">hello@thedoctornetwork.com.au</a></div></div></section>')

h = re.sub(r"<main>.*?</main>", lambda m: "<main>" + hero + glance + tiers + included + how + extras + enquire + note + closing + "</main>", h, count=1, flags=re.S)
write(FNAME, h)
print("built", FNAME)
