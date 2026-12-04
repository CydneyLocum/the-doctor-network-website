#!/usr/bin/env python3
"""Build a static, Google-readable page for every live job.

Runs on a schedule in GitHub Actions (.github/workflows/build-job-pages.yml).
Reads live jobs from the same Google Apps Script the website uses, then:
  - writes one page per job:  job-<title>-<location>-<job id>.html
  - removes pages for jobs that are no longer live
  - writes job-pages.json (job id -> page) so job tiles link to the static pages
  - adds the jobs as plain links inside the Jobs page and homepage (for search engines)
  - refreshes the job entries in sitemap.xml

Usage:  python3 scripts/build_job_pages.py            (fetch live jobs)
        python3 scripts/build_job_pages.py jobs.json  (use a saved API response, for testing)
"""
import datetime as dt
import html
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cleanurls import clean as clean_urls  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://thedoctornetwork.com.au"
MANIFEST = "job-pages.json"
TODAY = dt.datetime.now(dt.timezone(dt.timedelta(hours=10))).date().isoformat()


def path(*p):
    return os.path.join(ROOT, *p)


def read(p):
    with open(path(p), encoding="utf-8") as f:
        return f.read()


def write(p, text):
    if p.endswith((".html", ".xml")):
        text = clean_urls(text, os.path.dirname(p))
    with open(path(p), "w", encoding="utf-8") as f:
        f.write(text)


def e(v):
    return html.escape(str(v or ""), quote=True)


# Friendlier wording for job text that comes straight from clients' sheets and job notes.
# Each rule rewrites a blunt phrase into the site's warmer tone without changing what the role needs.
A = r"(?:'|’|&#x27;|&#39;)"
FRIENDLY = [
    (r"[,;]?\s*don" + A + r"?t want IMG" + A + r"?s\b\.?", ""),          # never publish an exclusion like this
    (r"(?im)^[ \t]*Domestic GPs only\.?[ \t]*\n?", ""),
    (r"\bOnly local VR GP\b", "VR GP"),
    (r"\bVR female only\b", "VR, and the practice is looking for a female GP"),
    (r"(?<=[a-z0-9])[ \t]+female only\b", ". The practice is looking for a female GP"),
    (r"\bfemale only\b", "The practice is looking for a female GP"),
    (r"\bVR only please\b", "VR GPs, please"),
    (r"-\s*No superviosion\s*-\s*only VR needed", "- no supervision on site, so it suits a VR GP"),
    (r"\bNot looking for a locum at this stage\b", "Permanent role for now, rather than a locum"),
    (r"\bNot looking for locum\b", "Permanent role, rather than a locum"),
    (r"\bLooking for permanent only\b", "Looking for a permanent GP"),
    (r"\bMust have paediatrics and womens health experience\b", "Experience in paediatrics and women" + "'" + "s health is needed"),
    (r"\bApplicants must hold FRACGP or FACRRM\.", "You" + "'" + "ll need FRACGP or FACRRM."),
    (r"\bMust be able to work flexibly across the service" + A + r"s mental health facilities\.", "You" + "'" + "ll work flexibly across the service" + "'" + "s mental health facilities."),
    (r"\(must cover all dates\)", "(ideally covering all dates)"),
    (r"\bFull dates required;", "Ideally covering the full dates;"),
    (r"\bOn-call is required and may include public holidays\.", "Includes on-call, which may fall on public holidays."),
    (r"\bParticipation in the on-call roster is required and is included in the daily rate", "The role includes the on-call roster, which is covered in the daily rate"),
    (r"\bOn-call required\.", "Includes on-call."),
]


def friendly(v):
    if not isinstance(v, str) or not v:
        return v
    for pat, rep in FRIENDLY:
        v = re.sub(pat, rep, v, flags=re.I)
    return v


def para(v):
    return e(v).replace("\n", "<br>")


def slugify(v):
    return re.sub(r"[^a-z0-9]+", "-", str(v or "").lower()).strip("-")


def iso(v):
    """'14/09/2026' or '2026-09-14' -> '2026-09-14'; anything else -> ''."""
    s = str(v or "").strip()
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})$", s)
    if m:
        try:
            return dt.date(int(m[3]), int(m[2]), int(m[1])).isoformat()
        except ValueError:
            return ""
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    return m.group(0) if m else ""


def nice(v):
    s = str(v or "").strip()
    d = iso(s)
    if d and re.match(r"^\d{1,2}/\d{1,2}/\d{4}$", s):
        y, mth, day = d.split("-")
        return f"{int(day)} {dt.date(2000, int(mth), 1).strftime('%b')} {y}"
    return s


def date_range(j):
    a, b = nice(j.get("startDate")), nice(j.get("endDate"))
    if a and not iso(j.get("startDate")) and not b:
        return f"Start: {a}"
    if a and b:
        return f"{a} – {b}"
    if a:
        return f"From {a}"
    if b:
        return f"Until {b}"
    return ""


def fetch_jobs():
    if len(sys.argv) > 1:
        data = json.loads(read(sys.argv[1]) if not os.path.isabs(sys.argv[1]) else open(sys.argv[1]).read())
    else:
        url = re.search(r'APPS_SCRIPT_URL:\s*"([^"]+)"', read("assets/config.js")).group(1)
        req = urllib.request.Request(url + "?action=jobs", headers={"User-Agent": "TDN-job-page-builder"})
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8"))
    if not data.get("ok"):
        raise SystemExit("Jobs feed returned an error, leaving pages unchanged: %s" % data.get("error"))
    return [j for j in data.get("jobs", []) if str(j.get("jobId", "")).strip()]


def page_name(j):
    parts = [j.get("positionTitle"), j.get("location"), j.get("jobId")]
    return "job-" + slugify("-".join(str(p) for p in parts if p)) + ".html"


def place(j):
    loc, st = str(j.get("location") or "").strip(), str(j.get("state") or "").strip()
    if loc and st and st.lower() in loc.lower().split():
        return loc
    return ", ".join(x for x in [loc, st] if x)


def employment_types(t):
    t = str(t or "").lower()
    out = []
    if "perm" in t or "full" in t:
        out.append("FULL_TIME")
    if "part" in t:
        out.append("PART_TIME")
    if any(k in t for k in ("locum", "temp", "contract")):
        out += ["TEMPORARY", "CONTRACTOR"]
    return out


def salary(v):
    s = str(v or "").lower().replace(",", "")
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s)]
    if not nums:
        return None
    n = nums[0]
    if "hour" in s or "/hr" in s or re.search(r"\bph\b", s):
        unit = "HOUR"
    elif "day" in s:
        unit = "DAY"
    elif "week" in s:
        unit = "WEEK"
    elif "annual" in s or "year" in s or "pa" in s.split() or n > 10000:
        unit = "YEAR"
    else:
        return None
    value = {"@type": "QuantitativeValue", "unitText": unit}
    if len(nums) >= 2 and nums[1] > nums[0]:
        value.update(minValue=nums[0], maxValue=nums[1])
    else:
        value["value"] = n
    return {"@type": "MonetaryAmount", "currency": "AUD", "value": value}


