#!/usr/bin/env python3
"""Tell Bing (and other IndexNow search engines) which pages changed, so they recrawl them quickly.

    python3 scripts/indexnow.py <git range>     e.g. HEAD~1..HEAD
    python3 scripts/indexnow.py --all           every page in sitemap.xml

The key file (<key>.txt in the site root) proves we own the site. It is public by design, not a secret.
"""
import glob, json, os, re, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://thedoctornetwork.com.au"
KEY = "6918b2346c034640946424c2259f97ab"

def changed(rng):
    out = subprocess.run(["git", "diff", "--name-only", rng, "--", "*.html"], cwd=ROOT, capture_output=True, text=True).stdout
    return [f for f in out.split() if "/" not in f]

def main():
    if sys.argv[1:] == ["--all"]:
        urls = re.findall(r"<loc>([^<]+)</loc>", open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read())
    else:
        files = changed(sys.argv[1] if len(sys.argv) > 1 else "HEAD~1..HEAD")
        urls = [SITE + "/" if f == "index.html" else f"{SITE}/{f[:-5]}" for f in files]
    urls = sorted(set(urls))[:10000]
    if not urls:
        print("indexnow: nothing to submit"); return
    body = json.dumps({"host": "thedoctornetwork.com.au", "key": KEY, "keyLocation": f"{SITE}/{KEY}.txt", "urlList": urls}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(f"{SITE}/{KEY}.txt", timeout=30) as k:
            print("indexnow: key file", k.status, k.read(64).decode(errors="replace"))
    except Exception as e:
        print(f"indexnow: key file not reachable ({e})")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"indexnow: submitted {len(urls)} URLs, HTTP {r.status}")
    except Exception as e:
        detail = e.read().decode(errors="replace")[:300] if hasattr(e, "read") else ""
        print(f"indexnow: failed ({e}) {detail}, not fatal")

if __name__ == "__main__":
    main()
