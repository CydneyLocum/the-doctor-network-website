#!/usr/bin/env python3
"""Market numbers for articles, read from the job pages the builder has published.

    python3 scripts/market_stats.py          # prints a JSON summary

Psychiatry: job-*.html (JobPosting data plus the visible facts list).
GP: gpjob-*.html (same, plus billing %, DPA status and hours).
Only uses what is on the public pages, so practice names never appear.
"""
import glob
import json
import os
import re
import statistics as st
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def page(f):
    h = open(f, encoding="utf-8").read()
    ld = {}
    for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        d = json.loads(m)
        if d.get("@type") == "JobPosting":
            ld = d
    facts = {k.strip(): re.sub(r"<[^>]+>", "", v).strip() for k, v in re.findall(r"<li><strong>([^<]+):</strong>(.*?)</li>", h)}
    return ld, facts


def amount(ld):
    v = (ld.get("baseSalary") or {}).get("value") or {}
    n = v.get("value") or v.get("minValue")
    return v.get("unitText"), n


def summary(nums):
    nums = sorted(nums)
    if not nums:
        return None
    return {"n": len(nums), "median": st.median(nums), "min": nums[0], "max": nums[-1]}


def psych():
    out = {"roles": 0, "by_state": Counter(), "by_type": Counter(), "by_subspecialty": Counter(),
           "consultant_locum_day_rates": defaultdict(list), "registrar_or_cmo": 0, "telehealth": 0, "new_last_30_days": 0}
    man = json.load(open(os.path.join(ROOT, "job-pages.json")))
    import datetime as dt
    cutoff = (dt.date.today() - dt.timedelta(days=30)).isoformat()
    out["new_last_30_days"] = sum(1 for v in man.values() if v.get("firstPublished", "") >= cutoff)
    for f in glob.glob(os.path.join(ROOT, "job-*.html")):
        ld, facts = page(f)
        if not ld:
            continue
        out["roles"] += 1
        title = ld.get("title", "").lower()
        state = ld.get("jobLocation", {}).get("address", {}).get("addressRegion") or "Telehealth/other"
        out["by_state"][state] += 1
        for t in ld.get("employmentType") or ["UNSPECIFIED"]:
            out["by_type"][t] += 1
        out["by_subspecialty"][ld.get("occupationalCategory") or "Unspecified"] += 1
        if ld.get("jobLocationType") == "TELECOMMUTE":
            out["telehealth"] += 1
        if any(w in title for w in ("registrar", "cmo", "career medical", "medical officer", "trainee")):
            out["registrar_or_cmo"] += 1
            continue
        unit, n = amount(ld)
        if unit == "DAY" and n and "psychiatr" in title and 1000 <= n <= 6000:
            out["consultant_locum_day_rates"][state].append(n)
    rates = out.pop("consultant_locum_day_rates")
    out["consultant_day_rate_all"] = summary([x for v in rates.values() for x in v])
    out["consultant_day_rate_by_state"] = {k: summary(v) for k, v in sorted(rates.items())}
    return out


def gp():
    out = {"roles": 0, "by_state": Counter(), "dpa": Counter(), "billing": Counter(), "billing_pct": Counter(),
           "hours": Counter(), "kind": Counter(), "hourly_rates": defaultdict(list), "hourly_guarantee_mentions": 0}
    for f in glob.glob(os.path.join(ROOT, "gpjob-*.html")):
        ld, facts = page(f)
        if not ld:
            continue
        out["roles"] += 1
        state = ld.get("jobLocation", {}).get("address", {}).get("addressRegion", "")
        out["by_state"][state] += 1
        out["dpa"][facts.get("DPA status", "Not stated")] += 1
        bill = facts.get("Billing", "")
        out["billing"][bill.split("·")[0].strip() or "Not stated"] += 1
        m = re.search(r"(\d{2})\s*%", bill)
        out["billing_pct"][f"{m.group(1)}%" if m else "Not stated"] += 1
        out["hours"][facts.get("Hours", "Not stated")] += 1
        h = open(f, encoding="utf-8").read()
        out["kind"][re.search(r'<div class="pills"><span class="pill">([^<]+)', h).group(1)] += 1
        if re.search(r"guarant", h, re.I):
            out["hourly_guarantee_mentions"] += 1
        unit, n = amount(ld)
        if unit == "HOUR" and n and 80 <= n <= 400:
            out["hourly_rates"][state].append(n)
    rates = out.pop("hourly_rates")
    out["hourly_rate_all"] = summary([x for v in rates.values() for x in v])
    out["hourly_rate_by_state"] = {k: summary(v) for k, v in sorted(rates.items())}
    return out


if __name__ == "__main__":
    print(json.dumps({"psychiatry": psych(), "gp": gp()}, indent=1, default=dict))