def is_telehealth(j):
    text = " ".join(str(j.get(k) or "") for k in ("location", "positionTitle", "state")).lower()
    return "telehealth" in text or "tele-health" in text


def valid_through(j):
    """When the listing expires for Google.

    Live jobs are rebuilt every 3 hours and removed once unpublished, so the date just needs to
    stay ahead of today while a job is live: at least 30 days out, rounded up to the 1st of the
    next month (so pages only change monthly), or the placement end date if that is later.
    """
    today = dt.date.fromisoformat(TODAY)
    ahead = today + dt.timedelta(days=30)
    rolling = dt.date(ahead.year + (ahead.month == 12), ahead.month % 12 + 1, 1)
    end = iso(j.get("endDate"))
    return max(rolling.isoformat(), end) if end else rolling.isoformat()


def job_schema(j, url, posted):
    desc = "".join(
        f"<p><strong>{lbl}</strong></p><p>{para(j.get(k))}</p>" if lbl else f"<p>{para(j.get(k))}</p>"
        for lbl, k in [("", "shortSummary"), ("Overview", "overview"), ("Role details", "roleDetails"),
                       ("Why consider it", "whyConsiderIt"), ("Location", "locationInformation"),
                       ("Dates", "_dates"), ("Rate / salary", "salaryRate")]
        if j.get(k)
    )
    if not (j.get("shortSummary") or j.get("overview")):
        where = place(j)
        desc = (f"<p>{e(j.get('employmentType'))} {e(j.get('positionTitle'))} role"
                + (f" in {e(where)}" if where else "") + ", recruited by The Doctor Network. "
                "Enquire for full details in a confidential conversation.</p>") + desc
    org = j.get("organisationDisplay")
    s = {
        "@context": "https://schema.org",
        "@type": "JobPosting",
        "title": j.get("positionTitle", ""),
        "description": desc,
        "datePosted": posted,
        "identifier": {"@type": "PropertyValue", "name": "The Doctor Network", "value": j.get("jobId", "")},
        "hiringOrganization": {"@type": "Organization",
                               "name": org if org and org != "Confidential" else "The Doctor Network",
                               "sameAs": SITE + "/", "logo": SITE + "/assets/logo-square.png"},
        "jobLocation": {"@type": "Place", "address": {"@type": "PostalAddress",
                                                      "addressLocality": j.get("location", ""),
                                                      "addressRegion": j.get("state", ""),
                                                      "addressCountry": "AU"}},
        "directApply": True,
        "url": url,
    }
    if is_telehealth(j):
        # remote role: Google's way to mark work done from anywhere in Australia
        s["jobLocationType"] = "TELECOMMUTE"
        s["applicantLocationRequirements"] = {"@type": "Country", "name": "Australia"}
        if not j.get("state"):
            del s["jobLocation"]
    if employment_types(j.get("employmentType")):
        s["employmentType"] = employment_types(j.get("employmentType"))
    if sub(j) or j.get("specialty"):
        s["occupationalCategory"] = sub(j) or j["specialty"]
    if salary(j.get("salaryRate")):
        s["baseSalary"] = salary(j.get("salaryRate"))
    if j.get("startDate") and iso(j.get("startDate")):
        s["jobStartDate"] = iso(j.get("startDate"))
    s["validThrough"] = valid_through(j) + "T23:59:59+10:00"
    return s


def set_head(h, title, desc, url, og_type="article"):
    h = re.sub(r"<title>.*?</title>", f"<title>{e(title)}</title>", h, count=1, flags=re.S)
    h = re.sub(r'<meta name="robots"[^>]*>', "", h)
    h = re.sub(r'<link rel="canonical"[^>]*>', "", h)
    for pat in [r'<meta name="description"[^>]*>', r'<meta property="og:[a-z_:]+"[^>]*>', r'<meta name="twitter:[a-z]+"[^>]*>']:
        h = re.sub(pat, "", h)
    tags = (f'<meta name="description" content="{e(desc)}">'
            f'<link rel="canonical" href="{url}">'
            f'<meta property="og:type" content="{og_type}"><meta property="og:site_name" content="The Doctor Network">'
            f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">'
            f'<meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/assets/og-image.jpg">'
            f'<meta name="twitter:card" content="summary_large_image">')
    return h.replace("</title>", "</title>" + tags, 1)


def sub(j):
    return (j.get("subSpecialty") or j.get("subspecialty") or "").strip()


