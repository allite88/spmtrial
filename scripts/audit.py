#!/usr/bin/env python3
"""Page-by-page SEO audit. Reads either the live site or the local site/ folder.

    python3 scripts/audit.py --live  --out FILE.csv [--extra urls.txt]
    python3 scripts/audit.py --local --out FILE.csv [--extra urls.txt]

--extra: more paths to check besides the sitemap (one per line). Pages are fetched 8 at a time.
"""
import argparse, collections, csv, html, json, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://spmtrial.com"
UA = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"

def live(path):
    r = subprocess.run(["curl", "-s", "--retry", "2", "-m", "40", "-A", UA, "-w", "\n%{http_code} %{num_redirects} %{redirect_url}|%header{x-robots-tag}",
                        SITE + path], capture_output=True, text=True)
    body, _, tail = r.stdout.rpartition("\n")
    left, _, xr = tail.partition("|")
    p = left.split(" ")
    return body, p[0], (p[2] if len(p) > 2 else ""), xr

def local(path):
    fp = os.path.join(ROOT, "site", path.strip("/"), "index.html") if path.endswith("/") else os.path.join(ROOT, "site", path.strip("/"))
    if not os.path.exists(fp): return "", "404", "", ""
    return open(fp, encoding="utf-8").read(), "200", "", ""

def text_of(h):
    h = re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()

def kind(p):
    if p == "/": return "home"
    if p.startswith("/spm/"): return "subject"
    if re.match(r"^/soalan-percubaan-spm-\d{4}/$", p): return "year"
    if re.match(r"^/soalan-percubaan-spm-\d{4}/[^/]+/$", p): return "state"
    return "other"

def one(get, p):
    h, st, redir, xr = get(p)
    g = lambda rx: (re.search(rx, h, re.S) or [None, ""])[1]
    main = g(r"<main[^>]*>(.*?)</main>")
    prose = re.sub(r'(?s)<div class="row".*?</div></div>', " ", main)          # text that is not a paper row
    bad_ld = 0; types = []
    for b in re.findall(r'(?s)<script type="application/ld\+json">(.*?)</script>', h):
        try: types.append(json.loads(b).get("@type"))
        except Exception: bad_ld += 1
    links = [u for u in re.findall(r'<a\b[^>]*href="([^"#?]+)', h)]
    return {"url": p, "type": kind(p), "status": st, "redirect": redir, "x_robots": xr,
            "robots": g(r'name="robots" content="([^"]*)'), "canonical_ok": g(r'rel="canonical" href="([^"]*)') == SITE + p,
            "title": html.unescape(g(r"<title>(.*?)</title>")), "h1": text_of(g(r"<h1[^>]*>(.*?)</h1>")), "h1_count": len(re.findall(r"<h1\b", h)),
            "description": html.unescape(g(r'name="description" content="([^"]*)')),
            "words": len(text_of(main).split()), "words_outside_rows": len(text_of(prose).split()),
            "sets": len(re.findall(r'<div class="row" id="r-', main)), "files": len({u for u in links if "drive.google.com" in u}),
            "jsonld": "+".join(str(t) for t in types), "bad_jsonld": bad_ld, "kb": len(h.encode()) // 1024,
            "dup_ids": sum(1 for v in collections.Counter(re.findall(r'\sid="([^"]+)"', h)).values() if v > 1),
            "_int": {re.sub(r"^https://spmtrial\.com", "", u) for u in links if u.startswith("/") or u.startswith(SITE)}}

def main():
    a = argparse.ArgumentParser(); a.add_argument("--live", action="store_true"); a.add_argument("--local", action="store_true")
    a.add_argument("--out", required=True); a.add_argument("--extra"); a = a.parse_args()
    get = live if a.live else local
    sm = get("/sitemap.xml")[0]
    ents = re.findall(r"<loc>https://spmtrial\.com([^<]*)</loc>(?:<lastmod>([^<]*))?", sm)
    paths = [p for p, _ in ents]; lm = dict(ents)
    if a.extra: paths += [p for p in open(a.extra).read().split() if p not in lm]
    with ThreadPoolExecutor(8) as ex: rows = list(ex.map(lambda p: one(get, p), paths))
    inl = collections.Counter(); by = {r["url"]: r for r in rows}
    for r in rows:
        for u in r["_int"]:
            if u != r["url"]: inl[u] += 1
    depth = {"/": 0}; q = ["/"]
    while q:
        x = q.pop(0)
        for u in by.get(x, {}).get("_int", ()):
            if u in by and u not in depth: depth[u] = depth[x] + 1; q.append(u)
    tt = collections.Counter(r["title"] for r in rows); dd = collections.Counter(r["description"] for r in rows)
    for r in rows:
        r["in_sitemap"] = r["url"] in lm; r["lastmod"] = lm.get(r["url"], ""); r["inlinks"] = inl[r["url"]]; r["depth"] = depth.get(r["url"], "")
        p = []
        if r["status"] != "200": p.append("status " + r["status"])
        if not r["canonical_ok"]: p.append("canonical")
        if r["in_sitemap"] and "noindex" in (r["robots"] + r["x_robots"]): p.append("noindex in sitemap")
        if not r["in_sitemap"] and "noindex" not in r["robots"] and r["status"] == "200": p.append("indexable but not in sitemap")
        if r["h1_count"] != 1: p.append("h1 x%d" % r["h1_count"])
        if tt[r["title"]] > 1: p.append("duplicate title")
        if dd[r["description"]] > 1: p.append("duplicate description")
        if r["bad_jsonld"]: p.append("bad json-ld")
        if r["dup_ids"]: p.append("duplicate ids x%d" % r["dup_ids"])
        if r["in_sitemap"] and r["depth"] == "": p.append("not reachable from home")
        r["problems"] = "; ".join(p)
    unknown = sorted(u for u in inl if u not in by and not u.startswith(("/cdn-cgi", "/media")))
    with ThreadPoolExecutor(8) as ex: broken = [(u, s) for u, s in zip(unknown, ex.map(lambda u: get(u)[1], unknown)) if s != "200"]
    cols = [c for c in rows[0] if not c.startswith("_")]
    with open(a.out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    print(len(rows), "pages;", len(lm), "in sitemap;", sum(1 for r in rows if r["problems"]), "with problems; lastmod values:", dict(collections.Counter(lm.values())))
    for k in ("home", "subject", "year", "state", "other"):
        s = [r for r in rows if r["type"] == k and r["in_sitemap"]]
        if s: print(f"  {k:8} n={len(s):3} words outside rows: median {sorted(r['words_outside_rows'] for r in s)[len(s)//2]}, min {min(r['words_outside_rows'] for r in s)}; min inlinks {min(r['inlinks'] for r in s)}; max KB {max(r['kb'] for r in s)}")
    for pr, n in collections.Counter(x for r in rows for x in r["problems"].split("; ") if x).most_common(20): print("  !", pr, n)
    print("  broken internal links:", broken)

if __name__ == "__main__": main()
