#!/usr/bin/env python3
"""Find Google Drive files that their owners have deleted.

    python3 scripts/deadlinks.py            # every Drive file in data/pages.json (~20 min)
    python3 scripts/deadlinks.py --recent   # only files in the three latest trial years (~5 min, used weekly)

Reads the first bytes of each file. "Deleted" = Google answers 404 twice. Anything else that is unclear (busy, blocked,
needs login) is NOT treated as deleted. Stops early if Google starts refusing requests.
Writes data/dead-links.json {driveId: date first seen deleted}. build.py leaves those buttons out; a file that comes back is shown again.
"""
import collections, datetime, json, os, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "dead-links.json")
ID = re.compile(r"/file/d/([\w-]{20,})")
refused = 0; lock = threading.Lock()

def probe(i):
    r = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "20", "-r", "0-100", "-w", "%{http_code} %{redirect_url}",
                        f"https://drive.usercontent.google.com/download?id={i}&export=download&confirm=t"], capture_output=True, text=True).stdout
    return "refused" if "/sorry/" in r or r[:3] in ("429", "403") else r[:3]

def check(i):
    global refused
    if refused > 40: return i, "stopped"
    s = probe(i)
    if s == "404": time.sleep(1); s = "404" if probe(i) == "404" else "unclear"
    with lock: refused = refused + 1 if s == "refused" else 0
    return i, "alive" if s in ("200", "206") else ("deleted" if s == "404" else s)

def main():
    d = json.load(open(os.path.join(ROOT, "data", "pages.json"), encoding="utf-8"))
    ids = collections.OrderedDict(); y0 = datetime.date.today().year - 2
    for p in d.values():
        for g in p["groups"]:
            m = re.search(r"\b20\d\d\b", " ".join(g.get(k, "") for k in ("label", "ctx", "h3", "h2")))
            for l in g["links"]:
                f = ID.search(l["u"])
                if f: ids[f[1]] = max(ids.get(f[1], 0), int(m[0]) if m else 0)
    todo = sorted(ids, key=lambda i: -ids[i])
    if "--recent" in sys.argv: todo = [i for i in todo if ids[i] >= y0]
    with ThreadPoolExecutor(10) as ex: res = dict(ex.map(check, todo))
    dead = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for i, s in res.items():
        if s == "alive": dead.pop(i, None)
        elif s == "deleted": dead.setdefault(i, datetime.date.today().isoformat())
    json.dump(dead, open(OUT, "w"), indent=0, sort_keys=True)
    print(len(todo), "files:", dict(collections.Counter(res.values())), "| deleted in total:", len(dead))
    by = collections.Counter(ids[i] for i in dead if i in ids); print("deleted by year:", dict(sorted(by.items(), reverse=True)))
if __name__ == "__main__": main()