def build_page(template, j, name, posted):
    j = {k: friendly(v) for k, v in j.items()}
    url = f"{SITE}/{name}"
    where = place(j)
    kind = f"{j.get('employmentType')} job" if j.get("employmentType") else "Job"
    title = f"{j.get('positionTitle') or 'Medical job'} – {kind}" + (f" in {where}" if where else "")
    page_title = f"{title} | The Doctor Network"
    desc = (j.get("shortSummary") or "").strip()
    desc = (f"{desc}. " if desc and not desc.endswith(".") else (desc + " " if desc else "")) + \
        f"{j.get('employmentType', '')} {sub(j) or j.get('specialty', '') or 'medical'} role in {where}. Enquire confidentially with The Doctor Network."
    desc = re.sub(r"\s+", " ", desc).strip()[:158]

    j = dict(j, _dates=date_range(j))
    pills = "".join(f'<span class="pill">{e(x)}</span>' for x in [j.get("employmentType"), j.get("sector"), j.get("specialty"), sub(j)] if x)
    facts = [("Location", where), ("Dates", j["_dates"]), ("Rate / salary", j.get("salaryRate")),
             ("Organisation", j.get("organisationDisplay") if j.get("organisationDisplay") not in ("", "Confidential", None) else "")]
    facts_html = "".join(f"<li><strong>{lbl}:</strong> {e(v)}</li>" for lbl, v in facts if v)
    body = []
    if facts_html:
        body.append(f'<ul class="job-facts">{facts_html}</ul>')
    for lbl, k, tag in [("Overview", "overview", "h2"), ("Role details", "roleDetails", "h3"),
                        ("Why consider this role", "whyConsiderIt", "h3"), ("Location", "locationInformation", "h3")]:
        if j.get(k):
            body.append(f"<{tag}>{lbl}</{tag}><p>{para(j.get(k))}</p>")
    if len(body) <= 1:
        body.append("<p>Further details are available in a confidential conversation. Send an enquiry and we'll be in touch.</p>")
    more = []
    if is_psych(j) and str(j.get("state") or "").upper() in {c for c, _, _, _ in STATES}:
        st = str(j["state"]).upper()
        more.append(f'<a class="text-link" href="{state_page(st)}">More psychiatry jobs in {st} →</a>')
    for key, fname, label, _ in SUBSPECIALTIES:
        if sub(j) == key:
            more.append(f'<a class="text-link" href="{fname}">More {label.lower()} →</a>')
    if more:
        body.append('<p class="job-more">' + "<br>".join(more) + "</p>")
    body.append('<p class="job-back"><a class="text-link" href="opportunities.html">← See all current jobs</a></p>')

    main = (f'<section class="page-hero"><div class="shell"><div class="reveal"><div class="kicker">{e(sub(j) or j.get("specialty") or "Medical")} job · {e(j.get("state") or "Australia")}</div>'
            f'<h1>{e(j.get("positionTitle"))}</h1><p>{e(j.get("shortSummary"))}</p><div class="pills">{pills}</div>'
            f'<div class="hero-actions"><a class="button coral" href="#enquire">Enquire about this role →</a></div></div></div></section>'
            f'<section class="section"><div class="shell content-grid"><article class="job-body reveal">{"".join(body)}</article><aside id="enquire" class="reveal delay-1">FORM</aside></div></section>')

    form = re.search(r'<form class="form-card demo-form" data-form-type="job_enquiry">.*?</form>', template, re.S).group(0)
    form = form.replace('id="enquiryJobId">', f'value="{e(j.get("jobId"))}">').replace('id="enquiryJobTitle">', f'value="{e(j.get("positionTitle"))}">')
    main = main.replace("FORM", form)

    h = set_head(template, page_title, desc, url)
    h = re.sub(r"<main>.*?</main>", lambda m: "<main>" + main + "</main>", h, count=1, flags=re.S)
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "Jobs", "item": SITE + "/opportunities.html"},
        {"@type": "ListItem", "position": 3, "name": j.get("positionTitle", ""), "item": url}]}
    ld = ('<script type="application/ld+json">' + json.dumps(job_schema(j, url, posted), ensure_ascii=False) + "</script>"
          '<script type="application/ld+json">' + json.dumps(crumbs, ensure_ascii=False) + "</script>")
    return h.replace("</head>", ld + "</head>", 1)


def static_card(j, name):
    meta = " · ".join(x for x in [sub(j) or j.get("specialty"), j.get("location")] if x)
    extra = "".join(f'<div class="{c}">{e(v)}</div>' for c, v in [("job-dates", date_range(j)), ("job-rate", j.get("salaryRate"))] if v)
    pills = "".join(f'<span class="pill">{e(x)}</span>' for x in [j.get("employmentType"), j.get("sector")] if x)
    search = " ".join(str(x or "") for x in [j.get("positionTitle"), j.get("specialty"), sub(j), j.get("location"), j.get("state")]).lower()
    data = "".join(f' data-{k}="{e(str(v or "").strip())}"' for k, v in [
        ("search", search), ("specialty", j.get("specialty")), ("subspecialty", sub(j)),
        ("state", j.get("state")), ("type", j.get("employmentType")), ("sector", j.get("sector"))])
    return (f'<article class="job-card"{data}><div class="pills">{pills}</div><h3>{e(j.get("positionTitle"))}</h3>'
            f'<p>{e(j.get("shortSummary"))}</p><div class="job-meta">{e(meta)}{extra}</div>'
            f'<a class="text-link" href="{name}">View job</a></article>')


# ---------------------------------------------------------------------------
# Hub pages: one page per state, per psychiatry sub-specialty, plus a pay-rates
# page, all rebuilt from the live jobs on every run.
# ---------------------------------------------------------------------------

STATES = [
    ("NSW", "New South Wales", "nsw",
     "Locum psychiatry work in New South Wales ranges from busy Sydney metro services to regional hubs like the Hunter, Illawarra, Central West and Northern Rivers, plus rural and remote sites in the far west. Regional roles often include travel and accommodation."),
    ("VIC", "Victoria", "vic",
     "Victorian locum psychiatry roles span Melbourne's metro mental health services and regional centres such as Geelong, Ballarat, Bendigo, Gippsland and the north-east. Many regional placements include travel and accommodation."),
    ("QLD", "Queensland", "qld",
     "Queensland has a steady flow of locum psychiatry work, from Brisbane and the Gold and Sunshine Coasts to regional centres like Townsville, Cairns, Mackay and Rockhampton, and remote outreach across the north and west."),
    ("WA", "Western Australia", "wa",
     "Western Australia offers locum psychiatry roles in Perth's metro services and right across the regions, from the South West and Great Southern to the Pilbara and Kimberley. Regional packages commonly cover flights, accommodation and a car."),
    ("SA", "South Australia", "sa",
     "South Australian locum psychiatry roles are based mainly in Adelaide's metro services, with regional work in centres such as Mount Gambier, Whyalla, Port Augusta and the Riverland."),
    ("TAS", "Tasmania", "tas",
     "Tasmania's locum psychiatry roles are spread across Hobart, Launceston and the north-west coast, and suit doctors looking for a change of pace with genuine variety in their caseload."),
    ("NT", "Northern Territory", "nt",
     "Northern Territory locum psychiatry work is centred on Darwin and Alice Springs, with outreach to remote communities. It's rewarding work with a strong focus on culturally safe care, and roles usually include travel and accommodation."),
    ("ACT", "the ACT", "act",
     "Locum psychiatry roles in the ACT are based in Canberra's public and private mental health services, and suit doctors who want metro-style work in a smaller city."),
]

SUBSPECIALTIES = [
    ("General Adult Psychiatry", "general-adult-psychiatry-jobs.html", "General adult psychiatry jobs",
     "General adult psychiatry roles cover acute inpatient units, community teams and outpatient clinics. They're the backbone of most mental health services, and there's steady demand for both locum and permanent consultants."),
    ("Community Psychiatry", "community-psychiatry-jobs.html", "Community psychiatry jobs",
     "Community psychiatry roles work with adult community mental health teams, continuing care and crisis or acute care teams outside hospital, often with a mix of clinic, home visits and team leadership."),
    ("Child & Adolescent Psychiatry", "child-adolescent-psychiatry-jobs.html", "Child and adolescent psychiatry jobs",
     "Child and adolescent psychiatry (CAMHS / CYMHS) roles cover infant, child and youth mental health in community clinics, inpatient units and consultation services. Experienced child psychiatrists are in short supply, especially outside the capitals."),
    ("Older Persons Psychiatry", "older-persons-psychiatry-jobs.html", "Older persons psychiatry jobs",
     "Older persons (old age) psychiatry roles cover inpatient, community and residential aged care work, often alongside geriatric medicine. Demand is growing as the population ages."),
    ("Consultation-Liaison Psychiatry", "consultation-liaison-psychiatry-jobs.html", "Consultation-liaison psychiatry jobs",
     "Consultation-liaison psychiatry roles support general hospital wards and emergency departments, assessing patients with mental health needs alongside medical and surgical teams."),
    ("Forensic Psychiatry", "forensic-psychiatry-jobs.html", "Forensic psychiatry jobs",
     "Forensic psychiatry roles span secure units, prison and custodial health, court liaison and community forensic teams."),
    ("Addiction / Drug & Alcohol Psychiatry", "addiction-psychiatry-jobs.html", "Addiction psychiatry jobs",
     "Addiction psychiatry roles cover drug and alcohol services, withdrawal units, opioid treatment programs and consultation to other teams."),
    ("Rehabilitation & Neuropsychiatry", "rehabilitation-neuropsychiatry-jobs.html", "Rehabilitation and neuropsychiatry jobs",
     "Rehabilitation and neuropsychiatry roles support people with complex, longer-term needs, including brain injury and neurodevelopmental conditions, often in specialist inpatient or community programs."),
]

