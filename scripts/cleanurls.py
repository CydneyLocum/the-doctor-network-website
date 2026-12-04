#!/usr/bin/env python3
"""Clean URLs: links point at /contact rather than /contact.html.

GitHub Pages serves contact.html at /contact, so the files keep their .html names and only the
links change. Every script that writes HTML passes its output through clean() before saving, so new
pages come out with clean links too.

    python3 scripts/cleanurls.py          rewrite every page and the sitemap in place
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://thedoctornetwork.com.au"

_ABS = re.compile(r"(https://thedoctornetwork\.com\.au/)([A-Za-z0-9_\-./]*?)\.html(?=[\"'<?#\s)\]&,]|$)")
_REL = re.compile(r"""(\b(?:href|action)=)(["'])(?!https?:|mailto:|tel:|#|//)([A-Za-z0-9_\-./]+?)\.html((?:[?#][^"']*)?)\2""")


def _strip(path):
    """'index' -> '', 'GPJobsBoard/index' -> 'GPJobsBoard/', 'contact' -> 'contact'."""
    if path == "index":
        return ""
    if path.endswith("/index"):
        return path[:-5]
    return path


def clean(text, from_dir=""):
    """Rewrite local .html links in a page's text. from_dir is the page's folder relative to the site root."""
    text = _ABS.sub(lambda m: m.group(1) + _strip(m.group(2)), text)

    def rel(m):
        attr, q, path, tail = m.groups()
        base = ROOT if path.startswith("/") else os.path.join(ROOT, from_dir)
        target = os.path.normpath(os.path.join(base, path.lstrip("/") + ".html"))
        if not os.path.exists(target):
            return m.group(0)
        new = _strip(path)
        if new in ("", "/"):
            new = "/"
        return f"{attr}{q}{new}{tail}{q}"

    return _REL.sub(rel, text)


def main():
    changed = 0
    for dirpath, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "scripts", "articles")]
        for f in files:
            if not (f.endswith(".html") or f == "sitemap.xml"):
                continue
            p = os.path.join(dirpath, f)
            rel_dir = os.path.relpath(dirpath, ROOT)
            rel_dir = "" if rel_dir == "." else rel_dir
            s = open(p, encoding="utf-8").read()
            n = clean(s, rel_dir)
            if n != s:
                open(p, "w", encoding="utf-8").write(n)
                changed += 1
    print(f"cleanurls: rewrote {changed} files")


if __name__ == "__main__":
    main()
