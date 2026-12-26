#!/usr/bin/env python3
"""One command to refresh the whole site.

    python3 scripts/update.py            # crawl Bumi Gemilang again (~6 min), then rebuild
    python3 scripts/update.py --offline  # rebuild from the last crawl only (no network)

Steps:
  1. Fetch the SPM hub page and re-discover every SPM sub-page it links to (so new 2027/2028
     pages are picked up automatically).
  2. Fetch each sub-page (HTML only, 1 request/second). Nothing is downloaded from Google Drive.
  3. Extract links -> data/pages.json, and write a change report (new / removed links).
  4. Rebuild the static site into site/.
"""
import csv, hashlib, json, os, re, subprocess, sys, time, datetime, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
RAW, RAW2 = os.path.join(DATA, "raw"), os.path.join(DATA, "raw2")
HUB = "https://www.bumigemilang.com/soalan-percubaan-spm/"
UA = {"User-Agent": "Mozilla/5.0 (compatible; spm-directory-updater)"}
DELAY = 1.0

def fetch(url, path):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    open(path, "wb").write(data)
    return len(data)

def fname(u):
    return re.sub(r"https?://www\.bumigemilang\.com/", "", u).rstrip("/").replace("/", "_") + ".html"

def discover(hub_html):
    """Same rule as the first build: every internal bumigemilang link inside the hub's content,
    before the comments section, except category pages."""
    s = hub_html[hub_html.find('class="entry-content'):]
    for stop in ['class="entry-footer', 'id="comments"']:
        j = s.find(stop)
        if j > 0: s = s[:j]
    urls = []
    for u in re.findall(r'href="(https?://www\.bumigemilang\.com/[^"#]+)', s):
        u = re.sub(r"(%20)+$", "", u.strip())
        if "/category/" in u or "/wp-content/" in u: continue
        if not u.endswith("/"): u += "/"
        if u not in urls: urls.append(u)
    return urls

def link_set(path):
    if not os.path.exists(path): return set()
    d = json.load(open(path, encoding="utf-8"))
    return {l["u"] for p in d.values() for g in p["groups"] for l in g["links"]}

STATES = {"NEW": "new data obtained", "SAME": "source read, no new data", "FALLBACK": "source could not be read, site rebuilt from old data", "FAILED": "whole run failed"}