PAY_PAGE = "locum-psychiatrist-pay-rates.html"


def state_page(code):
    return f"locum-psychiatrist-jobs-{code.lower()}.html"


def is_psych(j):
    return "psychiatr" in str(j.get("specialty") or "").lower()


def is_consultant(j):
    t = str(j.get("positionTitle") or "").lower()
    return not any(k in t for k in ("registrar", "trainee", "medical officer", "cmo", "resident", "junior"))


def day_rate(j):
    """'$2750 per day' / 'Up to $2800 per day' / '$2700 - $2900 per day' -> midpoint dollars; else None."""
    s = str(j.get("salaryRate") or "").lower().replace(",", "")
    if "day" not in s:
        return None
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s) if 500 <= float(x) <= 10000]
    if not nums:
        return None
    return (nums[0] + nums[1]) / 2 if len(nums) >= 2 else nums[0]


def money(n):
    return "${:,.0f}".format(n)


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def hub_shell(template, fname, title, desc, kicker, h1, intro, body, crumb_name):
    url = f"{SITE}/{fname}"
    h = set_head(template, title, desc, url, og_type="website")
    h = re.sub(r'<meta name="robots"[^>]*>', "", h)
    main = (f'<section class="page-hero"><div class="shell"><div class="kicker">{e(kicker)}</div><h1>{e(h1)}</h1>'
            f'<p>{intro}</p><div class="hero-actions"><a class="button coral" href="join.html">Join the Network →</a>'
            f'<a class="button outline" href="opportunities.html">All jobs</a></div></div></section>{body}')
    h = re.sub(r"<main>.*?</main>", lambda m: "<main>" + main + "</main>", h, count=1, flags=re.S)
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "Jobs", "item": SITE + "/opportunities.html"},
        {"@type": "ListItem", "position": 3, "name": crumb_name, "item": url}]}
    return h.replace("</head>", '<script type="application/ld+json">' + json.dumps(crumbs, ensure_ascii=False) + "</script></head>", 1)


def job_grid(items, empty_msg):
    if not items:
        return (f'<p class="hub-empty">{empty_msg} New roles are added most days. '
                f'<a class="text-link" href="join.html">Join the Network</a> and we\'ll let you know when something suitable comes up.</p>')
    return '<div class="jobs-grid">' + "".join(static_card(j, n) for j, n in items) + "</div>"


def browse_links(current=None):
    st = "".join(f'<a class="pill hub-link" href="{state_page(c)}">{c}</a>' for c, _, _, _ in STATES if state_page(c) != current)
    sp = "".join(f'<a class="pill hub-link" href="{f}">{e(label.replace(" jobs", ""))}</a>' for _, f, label, _ in SUBSPECIALTIES if f != current)
    pay = "" if current == PAY_PAGE else f'<p><a class="text-link" href="{PAY_PAGE}">Locum psychiatrist pay rates →</a></p>'
    return (f'<section class="section white"><div class="shell"><div class="section-heading"><div class="kicker">Browse</div>'
            f'<h2>More psychiatry jobs.</h2></div><h3>By state</h3><div class="spec-pills">{st}</div>'
            f'<h3 style="margin-top:28px">By sub-specialty</h3><div class="spec-pills">{sp}</div>{pay}</div></section>')


