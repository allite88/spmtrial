#!/usr/bin/env python3
"""Check that the Google Drive files on the built site still open without a login.

    python3 scripts/check_links.py --years 2024,2025,2026 --out data/link-check.json

Reads the built site/ pages. One light request per file, 8 at a time. Result: {"date":…, "bad": {url: reason}, "checked": n}
"""
import argparse, collections, datetime, json, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def check(u):
    m = re.search(r"/file/d/([\w-]+)", u)
    if not m: return u, "skip"
    r = ""
    for _ in range(2):
        r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "25", "-w", "%{http_code} %{redirect_url}", f"https://drive.google.com/file/d/{m[1]}/view"],
                           capture_output=True, text=True).stdout
        if r.startswith("200"): return u, "ok"
        if r.startswith("404"): return u, "missing"
        if "accounts.google.com" in r or "ServiceLogin" in r: return u, "needs login"
    return u, "error " + r[:40]

def main():
    a = argparse.ArgumentParser(); a.add_argument("--years", required=True); a.add_argument("--out", required=True); a = a.parse_args()
    urls = []
    for y in a.years.split(","):
        h = open(os.path.join(ROOT, "site", f"soalan-percubaan-spm-{y}", "index.html"), encoding="utf-8").read()
        urls += re.findall(r'href="(https://drive\.google\.com/[^"]+)"', h)
    urls = list(dict.fromkeys(urls))
    with ThreadPoolExecutor(8) as ex: res = dict(ex.map(check, urls))
    c = collections.Counter(v.split(" ")[0] if v.startswith("error") else v for v in res.values())
    json.dump({"date": datetime.date.today().isoformat(), "years": a.years, "checked": len(urls) - c["skip"], "bad": {u: v for u, v in res.items() if v not in ("ok", "skip")}},
              open(a.out, "w"), indent=0)
    print(len(urls), dict(c))
if __name__ == "__main__": main()