def record(state, note="", **n):
    """One line per run in data/run-log.csv, and the same line on the GitHub run page. States: see STATES."""
    log = os.path.join(DATA, "run-log.csv"); new = not os.path.exists(log)
    cols = ["pages", "failed_pages", "new_links", "removed_links"]
    with open(log, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if new: w.writerow(["utc", "where", "state", "meaning", *cols, "note"])
        w.writerow([datetime.datetime.now(datetime.timezone.utc).strftime("%F %T"), "github" if os.environ.get("GITHUB_ACTIONS") else "manual", state, STATES[state], *[n.get(c, "") for c in cols], note[:200]])
    line = f"{state}: {STATES[state]}. " + ", ".join(f"{k}={v}" for k, v in n.items()) + (f". {note}" if note else "")
    print(("::error::" if state in ("FALLBACK", "FAILED") else "::notice::") + line.replace("\n", " "))
    if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(line + "\n")
    if os.environ.get("GITHUB_ACTIONS"):   # the workflow commits what is staged: keep the log, the check date and the page dates too
        subprocess.run(["git", "add", *[os.path.join("data", f) for f in ("run-log.csv", "last-crawl.txt", "page-dates.json", "pending.txt") if os.path.exists(os.path.join(DATA, f))]], cwd=ROOT)

PENDING = os.path.join(DATA, "pending.txt")
PENDING_HEAD = """# Register of new links found by the updater. This file is public, so it holds a code for each link, never the link itself.
# First column:  ?  = waiting for a check, not on the website     ok = checked, publish it     x = refused for good
# To decide: open the source page, check the paper, change ? to ok or x, then commit. Do not delete lines: they are the record.
# "ok" links go online at the next successful run (Monday 02:00, or "Run workflow" on GitHub).
# state <tab> code <tab> date found <tab> source page <tab> button name
"""
code = lambda u: hashlib.sha256(u.encode()).hexdigest()[:20]

def register():
    """{code: state} from data/pending.txt. A line that is not clearly "ok" keeps its link offline."""
    if not os.path.exists(PENDING): return {}
    rows = [l.split("\t") for l in open(PENDING, encoding="utf-8").read().splitlines() if l.strip() and not l.startswith("#")]
    return {r[1].strip(): r[0].strip().lower() for r in rows if len(r) > 1}

def hold(added, pages_json):
    """Keep every link nobody has approved out of data/pages.json (public) and note it in the register. Returns (newly noted, approved links)."""
    reg = register(); d = json.load(open(pages_json, encoding="utf-8")); info = {}
    ok = {u for u in added if reg.get(code(u)) == "ok"}; off = set(added) - ok
    for u, p in d.items():
        for g in p["groups"]:
            for l in g["links"]: info.setdefault(l["u"], (u, " / ".join(x for x in (g.get("label", ""), l["t"]) if x)))
            g["links"] = [l for l in g["links"] if l["u"] not in off]
    json.dump(d, open(pages_json, "w", encoding="utf-8"), ensure_ascii=False)
    flat = lambda x: re.sub(r"https?://\S+", "", re.sub(r"\s+", " ", str(x))).strip()
    new = sorted(u for u in off if code(u) not in reg)
    old = open(PENDING, encoding="utf-8").read() if os.path.exists(PENDING) else PENDING_HEAD
    with open(PENDING, "w", encoding="utf-8") as f:
        f.write(old if old.endswith("\n") else old + "\n")
        for u in new: f.write("\t".join(["?", code(u), datetime.date.today().isoformat(), info[u][0], flat(info[u][1])]) + "\n")
    return len(new), ok

def main():
    try: run()
    except BaseException as e:
        if not (isinstance(e, SystemExit) and not e.code): record("FAILED", f"{type(e).__name__}: {e}")
        raise

def run():
    offline = "--offline" in sys.argv
    os.makedirs(RAW, exist_ok=True); os.makedirs(RAW2, exist_ok=True)
    urls_file = os.path.join(DATA, "urls.txt")
    if not offline:
        print("1/4 Hub:", HUB)
        try:
            fetch(HUB, os.path.join(RAW, "soalan-percubaan-spm.html"))
        except Exception as e:
            # e.g. the source refuses GitHub's servers. Say so in the run's annotations and publish what we already have;
            # data/last-crawl.txt is NOT touched, so the site keeps showing the true date of the last check.
            subprocess.run([sys.executable, os.path.join(HERE, "build.py")], check=True)
            return record("FALLBACK", f"hub page: {type(e).__name__}: {e}")
        urls = discover(open(os.path.join(RAW, "soalan-percubaan-spm.html"), encoding="utf-8", errors="ignore").read())
        saved = open(urls_file).read() if os.path.exists(urls_file) else ""
        old = set(saved.split())
        if len(urls) < 0.7 * len(old):   # a block page or a new layout: never treat it as "papers removed"
            subprocess.run([sys.executable, os.path.join(HERE, "build.py")], check=True)
            return record("FALLBACK", f"hub page lists only {len(urls)} sub-pages, last time {len(old)}")
        new_pages = [u for u in urls if u not in old]
        open(urls_file, "w").write("\n".join(urls))
        print(f"    {len(urls)} sub-pages ({len(new_pages)} new)")
        for u in new_pages[:30]: print("     +", u)
        print("2/4 Crawling sub-pages (1 req/s)…")
        failed = []
        for i, u in enumerate(urls, 1):
            try: fetch(u, os.path.join(RAW2, fname(u)))
            except Exception as e:
                failed.append(u); print("    ! gagal:", u, e)
            if i % 25 == 0: print(f"    {i}/{len(urls)}")
            time.sleep(DELAY)
        if failed: print(f"    {len(failed)} page(s) failed — their last saved links are kept")
        if len(failed) > 0.2 * len(urls):
            open(urls_file, "w").write(saved)
            subprocess.run([sys.executable, os.path.join(HERE, "build.py")], check=True)
            return record("FALLBACK", "too many sub-pages could not be read", pages=len(urls), failed_pages=len(failed))
    else:
        print("Offline: using cached pages in data/raw*"); urls, failed = [], []

    print("3/4 Extracting links…")
    pages_json = os.path.join(DATA, "pages.json")
    before = link_set(pages_json); prev = json.load(open(pages_json, encoding="utf-8")) if os.path.exists(pages_json) else {}
    subprocess.run([sys.executable, os.path.join(HERE, "extract.py"), DATA, pages_json, urls_file], check=True)
    now = json.load(open(pages_json, encoding="utf-8")); keep = [u for u in failed if u in prev and u not in now]
    if keep:   # GitHub starts without data/raw2, so an unread page has no old copy: put its last saved links back
        now.update({u: prev[u] for u in keep}); order = {u: i for i, u in enumerate(urls)}
        now = dict(sorted(now.items(), key=lambda x: order.get(x[0], len(order))))   # same page order as a full read
        json.dump(now, open(pages_json, "w"), ensure_ascii=False)
    after = link_set(pages_json)
    added, removed = sorted(after - before), sorted(before - after)
    noted, ok = hold(added, pages_json) if before else (0, set(added))      # no "before" = very first build
    held = [u for u in added if u not in ok]
    rep = os.path.join(DATA, f"changes-{datetime.date.today().isoformat()}.txt")
    with open(rep, "w") as f:
        f.write(f"+{len(ok)} new links published, {len(held)} not published, -{len(removed)} removed\n\n[NEW]\n" + "\n".join(sorted(ok)) + "\n\n[NOT PUBLISHED: waiting or refused, see pending.txt]\n" + "\n".join(map(code, held)) + "\n\n[REMOVED]\n" + "\n".join(removed) + "\n")
    print(f"    +{len(added)} new, -{len(removed)} removed  -> {os.path.relpath(rep, ROOT)}")
    if before and len(removed) > 0.3 * len(before):
        print("    ⚠ More than 30% of links disappeared — the source site may have changed layout. Stopping (old site stays online).")
        if "--force" not in sys.argv: sys.exit(f"{len(removed)} of {len(before)} links disappeared, nothing published")

    if not offline:
        open(os.path.join(DATA, "last-crawl.txt"), "w").write(datetime.date.today().isoformat() + "\n")
    waiting = sum(v not in ("ok", "x") for v in register().values())
    print(f"    {len(ok)} approved link(s) published, {noted} new link(s) noted, {waiting} wait for a check (data/pending.txt)")
    print("4/4 Building site…")
    subprocess.run([sys.executable, os.path.join(HERE, "build.py")], check=True)
    if not offline: record("NEW" if ok or noted else "SAME", pages=len(urls), failed_pages=len(failed), new_links=len(ok) + noted, removed_links=len(removed), note=f"{len(ok)} approved links published, {noted} new links noted, {waiting} wait for a check")
    ping_indexnow()
    print("Done. Upload the site/ folder to your host.")

def ping_indexnow():
    """Tell Bing (and other IndexNow engines) which pages exist, so new trial papers get indexed fast.
    Bing's index also feeds ChatGPT search, Copilot and DuckDuckGo. Never fails the update."""
    try:
        import json, re, urllib.request
        cfg = json.load(open(os.path.join(ROOT, "config.json")))
        key, site = cfg.get("indexnow_key"), cfg.get("site_url", "").rstrip("/")
        if not key or not site: return
        xml = open(os.path.join(ROOT, "site", "sitemap.xml"), encoding="utf-8").read()
        urls = re.findall(r"<loc>([^<]+)</loc>", xml)[:10000]
        body = json.dumps({"host": site.split("//")[1], "key": key, "keyLocation": f"{site}/{key}.txt", "urlList": urls}).encode()
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, headers={"content-type": "application/json; charset=utf-8"})
        print("    IndexNow:", urllib.request.urlopen(req, timeout=30).status, f"({len(urls)} URLs)")
    except Exception as e:
        print("    IndexNow skipped:", e)

if __name__ == "__main__":
    main()