def build_hubs(template, items):
    """items: list of (job, page_name) for live psychiatry jobs. Returns list of (filename, lastmod)."""
    out = []
    today_nice = dt.date.fromisoformat(TODAY).strftime("%-d %B %Y")

    for code, name, _, intro in STATES:
        fname = state_page(code)
        mine = [(j, n) for j, n in items if str(j.get("state") or "").upper() == code]
        n = len(mine)
        subs = sorted({sub(j) for j, _ in mine if sub(j)})
        count_line = (f"<p><strong>{n} psychiatry role{'s' if n != 1 else ''} live in {code}</strong> right now"
                      + (f", including {', '.join(s.lower() for s in subs[:4])}" if subs else "") + ".</p>") if n else ""
        body = (f'<section class="section"><div class="shell">{count_line}'
                f'{job_grid(mine, f"There are no psychiatry roles live in {name} right now.")}</div></section>'
                + browse_links(fname))
        title = f"Locum Psychiatrist Jobs {code} | Psychiatry Jobs in {name.replace('the ', '')} | The Doctor Network"
        desc = (f"{n} current locum and permanent psychiatry jobs in {name}. " if n else f"Locum and permanent psychiatry jobs in {name}. ") + \
            "Consultant psychiatrist roles in metro and regional services, updated daily."
        write(fname, hub_shell(template, fname, title, desc[:158], f"Psychiatry jobs · {code}",
                               f"Locum psychiatrist jobs in {name}", e(intro), body, f"Psychiatry jobs {code}"))
        out.append(fname)

    for key, fname, label, intro in SUBSPECIALTIES:
        mine = [(j, n) for j, n in items if sub(j) == key]
        n = len(mine)
        states = sorted({str(j.get("state") or "").upper() for j, _ in mine if j.get("state")})
        count_line = (f"<p><strong>{n} {label.lower().replace(' jobs', '')} role{'s' if n != 1 else ''} live</strong>"
                      + (f" across {', '.join(states)}" if states else "") + ".</p>") if n else ""
        body = (f'<section class="section"><div class="shell">{count_line}'
                f'{job_grid(mine, f"There are no {label.lower()} live right now.")}</div></section>' + browse_links(fname))
        title = f"{label.title().replace('And', 'and')} Australia | Locum and Permanent | The Doctor Network"
        desc = (f"{n} current {label.lower()} across Australia. " if n else f"Current {label.lower()} across Australia. ") + \
            "Locum and permanent consultant roles, updated daily."
        write(fname, hub_shell(template, fname, title, desc[:158], "Psychiatry jobs", f"{label} in Australia",
                               e(intro), body, label))
        out.append(fname)

    # pay rates page, from consultant day rates on the board right now
    rated = [(j, day_rate(j)) for j, _ in items if is_consultant(j)]
    rated = [(j, r) for j, r in rated if r]
    rows, all_rates = [], [r for _, r in rated]
    for code, name, _, _ in STATES:
        rs = [r for j, r in rated if str(j.get("state") or "").upper() == code]
        if len(rs) >= 2:
            rows.append(f'<tr><td><a class="text-link" href="{state_page(code)}">{code}</a></td><td>{len(rs)}</td>'
                        f'<td>{money(median(rs))}</td><td>{money(min(rs))} – {money(max(rs))}</td></tr>')
        elif len(rs) == 1:
            rows.append(f'<tr><td><a class="text-link" href="{state_page(code)}">{code}</a></td><td>1</td>'
                        f'<td>{money(rs[0])}</td><td>–</td></tr>')
    if all_rates:
        summary = (f"<p>Across the <strong>{len(all_rates)} consultant locum roles</strong> with a quoted day rate on our board "
                   f"as at {today_nice}, the median rate is <strong>{money(median(all_rates))} per day</strong>, ranging from "
                   f"{money(min(all_rates))} to {money(max(all_rates))}.</p>")
        table = ('<div class="rate-table-wrap"><table class="rate-table"><thead><tr><th>State</th><th>Roles</th>'
                 '<th>Median day rate</th><th>Range</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")
    else:
        summary, table = "<p>We don't have enough quoted day rates on the board right now to show a meaningful figure.</p>", ""
    faq = [
        ("How much does a locum psychiatrist earn per day in Australia?",
         (f"Based on the consultant locum roles currently on our board, the median quoted rate is {money(median(all_rates))} per day. "
          if all_rates else "")
         + "Rates vary with location, setting, on-call, urgency and whether travel and accommodation are included."),
        ("Why do locum psychiatry rates vary so much?",
         "Remote and regional roles, short-notice cover, heavy on-call and hard-to-fill sub-specialties usually pay more. "
         "Metro roles and longer bookings tend to sit lower, but are often easier to fit around life."),
        ("Are travel and accommodation included?",
         "For most regional and remote locums, yes: flights, accommodation and often a car are covered on top of the day rate. "
         "Check each role, as packages differ."),
        ("Do registrars and CMOs earn the same?",
         "Not quite. These figures are for consultant roles. Registrar, trainee and career medical officer locums are paid at different rates, so get in touch and we'll give you a guide."),
    ]
    faq_html = "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
    body = (f'<section class="section white"><div class="shell policy">{summary}{table}'
            '<p class="hub-note">These figures come from the live roles on our jobs board and update automatically. '
            'They\'re a guide only: hourly-rate roles, permanent salaries and roles without a quoted rate aren\'t included, '
            'and the right rate for a particular booking depends on the details.</p></div></section>'
            f'<section class="section"><div class="shell"><div class="section-heading"><div class="kicker">Common questions</div>'
            f'<h2>Locum psychiatry pay, explained.</h2></div><div class="faq">{faq_html}</div></div></section>' + browse_links(PAY_PAGE))
    title = "Locum Psychiatrist Pay Rates Australia | Day Rates by State | The Doctor Network"
    desc = (f"What do locum psychiatrists earn per day in Australia? Live median day rates by state from "
            f"{len(all_rates)} current consultant roles, updated daily.")[:158]
    h = hub_shell(template, PAY_PAGE, title, desc, "Pay rates", "Locum psychiatrist pay rates in Australia",
                  "What consultant psychiatrists are being offered for locum work right now, by state, from the live roles on our jobs board.",
                  body, "Locum psychiatrist pay rates")
    h = h.replace("</head>", '<script type="application/ld+json">' + json.dumps(faq_ld, ensure_ascii=False) + "</script></head>", 1)
    write(PAY_PAGE, h)
    out.append(PAY_PAGE)
    return out


def hub_links_html():
    st = "".join(f'<a class="pill hub-link" href="{state_page(c)}">{c}</a>' for c, _, _, _ in STATES)
    sp = "".join(f'<a class="pill hub-link" href="{f}">{e(label.replace(" jobs", ""))}</a>' for _, f, label, _ in SUBSPECIALTIES)
    return (f'<div class="hub-browse"><p><strong>Psychiatry jobs by state:</strong></p><div class="spec-pills">{st}</div>'
            f'<p style="margin-top:18px"><strong>By sub-specialty:</strong></p><div class="spec-pills">{sp}</div>'
            f'<p style="margin-top:18px"><a class="text-link" href="{PAY_PAGE}">Locum psychiatrist pay rates →</a></p></div>')


def replace_between(text, start, end, inner):
    if start not in text:
        return text
    a = text.index(start) + len(start)
    b = text.index(end, a)
    return text[:a] + inner + text[b:]


# ---------------------------------------------------------------------------
# GP jobs: read the same 13 public Google Sheets the GP Jobs Board uses and give
# every "Hiring" role its own page (gpjob-*.html), plus a page per state
# (gp-jobs-<state>.html). Practice names are never shown on these pages.
# ---------------------------------------------------------------------------
import csv
import hashlib
import io

GP_MANIFEST = "gp-job-pages.json"
GP_STATES = [("NSW", "New South Wales"), ("VIC", "Victoria"), ("QLD", "Queensland"), ("WA", "Western Australia"),
             ("SA", "South Australia"), ("TAS", "Tasmania"), ("ACT", "the ACT"), ("NT", "the Northern Territory")]
GP_STATE_INTRO = {
    "NSW": "GP roles across New South Wales, from Sydney and the Central Coast to the Hunter, Illawarra and regional towns, including DPA locations.",
    "VIC": "GP roles across Victoria, from Melbourne's suburbs to Geelong, Ballarat, Bendigo, Gippsland and regional towns, including DPA locations.",
    "QLD": "GP roles across Queensland, from Brisbane and the Gold and Sunshine Coasts to regional centres and rural towns, including DPA locations.",
    "WA": "GP roles across Western Australia, from Perth's suburbs to the South West and regional WA, including DPA locations.",
    "SA": "GP roles across South Australia, from Adelaide's suburbs to regional towns, including DPA locations.",
    "TAS": "GP roles across Tasmania, in Hobart, Launceston, the north-west coast and smaller towns, including DPA locations.",
    "ACT": "GP roles in Canberra and the surrounding region.",
    "NT": "GP roles in Darwin, Alice Springs and the wider Northern Territory.",
}


def gp_state_page(code):
    return f"gp-jobs-{code.lower()}.html"


def gp_sheet_ids():
    m = re.search(r"const SHEET_IDS\s*=\s*\[(.*?)\];", read("GPJobsBoard/index.html"), re.S)
    return re.findall(r"'([A-Za-z0-9_-]{20,})'", m.group(1)) if m else []


def fetch_gp_rows():
    """All rows from every GP sheet, or None if any sheet couldn't be read (so nothing gets removed by mistake)."""
    test = os.environ.get("GP_TEST_CSV")
    texts = []
    if test:
        texts = [open(test, encoding="utf-8").read()]
    else:
        ids = gp_sheet_ids()
        if not ids:
            print("GP: no sheet IDs found in GPJobsBoard/index.html, skipping GP pages")
            return None
        for sid in ids:
            url = f"https://docs.google.com/spreadsheets/d/{sid}/gviz/tq?tqx=out:csv&gid=0"
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "TDN-job-page-builder"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    t = r.read().decode("utf-8")
            except Exception as ex:  # noqa: BLE001
                print(f"GP: could not read sheet {sid[:8]}… ({ex}), skipping GP pages this run")
                return None
            if re.match(r"^\s*<(!DOCTYPE|html)", t, re.I):
                print(f"GP: sheet {sid[:8]}… is not shared publicly, skipping GP pages this run")
                return None
            texts.append(t)
    rows = []
    for t in texts:
        for i, cols in enumerate(csv.reader(io.StringIO(t))):
            if i == 0 and cols and cols[0].strip().lower() == "states":
                continue
            if any(c.strip() for c in cols):
                rows.append(cols + [""] * (13 - len(cols)))
    return rows


def _low(v):
    return str(v or "").strip().lower()


def gp_record(cols):
    state_raw, practice, suburb_raw, gptype, dpa, start, perm, billing, billing_pct, pay, offer, vac, updated = [str(c or "").strip() for c in cols[:13]]
    if not practice and not suburb_raw:
        return None
    state = state_raw.upper() if state_raw.upper() in {c for c, _ in GP_STATES} else ""
    m = re.search(r"(\d{4})(?!.*\d{4})", suburb_raw)
    postcode = m.group(1) if m else ""
    suburb = suburb_raw.replace(postcode, "") if postcode else suburb_raw
    suburb = re.sub(r"\b(NSW|VIC|QLD|WA|SA|TAS|ACT|NT)\b\.?", "", suburb, flags=re.I)
    suburb = re.sub(r"\s+[A-Za-z]$", "", re.sub(r"^[,\s]+|[,\s]+$", "", suburb)).strip()
    v = _low(vac)
    if "no vacancy" in v or "closed" in v or "filled" in v:
        status = "No Vacancy"
    elif "hiring" in v or "open" in v:
        status = "Hiring"
    else:
        status = "Will Update Soon"
    lowg = _low(gptype)
    gp_label = "VR or non-VR GP" if ("non-vr" in lowg or "non vr" in lowg) and "vr" in lowg.replace("non-vr", "").replace("non vr", "") \
        else ("VR GP" if "vr" in lowg else "GP")
    lowd = _low(dpa)
    dpa_label = ("DPA exempt" if "exempt" in lowd else "DPA (MM1)" if "mm1" in lowd else
                 "DPA (MM2-7)" if re.search(r"mm[2-7]", lowd) else "Non-DPA" if "nondpa" in lowd.replace(" ", "").replace("-", "") else "")
    km = re.search(r"locum\s+or\s+perm[a-z]*\s*[:?\-–]?\s*([^\n]{0,40})", offer, re.I)
    kv = _low(km.group(1)) if km else ""
    if "both" in kv or ("locum" in kv and "perm" in kv):
        kind = "Locum or permanent"
    elif kv.startswith("locum"):
        kind = "Locum"
    else:
        kind = "Permanent"
    billing = re.sub(r"\s*billing$", "", billing, flags=re.I)
    billing = billing[:1].upper() + billing[1:].lower() if billing else ""
    if suburb.isupper() or suburb.islower():
        suburb = suburb.title()
    sm = re.match(r"^(\d{4}-\d{2}-\d{2})", start)
    if sm:
        start = dt.date.fromisoformat(sm.group(1)).strftime("%-d %b %Y") if sm.group(1) >= TODAY else "ASAP"
    # never show the practice: remove its name (and contact details, just in case) from the free-text details
    details = friendly(offer)
    perm = friendly(perm)
    if practice:
        details = re.sub(re.escape(practice), "the practice", details, flags=re.I)
    details = re.sub(r"\S+@\S+|https?://\S+|www\.\S+|(\+61|\b0)[\d\s]{8,}", "", details)
    key = hashlib.sha1(f"{state}|{practice.lower()}|{suburb.lower()}".encode()).hexdigest()[:6]
    return {"ref": f"GP-{key.upper()}", "key": key, "state": state, "suburb": suburb or "Regional", "postcode": postcode,
            "gp": gp_label, "dpa": dpa_label, "start": start, "hours": perm, "billing": billing, "billingPct": billing_pct,
            "pay": (pay[:1].upper() + pay[1:]) if _low(pay) not in ("", "none", "n/a", "na", "not specified", "-") else "", "details": details.strip(),
            "status": status, "kind": kind}


def gp_page_name(g):
    return f"gpjob-{slugify(g['suburb'])}-{g['state'].lower() or 'au'}-{g['key']}.html"


def gp_where(g):
    return ", ".join(x for x in [g["suburb"], g["state"]] if x)


def gp_title(g):
    return f"{g['kind']} {g['gp']} job in {gp_where(g)}"


def gp_schema(g, url, posted):
    hours = _low(g["hours"])
    emp = [] if g["kind"] == "Locum" else ((["FULL_TIME"] if "full" in hours else []) + (["PART_TIME"] if "part" in hours else []) or ["FULL_TIME"])
    if "Locum" in g["kind"]:
        emp += ["TEMPORARY"]
    desc = "".join(f"<p>{para(x)}</p>" for x in [
        f"{g['kind']} {g['gp']} role in {gp_where(g)}, recruited by The Doctor Network.",
        " · ".join(x for x in [g["dpa"], g["billing"] and f"{g['billing']} billing", g["billingPct"] and f"{g['billingPct']} of billings",
                               g["pay"], g["hours"]] if x and x != "Not specified"),
        g["details"]] if x)
    s = {"@context": "https://schema.org", "@type": "JobPosting", "title": f"General Practitioner ({g['gp']})", "description": desc,
         "datePosted": posted, "validThrough": valid_through({}) + "T23:59:59+10:00",
         "identifier": {"@type": "PropertyValue", "name": "The Doctor Network", "value": g["ref"]},
         "hiringOrganization": {"@type": "Organization", "name": "The Doctor Network", "sameAs": SITE + "/", "logo": SITE + "/assets/logo-square.png"},
         "jobLocation": {"@type": "Place", "address": {"@type": "PostalAddress", "addressLocality": g["suburb"], "addressRegion": g["state"],
                                                      "postalCode": g["postcode"], "addressCountry": "AU"}},
         "employmentType": emp, "occupationalCategory": "General Practice", "directApply": True, "url": url}
    if not g["postcode"]:
        del s["jobLocation"]["address"]["postalCode"]
    sal = salary(g["pay"])
    if sal:
        s["baseSalary"] = sal
    return s


def build_gp_page(template, g, name, posted):
    url = f"{SITE}/{name}"
    title = gp_title(g)
    desc = re.sub(r"\s+", " ", f"{g['kind']} {g['gp']} job in {gp_where(g)}. "
                  + " ".join(x for x in [g["dpa"], g["billing"] and f"{g['billing']} billing.", g["pay"]] if x)
                  + " Enquire confidentially with The Doctor Network.").strip()[:158]
    pills = "".join(f'<span class="pill">{e(x)}</span>' for x in [g["kind"], g["gp"], g["dpa"], g["billing"] and f"{g['billing']} billing"] if x and x != "Not specified")
    facts = [("Location", gp_where(g) + (f" {g['postcode']}" if g["postcode"] else "")), ("GP type", g["gp"]), ("DPA status", g["dpa"]),
             ("Billing", " · ".join(x for x in [g["billing"], g["billingPct"] and f"{g['billingPct']} of billings"] if x and x != "Not specified")),
             ("Rate", g["pay"]), ("Hours", g["hours"]), ("Start", g["start"])]
    facts_html = "".join(f"<li><strong>{lbl}:</strong> {e(v)}</li>" for lbl, v in facts if v and v != "Not specified")
    body = [f'<ul class="job-facts">{facts_html}</ul>']
    if g["details"]:
        body.append(f"<h2>About the role</h2><p>{para(g['details'])}</p>")
    body.append("<p>We keep practice names confidential. Send an enquiry and we'll happily share the full details with you.</p>")
    if g["state"]:
        body.append(f'<p class="job-more"><a class="text-link" href="{gp_state_page(g["state"])}">More GP jobs in {g["state"]} →</a><br>'
                    f'<a class="text-link" href="GPJobsBoard/">Browse the full GP Jobs Board →</a></p>')
    body.append('<p class="job-back"><a class="text-link" href="opportunities.html">← See all current jobs</a></p>')
    main = (f'<section class="page-hero"><div class="shell"><div class="kicker">GP job · {e(g["state"] or "Australia")}</div>'
            f'<h1>{e(g["gp"])} – {e(gp_where(g))}</h1><p>{e(g["kind"])} general practice role'
            + (f", {e(g['billing'].lower())} billing" if g["billing"] and g["billing"] != "Not specified" else "")
            + (f", {e(g['pay'])}" if g["pay"] else "") + f'.</p><div class="pills">{pills}</div>'
            f'<div class="hero-actions"><a class="button coral" href="#enquire">Enquire about this role →</a></div></div></section>'
            f'<section class="section"><div class="shell content-grid"><article class="job-body">{"".join(body)}</article><aside id="enquire">FORM</aside></div></section>')
    form = re.search(r'<form class="form-card demo-form" data-form-type="job_enquiry">.*?</form>', template, re.S).group(0)
    form = form.replace('id="enquiryJobId">', f'value="{e(g["ref"])}">').replace('id="enquiryJobTitle">', f'value="{e(title)}">')
    main = main.replace("FORM", form)
    h = set_head(template, f"{title} | The Doctor Network", desc, url)
    h = re.sub(r"<main>.*?</main>", lambda m: "<main>" + main + "</main>", h, count=1, flags=re.S)
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "GP jobs", "item": SITE + "/GPJobsBoard/"},
        {"@type": "ListItem", "position": 3, "name": title, "item": url}]}
    ld = ('<script type="application/ld+json">' + json.dumps(gp_schema(g, url, posted), ensure_ascii=False) + "</script>"
          '<script type="application/ld+json">' + json.dumps(crumbs, ensure_ascii=False) + "</script>")
    return h.replace("</head>", ld + "</head>", 1)


