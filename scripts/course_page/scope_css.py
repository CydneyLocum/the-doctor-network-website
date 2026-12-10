"""Scopes the course-page design CSS (source.css) under .o2 so it can't affect the site header and footer."""
import re

DROP = re.compile(r"\.(gh|wm|gnav|burger|foot|ln|o1-|o3-|bento|tile|stack|minitl|tl|cmp|helpme|buy|bstep|choice|sum|terms|back|order|seg|cbx|tstrip|pay|paylist|ptable|steps|stepc|inside3|mlist|rules?|feat4|addon-bar|ph|appm|toast|chips|minichk|o1)(?![\w-])|\.foot|\.o1|\.o3")


def scope_sel(sel):
    sel = sel.strip()
    if not sel or DROP.search(sel):
        return None
    if sel in (":root", "body"):
        return ".o2"
    if sel == "html":
        return None
    return ".o2 " + sel


def scope_block(css):
    out, i = [], 0
    while i < len(css):
        j = css.find("{", i)
        if j < 0:
            break
        head = css[i:j].strip()
        if head.startswith("@media"):
            depth, k = 1, j + 1
            while depth:
                if css[k] == "{": depth += 1
                elif css[k] == "}": depth -= 1
                k += 1
            inner = scope_block(css[j + 1:k - 1])
            if inner.strip():
                out.append(f"{head}{{{inner}}}")
            i = k
            continue
        k = css.find("}", j)
        body = css[j + 1:k]
        sels = [s for s in (scope_sel(x) for x in head.split(",")) if s]
        if sels:
            out.append(",".join(sels) + "{" + body + "}")
        i = k + 1
    return "\n".join(out)


def build(path):
    css = re.sub(r"/\*.*?\*/", "", open(path).read(), flags=re.S)
    return scope_block(css)
