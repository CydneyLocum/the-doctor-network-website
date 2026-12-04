#!/usr/bin/env python3
"""Publish an Insights article.

    python3 scripts/publish_article.py articles/<slug>.json

The JSON file holds:
  slug         page name without .html (e.g. "gp-pay-guide-australia")
  seo_title    <title> text, without " | The Doctor Network"
  description  meta description, 150-158 characters
  kicker       section label, e.g. "Market Insight", "GP Careers", "Career Advice", "Pay & Rates"
  headline     the H1
  lede         one-sentence intro under the H1
  minutes      read time
  date         YYYY-MM-DD (defaults to today, Sydney time)
  body_html    the article body: <p>, <h2>, <h3>, <ul>, <table class="rate-table"> etc.
  home         optional, false to leave the article off the homepage (it still goes on Insights)

The page shell (header, footer, analytics, styles) is copied from an existing article, so it stays in step
with the site. The script also adds the article to the top of Insights and the homepage, and to the sitemap.
Running it again for the same slug updates the article in place.
"""
import datetime as dt
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cleanurls import clean as clean_urls  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://thedoctornetwork.com.au"
SHELL_FROM = "taking-a-regional-medical-role.html"
HOME_CARDS = 6


def p(f):
    return os.path.join(ROOT, f)


def read(f):
    return open(p(f), encoding="utf-8").read()


def write(f, s):
    if f.endswith((".html", ".xml")):
        s = clean_urls(s, os.path.dirname(f))
    open(p(f), "w", encoding="utf-8").write(s)


def e(s):
    return html.escape(str(s or ""), quote=True)


def card(a, tag="article", arrow=" →", cls="insight"):
    inner = (f'<div class="card-kicker">{e(a["kicker"])}</div><h3>{e(a["headline"])}</h3>'
             f'<a class="text-link" href="{a["slug"]}.html">Read article{arrow}</a>')
    if cls == "insight":
        return f'<article class="insight"><div class="insight-art"></div><div class="insight-body">{inner}</div></article>'
    return f'<article class="feature-card">{inner}</article>'


def existing_cards(text):
    """(kicker, headline, slug) for each article card in Insights, newest first."""
    return re.findall(r'<div class="card-kicker">([^<]*)</div><h3>([^<]*)</h3><a class="text-link" href="([a-z0-9-]+)(?:\.html)?">', text)