def gp_card(g, name):
    meta = " · ".join(x for x in [g["dpa"], g["billing"] and g["billing"] != "Not specified" and f"{g['billing']} billing", g["hours"] if g["hours"] != "Not specified" else ""] if x)
    rate = f'<div class="job-rate">{e(g["pay"])}</div>' if g["pay"] else ""
    return (f'<article class="job-card" data-state="{e(g["state"])}" data-specialty="General Practice" data-type="{e(g["kind"])}">'
            f'<div class="pills"><span class="pill">{e(g["kind"])}</span><span class="pill">{e(g["gp"])}</span></div>'
            f'<h3>GP – {e(gp_where(g))}</h3><div class="job-meta">{e(meta)}{rate}</div>'
            f'<a class="text-link" href="{name}">View job</a></article>')


def gp_links_html():
    st = "".join(f'<a class="pill hub-link" href="{gp_state_page(c)}">{c}</a>' for c, _ in GP_STATES)
    return (f'<div class="hub-browse"><p><strong>GP jobs by state:</strong></p><div class="spec-pills">{st}</div>'
            f'<p style="margin-top:18px"><a class="text-link" href="GPJobsBoard/">Browse the full GP Jobs Board →</a></p></div>')


def build_gp(hub_template, job_template):
    rows = fetch_gp_rows()
    if rows is None:
        return None
    try:
        manifest = json.loads(read(GP_MANIFEST))
    except (FileNotFoundError, ValueError):
        manifest = {}
    recs = [r for r in (gp_record(c) for c in rows) if r and r["status"] == "Hiring" and r["state"]]
    new_manifest, written, by_state = {}, set(), {}
    for g in recs:
        name = gp_page_name(g)
        if name in written:  # same practice and suburb listed twice: keep the first
            continue
        first = (manifest.get(g["ref"]) or {}).get("firstPublished") or TODAY
        write(name, build_gp_page(job_template, g, name, first))
        written.add(name)
        new_manifest[g["ref"]] = {"page": name, "title": gp_title(g), "firstPublished": first,
                                  # fields the Jobs page and homepage finder use to list GP roles as filterable tiles
                                  "state": g["state"], "suburb": g["suburb"], "kind": g["kind"], "gp": g["gp"],
                                  "summary": " · ".join(x for x in [g["dpa"], g["billing"] and f"{g['billing']} billing", g["hours"]] if x and x != "Not specified")}
        by_state.setdefault(g["state"], []).append((g, name))
    for f in sorted(os.listdir(ROOT)):
        if re.match(r"^gpjob-[a-z0-9-]+\.html$", f) and f not in written:
            os.remove(path(f))
            print("removed", f)
    write(GP_MANIFEST, json.dumps(new_manifest, indent=1, sort_keys=True) + "\n")

    hubs = []
    for code, name in GP_STATES:
        fname = gp_state_page(code)
        mine = by_state.get(code, [])
        n = len(mine)
        grid = ('<div class="jobs-grid">' + "".join(gp_card(g, p) for g, p in mine) + "</div>") if mine else (
            f'<p class="hub-empty">There are no GP roles live in {name} right now. '
            '<a class="text-link" href="join.html">Join the Network</a> and we\'ll let you know when something suitable comes up.</p>')
        dpa_n = sum(1 for g, _ in mine if g["dpa"].startswith("DPA"))
        count = (f"<p><strong>{n} GP role{'s' if n != 1 else ''} hiring in {code}</strong>"
                 + (f", {dpa_n} in DPA locations" if dpa_n else "") + ".</p>") if n else ""
        others = "".join(f'<a class="pill hub-link" href="{gp_state_page(c)}">{c}</a>' for c, _ in GP_STATES if c != code)
        body = (f'<section class="section"><div class="shell">{count}{grid}</div></section>'
                f'<section class="section white"><div class="shell"><div class="section-heading"><div class="kicker">Browse</div>'
                f'<h2>GP jobs in other states.</h2></div><div class="spec-pills">{others}</div>'
                f'<p style="margin-top:18px"><a class="text-link" href="GPJobsBoard/">Browse the full GP Jobs Board →</a> · '
                f'<a class="text-link" href="gp-recruitment.html">GP recruitment</a></p></div></section>')
        title = f"GP Jobs {code} | Locum and Permanent GP Jobs in {name.replace('the ', '')} | The Doctor Network"
        desc = ((f"{n} GP jobs hiring now in {name}. " if n else f"GP jobs in {name}. ")
                + "VR and DPA roles, billing splits and rates listed. Enquire confidentially.")[:158]
        write(fname, hub_shell(hub_template, fname, title, desc, f"GP jobs · {code}", f"GP jobs in {name}",
                               e(GP_STATE_INTRO[code]), body, f"GP jobs {code}"))
        hubs.append(fname)

    write("gp-recruitment.html", replace_between(read("gp-recruitment.html"), "<!--GPHUBS:START-->", "<!--GPHUBS:END-->", gp_links_html()))
    sm = read("sitemap.xml")
    if "<!--GPJOBS:START-->" not in sm:
        sm = sm.replace("</urlset>", "<!--GPJOBS:START--><!--GPJOBS:END-->\n</urlset>")
    entries = "".join(f"<url><loc>{SITE}/{f}</loc><lastmod>{TODAY}</lastmod><priority>0.7</priority></url>\n" for f in hubs)
    entries += "".join(f"<url><loc>{SITE}/{v['page']}</loc><lastmod>{v['firstPublished']}</lastmod><priority>0.6</priority></url>\n"
                       for v in new_manifest.values())
    write("sitemap.xml", replace_between(sm, "<!--GPJOBS:START-->", "<!--GPJOBS:END-->", "\n" + entries))
    return len(new_manifest), len(hubs)


def main():
    jobs = fetch_jobs()
    try:
        manifest = json.loads(read(MANIFEST))
    except (FileNotFoundError, ValueError):
        manifest = {}
    template = read("opportunity.html")

    new_manifest, cards, written, seen, psych_items = {}, [], set(), {}, []
    for j in jobs:
        jid = str(j["jobId"]).strip()
        if jid in seen:
            print(f"WARNING: Job ID {jid} is used twice ({seen[jid]} and {j.get('positionTitle')} – {j.get('location')}). "
                  "Give each row its own Job ID in the sheet.")
        seen[jid] = f"{j.get('positionTitle')} – {j.get('location')}"
        name = page_name(j)
        first_seen = (manifest.get(jid) or {}).get("firstPublished") or TODAY
        posted = iso(j.get("dateAdded")) or first_seen
        write(name, build_page(template, j, name, posted))
        written.add(name)
        new_manifest[jid] = {"page": name, "title": j.get("positionTitle", ""), "firstPublished": first_seen,
                             "lastmod": iso(j.get("lastUpdated")) or posted}
        cards.append(static_card(j, name))
        if is_psych(j):
            psych_items.append((j, name))

    # remove pages for jobs that are no longer live (or were renamed); every job-*.html page is builder-owned
    for f in sorted(os.listdir(ROOT)):
        if re.match(r"^job-[a-z0-9-]+\.html$", f) and f not in written:
            os.remove(path(f))
            print("removed", f)

    write(MANIFEST, json.dumps(new_manifest, indent=1, sort_keys=True) + "\n")

    # plain links on the Jobs page and homepage, replaced by the live tiles once the page loads
    write("opportunities.html", replace_between(read("opportunities.html"), "<!--JOBS:START-->", "<!--JOBS:END-->", "".join(cards)))
    write("index.html", replace_between(read("index.html"), "<!--JOBS:START-->", "<!--JOBS:END-->", "".join(cards[:3])))

    # sitemap job entries
    sm = read("sitemap.xml")
    entries = "".join(f"<url><loc>{SITE}/{v['page']}</loc><lastmod>{v['lastmod']}</lastmod><priority>0.7</priority></url>\n"
                      for v in new_manifest.values())
    if "<!--JOBS:START-->" not in sm:
        sm = sm.replace("</urlset>", "<!--JOBS:START--><!--JOBS:END-->\n</urlset>")
    write("sitemap.xml", replace_between(sm, "<!--JOBS:START-->", "<!--JOBS:END-->", "\n" + entries))
    # state, sub-specialty and pay-rate pages, plus links to them
    hub_template = read("about.html")
    hubs = build_hubs(hub_template, psych_items)
    for page in ("opportunities.html", "psychiatry-recruitment.html"):
        write(page, replace_between(read(page), "<!--HUBS:START-->", "<!--HUBS:END-->", hub_links_html()))
    sm = read("sitemap.xml")
    if "<!--HUBS:START-->" not in sm:
        sm = sm.replace("<!--JOBS:START-->", "<!--HUBS:START--><!--HUBS:END-->\n<!--JOBS:START-->")
    hub_entries = "".join(f"<url><loc>{SITE}/{f}</loc><lastmod>{TODAY}</lastmod><priority>0.8</priority></url>\n" for f in hubs)
    write("sitemap.xml", replace_between(sm, "<!--HUBS:START-->", "<!--HUBS:END-->", "\n" + hub_entries))
    print(f"built {len(new_manifest)} job page(s) and {len(hubs)} hub page(s)")

    gp = build_gp(hub_template, template)
    if gp:
        print(f"built {gp[0]} GP job page(s) and {gp[1]} GP state page(s)")


if __name__ == "__main__":
    main()