def main():
    a = json.load(open(sys.argv[1], encoding="utf-8"))
    for k in ("slug", "seo_title", "description", "kicker", "headline", "lede", "body_html"):
        if not a.get(k):
            raise SystemExit(f"missing {k}")
    a["date"] = a.get("date") or dt.datetime.now(dt.timezone(dt.timedelta(hours=11))).date().isoformat()
    slug, url = a["slug"], f"{SITE}/{a['slug']}"
    title = f"{a['seo_title']} | The Doctor Network"
    month = dt.date.fromisoformat(a["date"]).strftime("%B %Y")

    # keep the original publish date if the article already exists
    published = a["date"]
    if os.path.exists(p(slug + ".html")):
        m = re.search(r'"datePublished": "([\d-]+)"', read(slug + ".html"))
        published = m.group(1) if m else published

    insights = read("insights.html")
    others = [(k, h, s) for k, h, s in existing_cards(insights) if s != slug][:2]
    more = "".join(card({"kicker": html.unescape(k), "headline": html.unescape(h), "slug": s}, cls="feature") for k, h, s in others)

    shell = read(SHELL_FROM)
    head, rest = shell.split("</head>", 1)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', "", head, flags=re.S)
    head = re.sub(r"<title>.*?</title>", f"<title>{e(title)}</title>", head, flags=re.S)
    for prop in ("og:title", "twitter:title"):
        head = re.sub(rf'(<meta (?:property|name)="{prop}" content=")[^"]*"', lambda m: m.group(1) + e(title) + '"', head)
    for prop in ('name="description"', 'property="og:description"', 'name="twitter:description"'):
        head = re.sub(rf'(<meta {prop} content=")[^"]*"', lambda m: m.group(1) + e(a["description"]) + '"', head)
    head = re.sub(r'(<link rel="canonical" href=")[^"]*"', rf'\g<1>{url}"', head)
    head = re.sub(r'(<meta property="og:url" content=")[^"]*"', rf'\g<1>{url}"', head)
    post = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": a["headline"], "description": a["description"],
            "datePublished": published, "dateModified": a["date"], "mainEntityOfPage": url, "image": f"{SITE}/assets/og-image.jpg",
            "author": {"@type": "Organization", "name": "The Doctor Network", "url": SITE + "/"},
            "publisher": {"@type": "Organization", "name": "The Doctor Network", "logo": {"@type": "ImageObject", "url": f"{SITE}/assets/logo-square.png"}},
            "articleSection": a["kicker"]}
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "Insights", "item": f"{SITE}/insights.html"},
        {"@type": "ListItem", "position": 3, "name": a["headline"], "item": url}]}
    head += "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in (post, crumbs))

    main_html = (f'<main><section class="page-hero"><div class="shell"><div class="kicker">{e(a["kicker"])}</div><h1>{e(a["headline"])}</h1>'
                 f'<p>{e(a["lede"])}</p><p class="article-meta"><a class="text-link" href="insights.html">Insights</a> · The Doctor Network · '
                 f'{month} · {int(a.get("minutes") or 5)} min read</p></div></section><section class="section white"><div class="shell policy article-body">\n'
                 f'{a["body_html"].strip()}\n</div></section>'
                 + (f'<section class="section"><div class="shell"><div class="section-heading"><div class="kicker">Keep reading</div>'
                    f'<h2>More from Insights.</h2></div><div class="spec-links">{more}</div></div></section>' if more else "")
                 + "</main>")
    rest = re.sub(r"<main>.*?</main>", lambda m: main_html, rest, count=1, flags=re.S)
    write(slug + ".html", head + "</head>" + rest)

    # Insights page: newest first
    new_card = card(a)
    insights = re.sub(rf'<article class="insight">(?:(?!</article>).)*?href="{slug}(?:\.html)?".*?</article>', "", insights, flags=re.S)
    insights = insights.replace('<div class="shell insight-grid">', '<div class="shell insight-grid">' + new_card, 1)
    write("insights.html", insights)

    # homepage: newest first, keep the same number of cards
    home = read("index.html")
    lines = home.split("\n")
    idx = [i for i, l in enumerate(lines) if l.strip().startswith('<article class="insight">')]
    if idx and a.get("home", True):
        cards = [lines[i] for i in idx if f'href="{slug}"' not in lines[i] and f'href="{slug}.html"' not in lines[i]]
        indent = re.match(r"\s*", lines[idx[0]]).group(0)
        cards = [indent + card(a, arrow="")] + cards
        cards = cards[:HOME_CARDS]
        lines = lines[:idx[0]] + cards + lines[idx[-1] + 1:]
        write("index.html", "\n".join(lines))

    # sitemap
    sm = read("sitemap.xml")
    entry = f"<url><loc>{url}</loc><lastmod>{a['date']}</lastmod><priority>0.6</priority></url>"
    if f"<loc>{url}</loc>" in sm:
        sm = re.sub(rf"<url><loc>{re.escape(url)}</loc>.*?</url>", entry, sm)
    else:
        sm = re.sub(r"(<url><loc>https://thedoctornetwork\.com\.au/insights</loc>)<lastmod>[^<]*</lastmod>",
                    rf"\g<1><lastmod>{a['date']}</lastmod>", sm)
        sm = sm.replace(f"<url><loc>{SITE}/insights</loc>", entry + f"\n<url><loc>{SITE}/insights</loc>", 1)
    write("sitemap.xml", sm)
    print(f"published {slug}.html")


if __name__ == "__main__":
    main()
