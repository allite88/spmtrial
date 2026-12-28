#!/usr/bin/env python3
"""Build a static, SEO/GEO-friendly SPM resource directory from data/pages.json.

All resources are LINKS to publicly shared files (Google Drive etc.). Nothing is downloaded.
Edit SITE_URL / SITE_NAME below before deploying.
"""
import json, re, os, html, shutil, datetime, hashlib, urllib.parse
from collections import Counter, OrderedDict, defaultdict
from urllib.parse import urlparse

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(_ROOT, "config.json"), encoding="utf-8"))
# SITE_URL env (local tests) > config.json
SITE_URL = (os.environ.get("SITE_URL") or CFG["site_url"]).rstrip("/")
BASE = urlparse(SITE_URL).path.rstrip("/")   # e.g. "/arkib-spm" when served from a sub-path
SITE_NAME = CFG.get("site_name", "TrialSPM")
CONTACT = CFG.get("contact_email", "")
AD_CLIENT = CFG.get("adsense_client", "").strip()
AD_SLOTS = CFG.get("ad_slots", {})
GA4 = CFG.get("ga4_measurement_id", "").strip()
GSC = CFG.get("search_console_verification", "").strip()
AD_PREVIEW = os.environ.get("AD_PREVIEW") == "1" or CFG.get("ads_show_placeholders", False)
SITE_TAGLINE = "Semua bahan SPM dalam satu tempat — tersusun ikut subjek, tahun dan negeri"
REAL_TODAY = datetime.date.today().isoformat()
TODAY = "@@PAGE-DATE@@"      # replaced in page() by the day this page's content last changed (data/page-dates.json)
CHECKED = "@@CHECKED@@"      # replaced by the day the sources were last read successfully (written by update.py)
def _read(fp):
    try: return open(os.path.join(_ROOT, "data", fp), encoding="utf-8").read().strip()
    except OSError: return ""
CHECKED_DAY = _read("last-crawl.txt") or REAL_TODAY
PAGE_DATES = json.loads(_read("page-dates.json") or "{}")   # {path: [content hash, date]}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "pages.json")
OUT = os.path.join(ROOT, "site")

# ---------------------------------------------------------------- taxonomy
# (slug, display name, english/alt name, category, match regexes, exclude regexes)
SUBJECTS = [
    ("addmath", "Matematik Tambahan", "Additional Mathematics", "Sains & Matematik", [r"matematik tambahan", r"additional math", r"add ?maths?"], []),
    ("matematik", "Matematik", "Mathematics", "Teras", [r"matematik", r"mathematics", r"\bmaths?\b"], [r"tambahan", r"additional"]),
    ("kesusasteraan-tamil", "Kesusasteraan Tamil", "Tamil Literature", "Bahasa", [r"kesusasteraan tamil"], []),
    ("kesusasteraan-cina", "Kesusasteraan Cina", "Chinese Literature", "Bahasa", [r"kesusasteraan cina"], []),
    ("kmk", "Kesusasteraan Melayu Komunikatif", "KMK", "Bahasa", [r"kesusasteraan melayu", r"\bkmk\b"], []),
    ("est", "English for Science and Technology", "EST", "Bahasa", [r"english for science", r"\best\b"], []),
    ("bm", "Bahasa Melayu", "Malay Language (BM)", "Teras", [r"bahasa melayu", r"\bbm\b"], []),
    ("bi", "Bahasa Inggeris", "English", "Teras", [r"bahasa inggeris", r"\benglish\b", r"speaking test"], [r"english for science"]),
    ("sejarah", "Sejarah", "History", "Teras", [r"sejarah"], []),
    ("pendidikan-moral", "Pendidikan Moral", "Moral Education", "Teras", [r"pendidikan moral"], []),
    ("pendidikan-islam", "Pendidikan Islam", "Islamic Education", "Teras", [r"pendidikan islam"], []),
    ("sains-komputer", "Sains Komputer", "Computer Science", "Sains & Matematik", [r"sains komputer"], []),
    ("sains-sukan", "Sains Sukan", "Sports Science", "Teknikal & Vokasional", [r"sains sukan"], []),
    ("srt", "Sains Rumah Tangga", "Home Science (SRT)", "Teknikal & Vokasional", [r"sains rumah tangga", r"\bsrt\b"], []),
    ("sains-tambahan", "Sains Tambahan", "Additional Science", "Sains & Matematik", [r"sains tambahan"], []),
    ("kimia", "Kimia", "Chemistry", "Sains & Matematik", [r"kimia", r"chemistry"], []),
    ("fizik", "Fizik", "Physics", "Sains & Matematik", [r"fizik", r"physics"], []),
    ("biologi", "Biologi", "Biology", "Sains & Matematik", [r"biologi", r"biology"], []),
    ("sains", "Sains", "Science", "Teras", [r"\bsains\b", r"\bscience\b"], [r"komputer", r"sukan", r"rumah tangga", r"tambahan", r"english for science"]),
    ("prinsip-perakaunan", "Prinsip Perakaunan", "Principles of Accounting", "Perdagangan & Sastera", [r"perakaunan"], []),
    ("perniagaan", "Perniagaan", "Business", "Perdagangan & Sastera", [r"perniagaan"], []),
    ("ekonomi", "Ekonomi", "Economics", "Perdagangan & Sastera", [r"ekonomi"], []),
    ("geografi", "Geografi", "Geography", "Perdagangan & Sastera", [r"geografi"], []),
    ("psv", "Pendidikan Seni Visual", "Visual Arts (PSV)", "Perdagangan & Sastera", [r"seni visual", r"\bpsv\b"], []),
    ("tasawwur-islam", "Tasawwur Islam", "Tasawwur Islam", "Agama", [r"tasawwur"], []),
    ("pqs", "Pendidikan Al-Quran dan Al-Sunnah", "PQS", "Agama", [r"al-quran", r"\bpqs\b"], []),
    ("psi", "Pendidikan Syariah Islamiah", "PSI", "Agama", [r"syariah islamiah", r"\bpsi\b"], []),
    ("al-syariah", "Al-Syariah", "Al-Syariah", "Agama", [r"al[- ]syariah"], []),
    ("lam", "Al-Lughah Al-Arabiah Al-Mu'asirah", "LAM", "Agama", [r"lughah", r"\blam\b"], []),
    ("manahij", "Manahij Al-Ulum Al-Islamiah", "MUI", "Agama", [r"manahij", r"\bmui\b"], []),
    ("usul-al-din", "Usul Al-Din", "Usuluddin", "Agama", [r"usul ?al[- ]din", r"usuluddin"], []),
    ("adab-balaghah", "Al-Adab wa Al-Balaghah", "Adab wa Balaghah", "Agama", [r"adab wa", r"balaghah"], []),
    ("bahasa-arab", "Bahasa Arab", "Arabic", "Bahasa", [r"bahasa arab"], []),
    ("bahasa-cina", "Bahasa Cina", "Chinese", "Bahasa", [r"bahasa cina"], []),
    ("bahasa-tamil", "Bahasa Tamil", "Tamil", "Bahasa", [r"bahasa tamil"], []),
    ("bahasa-iban", "Bahasa Iban", "Iban", "Bahasa", [r"bahasa iban"], []),
    ("gkt", "Grafik Komunikasi Teknikal", "GKT", "Teknikal & Vokasional", [r"grafik komunikasi", r"\bgkt\b"], []),
    ("pertanian", "Pertanian", "Agriculture", "Teknikal & Vokasional", [r"pertanian"], []),
    ("reka-cipta", "Reka Cipta", "Invention", "Teknikal & Vokasional", [r"reka cipta"], []),
    ("asas-kelestarian", "Asas Kelestarian", "Sustainability", "Teknikal & Vokasional", [r"kelestarian"], []),
]
SUBJ = {s[0]: s for s in SUBJECTS}
CATEGORIES = ["Teras", "Sains & Matematik", "Perdagangan & Sastera", "Bahasa", "Agama", "Teknikal & Vokasional"]

def match_subject(text):
    t = " " + text.lower().replace("’", "'") + " "
    for slug, _n, _e, _c, inc, exc in SUBJECTS:
        if any(re.search(p, t) for p in inc) and not any(re.search(p, t) for p in exc):
            return slug
    return None

TYPES = OrderedDict([
    ("percubaan", ("Soalan Percubaan", "Kertas soalan percubaan (trial) SPM + skema jawapan, ikut tahun dan negeri")),
    ("sebenar", ("Soalan Sebenar SPM", "Kertas soalan peperiksaan sebenar SPM tahun-tahun lepas + ulasan jawapan")),
    ("nota", ("Nota Ringkas", "Nota ringkas dan padat Tingkatan 4 & 5 ikut bab")),
    ("latihan", ("Latihan & Modul", "Soalan latihan, modul, KBAT dan soalan ikut bab/topik")),
    ("bukuteks", ("Buku Teks & Jawapan", "Buku teks digital KSSM Tingkatan 4 & 5 dan jawapannya")),
    ("karangan", ("Karangan & Penulisan", "Contoh karangan dan rangka karangan")),
    ("lisan", ("Ujian Lisan / Bertutur", "Contoh soalan dan jawapan ujian lisan / speaking test")),
    ("amali", ("Ujian Amali (UAS)", "Soalan percubaan Ujian Amali Sains SPM")),
    ("teknik", ("Teknik Menjawab & Tips", "Teknik menjawab, analisis soalan, tips dan panduan")),
    ("lain", ("Lain-lain", "Bahan rujukan lain")),
])

def classify(title):
    t = title.lower()
    if re.search(r"amali|\buas\b", t): return "amali"
    if re.search(r"lisan|bertutur|speaking", t): return "lisan"
    if re.search(r"buku teks|textbook|download form", t): return "bukuteks"
    if re.search(r"analisis|teknik|tips|panduan|strategi|kata-kata kunci|kalkulator|target", t): return "teknik"
    if "sebenar" in t and "percubaan" not in t: return "sebenar"
    if "percubaan" in t and not re.search(r"ikut (bab|topik)", t): return "percubaan"
    if re.search(r"karangan|essay|writing|email", t): return "karangan"
    if re.search(r"latihan|modul|kbat|ramalan|ujian|esei|pembuktian|ikut (bab|topik)|percubaan", t): return "latihan"
    if "nota" in t: return "nota"
    return "lain"

def classify_group(text, default):
    t = text.lower()
    if re.search(r"sebenar", t): return "sebenar"
    if re.search(r"buku teks", t): return "bukuteks"
    if re.search(r"lisan|bertutur|speaking", t): return "lisan"
    if re.search(r"karangan|essay", t): return "karangan"
    if re.search(r"analisis|teknik|tips|tajuk famous|ramalan", t): return "teknik"
    if re.search(r"nota", t): return "nota"
    if re.search(r"percubaan", t): return "percubaan"
    return default

STATES = ["Perlis", "Kedah", "Pulau Pinang", "Perak", "Selangor", "Kuala Lumpur", "Putrajaya", "Negeri Sembilan",
          "Melaka", "Johor", "Pahang", "Terengganu", "Kelantan", "Sabah", "Sarawak", "Labuan", "MRSM", "SBP", "YIK"]
STATE_ALIASES = {"penang": "Pulau Pinang", "p. pinang": "Pulau Pinang", "pp": "Pulau Pinang", "n. sembilan": "Negeri Sembilan",
                 "n9": "Negeri Sembilan", "kl": "Kuala Lumpur", "wp kuala lumpur": "Kuala Lumpur", "wpkl": "Kuala Lumpur", "jb": "Johor", "segamat": "Johor", "kulai": "Johor", "tangkak": "Johor", "kuantan": "Pahang",
                 "batu pahat": "Johor", "muar": "Johor", "kluang": "Johor", "kota tinggi": "Johor", "pasir gudang": "Johor",
                 "mpsm": None}

def find_state(text):
    t = text.lower()
    for s in STATES:
        if re.search(r"\b" + re.escape(s.lower()) + r"\b", t): return s   # whole word: "Perakaunan" is not Perak
    for a, s in STATE_ALIASES.items():
        if s and re.search(r"\b" + re.escape(a) + r"\b", t): return s
    return None

def find_year(*texts):
    for t in texts:
        m = re.search(r"\b(20[0-3]\d)\b", t or "")
        if m: return int(m.group(1))
    return None

# ---------------------------------------------------------------- helpers
E = lambda s: html.escape(s or "", quote=True)

def clean_url(u):
    u = u.strip().replace("&amp;", "&")
    if "drive.google.com/file/d/" in u:
        m = re.search(r"/file/d/([\w-]+)", u)
        if m: return "https://drive.google.com/file/d/%s/view" % m.group(1)
    u = re.sub(r"[?&]usp=(drive_link|sharing|drivesdk|drive_web)$", "", u)
    return u

def link_kind(text, url):
    t = text.lower(); h = urlparse(url).netloc
    if "forms.gle" in h or "/forms/" in url: return "quiz"
    if re.search(r"jawapan|skema|answer|ulasan|penyelesaian|marking", t): return "ans"
    if re.search(r"kertas|paper|soalan|\bk[123]\b", t): return "paper"
    return "doc"

def link_label(text, url):
    if text: return text
    h = urlparse(url).netloc
    if "forms.gle" in h or "/forms/" in url: return "Jawab Online (Google Form)"
    if "drive.google" in h or "docs.google" in h: return "Buka (Google Drive)"
    return "Buka pautan"

def strip_label(label, subj_slug, year):
    """'2026 Kimia Johor Batu Pahat' -> 'Johor Batu Pahat' (for display inside a subject/year block)."""
    s = label
    if year: s = re.sub(r"\b%d\b" % year, "", s)
    if subj_slug:
        _sl, name, en, *_ = SUBJ[subj_slug]
        for w in [name, en] + [x for x in re.findall(r"\(([^)]+)\)", en)]:
            s = re.sub(re.escape(w), "", s, flags=re.I)
        for p in SUBJ[subj_slug][4]:
            s = re.sub(p, "", s, flags=re.I)
    s = re.sub(r"\s{2,}", " ", s).strip(" -–:,")
    return s or label

# ---------------------------------------------------------------- collect
pages = json.load(open(DATA, encoding="utf-8"))
# register of new links (data/pending.txt, written by update.py): anything not marked "ok" stays off the site
PENDING = []
if os.path.exists(os.path.join(ROOT, "data", "pending.txt")):
    PENDING = [(l.split("\t") + [""] * 5)[:5] for l in open(os.path.join(ROOT, "data", "pending.txt"), encoding="utf-8").read().splitlines() if l.strip() and not l.startswith("#")]
_held = {l[1].strip() for l in PENDING if l[0].strip().lower() != "ok"}
if _held:
    for _p in pages.values():
        for _g in _p["groups"]: _g["links"] = [l for l in _g["links"] if hashlib.sha256(l["u"].encode()).hexdigest()[:20] not in _held]
hub = pages.pop("__hub__")
# the hub itself is also linked under other URLs -> handle it once, via the hub-aware logic below
for _u in [u for u, p in pages.items() if p["title"] == hub["title"]]:
    pages.pop(_u)

# subject -> type -> list of blocks; block = {src_url, src_title, year, rows:[{ctx,label,state,year,links}]}
store = defaultdict(lambda: defaultdict(list))
seen = defaultdict(set)          # subject -> urls seen (dedupe)
articles = defaultdict(lambda: defaultdict(list))  # subj -> type -> [(title,url)] pages with no external file links
info_links = []

MULTI = lambda title, url: ("semua subjek" in title.lower()) or ("sebenar" in title.lower() and "tahun lepas" in title.lower()) \
    or "koleksi-bank-soalan" in url or re.search(r"amali|\buas\b", title.lower())

import hashlib
QUIZ_FILE = os.path.join(ROOT, "data", "quiz_links.json")
QUIZ = {}   # Allite quiz links live in Cloudflare KV (worker/) and are added in the browser by app.js
_rid_seen = defaultdict(int)

def make_rid(subj, typ, g, year):
    """Stable id for a row so quiz links survive weekly re-crawls."""
    key = "|".join([subj, typ, str(year or ""), g["h2"], g["h3"], g["ctx"], g["label"]]).lower()
    h = hashlib.sha1(key.encode("utf-8")).hexdigest()[:10]
    _rid_seen[h] += 1
    return h if _rid_seen[h] == 1 else "%s-%d" % (h, _rid_seen[h])

DEAD = json.loads(_read("dead-links.json") or "{}")   # Drive files deleted by their owners (scripts/deadlinks.py): not shown
YEAR_FIX = {"4d09631c80": 2023}   # BM Johor Tangkak: listed under 2024, all four covers say 2023
FIXES = json.loads(_read("label-fixes.json") or "{}")   # Drive id -> right button name (None: leave out), for files whose name on the source page is wrong
def load_quiz_ids():
    """Row ids that have an Allite quiz: such a row stays on the page even when its paper files are gone."""
    try:
        import urllib.request
        req = urllib.request.Request(CFG.get("site_url", "").rstrip("/") + "/quiz-links.json", headers={"User-Agent": "Mozilla/5.0 (compatible; spmtrial-build/1.0; +https://spmtrial.com)"})
        ids = sorted(json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8")))
        if ids: json.dump(ids, open(os.path.join(ROOT, "data", "quiz-ids.json"), "w"), indent=0)
        return set(ids)
    except Exception as e:
        print("  quiz ids: could not fetch (%s) — using saved list" % e)
        return set(json.loads(_read("quiz-ids.json") or "[]"))
QUIZ_IDS = load_quiz_ids() if DEAD else set()
DEAD_YEAR = Counter()   # (subject, year) -> number of deleted files left out
_deadid = re.compile(r"/file/d/([\w-]+)")

MOVED = set()   # real papers taken out of the trial lists; they keep their print button

def add_rows(subj, typ, src_url, src_title, groups, multi=False):
    rows = []
    for g in groups:
        links = []; gone = 0; fixed = False
        for l in g["links"]:
            u = clean_url(l["u"])
            if u in seen[subj]: continue
            seen[subj].add(u)
            m = _deadid.search(u)
            if m and m.group(1) in DEAD: gone += 1; continue
            fx = FIXES.get(m.group(1)) if m else None
            if fx:
                if fx["t"] is None: continue               # wrong file for this row
                fixed = True; l = dict(l, t=fx["t"])
            links.append({"t": link_label(l["t"], u), "u": u, "k": link_kind(l["t"] or g["label"], u)})
        if fixed: links.sort(key=lambda x: (x["t"].startswith("Ralat"), (re.findall(r"[1-5]", x["t"]) or ["9"])[-1], x["k"] == "ans"))   # Kertas 1, Jawapan K1, Kertas 2, Jawapan K2
        year = find_year(g["label"], g["ctx"], g["h3"], g["h2"]) if typ in ("percubaan", "sebenar", "amali") else None
        if gone and typ == "percubaan": DEAD_YEAR[(subj, year)] += gone
        if not links:
            if not gone: continue
            rid = make_rid(subj, typ, g, year)         # also keeps the numbering of same-named rows stable
            if rid not in QUIZ_IDS: continue
        else: rid = make_rid(subj, typ, g, year)
        if rid in YEAR_FIX:                                # every file of the set shows another year on its cover; the row id stays
            g = dict(g, label=g["label"].replace(str(year), str(YEAR_FIX[rid])), h3=g["h3"].replace(str(year), str(YEAR_FIX[rid])), ctx=g["ctx"].replace(str(year), str(YEAR_FIX[rid])))
            year = YEAR_FIX[rid]
        rows.append({"rid": rid, "src": src_url, "typ": typ, "subj": subj,
                     "h2": g["h2"], "h3": g["h3"], "ctx": g["ctx"], "label": g["label"], "year": year,
                     "state": (find_state(g["label"]) or find_state(g["ctx"])) if typ in ("percubaan", "amali") else None,
                     "links": links, "gone": gone})
    # real SPM / SPM Ulangan papers listed on a trial page belong with the real papers (row ids stay as they were)
    if typ == "percubaan":
        real = [r for r in rows if re.search(r"soalan (?:peperiksaan )?sebenar|\bspmu\b|spm ulangan", " ".join([r["h3"], r["ctx"], r["label"]]), re.I)]
        if real:
            rows = [r for r in rows if r not in real]
            for r in real: r["typ"], r["state"] = "sebenar", None; MOVED.add(r["rid"])
            store[subj]["sebenar"].append({"src": src_url, "title": src_title, "rows": real})
    if rows:
        store[subj][typ].append({"src": src_url, "title": src_title, "rows": rows})

# 1) subject-specific pages
for url, p in pages.items():
    title = p["title"]
    if MULTI(title, url): continue
    subj = match_subject(title)
    if not subj:
        if p["groups"] or True: info_links.append((title, url))
        continue
    typ = classify(title)
    if sum(len(g["links"]) for g in p["groups"]) == 0:
        articles[subj][typ].append((title, url)); continue
    add_rows(subj, typ, url, title, p["groups"])
    if sum(len(g["links"]) for g in p["groups"]) <= 1 and not store[subj][typ]:
        pass

# 2) multi-subject pages: split groups by heading subject
for url, p in pages.items():
    title = p["title"]
    if not MULTI(title, url): continue
    typ = "sebenar" if "sebenar" in title.lower() else ("amali" if re.search(r"amali|uas", title.lower()) else "percubaan")
    by = defaultdict(list)
    for g in p["groups"]:
        s = match_subject(g["h2"]) or match_subject(g["h3"]) or (match_subject(g["label"]) if typ != "percubaan" else None)
        if typ == "amali": s = match_subject(g["h2"] + " " + g["h3"] + " " + g["ctx"] + " " + g["label"]) or "sains"
        if s: by[s].append(g)
    for s, gs in by.items():
        add_rows(s, typ, url, title, gs)

# 3) hub page groups (direct links under each subject heading)
for g in hub["groups"]:
    s = match_subject(g["h2"])
    if not s: continue
    typ = classify_group(" ".join([g["ctx"], g["label"]] + [l["t"] for l in g["links"][:1]]), "lain")
    add_rows(s, typ, "https://www.bumigemilang.com/soalan-percubaan-spm/", hub["title"], [g])

# 4) the owner's own papers (added in /admin → "Kertas sendiri", stored in Cloudflare KV). Shown first in their year.
def own_kind(t):
    t = t.lower()
    if re.match(r"(jawapan|skema|answer|marking)", t): return "ans"
    if re.match(r"(kertas|paper|soalan)", t): return "paper"
    return "doc"

def load_custom():
    cache = os.path.join(ROOT, "data", "custom-rows.json")
    try:
        import urllib.request
        req = urllib.request.Request(CFG.get("site_url", "").rstrip("/") + "/custom-rows.json",
                                     headers={"User-Agent": "Mozilla/5.0 (compatible; spmtrial-build/1.0; +https://spmtrial.com)", "Cache-Control": "no-cache"})
        rows = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8"))
        json.dump(rows, open(cache, "w", encoding="utf-8"), ensure_ascii=False)
        return rows
    except Exception as e:
        print("  own papers: could not fetch (%s) — using cache" % e)
        return json.load(open(cache, encoding="utf-8")) if os.path.exists(cache) else []

OWN = json.load(open(os.environ["OWN_FILE"], encoding="utf-8")) if os.environ.get("OWN_FILE") else (load_custom() if CFG.get("site_url") and not os.environ.get("NO_CUSTOM") else [])  # OWN_FILE: local testing
for c in OWN:
    if not c.get("on", True) or c.get("s") not in SUBJ or c.get("t") not in TYPES: continue
    links = []
    for l in c.get("links", []):
        u = clean_url(l["u"])
        if u in seen[c["s"]]: continue
        seen[c["s"]].add(u)
        links.append({"t": l["t"], "u": u, "k": own_kind(l["t"])})
    if not links: continue
    st = c.get("st") or (find_state(c.get("label", "")) if c["t"] in ("percubaan", "amali") else None)
    row = {"rid": c["id"], "src": CFG.get("site_url", "") + "/", "typ": c["t"], "subj": c["s"], "h2": "", "h3": "", "ctx": "",
           "label": c.get("label") or st or "Kertas", "year": c.get("y"), "state": st or None, "links": links, "own": True}
    store[c["s"]][c["t"]].insert(0, {"src": row["src"], "title": "Koleksi " + CFG.get("site_name", "SPMTrial"), "rows": [row]})
print("own papers:", sum(1 for c in OWN if c.get("on", True)))

# ---------------------------------------------------------------- stats
def count_links(subj, typ=None):
    ts = [typ] if typ else store[subj].keys()
    return sum(len(r["links"]) for t in ts for b in store[subj].get(t, []) for r in b["rows"])

subjects_live = [s for s in SUBJECTS if count_links(s[0]) or any(articles[s[0]].values())]
TOTAL = sum(count_links(s[0]) for s in subjects_live)
trial_years = sorted({r["year"] for s in store for b in store[s].get("percubaan", []) for r in b["rows"] if r["year"]}, reverse=True)
trial_years = [y for y in trial_years if 2015 <= y <= datetime.date.today().year + 1]

# ---------------------------------------------------------------- templates
CSS = open(os.path.join(os.path.dirname(__file__), "style.css"), encoding="utf-8").read()
JS = open(os.path.join(os.path.dirname(__file__), "app.js"), encoding="utf-8").read()

def jsonld(obj):
    return '<script type="application/ld+json">%s</script>' % json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")

ORG = {"@type": "Organization", "@id": SITE_URL + "/#org", "name": SITE_NAME, "url": SITE_URL + "/"}
WEB = {"@type": "WebSite", "@id": SITE_URL + "/#web", "name": SITE_NAME, "url": SITE_URL + "/"}

def item_list(items):
    """ItemList for things that are visible on the page: [(name, url path or #anchor on this site)]."""
    return {"@type": "ItemList", "numberOfItems": len(items),
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "url": SITE_URL + u} for i, (n, u) in enumerate(items)]}

def breadcrumb_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE_URL + u} for i, (n, u) in enumerate(items)]}

def faq_ld(faqs):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub("<[^>]+>", "", a)}} for q, a in faqs]}

NEW_DATES = {}
PROMO = '<div class="promo" id="promo"><div id="sup-strip"></div><div id="spx" class="spx"></div><div id="cmx"></div></div>'

def place_promo(path, body):
    """Sponsor + community boxes come after the first block of papers (home: after the state links)."""
    if path == "/": return body.replace("<!--promo-->", PROMO, 1)
    i = body.find('<details class="yr"')
    j = body.find("</details>", i) if i >= 0 else -1
    if j < 0: return body + "\n" + PROMO
    j += len("</details>")
    return body[:j] + "\n" + PROMO + body[j:]

ALT_LANG = [("ms", "/"), ("zh-Hans", "/zh/"), ("en", "/en/"), ("x-default", "/")]   # home page in each language (pages_lang.py)
LANG_UI = {
    "/zh/": {"lang": "zh-Hans", "og": "zh_CN", "skip": "跳到内容", "ph": "搜索试卷，例如 kimia 2026 johor", "nav": ("科目", "预考卷", "历年真题"),
             "foot": "公开分享的 SPM 试卷链接目录。文件由原主人存放，我们只整理链接。试卷版权属于作者、学校或教育局。", "upd": "更新日期",
             "links": (("/", "首页（马来文）"), ("/cari/", "搜索"), ("/cetak/", "打印服务"), ("/hubungi/", "联系我们"), ("/privasi/", "隐私政策"), ("/en/", "English"))},
    "/en/": {"lang": "en", "og": "en_US", "skip": "Skip to content", "ph": "Search, e.g. kimia 2026 johor", "nav": ("Subjects", "Trials", "Past-year papers"),
             "foot": "A directory of publicly shared SPM paper links. Files are hosted by their owners; we only organise the links. Copyright belongs to the authors, schools or education departments.", "upd": "Updated",
             "links": (("/", "Home (Malay)"), ("/cari/", "Search"), ("/cetak/", "Print service"), ("/hubungi/", "Contact"), ("/privasi/", "Privacy policy"), ("/zh/", "中文"))},
}

def localize(path, doc):
    """Menu, search box and footer of a /zh/ or /en/ page in its own language."""
    u = LANG_UI[path]
    def one(pat, new):
        nonlocal doc
        doc, k = re.subn(pat, lambda m: new, doc, count=1, flags=re.S)
        if k != 1: raise SystemExit(f"localize {path}: pattern not found: {pat}")
    one('<html lang="ms">', f'<html lang="{u["lang"]}">')
    one('content="ms_MY"', f'content="{u["og"]}"')
    one("Langkau ke kandungan", u["skip"])
    one(r'placeholder="[^"]*" aria-label="Cari bahan SPM"', f'placeholder="{E(u["ph"])}" aria-label="{E(u["ph"])}"')
    y = trial_years[0]
    one(r'<nav class="topnav".*?</nav>', f'<nav class="topnav"><a href="/#subjek">{u["nav"][0]}</a><a href="/soalan-percubaan-spm-{y}/">{u["nav"][1]} {y}</a><a href="/soalan-sebenar-spm/">{u["nav"][2]}</a></nav>')
    one(r'<footer class="foot">.*?</footer>', f'<footer class="foot"><div class="wrap"><p><strong>{E(SITE_NAME)}</strong> — {u["foot"]}</p><p class="muted">{u["upd"]}: {TODAY}</p><p class="muted">'
        + " · ".join(f'<a href="{h}">{t}</a>' for h, t in u["links"]) + "</p></div></footer>")
    one('<div id="sup-card"></div>', "")
    return doc

def page(path, title, desc, body, crumbs=None, lds=(), keywords="", noindex=False):
    canon = SITE_URL + path
    sig = hashlib.sha1(json.dumps([title, desc, body, list(lds)], ensure_ascii=False).encode("utf-8")).hexdigest()[:12]
    old = PAGE_DATES.get(path)
    pdate = old[1] if old and old[0] == sig else REAL_TODAY
    PAGE_DATES[path] = NEW_DATES[path] = [sig, pdate]
    if path not in LANG_UI: body = place_promo(path, body)
    crumbs_html = ""
    if crumbs:
        crumbs_html = '<nav class="crumbs" aria-label="Breadcrumb"><ol>' + "".join(
            ('<li><a href="%s">%s</a></li>' % (E(u), E(n))) if i < len(crumbs) - 1 else '<li aria-current="page">%s</li>' % E(n)
            for i, (n, u) in enumerate(crumbs)) + "</ol></nav>"
        lds = list(lds) + [breadcrumb_ld(crumbs)]
    doc = f"""<!doctype html>
<html lang="ms">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
{'<meta name="keywords" content="%s">' % E(keywords) if keywords else ''}
<link rel="canonical" href="{E(canon)}">
{"".join(f'<link rel="alternate" hreflang="{h}" href="{SITE_URL}{u}">' for h, u in ALT_LANG) if path == "/" or path in LANG_UI else ""}
<meta name="robots" content="{"noindex,follow" if noindex else "index,follow,max-image-preview:large"}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{E(SITE_NAME)}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{E(canon)}">
<meta property="og:locale" content="ms_MY">
<meta property="og:image" content="{E(SITE_URL)}/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{E(SITE_NAME)} — Soalan Percubaan SPM + Skema Jawapan">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{E(SITE_URL)}/og.png">
<meta name="theme-color" content="#0f766e">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png">
<link rel="apple-touch-icon" href="/icon-180.png">
<style>{CSS}</style>
{('<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=%s" crossorigin="anonymous"></script>' % E(AD_CLIENT)) if AD_CLIENT else ''}
{('<meta name="google-adsense-account" content="%s">' % E(AD_CLIENT)) if AD_CLIENT else ''}
{('<meta name="google-site-verification" content="%s">' % E(GSC)) if GSC else ''}
{('<meta name="msvalidate.01" content="%s">' % E(CFG.get("bing_verification", ""))) if CFG.get("bing_verification") else ''}
{('<script async src="https://www.googletagmanager.com/gtag/js?id=%s"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}gtag("js",new Date());gtag("config","%s");</script>' % (E(GA4), E(GA4))) if GA4 else ''}
{''.join(jsonld(x) for x in lds)}
</head>
<body data-pg="{'home' if path == '/' else ('s:' + path.split('/')[2]) if path.startswith('/spm/') and path.count('/') >= 3 else 'other'}">
<a class="skip" href="#main">Langkau ke kandungan</a>
<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="/"><span class="logo">SPM</span><span>{E(SITE_NAME)}</span></a>
    <form class="hsearch" action="/cari/" role="search">
      <input type="search" name="q" placeholder="Cari: kimia {trial_years[0]} johor, nota sejarah bab 3…" aria-label="Cari bahan SPM">
    </form>
    <nav class="topnav" aria-label="Utama">
      <a href="/#subjek">Subjek</a>
      <a href="/soalan-percubaan-spm-{trial_years[0]}/">Percubaan {trial_years[0]}</a>
      <a href="/soalan-sebenar-spm/">Soalan Sebenar</a>
    </nav>
  </div>
</header>
<main id="main" class="wrap">
{crumbs_html}
{body}
<div id="sup-card"></div>
</main>
<footer class="foot">
  <div class="wrap">
    <p><strong>{E(SITE_NAME)}</strong> — direktori pautan bahan SPM (soalan percubaan, soalan sebenar, nota, buku teks) yang dikongsi secara awam. Semua fail dihoskan oleh pemilik asal (kebanyakannya Google Drive); kami hanya menyusun pautan supaya lebih mudah dicari.</p>
    <p class="muted">Hak cipta bahan milik penulis / sekolah / jabatan pendidikan berkenaan. Dikemas kini {TODAY}.</p>
    <p class="muted">Pautan rosak atau label salah? <a data-lapor href="mailto:{E(CONTACT)}?subject={urllib.parse.quote('Lapor pautan: ' + path)}&amp;body={urllib.parse.quote('Halaman: ' + canon + chr(10) + 'Kertas (subjek, tahun, negeri): ' + chr(10) + 'Masalah: ')}">Lapor melalui e-mel</a>.</p>
    <p class="muted"><a href="/">Utama</a> · <a href="/cari/">Cari</a> · <a href="/panduan-trial-spm/">Panduan Trial SPM</a> · <a href="/kongsi/">Kongsi Kertas</a> · <a href="/cetak/">🖨 Servis Cetak</a> · <a href="/soalan-sebenar-spm/">Soalan Sebenar SPM</a> · <a href="/tentang/">Tentang Kami</a> · <a href="/hubungi/">Hubungi</a> · <a href="/privasi/">Dasar Privasi</a> · <a href="/sitemap.xml">Sitemap</a> · <a href="/zh/" hreflang="zh-Hans" lang="zh-Hans">中文</a> · <a href="/en/" hreflang="en" lang="en">English</a></p>
  </div>
</footer>
<script>{JS}</script>
</body>
</html>"""
    if path in LANG_UI: doc = localize(path, doc)
    if BASE:
        doc = doc.replace('href="/', 'href="%s/' % BASE).replace('action="/', 'action="%s/' % BASE)
    doc = doc.replace(TODAY, pdate).replace(CHECKED, CHECKED_DAY)
    doc = doc.replace("<script>(function(){", '<script>window.BASE=%s;window.CONTACT=%s;(function(){' % (json.dumps(BASE), json.dumps(CONTACT)), 1)
    fp = os.path.join(OUT, path.strip("/"), "index.html") if path.endswith("/") else os.path.join(OUT, path.strip("/"))
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    open(fp, "w", encoding="utf-8").write(doc)
    if not noindex: SITEMAP.append(path)
    _ad_count[0] = 0   # next page starts fresh

SITEMAP = []

AD_MAX_PER_PAGE = 6
_ad_count = [0]

def ad(pos):
    """One ad unit. pos: top | incontent | infeed | bottom.
    - With adsense_client + a slot id: a fixed responsive unit at this exact spot.
    - With adsense_client only: an empty marker; Google Auto Ads decides placement.
    - AD_PREVIEW: grey placeholder boxes so you can see the layout before AdSense approval."""
    if _ad_count[0] >= AD_MAX_PER_PAGE and pos != "bottom": return ""
    _ad_count[0] += 1
    slot = AD_SLOTS.get(pos, "")
    fmt = 'data-ad-format="fluid" data-ad-layout-key="-fb+5w+4e-db+86"' if pos == "infeed" and slot else 'data-ad-format="auto" data-full-width-responsive="true"'
    if AD_CLIENT and slot:
        return ('<div class="ad ad-%s"><span class="adl">Iklan</span><ins class="adsbygoogle" style="display:block" data-ad-client="%s" data-ad-slot="%s" %s></ins>'
                '<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></div>') % (pos, E(AD_CLIENT), E(slot), fmt)
    if AD_PREVIEW:
        return '<div class="ad ad-%s ad-ph"><span class="adl">Iklan</span><div>Ruang iklan Google — %s</div></div>' % (pos, pos)
    return ""

def chips(links):
    out = []
    for l in links:
        out.append('<a class="c c-%s" href="%s" target="_blank" rel="noopener nofollow" title="%s">%s</a>' % (
            l["k"], E(l["u"]), E(l.get("full") or l["t"]), E(l["t"])))
    return "".join(out)

# ---- tidy layout: chapter table / aligned grid -------------------------------
CHAP_RE = re.compile(r"(?:\b(?:T|Tingkatan|Form|F)\s*([45])\b[\s,–-]*)?\b(?:Bab|Chapter|Topik|Topic|Unit)\s*(\d{1,2})\b", re.I)
FORM_RE = re.compile(r"\b(?:T|Tingkatan|Form|F)\s*([45])\b", re.I)
ROLE_WORDS = r"soalan|skema(?: jawapan)?|jawapan(?: lengkap)?|answers?|questions?|full solutions?|nota|notes"
SUBJ_WORDS = sorted({w for s in SUBJECTS for w in (s[1], s[2])} | {"KSSM", "SPM"}, key=len, reverse=True)

def _clean(s):
    s = re.sub(r"\[\d+\]", "", s)
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"\s{2,}", " ", s)
    return s.strip(" -–:,.;|")

def _strip_ctx(s):
    for w in SUBJ_WORDS:
        s = re.sub(r"\b" + re.escape(w) + r"\b", "", s, flags=re.I)
    s = re.sub(r"\b(?:Tingkatan|Form|T|F)\s*[45]\b", "", s, flags=re.I)
    return _clean(s)

def _topic(text, m):
    after = text[m.end():]
    after = re.sub(r"\((?:%s)\)" % ROLE_WORDS, "", after, flags=re.I)
    after = re.sub(r"[-–:]\s*(?:%s)\s*$" % ROLE_WORDS, "", after, flags=re.I)
    after = re.sub(r"\(.*?\)|\[.*?\]", "", after)
    after = re.sub(r"^\s*(?:%s)\b" % ROLE_WORDS, "", after, flags=re.I)
    after = _strip_ctx(after)
    after = _clean(re.sub(r"^\+\s*", "", after))
    if re.fullmatch(r"(?:\+|&|dan|%s|\s)*" % ROLE_WORDS, after, flags=re.I): return ""
    return after if re.search(r"[A-Za-z]{3}", after) and len(after) <= 45 else ""

def _short(text, m, topic, kind):
    s = text[:m.start()] + " " + text[m.end():]
    if topic: s = re.sub(re.escape(topic), "", s, flags=re.I)
    s = _strip_ctx(s)
    s = re.sub(r"^\((%s)\)" % ROLE_WORDS, r"\1", s, flags=re.I)
    s = _clean(s)
    if not s:
        s = {"ans": "Jawapan", "paper": "Soalan", "quiz": "Kuiz"}.get(kind, "Buka")
    return s[:1].upper() + s[1:]

def common_prefix_strip(links):
    texts = [l["t"] for l in links]
    if len(texts) < 3: return links
    words = [t.split() for t in texts]
    n = 0
    while all(len(w) > n + 1 for w in words) and len({w[n].lower() for w in words}) == 1: n += 1
    if n < 2: return links
    return [dict(l, t=_clean(" ".join(w[n:])) or l["t"], full=l["t"]) for l, w in zip(links, words)]

def shorten_grid(links, chap_m=None):
    out = []
    for l in links:
        t = l["t"]
        if chap_m:
            t = re.sub(r"\b(?:Bab|Chapter|Topik)\s*%s\b" % chap_m.group(2), "", t, flags=re.I)
            tp = _topic(chap_m.string, chap_m)
            if tp and len(_clean(re.sub(re.escape(tp), "", t, flags=re.I))) >= 3:
                t = re.sub(re.escape(tp), "", t, flags=re.I)
            t = re.sub(r"^\s*\((%s)\)" % ROLE_WORDS, r"\1", _clean(t), flags=re.I)
        t = _strip_ctx(t)
        out.append(dict(l, t=t if len(t) >= 3 else l["t"], full=l["t"]))
    seen = defaultdict(int)
    for o in out: seen[o["t"].lower()] += 1
    out = [o if seen[o["t"].lower()] == 1 else dict(o, t=_clean(re.sub(r"\[\d+\]", "", o["full"]))) for o in out]
    return common_prefix_strip(out) if not chap_m else out

def layout(r):
    """Return ('inline', links) | ('grid', links) | ('chap', [(key, topic, links)], rest)."""
    links = r["links"]
    ms = [CHAP_RE.search(l["t"]) if len(CHAP_RE.findall(l["t"])) == 1 else None for l in links]
    hit = [m for m in ms if m]
    _rt = " ".join([r["label"], r["ctx"], r["h3"] if not r["label"] else ""])
    single = CHAP_RE.search(_rt) if len(CHAP_RE.findall(_rt)) == 1 else None   # row is already about one chapter
    if not single and len(links) >= 4 and len(hit) >= 0.7 * len(links) and len({int(m.group(2)) for m in hit}) >= 2:
        row_form = FORM_RE.search(r["label"] + " " + r["ctx"])
        chaps = OrderedDict(); rest = []
        for l, m in zip(links, ms):
            if not m: rest.append(l); continue
            form = m.group(1) or (FORM_RE.search(l["t"]).group(1) if FORM_RE.search(l["t"]) else None)
            key = ((form if not row_form else None), int(m.group(2)))
            chaps.setdefault(key, []).append((l, m))
        fs = {k[0] for k in chaps} - {None}
        if len(fs) == 1:   # merge "Bab 1" with "T5 Bab 1" when only one form is present
            f1 = fs.pop(); merged = OrderedDict()
            for k, v in chaps.items(): merged.setdefault((f1, k[1]), []).extend(v)
            chaps = merged
            if row_form: chaps = OrderedDict(((None, k[1]), v) for k, v in chaps.items())
        out = []
        forms = {k[0] for k in chaps}
        for key, items in chaps.items():
            topics = [t for t in (_topic(l["t"], m) for l, m in items) if t]
            topic = sorted(topics, key=lambda t: (-topics.count(t), len(t)))[0] if topics else ""
            name = ("T%s " % key[0] if key[0] and len(forms) > 1 or (key[0] and not row_form) else "") + "Bab %d" % key[1]
            short = [dict(l, t=_short(l["t"], m, topic, l["k"]), full=l["t"]) for l, m in items]
            if any(x["k"] == "ans" for x in short):
                short = [dict(x, t="Soalan", k="paper") if x["t"] == "Buka" else x for x in short]
            short.sort(key=lambda x: {"paper": 0, "doc": 1, "ans": 2, "quiz": 3}[x["k"]])
            out.append((name, topic, short))
        return ("chap", out, shorten_grid(rest) if rest else [])
    if len(links) >= 5 or any(len(l["t"]) > 40 for l in links):
        return ("grid", shorten_grid(links, single))
    return ("inline", links)

def links_html(r):
    lay = layout(r)
    if lay[0] == "inline":
        lost = ""
        if r.get("gone") and not any(l["k"] == "paper" for l in r["links"]):
            lost = '<span class="lost">%s telah dipadam oleh pemiliknya</span>' % ("Kertas soalan" if r["links"] else "Fail")
        return '<div class="rc">%s%s</div>' % (chips(lay[1]), lost)
    if lay[0] == "grid":
        return '<div class="rc rc-grid">%s</div>' % chips(lay[1])
    rows = "".join('<div class="ch"><div class="chn"><b>%s</b>%s</div><div class="chl">%s</div></div>' % (
        E(n), (" " + E(t)) if t else "", chips(ls)) for n, t, ls in lay[1])
    rest = ('<div class="rc rc-grid">%s</div>' % chips(lay[2])) if lay[2] else ""
    return '<div class="rc rc-chap">%s%s</div>' % (rows, rest)

def layout_json(r):
    lay = layout(r)
    pack = lambda ls: [[l["t"], l["u"], l["k"]] for l in ls]
    if lay[0] == "chap":
        return ["c", [[n, t, pack(ls)] for n, t, ls in lay[1]], pack(lay[2])]
    return [lay[0][0], pack(lay[1])]

def allite_links(r):
    q = QUIZ.get(r.get("rid", ""), {})
    out = []
    for k, name in (("k1", "Allite K1 Online Quiz"), ("k2", "Allite K2 Online Quiz")):
        u = (q.get(k) or "").strip()
        if u.startswith("http"): out.append({"t": name, "u": u, "k": "allite"})
    for k, name in (("s1", "K1 Step-by-step"), ("s2", "K2 Step-by-step")):
        u = (q.get(k) or "").strip()
        if u.startswith("http"): out.append({"t": name, "u": u, "k": "allite c-step"})
    return out

def is_set(r):
    """A real paper set: has a question paper, alone or in one file with its answers ("Kertas 1, 2 + Jawapan").
    Not a set: answers only, Google Form quizzes, tips / notes rows that sit among the papers."""
    return any(l["k"] == "paper" or (l["k"] == "ans" and re.match(r"^(?:Kertas|Paper|Soalan)\b", l["t"], re.I)) for l in r["links"])

PAPER_NO = re.compile(r"\b(?:Kertas|Paper|K|P)\s*([1-5](?:(?:\s*(?:,|&|dan|\+|/)\s*|\s+)(?:Kertas|Paper|K|P)?\s*[1-5]\b)*)", re.I)
def _nos(t): return {int(x) for m in PAPER_NO.findall(t) for x in re.findall(r"[1-5]", m)}
def paper_facts(r):
    """What a trial row holds, read from its own buttons: (paper numbers, answer status, numbers with a scheme).
    Status: lengkap = every paper has a scheme · sebahagian = only some · ada = a scheme without a paper number · tiada = none."""
    ps, an, loose = set(), set(), False
    for l in r["links"]:
        t = l.get("full") or l["t"]
        if l["k"] == "paper" or (l["k"] == "ans" and re.match(r"^(?:Kertas|Paper|Soalan)\b", t, re.I)): ps |= _nos(t)
        if l["k"] == "ans":
            n = _nos(t); an |= n; loose = loose or not n
    st = "tiada" if not an and not loose else "ada" if loose or not ps else "lengkap" if ps <= an else "sebahagian"
    return sorted(ps), st, sorted(an)

def paper_name(r, name, disp):
    """The full name of a trial set, in words a student searches: (name, papers)."""
    ps, st, an = paper_facts(r)
    k = "Kertas " + ", ".join(map(str, ps)) if ps else "Kertas soalan"
    k += {"tiada": " (tiada skema)", "sebahagian": " + skema jawapan K" + ", K".join(map(str, [x for x in an if x in ps])) + " sahaja"}.get(st, " + skema jawapan")
    if st == "sebahagian" and not [x for x in an if x in ps]: k = k.split(" + ")[0] + " + skema jawapan"
    return f"Percubaan SPM {name} {r['year']}" + (f" {disp}" if disp else ""), k

TRIAL = set()   # rows that are a real trial set with a year
_twin = {}
def mark_twins():
    g = defaultdict(list)
    for s_ in store:
        for b in store[s_].get("percubaan", []):
            for r in b["rows"]:
                if r["year"] and r.get("rid") and is_set(r) and not re.match(r"\s*koleksi\b", r["label"] or "", re.I) and (r["state"] or not re.search(r"\b(?:koleksi|bab|topik|modul|tingkatan|t[45])\b", f'{r["label"]} {r["ctx"]}', re.I)): TRIAL.add(r["rid"])   # collections by topic are not a trial set
                lab = (r["label"] or r["ctx"] or "").strip(" :").lower()
                if lab and r["year"]: g[(s_, r["year"], r["ctx"], lab)].append(r)
    for rs in g.values():
        if len(rs) > 1:
            for i, r in enumerate(rs, 1): _twin[r["rid"]] = f" ({i} daripada {len(rs)})"
mark_twins()

def row_html(r, subj, year_ctx=None, show_label=None):
    label = show_label if show_label is not None else (r["label"] or r["ctx"] or r["h3"] or r["h2"])
    label = label.strip(" :")
    disp = strip_label(label, subj, year_ctx) if year_ctx else label
    if disp: disp += _twin.get(r.get("rid"), "")
    attrs = ' data-y="%s" data-s="%s"' % (r["year"] or "", E(r["state"] or "")) + (' data-own="1"' if r.get("own") else "")
    lh = links_html(r)
    al = allite_links(r)
    if al:   # same line as the paper buttons: insert inside the buttons container
        lh = lh[:-len("</div>")] + chips(al) + "</div>"
    sub = ""
    if r.get("rid") in TRIAL:   # the full name in plain sight, and on every button for screen readers
        full, k = paper_name(r, SUBJ[subj][1], strip_label(label, subj, r["year"]) + _twin.get(r.get("rid"), ""))
        sub = f'<small>Percubaan SPM {E(SUBJ[subj][1])} {r["year"]} · {E(k)}</small>'
        lh = re.sub(r'(<a class="c c-(?:paper|ans)"[^>]*? title="([^"]*)")>([^<]*)<', lambda m: f'{m.group(1)} aria-label="{m.group(3)} — {E(full)}">{m.group(3)}<', lh)
    return '<div class="row" id="r-%s"%s><div class="rl" title="%s">%s%s</div>%s</div>' % (
        E(r.get("rid", "")), attrs, E(label), E(disp) if disp else "&nbsp;", sub, lh)

def render_generic(blocks, subj):
    """Render blocks from source pages: heading per source, sub-heading per h2/h3/ctx change."""
    out = []
    for bi, b in enumerate(blocks):
        out.append('<div class="src"><h3>%s</h3>' % E(re.sub(r"[~_%]+$|\s*\[\d\]$|\(PU\)$", "", b["title"]).strip()))
        last = None
        for r in b["rows"]:
            sub = " › ".join(x for x in [r["h2"] if r["h2"] != b["title"] else "", r["h3"], r["ctx"]] if x)
            sub = re.sub(r"\s+", " ", sub)
            if sub and sub != last:
                out.append('<h4 class="sub">%s</h4>' % E(sub)); last = sub
            out.append(row_html(r, subj))
        out.append('</div>')
        if (bi + 1) % 3 == 0 and bi + 1 < len(blocks): out.append(ad("incontent"))
    return "".join(out)

def render_by_year(blocks, subj, typ):
    by = defaultdict(list)
    for b in blocks:
        for r in b["rows"]:
            by[r["year"] or 0].append(r)
    out = []
    years = sorted(by, reverse=True)
    for i, y in enumerate(years):
        rows = by[y]
        n = sum(len(r["links"]) for r in rows)
        yname = ("SPM %d" % y) if y else "Tahun lain / koleksi"
        out.append('<details class="yr" data-year="%s"%s><summary><span>%s %s</span><em>%d pautan</em></summary><div class="rows">' % (
            y or "", " open" if i < 2 else "", E(TYPES[typ][0]), yname, n))
        last = None
        for ri, r in enumerate(rows):
            if r["ctx"] and r["ctx"] != last and not find_state(r["ctx"]) and not re.match(r"^\d{4}\b", r["ctx"]):
                out.append('<h4 class="sub">%s</h4>' % E(r["ctx"])); last = r["ctx"]
            out.append(row_html(r, subj, year_ctx=y or None))
            if i == 0 and ri == 11 and len(rows) > 16: out.append(ad("infeed"))
        if DEAD_YEAR[(subj, y)] and typ == "percubaan":
            out.append(f'<p class="srcl muted">{DEAD_YEAR[(subj, y)]} fail tahun ini tidak dipaparkan kerana telah dipadam oleh pemilik asalnya. Ada salinannya? <a href="/kongsi/">Kongsi di sini</a>.</p>')
        out.append("</div></details>")
        if i == 0 and len(years) > 1: out.append(ad("incontent"))
    srcs = OrderedDict((b["src"], 1) for b in blocks)
    return "".join(out)

# ---------------------------------------------------------------- build
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)
search_index = []


SCI = {"biologi", "fizik", "kimia", "sains", "sains-tambahan", "sains-komputer", "sains-sukan", "srt"}
MATH = {"matematik", "addmath"}
LANG_ESSAY = {"bm", "bi", "bahasa-cina", "bahasa-tamil", "bahasa-arab", "bahasa-iban", "est", "kmk", "kesusasteraan-cina", "kesusasteraan-tamil"}
HUM = {"sejarah", "geografi", "ekonomi", "perniagaan", "prinsip-perakaunan", "pendidikan-moral", "pendidikan-islam", "tasawwur-islam"}

def trial_stats(slug):
    """Facts computed from the links themselves (so they are always true): latest year, sets, states, answer coverage, papers."""
    rows = [r for b in store[slug].get("percubaan", []) for r in b["rows"]]
    rows = [r for r in rows if is_set(r)]
    yrs = sorted({r["year"] for r in rows if r["year"]}, reverse=True)
    if not yrs: return None
    y = yrs[0]
    ry = [r for r in rows if r["year"] == y]
    st = Counter(r["state"] for r in ry if r["state"])
    with_ans = sum(1 for r in ry if any(l["k"] == "ans" for l in r["links"]))
    papers = Counter()
    for r in rows:
        for l in r["links"]:
            m = re.match(r"^(?:Kertas|Paper)\s*([123])\b", l["t"], re.I)
            if m and l["k"] == "paper": papers["Kertas " + m.group(1)] += 1
    return {"y": y, "yrs": yrs, "sets_y": len(ry), "sets_all": len(rows), "states_y": st, "ans_y": with_ans, "papers": papers}

try:
    PC = json.load(open(os.path.join(ROOT, "data", "pagecount.json"), encoding="utf-8"))
except Exception:
    PC = {}
_did = re.compile(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:.*&)?id=)([\w-]{20,})")

def _pages(u):
    m = _did.search(u or "")
    return PC.get(m.group(1), {}).get("p") if m else None

_BAB = re.compile(r"^(?:Bab|Chapter|Tema)\s*(\d{1,2})\s*[:.\-–]?\s*(.*)$", re.I)
_FORM = re.compile(r"Tingkatan\s*([45])|\bT([45])\b|Form\s*([45])", re.I)

def topic_list(slug, name):
    """Chapters (Bab) of Tingkatan 4 and 5, taken from the notes / textbook rows of this subject."""
    seen = {}
    for t in ("nota", "bukuteks", "latihan"):
        for b in store[slug].get(t, []):
            for r in b["rows"]:
                for txt in [r["label"]] + [l["t"] for l in r["links"][:1]]:
                    m = _BAB.match((txt or "").strip())
                    if not m or not m.group(2) or len(m.group(2)) > 70: continue
                    ctx = " ".join([r["label"], r["ctx"], r["h3"], r["h2"], b["title"]] + [l["t"] for l in r["links"][:3]])
                    f = _FORM.search(ctx)
                    form = next((g for g in (f.groups() if f else ()) if g), None)
                    if not form: continue
                    title = re.sub(r"\s*[\(\[].*$", "", m.group(2)).strip(" -–:")
                    if len(title) < 3 or re.search(r"soalan|jawapan|skema|nota|modul", title, re.I): continue
                    seen.setdefault((form, int(m.group(1))), title)
    if len(seen) < 4: return ""
    cols = []
    for form in ("4", "5"):
        ch = sorted((n, tt) for (f_, n), tt in seen.items() if f_ == form)
        if ch:
            cols.append(f'<div><h3>Tingkatan {form}</h3><ol>' + "".join(f'<li value="{n}">{E(tt)}</li>' for n, tt in ch) + "</ol></div>")
    return (f'<section class="sec topics" id="topik"><h2>Topik SPM {E(name)}: Tingkatan 4 &amp; 5</h2>'
            f'<p>Soalan SPM {E(name)} diambil daripada sukatan KSSM Tingkatan 4 dan 5. Senarai bab di bawah disusun daripada nota dan buku teks '
            f'dalam halaman ini — gunakannya sebagai senarai semak ulang kaji, dan cari bab yang sama dalam kertas percubaan.</p>'
            f'<div class="tcols">{"".join(cols)}</div></section>')

try:
    TOPICS = json.load(open(os.path.join(ROOT, "data", "topics.json"), encoding="utf-8"))   # made by scripts/topics.py
except Exception:
    TOPICS = {}

try:
    FMT = json.load(open(os.path.join(ROOT, "data", "exam-format.json"), encoding="utf-8"))
except Exception:
    FMT = {}

def exam_format(slug, name):
    """Paper format + tips, read from real trial paper covers; shown only once checked ("ok": true in data/exam-format.json)."""
    f = FMT.get(slug)
    if not isinstance(f, dict) or not f.get("ok"): return ""
    cards = "".join(
        f'<div class="fmt-p"><h3>{E(p["k"])}</h3><p class="muted">{E(p["masa"])} · {p["markah"]} markah</p><ul>'
        + "".join(f'<li><b>{E(b[0])}</b> ({E(b[1])}) — {E(b[2])}</li>' for b in p["bah"]) + "</ul></div>" for p in f["papers"])
    tips = "".join(f"<li>{E(t)}</li>" for t in f.get("tips", []))
    return (f'<section class="sec fmt" id="format"><h2>Format peperiksaan SPM {E(name)}</h2>'
            f'<p>Format di bawah disemak daripada kertas percubaan SPM terkini yang mengikut format KSSM.</p>'
            f'<div class="fmt-g">{cards}</div>' + (f'<h3>Tip menjawab</h3><ul>{tips}</ul>' if tips else "") + '</section>')

def topic_freq(slug, name):
    """Share of trial question pages per KSSM chapter (scripts/topics.py: each question page goes to the chapter it mentions most)."""
    if slug == "sejarah": return ""   # withdrawn 27 Dec 2026: keywords miss whole chapters (T5 B10 came out as 0%, yet Kertas 2 Q9 is usually from it)
    t = TOPICS.get(slug)
    if not t or t.get("read", 0) < 5 or len(t["ch"][0]) < 6: return ""
    n = t["read"]
    tot = sum(c[5] for c in t["ch"]) or 1
    ch = sorted(t["ch"], key=lambda c: (-c[5], -c[4]))
    mx = max(c[5] for c in ch) or 1
    pct = lambda c: round(100 * c[5] / tot)
    li = "".join(
        f'<li><span class="tf-n">T{c[0]} Bab {c[1]}</span><span class="tf-t">{E(c[2])}</span>'
        f'<span class="tf-bar"><i style="width:{round(100 * c[5] / mx)}%"></i></span><span class="tf-v">{pct(c)}%</span></li>' for c in ch)
    top = ch[:5]
    lead = (f"Kami membaca <b>{n}</b> set kertas soalan percubaan SPM {t['y']} {E(name)} (Kertas 1 dan 2, tanpa skema) daripada pelbagai negeri, "
            f"lalu mengira bab yang disoal pada setiap halaman soalan. Lima bab dengan bahagian soalan terbesar: <b>"
            + ", ".join(f"{E(c[2])} ({pct(c)}%)" for c in top) + "</b>. ")
    lead += "Semua bab tetap perlu diulang kaji — peratus ini hanya menunjukkan di mana tumpuan kertas percubaan tahun ini. "
    return (f'<section class="sec tfreq" id="topik-kerap"><h2>Topik paling kerap dalam Trial SPM {t["y"]} {E(name)}</h2>'
            f'<p>{lead}</p><ol class="tf">{li}</ol>'
            f'<p class="muted">Kaedah: teks setiap kertas dibaca (kertas imbasan dibaca dengan OCR); setiap halaman soalan diberikan kepada bab KSSM '
            f'yang kata kuncinya paling banyak muncul di halaman itu, dan peratus ialah bahagian halaman soalan bagi bab tersebut. '
            f'Halaman muka depan, rumus dan jadual tidak dikira. Ini anggaran kekerapan dalam kertas percubaan, bukan ramalan soalan SPM.</p></section>')

try:
    K2MAP = json.load(open(os.path.join(ROOT, "data", "k2-map.json"), encoding="utf-8"))   # question-by-question reading of Kertas 2, chapters checked by hand
except Exception:
    K2MAP = {}

def one_state(ss):
    """Groups of papers from the same state and year: they often follow one plan, so each group can be counted once."""
    g = defaultdict(list)
    for z in ss: g[z["y"], "Johor" if z["st"].startswith("Johor") or z["st"] in ("Muar", "Pasir Gudang") else re.sub(r" [123]$", "", z["st"])].append(z)
    return list(g.values())

def k2_partb(slug, name, d):
    """Matematik: Bahagian B of Kertas 2 is five compulsory 9-mark questions, nearly always one chapter each, so the useful view is which chapters fill it."""
    S, T = d["sets"], d["titles"]; n = len(S); ys = sorted({z["y"] for z in S}, reverse=True); y = ys[0]; N = {k: sum(z["y"] == k for z in S) for k in ys}
    code = lambda c: "T4 B8/T5 B7" if c == "S" else "–" if c == "?" else "T%s B%s" % tuple(c.split("-"))
    has = lambda z: {x for c in z["q"] for x in c.split("+") if x != "?"}
    G = one_state(S); al = Counter(x for z in S for x in has(z)); by = {k: Counter(x for z in S if z["y"] == k for x in has(z)) for k in ys}
    w = Counter()
    for v in G:
        for z in v:
            for x in has(z): w[x] += 1 / len(v)
    rows = "".join(f'<tr><td class="l">{E(T[c])}{"" if c == "S" else f" ({code(c)})"}</td>' + "".join(f"<td>{by[k][c]}</td>" for k in ys) + f'<td>{al[c]}</td><td>{w[c]:.1f}</td></tr>' for c, _ in al.most_common())
    short = lambda q: " + ".join(code(c) for c in q.split("+"))
    st = "".join(f'<tr><td class="l"><a href="#r-{E(z["rid"])}">{E(z["st"])}</a>{" ✓" if z["a"] else ""}</td>' + "".join(f'<td title="{E(" + ".join(T.get(x, "tidak dapat dibaca") for x in c.split("+")))}">{short(c)}</td>' for c in z["q"]) + "</tr>"
                 for z in sorted((z for z in S if z["y"] == y), key=lambda z: z["st"]))
    top = [c for c, _ in al.most_common(2)]; rare = [c for c in al if al[c] <= 3]
    return (f'<section class="sec mx" id="analisis-k2"><style>#analisis-k2 .cmp .l{{text-align:left;white-space:normal;min-width:190px}}#analisis-k2{{scroll-margin-top:140px}}#analisis-k2 h3{{margin-top:22px}}@media(max-width:640px){{#analisis-k2 .tblw{{max-height:none}}#analisis-k2 .cmp .l{{min-width:140px}}}}</style>'
            f'<h2>Analisis Kertas 2 Trial {E(name)}: bab dalam Bahagian B ({ys[-1]}–{y})</h2>'
            f'<p>Kami membaca Bahagian B dalam <b>{n} set</b> Kertas 2 percubaan ({N[y]} set {y}, {N[ys[-1]]} set {ys[-1]}). Bahagian ini ada lima soalan wajib, 9 markah setiap satu (45 markah), dan biasanya satu soalan memberi tumpuan kepada satu bab. '
            f'<b>{E(T[top[0]])}</b> ada dalam {al[top[0]]} daripada {n} set, dan <b>{E(T[top[1]])}</b> dalam {al[top[1]]} set.</p>'
            f'<h3>Pembahagian markah Kertas 2</h3><div class="tblw"><table class="cmp"><thead><tr><th class="l">Bahagian</th><th>Soalan</th><th>Markah</th></tr></thead><tbody>'
            f'<tr><td class="l">A — jawab semua, soalan pendek</td><td>1–10</td><td>40</td></tr><tr><td class="l">B — jawab semua, 9 markah setiap satu</td><td>11–15</td><td>45</td></tr><tr><td class="l">C — pilih satu, soalan situasi daripada beberapa bab</td><td>16–17</td><td>15</td></tr></tbody></table></div>'
            f'<h3>Bab yang mengisi Bahagian B</h3><div class="tblw"><table class="cmp"><thead><tr><th class="l">Bab</th>' + "".join(f"<th>{k} ({N[k]} set)</th>" for k in ys) + f'<th>Jumlah set</th><th>Setiap negeri dikira sekali</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p class="muted">Kiraan ialah bilangan set yang mempunyai bab itu dalam Bahagian B. Lajur akhir mengira {len(G)} kumpulan negeri/penerbit, kerana set daripada negeri yang sama (contohnya Selangor 1 dan 2) selalunya mempunyai susunan yang sama.</p>'
            f'<h3>Perbandingan negeri {y}: bab bagi Soalan 11 hingga 15</h3><p class="muted">Tekan nama set untuk terus ke kertas soalan. ✓ = ada fail skema jawapan. T4 B8/T5 B7 = Sukatan Serakan Data.</p>'
            f'<div class="tblw"><table class="cmp"><thead><tr><th class="l">Negeri / sekolah</th>{"".join(f"<th>S{i}</th>" for i in range(11, 16))}</tr></thead><tbody>{st}</tbody></table></div>'
            f'<h3>Cara guna untuk ulang kaji</h3><ul><li>Bahagian B ialah 45 daripada 100 markah Kertas 2. Pilih satu bab daripada jadual, kemudian buat soalan bab itu daripada tiga negeri berbeza.</li>'
            f'<li>Nombor soalan tidak tetap: Matriks, contohnya, boleh jadi Soalan 11 atau Soalan 15. Cari babnya, bukan nombornya.</li>'
            f'<li>Bab yang jarang ada di sini ({", ".join(E(T[c]) for c in rare)}) masih boleh keluar dalam Kertas 1, Bahagian A atau Bahagian C.</li></ul>'
            f'<p class="muted">Kaedah: teks kertas dibaca dengan komputer (OCR), kemudian bab setiap soalan 11–15 dikelaskan satu demi satu dengan bantuan AI. Bab ini belum disahkan oleh guru. “–” bermaksud soalan itu tidak dapat dibaca dalam imbasan. Ini corak kertas percubaan, bukan ramalan soalan SPM. Disemak: 27 Disember 2026.</p></section>')

TEMA_CSS = '<style>#analisis-k2 .cmp .l{text-align:left;white-space:normal;min-width:150px}#analisis-k2 .cmp.w td{white-space:normal;text-align:left;min-width:120px}#analisis-k2{scroll-margin-top:140px}#analisis-k2 h3{margin-top:22px}@media(max-width:640px){#analisis-k2 .tblw{max-height:none}}</style>'
def tema(d):
    """Bahasa Melayu and Bahasa Inggeris have no chapters: show essay themes, text types and the classic passage instead."""
    S = d["sets"]; n = len(S); ys = sorted({z["y"] for z in S}, reverse=True); y = ys[0]; N = {k: sum(z["y"] == k for z in S) for k in ys}; G = one_state(S); TH = d["themes"]
    tb = lambda head, body, w="": f'<div class="tblw"><table class="cmp{w}"><thead><tr>' + "".join(f'<th{"" if i else chr(32) + "class=" + chr(34) + "l" + chr(34)}>{h}</th>' for i, h in enumerate(head)) + f"</tr></thead><tbody>{body}</tbody></table></div>"
    tr = lambda first, cells: f'<tr><td class="l">{first}</td>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
    link = lambda z: f'<a href="#r-{E(z["rid"])}">{E(z["st"])}</a>{" ✓" if z["a"] else ""}'
    def table(has):
        al = Counter(x for z in S for x in has(z)); w = Counter()
        for v in G:
            for z in v:
                for x in has(z): w[x] += 1 / len(v)
        return al, "".join(tr(E(TH[c]), [sum(c in has(z) for z in S if z["y"] == k) for k in ys] + [al[c], f"{w[c]:.1f}"]) for c, _ in sorted(al.items(), key=lambda x: (-w[x[0]], x[0])))
    cols = [f"{k} ({N[k]} set)" for k in ys]; now = sorted((z for z in S if z["y"] == y), key=lambda z: z["st"])
    note = "Ini corak kertas percubaan, bukan ramalan soalan SPM. Disemak: 27 Disember 2026."
    if d["kind"] == "bm":
        al, rows = table(lambda z: {c for _, c in z["q"][1:] if c != "?"}); K = d["klasik"]; C = d["karya"]; kc = Counter((z["y"], z["c"]) for z in K); nk = Counter(z["y"] for z in K)
        ex = lambda c: [t for z in S for t, x in z["q"][1:] if x == c]
        eg = "".join(f"<li><b>{E(TH[c])}:</b> {E('; '.join(list(dict.fromkeys(ex(c)))[:6]))}</li>" for c, _ in al.most_common(6))
        return ('<section class="sec mx" id="analisis-k2">' + TEMA_CSS + f'<h2>Analisis Trial Bahasa Melayu: tema karangan Kertas 1 dan petikan klasik Kertas 2 ({ys[-1]}–{y})</h2>'
            f'<p>Kami membaca soalan karangan dalam <b>{n} set</b> Kertas 1 percubaan ({N[y]} set {y}, {N[ys[-1]]} set {ys[-1]}) dan petikan bahasa Melayu klasik dalam <b>{len(K)} set</b> Kertas 2. Bahagian A Kertas 1 ada satu soalan wajib (30 markah). Bahagian B memberi empat soalan dan murid menjawab satu (70 markah).</p>'
            '<h3>Tema dalam Bahagian B Kertas 1</h3>' + tb(["Tema", *cols, "Jumlah set", "Setiap negeri dikira sekali"], rows)
            + f'<p class="muted">Kiraan ialah bilangan set yang mempunyai sekurang-kurangnya satu soalan tentang tema itu. Lajur akhir mengira {len(G)} kumpulan negeri/penerbit, kerana empat set Johor {y} mempunyai empat tema yang hampir sama. Satu soalan diletakkan di bawah satu tema sahaja, walaupun boleh menyentuh dua tema.</p>'
            f'<h3>Contoh topik bagi enam tema utama</h3><ul>{eg}</ul>'
            '<h3>Petikan klasik dalam Kertas 2</h3><p>Semua ' + f'{len(K)} set yang kami baca menggunakan petikan daripada salah satu dua karya ini:</p>'
            + tb(["Karya", *[f"{k} ({nk[k]} set)" for k in ys], "Jumlah"], "".join(tr(f"<i>{E(C[c])}</i>", [kc[k, c] for k in ys] + [sum(kc[k, c] for k in ys)]) for c in C))
            + '<p class="muted">Baca kedua-dua karya. Kertas percubaan tidak menentukan karya yang akan digunakan dalam SPM.</p>'
            f'<h3>Perbandingan negeri {y}: topik setiap soalan karangan</h3><p class="muted">Tekan nama set untuk terus ke kertas soalan. ✓ = ada fail skema jawapan.</p>'
            + tb(["Negeri / sekolah", "Bahagian A", "B1", "B2", "B3", "B4"], "".join(tr(link(z), [E(t[:1].upper() + t[1:]) for t, _ in z["q"]]) for z in now), " w")
            + '<h3>Cara guna untuk ulang kaji</h3><ul><li>Pilih tiga tema daripada jadual pertama. Bagi setiap tema, tulis lima isi yang boleh digunakan untuk beberapa topik.</li>'
            '<li>Perhatikan kata tugas soalan: <i>punca</i>, <i>kesan</i>, <i>usaha</i>, <i>peranan</i>, <i>manfaat</i>. Topik yang sama boleh ditanya dengan kata tugas yang berbeza, jadi isinya juga berbeza.</li>'
            '<li>Jika soalan menyebut “selain usaha yang dinyatakan dalam petikan”, jangan ulang isi petikan. Jika soalan menyebut “berserta usaha lain”, gunakan isi petikan dan tambah isi sendiri.</li></ul>'
            f'<p class="muted">Kaedah: teks kertas dibaca dengan komputer (OCR), kemudian setiap soalan dibaca dan dikelaskan satu demi satu dengan bantuan AI. Pengelasan ini belum disahkan oleh guru. Bahagian A satu set 2025 tidak ada dalam fail. {note}</p></section>')
    GN = d["genres"]; P = [z for z in S if z["g"] != "?"]; al1, r1 = table(lambda z: {z["p1"][1]}); al2, r2 = table(lambda z: {z["p2"][1]}); gc = Counter(c for z in P for c in z["g"])
    MS = {"s": "cerita", "r": "ulasan", "a": "rencana", "p": "laporan"}
    return ('<section class="sec mx" id="analisis-k2">' + TEMA_CSS + f'<h2>Analisis Kertas 2 Trial Bahasa Inggeris: jenis teks dan topik ({ys[-1]}–{y})</h2>'
        f'<p>Kami membaca soalan dalam <b>{n} set</b> Kertas 2 (Writing) percubaan ({N[y]} set {y}, {N[ys[-1]]} set {ys[-1]}). Part 3 dapat dibaca dalam {len(P)} set: <b>semua {gc["s"]} set itu memberi satu pilihan story</b>, dan dua lagi pilihan datang daripada review, article dan report.</p>'
        '<h3>Susunan Kertas 2</h3>' + tb(["Bahagian", "Tugasan", "Panjang", "Markah"], tr("Part 1 — wajib", ["E-mel kepada kawan atau saudara", "kira-kira 80 patah perkataan", 20]) + tr("Part 2 — wajib", ["Esei dengan tiga nota yang diberi", "125–150 patah perkataan", 20]) + tr("Part 3 — pilih satu daripada tiga", ["Story, review, article atau report", "200–250 patah perkataan", 20]))
        + f'<h3>Jenis teks dalam Part 3</h3>' + tb(["Jenis teks", *[f"{k} ({sum(z['y'] == k for z in P)} set)" for k in ys], "Jumlah set"], "".join(tr(f"{GN[c]} ({MS[c]})", [sum(c in z["g"] for z in P if z["y"] == k) for k in ys] + [v]) for c, v in gc.most_common()))
        + '<h3>Topik e-mel dalam Part 1</h3>' + tb(["Topik", *cols, "Jumlah set", "Setiap negeri dikira sekali"], r1) + '<h3>Topik esei dalam Part 2</h3>' + tb(["Topik", *cols, "Jumlah set", "Setiap negeri dikira sekali"], r2)
        + f'<h3>Perbandingan negeri {y}</h3><p class="muted">Tekan nama set untuk terus ke kertas soalan. ✓ = ada fail skema jawapan.</p>'
        + tb(["Negeri / sekolah", "Part 1", "Part 2", "Part 3"], "".join(tr(link(z), [E(z["p1"][0][:1].upper() + z["p1"][0][1:]), E(z["p2"][0][:1].upper() + z["p2"][0][1:]), ", ".join(GN[c] for c in z["g"]) if z["g"] != "?" else "tiada dalam fail"]) for z in now), " w")
        + '<h3>Cara guna untuk ulang kaji</h3><ul><li>Kuasai <b>story</b> dan satu lagi jenis teks, contohnya review atau article. Dengan dua jenis ini, anda mempunyai lebih banyak pilihan dalam Part 3.</li>'
        '<li>Dalam Part 1, jawab setiap soalan yang ditanya dalam e-mel. Biasanya ada dua atau tiga soalan.</li><li>Dalam Part 2, tulis satu perenggan bagi setiap nota. Jangan tinggalkan mana-mana nota.</li>'
        '<li>Untuk story, latih cara menyambung ayat pertama atau ayat terakhir yang diberi.</li></ul>'
        f'<p class="muted">Kaedah: teks kertas dibaca dengan komputer (OCR), kemudian setiap soalan dibaca dan dikelaskan dengan bantuan AI. Pengelasan topik belum disahkan oleh guru. Satu set 2025 (Selangor) tidak dimasukkan kerana teksnya tidak dapat dibaca. {note}</p></section>')

def k2_map(slug, name):
    """Which chapter each Kertas 2 question comes from, set by set (only sets whose marks add up to the full paper are used)."""
    d = K2MAP.get(slug)
    if not d or not d.get("ok"): return ""
    if d.get("kind") == "b": return k2_partb(slug, name, d)
    if d.get("kind") in ("bm", "bi"): return tema(d)
    S, T = d["sets"], d["titles"]; n = len(S); ys = sorted({z["y"] for z in S}, reverse=True); y = ys[0]
    code = lambda c: "T%s B%s" % tuple(c.split("-"))
    per = lambda i, rs: Counter(z["q"][i] for z in rs)
    def top(i): return "; ".join(f"{E(T[c])} ({code(c)}) — {v} set" for c, v in per(i, S).most_common(3))
    rows = "".join(f'<tr><td>{i + 1}</td><td>{"A — struktur" if i < 4 else "B — esei"}</td><td>{10 if i < 4 else 20}</td>'
                   f'<td>{"/".join(sorted({"T" + z["q"][i][0] for z in S}))}</td><td class="l">{top(i)}</td></tr>' for i in range(len(S[0]["q"])))
    w = Counter()
    for v in one_state(S):                        # Johor 2026 alone is six papers with almost the same plan
        for z in v:
            for c in z["q"][4:]: w[c] += 1 / len(v)
    two = lambda z, i: "*" if i + 1 in z.get("d", []) else ""
    np = sum(bool(z["pat"]) for z in S)
    es = Counter(c for z in S for c in z["q"][4:]); es1 = Counter(c for z in S if z["y"] == y for c in z["q"][4:])
    n1 = sum(z["y"] == y for z in S)
    er = "".join(f'<tr><td class="l">{E(T[c])} ({code(c)})</td><td>{es1[c]}</td><td>{es[c] - es1[c]}</td><td>{es[c]}</td>{f"<td>{w[c]:.1f}</td>" if d.get("weighted") else ""}</tr>' for c, _ in (w if d.get("weighted") else es).most_common(8))
    st = "".join(f'<tr><td class="l"><a href="#r-{E(z["rid"])}">{E(z["st"])}</a>{" ✓" if z["a"] else ""}</td>' + "".join(f'<td title="{E(T[c])}">{code(c)}{two(z, i)}</td>' for i, c in enumerate(z["q"])) + "</tr>"
                 for z in sorted((z for z in S if z["y"] == y), key=lambda z: z["st"]))
    pat = Counter(p for z in S for p in z["pat"][4:]).most_common(3)
    k1 = d["k1"]
    return (f'<section class="sec mx" id="analisis-k2"><style>#analisis-k2 .cmp .l{{text-align:left;white-space:normal;min-width:210px}}#analisis-k2{{scroll-margin-top:140px}}#analisis-k2 h3{{margin-top:22px}}@media(max-width:640px){{#analisis-k2 .tblw{{max-height:none}}#analisis-k2 .k2q :is(th,td):is(:nth-child(2),:nth-child(3),:nth-child(4)){{display:none}}#analisis-k2 .cmp .l{{min-width:150px}}}}</style><h2>Analisis Kertas 2 Trial {E(name)}: soalan mana, bab mana ({ys[-1]}–{y})</h2>'
            f'<p>Kami membaca <b>{n} set</b> Kertas 2 percubaan ({n1} set {y}, {n - n1} set {ys[-1]}) soalan demi soalan. Dalam bacaan kami, susunannya sama dalam semua {n} set: '
            f'<b>Soalan 1–2 dan 5–6 daripada Tingkatan 4, Soalan 3–4 dan 8–9 daripada Tingkatan 5</b> (Soalan 7 hampir selalu Tingkatan 5), dan lima soalan esei datang daripada lima bab berbeza.</p>'
            f'<div class="tblw"><table class="cmp k2q"><thead><tr><th>Soalan</th><th>Bahagian</th><th>Markah</th><th>Tingkatan</th><th class="l">Bab paling kerap ({n} set)</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<h3>Bab yang paling kerap keluar sebagai esei (Bahagian B)</h3>'
            f'<div class="tblw"><table class="cmp"><thead><tr><th class="l">Bab</th><th>{y} ({n1} set)</th><th>{ys[-1]} ({n - n1} set)</th><th>Jumlah</th>{"<th>Setiap negeri dikira sekali</th>" if d.get("weighted") else ""}</tr></thead><tbody>{er}</tbody></table></div>'
            f'<p class="muted">Kiraan ialah bilangan soalan esei (satu soalan = satu kali), bukan markah. {"Lajur akhir penting" if d.get("weighted") else "Perhatian"}: beberapa daerah negeri yang sama, contohnya enam kertas Johor 2026, hampir sama susunan babnya, jadi jumlah biasa memberi berat lebih kepada negeri itu.</p>'
            f'<h3>Pecahan markah</h3><p>Soalan struktur biasanya dipecahkan kepada 2 + 4 + 4 markah. Bagi esei 20 markah, pecahan paling kerap ialah '
            + ", ".join(f'{p.replace("+", " + ")} ({v}×)' for p, v in pat) + f'. Kiraan ini daripada {5 * np} soalan esei dalam {np} set yang markahnya dapat dibaca penuh. Bahagian akhir esei hampir selalu bernilai 8 markah.</p>'
            f'<h3>Jenis soalan Kertas 1</h3><p>Dalam {k1["sets"]} set Kertas 1 ({ys[-1]}–{y}), {k1["n"]:,} ayat tanya dapat dibaca daripada lebih kurang {40 * k1["sets"]:,} soalan: '
            + ", ".join(f"{E(a)} {b}%" for a, b in k1["types"]) + '. Soalan “mengapakah” dan “bagaimanakah” meminta sebab dan cara, bukan sekadar fakta.</p>'
            f'<h3>Perbandingan negeri {y}: bab bagi setiap soalan Kertas 2</h3><p class="muted">Tekan nama set untuk terus ke kertas soalan. ✓ = ada fail skema jawapan. * = soalan menyentuh dua bab atau boleh dikira dalam bab lain.</p>'
            f'<div class="tblw"><table class="cmp"><thead><tr><th class="l">Negeri / sekolah</th>{"".join(f"<th>S{i + 1}</th>" for i in range(len(S[0]["q"])))}</tr></thead><tbody>{st}</tbody></table></div>'
            f'<h3>Cara guna untuk ulang kaji</h3><ul><li>Lihat jadual pertama untuk tahu bab yang biasa mengisi setiap nombor soalan, kemudian semak bab yang anda belum ulang kaji.</li>'
            f'<li>Cuba soalan yang sama nombornya daripada 3–4 negeri berturut-turut untuk melihat cara satu bab ditanya.</li><li>Jangan tinggalkan bab lain: jadual ini hanya tentang Kertas 2.</li></ul>'
            f'<p class="muted">Kaedah: teks kertas dibaca dengan komputer (OCR), dipecahkan ikut markah, kemudian bab setiap soalan dikelaskan satu demi satu dengan bantuan AI. ' + (f"Pecahan markah hanya menggunakan {np} set yang jumlah markahnya tepat 140 (40 + 100); {n - np} set lain imbasannya kurang jelas, jadi hanya babnya dikira. " if n > np else "Hanya set yang jumlah markahnya tepat 140 (40 + 100) dikira. ") +
            f'Sesetengah soalan menyentuh dua bab; kami memilih bab utama, dan pilihan bab ini belum disahkan oleh guru. T4 B5 = Tingkatan 4 Bab 5. Ini corak kertas percubaan, bukan ramalan soalan SPM. Disemak: 27 Disember 2026.</p></section>')

def cover(r):
    """What a set contains, from its button labels: ({"1","2",..} papers, has answers, question pages or 0 if unknown)."""
    ks = set(); pg = 0; unknown = False
    for l in r["links"]:
        m = re.match(r"^(?:Kertas|Paper)\s*[1-5](?:\s*(?:,|&|dan|\s)\s*(?:Kertas|Paper)?\s*[1-5]\b)*", l["t"], re.I)
        if m and l["k"] in ("paper", "ans"):
            ks.update(re.findall(r"[1-5]", m.group(0))); n = _pages(l["u"])
            if n and l["k"] == "paper": pg += n
            else: unknown = True          # not counted, or the file also holds the answers
    return ks, any(l["k"] == "ans" for l in r["links"]), (0 if unknown else pg)

def set_name(r, slug):
    return strip_label((r["label"] or r["ctx"] or r["state"] or "Set").strip(" :"), slug, r["year"])

def cell(rs, what):
    """Table cell: number of sets, ticks = sets with answers; jumps to the first of them on the same page."""
    if not rs: return "<td>–</td>"
    a = sum(1 for r in rs if cover(r)[1])
    return (f'<td><a href="#r-{E(rs[0]["rid"])}" title="{E(what)}: {len(rs)} set, {a} ada skema jawapan">{len(rs)} set'
            f'{" ✓" + (str(a) if a != len(rs) else "") if a else ""}</a></td>')

MATRIX_NOTE = "✓ = semua set ada skema jawapan; ✓2 = 2 set ada skema; tiada ✓ = skema belum ada; – = belum ada kertas dalam koleksi ini. Tekan sel untuk terus ke kertasnya."

def missing_note(slug, name):
    """Say plainly when there are no trial papers, or none from a state for the two latest years."""
    rows = [r for b in store[slug].get("percubaan", []) for r in b["rows"] if r["year"] and is_set(r)]
    a, b = trial_years[0], trial_years[1]
    if not rows:
        return (f'<p class="note"><b>Belum ada soalan percubaan SPM {E(name)}</b> dalam koleksi ini, termasuk {a} dan {b}. '
                'Bahan yang ada disenaraikan di bawah. Ada kertasnya? <a href="/kongsi/">Kongsi di sini</a>.</p>')
    got = {r["year"] for r in rows if r["state"]}
    miss = [y for y in (a, b) if y not in got]
    if not miss: return ""
    latest = max(r["year"] for r in rows)
    return (f'<p class="note"><b>Belum ada kertas negeri untuk {" dan ".join(map(str, miss))}</b> bagi {E(name)} dalam koleksi ini. '
            f'Kertas percubaan terkini yang ada: {latest}.</p>')

def state_index(slug, name):
    """Subject page: state × year table (answers "is there a Johor 2025 paper, with answers?")."""
    rows = [r for b in store[slug].get("percubaan", []) for r in b["rows"] if r["year"] and r["state"] and is_set(r)]
    ys = sorted({r["year"] for r in rows}, reverse=True)[:5]
    by = defaultdict(list)
    for r in rows:
        if r["year"] in ys: by[(r["state"], r["year"])].append(r)
    sts = [s for s in STATES if any((s, y) in by for y in ys)]
    if len(sts) < 3: return ""
    tr = "".join(f'<tr><th scope="row">{E(s)}</th>' + "".join(cell(by.get((s, y)), f"Trial SPM {name} {s} {y}") for y in ys) + "</tr>" for s in sts)
    return (f'<details class="mx" id="ikut-negeri"><summary>Trial SPM {E(name)} ikut negeri dan tahun <em>{len(sts)} negeri/institusi, {ys[-1]}–{ys[0]}</em></summary>'
            f'<div class="tblw"><table class="cmp"><thead><tr><th>Negeri</th>{"".join(f"<th>{y}</th>" for y in ys)}</tr></thead><tbody>{tr}</tbody></table></div>'
            f'<p class="muted">{MATRIX_NOTE}</p></details>')

CORE = ["bm", "bi", "sejarah", "matematik", "addmath", "sains", "fizik", "kimia", "biologi", "pendidikan-islam", "pendidikan-moral", "prinsip-perakaunan", "ekonomi", "perniagaan", "geografi"]
SHORT = {"bm": "BM", "bi": "BI", "matematik": "Maths", "addmath": "Add Maths", "pendidikan-islam": "P. Islam", "pendidikan-moral": "Moral", "prinsip-perakaunan": "Akaun"}

def year_matrix(y, rows_by_subj):
    """Year page: state × main subjects."""
    subs = [(s_, rs) for c in CORE for s_, rs in rows_by_subj if s_[0] == c]
    by = defaultdict(list)
    for s_, rs in subs:
        for r in rs:
            if r["state"] and is_set(r): by[(r["state"], s_[0])].append(r)
    sts = [s for s in STATES if any((s, x[0][0]) in by for x in subs)]
    if len(sts) < 3 or len(subs) < 3: return ""
    tr = "".join(f'<tr><th scope="row">{E(st)}</th>' + "".join(cell(by.get((st, s_[0])), f"Trial SPM {s_[1]} {st} {y}") for s_, _ in subs) + "</tr>" for st in sts)
    return (f'<details class="mx" id="kelengkapan"><summary>Jadual kelengkapan Trial SPM {y}: negeri × subjek <em>{len(sts)} negeri/institusi, {len(subs)} subjek utama</em></summary>'
            f'<div class="tblw"><table class="cmp"><thead><tr><th>Negeri</th>{"".join(f"<th>{E(SHORT.get(s_[0], s_[1]))}</th>" for s_, _ in subs)}</tr></thead><tbody>{tr}</tbody></table></div>'
            f'<p class="muted">{MATRIX_NOTE}</p></details>')

def state_report(y, st, rbs, all_rbs):
    """State page: (short summary for the top, full completeness section). Everything is counted from the links."""
    rbs = [(s_, [r for r in rs if is_set(r)]) for s_, rs in rbs]
    rbs = [x for x in rbs if x[1]]
    sets = [(s_, r) for s_, rs in rbs for r in rs]
    n, a = len(sets), sum(1 for _, r in sets if cover(r)[1])
    both = sum(1 for _, r in sets if {"1", "2"} <= cover(r)[0])
    none = [(s_, r) for s_, r in sets if not cover(r)[1]]
    li = [f"<li><b>{n}</b> set kertas percubaan SPM {y} {E(st)} untuk <b>{len(rbs)}</b> subjek; <b>{a}</b> set ada skema jawapan.</li>",
          f"<li><b>{both}</b> set mempunyai Kertas 1 dan Kertas 2; selebihnya satu kertas sahaja atau subjek yang tidak menggunakan dua kertas.</li>"]
    big = sorted(rbs, key=lambda x: -len(x[1]))
    if len(big[0][1]) > 1:
        li.append("<li><b>Paling banyak pilihan:</b> " + ", ".join(f'<a href="#{s_[0]}">{E(s_[1])}</a> ({len(rs)} set)' for s_, rs in big[:4] if len(rs) > 1) + ".</li>")
    if none:
        li.append("<li><b>Skema belum ada:</b> " + ", ".join(f'<a href="#r-{E(r["rid"])}">{E(s_[1])} — {E(set_name(r, s_[0]))}</a>' for s_, r in none[:6])
                  + (f" dan {len(none) - 6} lagi" if len(none) > 6 else "") + ".</li>")
    else:
        li.append("<li><b>Skema:</b> setiap set di halaman ini ada pautan jawapan.</li>")
    top = f'<section class="tldr" aria-label="Ringkasan"><h2>Ringkasan Trial SPM {y} {E(st)}</h2><ul>{"".join(li)}</ul></section>'
    prev = Counter(s_[0] for s_ in subjects_live for b in store[s_[0]].get("percubaan", []) for r in b["rows"] if r["year"] == y - 1 and r["state"] == st)
    tr = ""
    for s_, rs in rbs:
        c = [cover(r) for r in rs]
        k = lambda x: sum(1 for z in c if x in z[0]) or "–"
        pg = [z[2] for z in c if z[2]]
        ans = sum(1 for z in c if z[1])
        names = [set_name(r, s_[0]) for r in rs]
        area = ", ".join(dict.fromkeys(re.sub(r"^" + re.escape(st) + r"\s+(?=[A-Z][a-z]{3})(?!Bahru)", "", x) for x in names))
        tr += (f'<tr><th scope="row"><a href="#{s_[0]}">{E(s_[1])}</a></th><td>{len(rs)}</td><td>{k("1")}</td><td>{k("2")}</td><td>{k("3")}</td><td>{ans}/{len(rs)}</td>'
               f'<td>{(str(min(pg)) + ("–" + str(max(pg)) if max(pg) != min(pg) else "")) if pg else "–"}</td><td>{prev.get(s_[0]) or "–"}</td><td class="l">{E(area)}</td></tr>')
    here = {s_[0] for s_, _ in rbs}
    miss = [s_ for s_, _ in all_rbs if s_[0] not in here]
    ms = ""
    if miss:
        ms = (f"<p><b>Subjek yang belum ada kertas {E(st)} {y} di sini:</b> " + ", ".join(f'<a href="/spm/{s_[0]}/#percubaan">{E(s_[1])}</a>' for s_ in miss)
              + f'. Kertas negeri lain untuk subjek ini ada di halaman subjek masing-masing. Ada kertas {E(st)}? <a href="/kongsi/">Kongsi di sini</a>.</p>')
    full = (f'<section class="sec compare" id="kelengkapan"><h2>Kelengkapan kertas Trial SPM {y} {E(st)} ikut subjek</h2>'
            f'<div class="tblw"><table class="cmp"><thead><tr><th>Subjek</th><th>Set</th><th>Kertas 1</th><th>Kertas 2</th><th>Kertas 3</th><th>Ada skema</th><th>Halaman soalan</th><th>Set {y - 1}</th><th class="l">Kawasan / set</th></tr></thead><tbody>{tr}</tbody></table></div>'
            f'<p class="muted">Dikira terus daripada pautan di halaman ini. "Halaman soalan" ialah jumlah halaman Kertas 1–3 bagi satu set (tanpa skema); "–" bermaksud tiada atau belum dapat dikira.</p>{ms}</section>')
    return top, full

def paper_compare(slug, name):
    """Latest-year trial papers side by side: number of pages of each paper (from data/pagecount.json) and answer cover."""
    t = trial_stats(slug)
    if not t: return ""
    y = t["y"]
    rows = [r for b in store[slug].get("percubaan", []) for r in b["rows"] if r["year"] == y]
    out = []
    for r in rows:
        k = {"1": None, "2": None}; ans = False; tot = 0
        for l in r["links"]:
            pg = _pages(l["u"])
            if l["k"] == "ans": ans = True
            m = re.match(r"^(?:Kertas|Paper)\s*([12])\b", l["t"], re.I)
            if m and l["k"] == "paper" and pg: k[m.group(1)] = (k[m.group(1)] or 0) + pg
            if pg: tot += pg
        if not (k["1"] or k["2"]): continue
        lab = (r["label"] or r["state"] or "").strip()
        lab = re.sub(r"^\d{4}\s*", "", lab)
        lab = re.sub(r"^" + re.escape(name) + r"\s*", "", lab, flags=re.I) or lab
        out.append((lab or "—", k["1"], k["2"], ans, tot))
    if len(out) < 3: return ""
    out.sort(key=lambda x: x[0])
    k2 = [x[2] for x in out if x[2]]
    longest = max(out, key=lambda x: (x[2] or 0) + (x[1] or 0))
    note = []
    if k2:
        note.append(f"Purata Kertas 2 ialah <b>{round(sum(k2) / len(k2))} halaman</b> (antara {min(k2)} hingga {max(k2)} halaman).")
    note.append(f"Set paling panjang ialah <b>{E(longest[0])}</b> ({(longest[1] or 0) + (longest[2] or 0)} halaman soalan).")
    na = sum(1 for x in out if x[3])
    note.append(f"{na} daripada {len(out)} set ini ada skema jawapan.")
    tr = "".join(f"<tr><td>{E(a)}</td><td>{b or '–'}</td><td>{c or '–'}</td><td>{'✓' if d else '–'}</td></tr>" for a, b, c, d, _ in out)
    return (f'<section class="sec compare" id="banding"><h2>Perbandingan kertas percubaan SPM {y} {E(name)}</h2>'
            f'<p>Bilangan halaman setiap kertas membantu anda memilih set untuk latihan dengan masa sebenar. {" ".join(note)}</p>'
            f'<div class="tblw"><table class="cmp"><thead><tr><th>Negeri / sekolah</th><th>Kertas 1 (ms)</th><th>Kertas 2 (ms)</th><th>Jawapan</th></tr></thead>'
            f'<tbody>{tr}</tbody></table></div><p class="muted">Halaman dikira terus daripada fail PDF. "–" bermaksud kertas itu tiada dalam set atau tidak dapat dikira.</p></section>')

# ---- SPM 2026 papers moved to 11-18 January 2027. Checked 28 Dec 2026 against the Examination Board's timetable (LP/SPM/2026PS).
# Everything below leaves the site by itself at the first build after 18 January 2027.
JAN_URL = "https://lp.moe.gov.my/index.php/jw-spm/1468-jadual-waktu-peperiksaan-sijil-pelajaran-malaysia-tahun-2026-penjadualan-semula"
JAN = [("matematik", 2, "1449/2", "Isnin, 11 Januari 2027", "8:15 pagi – 10:45 pagi", "2 jam 30 minit", "semula"),
       ("sains", 1, "1511/1", "Selasa, 12 Januari 2027", "8:15 pagi – 9:30 pagi", "1 jam 15 minit", "tangguh"),
       ("fizik", 1, "4531/1", "Selasa, 12 Januari 2027", "8:15 pagi – 9:30 pagi", "1 jam 15 minit", "tangguh"),
       ("sains", 2, "1511/2", "Selasa, 12 Januari 2027", "10:30 pagi – 1:00 tengah hari", "2 jam 30 minit", "tangguh"),
       ("sejarah", 1, "1249/1", "Rabu, 13 Januari 2027", "8:15 pagi – 9:15 pagi", "1 jam", "semula"),
       ("perniagaan", 2, "3766/2", "Rabu, 13 Januari 2027", "10:45 pagi – 1:00 tengah hari", "2 jam 15 minit", "semula"),
       ("biologi", 1, "4551/1", "Isnin, 18 Januari 2027", "8:15 pagi – 9:30 pagi", "1 jam 15 minit", "semula"),
       ("biologi", 2, "4551/2", "Isnin, 18 Januari 2027", "10:45 pagi – 1:15 tengah hari", "2 jam 30 minit", "semula")]
if REAL_TODAY > "2027-01-18": JAN = []
JAN_WHY = {"semula": "perlu diduduki semula", "tangguh": "ditangguhkan daripada tarikh asal"}
JAN_CSS = ('<style>.jan .tblw{overflow-x:auto}.jan table{border-collapse:collapse;width:100%;font-size:14px;margin:8px 0}.jan th,.jan td{padding:7px 9px 7px 0;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}'
           '.jan summary{cursor:pointer;font-weight:600;padding:9px 0}.jan .c{margin:0 6px 5px 0;white-space:nowrap}.jan p{margin:8px 0;font-size:14.5px}</style>')

def jan_sets(slug, k):
    """2026 trial sets that hold paper k: [(row, its question buttons, its answer buttons)]."""
    out = []
    for b in store[slug].get("percubaan", []):
        for r in b["rows"]:
            if r["year"] != 2026 or r.get("rid") not in TRIAL: continue
            nos = lambda l: _nos(l.get("full") or l["t"])
            q = [l for l in r["links"] if k in nos(l) and (l["k"] == "paper" or (l["k"] == "ans" and re.match(r"^(?:Kertas|Paper|Soalan)\b", l["t"], re.I)))]
            if q: out.append((r, q, [l for l in r["links"] if l["k"] == "ans" and l not in q and (k in nos(l) or not nos(l))]))
    return out

def jan_ans(rs): return sum(1 for _, q, a in rs if a or any(l["k"] == "ans" for l in q))

def jan_box(slug, name):
    """Subject page: date and time of the January paper, then the matching 2026 trial papers with their answers."""
    ps = [x for x in JAN if x[0] == slug]
    if not ps: return ""
    out = [f'<section class="tldr jan" id="januari-2027">{JAN_CSS}<h2>SPM 2026 {E(name)}: peperiksaan Januari 2027</h2><ul>']
    out += [f'<li><b>{E(name)} Kertas {k} ({code})</b>: {day}, {tm} ({dur}). Kertas ini {JAN_WHY[why]}.</li>' for _, k, code, day, tm, dur, why in ps]
    out.append(f'</ul><p>Sumber: <a href="{JAN_URL}" target="_blank" rel="noopener">jadual penjadualan semula Lembaga Peperiksaan</a>. Semak juga dengan sekolah anda.</p>')
    for _, k, *_x in ps:
        rs = jan_sets(slug, k)
        if not rs: continue
        rows = "".join('<tr><th scope="row"><a href="#r-%s">%s</a></th><td>%s</td><td>%s</td></tr>' % (
            E(r["rid"]), E(set_name(r, slug) + _twin.get(r["rid"], "")), chips(q), chips(a) or ("Dalam fail yang sama" if any(l["k"] == "ans" for l in q) else "Belum ada")) for r, q, a in rs)
        out.append(f'<details><summary>Latihan: {len(rs)} set percubaan 2026 {E(name)} Kertas {k} ({jan_ans(rs)} ada skema jawapan)</summary><div class="tblw"><table>'
                   f'<thead><tr><th>Negeri / sekolah</th><th>Kertas {k}</th><th>Skema jawapan</th></tr></thead><tbody>{rows}</tbody></table></div></details>')
    out.append('<p class="muted">Ini kertas percubaan negeri dan sekolah untuk latihan, bukan soalan ramalan.</p></section>')
    return "".join(out)

def jan_home():
    if not JAN: return ""
    rows = "".join(f'<tr><td>{day.replace(" Januari 2027", " Jan")}<br>{tm}</td><th scope="row"><a href="/spm/{sl}/#januari-2027">{E(SUBJ[sl][1])} Kertas {k}</a></th><td>{len(jan_sets(sl, k))} set, {jan_ans(jan_sets(sl, k))} ada skema</td></tr>' for sl, k, code, day, tm, dur, why in JAN)
    return (f'<section class="tldr jan" id="januari-2027">{JAN_CSS}<h2>SPM 2026: 8 kertas pada 11–18 Januari 2027</h2><div class="tblw"><table><thead><tr><th>Tarikh dan masa</th><th>Kertas</th><th>Percubaan 2026</th></tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p>Tekan nama kertas untuk buka soalan percubaan 2026 dan skema jawapannya. Sumber tarikh: <a href="{JAN_URL}" target="_blank" rel="noopener">Lembaga Peperiksaan</a>.</p></section>')

def jan_faq(slug, name):
    ps = [x for x in JAN if x[0] == slug]
    return [(f"Bilakah peperiksaan SPM 2026 {name} yang dijadualkan semula?",
             "; ".join(f"{name} Kertas {k} ({code}): {day}, {tm}" for _, k, code, day, tm, *_x in ps) + ". Tarikh ini daripada jadual penjadualan semula Lembaga Peperiksaan.")] if ps else []

def summary_box(slug, name, en):
    t = trial_stats(slug)
    if not t: return ""
    y, n, st = t["y"], t["sets_y"], t["states_y"]
    top = ", ".join(x for x, _ in st.most_common(8))
    pct = round(100 * t["ans_y"] / n) if n else 0
    li = [f'<li><b>Terkini:</b> {n} set soalan percubaan SPM {y} {E(name)}' + (f' daripada {len(st)} negeri/institusi ({E(top)}{"…" if len(st) > 8 else ""})' if st else "") + '.</li>',
          f'<li><b>Skema jawapan:</b> {t["ans_y"]} daripada {n} set {y} ({pct}%) disertakan pautan jawapan.</li>']
    if t["papers"]:
        li.append('<li><b>Kertas tersedia:</b> ' + ", ".join(f'{k} ({v})' for k, v in sorted(t["papers"].items())) + f' — semua tahun {t["yrs"][-1]}–{y}.</li>')
    li.append(f'<li><b>Jumlah:</b> {t["sets_all"]} set percubaan {E(name)} dari {len(t["yrs"])} tahun. Kertas baharu disemak kali terakhir {CHECKED}.</li>')
    return ('<section class="tldr" aria-label="Ringkasan"><h2>Ringkasan: Trial SPM %s %s</h2><ul>%s</ul></section>' % (E(name), y, "".join(li)))

def study_guide(slug, name):
    if slug in SCI:
        tip = f"Untuk {name}, Kertas 2 banyak soalan struktur dan esei — bandingkan jawapan anda dengan <b>kata kunci dalam skema</b>, kerana markah diberi untuk istilah dan fakta yang tepat. Ulang kaji juga soalan berkaitan eksperimen dan rajah."
    elif slug in MATH:
        tip = f"Untuk {name}, sentiasa <b>tunjukkan jalan kerja</b>. Skema jawapan memberi markah untuk setiap langkah, jadi semak di mana anda kehilangan markah walaupun jawapan akhir betul."
    elif slug in LANG_ESSAY:
        tip = f"Untuk {name}, latih <b>penulisan/karangan dengan had masa</b> dan bandingkan dengan contoh jawapan dalam skema — perhatikan format, isi dan penggunaan bahasa."
    elif slug in HUM:
        tip = f"Untuk {name}, ikut <b>format jawapan skema</b> (isi + huraian/contoh). Senaraikan isi yang kerap keluar dalam beberapa negeri — itulah topik yang paling penting."
    else:
        tip = f"Untuk {name}, kenal pasti jenis soalan yang kerap keluar dalam kertas percubaan pelbagai negeri dan fokus pada topik tersebut."
    steps = [
        "Mula dengan kertas percubaan <b>tahun terkini</b> — formatnya paling hampir dengan SPM sebenar.",
        "Jawab <b>dalam masa sebenar peperiksaan</b>, tanpa melihat nota.",
        "Semak dengan <b>skema jawapan</b> dan catat kesilapan anda ikut topik.",
        "Ulang topik yang lemah, kemudian cuba kertas dari <b>negeri lain</b> — setiap negeri ada gaya soalan berbeza.",
        "Akhir sekali, cuba <b>soalan sebenar SPM</b> tahun lepas untuk menguji tahap sebenar.",
    ]
    return ('<section class="sec guide" id="panduan"><h2>Cara ulang kaji dengan soalan percubaan %s</h2><ol>%s</ol><p>%s</p></section>'
            % (E(name), "".join(f"<li>{x}</li>" for x in steps), tip))

def subj_faq(slug):
    _s, name, en, *_ = SUBJ[slug]
    yrs = sorted({r["year"] for b in store[slug].get("percubaan", []) for r in b["rows"] if r["year"]}, reverse=True)
    states = sorted({r["state"] for b in store[slug].get("percubaan", []) for r in b["rows"] if r["state"]})
    faqs = []
    if yrs:
        faqs.append((f"Di mana boleh dapat soalan percubaan SPM {yrs[0]} {name} beserta skema jawapan?",
                     f"Halaman {name} di {SITE_NAME} menyenaraikan pautan terus ke kertas soalan percubaan SPM {name} ({en}) "
                     f"dari tahun {yrs[-1]} hingga {yrs[0]}, termasuk skema jawapan, disusun ikut tahun dan negeri"
                     + (f" seperti {', '.join(states[:6])}" if states else "") + ". Klik nama kertas untuk membuka fail di Google Drive."))
    if store[slug].get("sebenar"):
        faqs.append((f"Adakah soalan sebenar SPM {name} tahun lepas tersedia?",
                     f"Ya. Bahagian Soalan Sebenar SPM mengandungi pautan ke kertas peperiksaan sebenar SPM {name} tahun-tahun lepas, kebanyakannya dengan ulasan atau contoh jawapan."))
    if store[slug].get("nota") or store[slug].get("bukuteks"):
        faqs.append((f"Ada nota ringkas dan buku teks {name} Tingkatan 4 dan 5?",
                     f"Ada. Bahagian Nota Ringkas dan Buku Teks & Jawapan memautkan nota ikut bab serta buku teks digital KSSM {name} Tingkatan 4 dan 5."))
    t_ = trial_stats(slug)
    if t_:
        faqs.insert(0, (f"Berapa banyak soalan percubaan SPM {t_['y']} {name} yang ada?",
                        f"Setakat {TODAY}, terdapat {t_['sets_y']} set soalan percubaan SPM {t_['y']} {name}"
                        + (f" daripada {len(t_['states_y'])} negeri/institusi" if t_['states_y'] else "")
                        + f", dan {t_['ans_y']} daripada set itu disertakan skema jawapan. Secara keseluruhan ada {t_['sets_all']} set dari tahun {t_['yrs'][-1]} hingga {t_['y']}."))
        faqs.append((f"Bilakah soalan percubaan SPM {t_['y'] + 1} {name} akan keluar?",
                     "Peperiksaan percubaan SPM biasanya diadakan oleh negeri dan sekolah sekitar Julai hingga September, dan kertas mula dikongsi selepas itu. "
                     "Kertas baharu ditambah ke halaman ini selepas ia dikongsi secara awam."))
        faqs.append((f"Bagaimana cara terbaik menggunakan soalan percubaan {name}?",
                     "Mulakan dengan kertas tahun terkini, jawab dalam masa sebenar peperiksaan, semak dengan skema jawapan, "
                     "catat kesilapan ikut topik, kemudian cuba kertas dari negeri lain dan akhir sekali soalan sebenar SPM."))
    faqs.append(("Perlukah saya mendaftar atau membayar untuk muat turun?",
                 "Tidak. Semua pautan ialah fail yang dikongsi secara awam oleh pemilik asal. Ia dibuka terus di Google Drive atau laman asal tanpa pendaftaran."))
    return jan_faq(slug, name) + faqs, yrs, states

for s in subjects_live:
    slug, name, en, cat = s[0], s[1], s[2], s[3]
    total = count_links(slug)
    faqs, yrs, states = subj_faq(slug)
    types_present = [t for t in TYPES if store[slug].get(t) or articles[slug].get(t)]
    yr_txt = f"{yrs[-1]}–{yrs[0]}" if yrs else ""
    # name only what the page really has
    parts = [x for x, k in (("Soalan Percubaan + Skema Jawapan", "percubaan"), ("Soalan Sebenar", "sebenar"), ("Nota", "nota"), ("Latihan & Modul", "latihan"), ("Buku Teks", "bukuteks")) if k in types_present and (k != "latihan" or not yrs)]
    has = (", ".join(parts[:-1]) + " & " + parts[-1]) if len(parts) > 1 else (parts[0] if parts else "Bahan")
    h1 = f"Trial SPM {name} {yrs[0]}: {has}" if yrs else f"{name} SPM: {has}"
    if not yrs: desc = f"{total} pautan bahan SPM {name} ({en}): {has}. Belum ada soalan percubaan dalam koleksi ini. Buka terus, percuma."
    else:
        desc = (f"{total} pautan bahan SPM {name} ({en}) tersusun: soalan percubaan {yr_txt} + skema jawapan ikut negeri, "
                f"soalan sebenar SPM, nota ringkas, latihan dan buku teks Tingkatan 4 & 5. Buka terus di Google Drive.")
    tabs = "".join('<a href="#%s">%s <em>%d</em></a>' % (t, TYPES[t][0], count_links(slug, t) + len(articles[slug].get(t, []))) for t in types_present)
    body = [f'<h1>{E(h1)}</h1>',
            f'<p class="lead">Koleksi <strong>{total}</strong> pautan bahan <strong>{E(name)}</strong> ({E(en)}) untuk calon SPM — '
            + (f'soalan percubaan dari <strong>{yrs[-1]}</strong> hingga <strong>{yrs[0]}</strong>' if yrs else 'bahan rujukan')
            + (f' daripada {len(states)} negeri/institusi' if states else '')
            + '. Klik butang untuk buka fail terus. <span class="legend"><i class="c c-paper">Kertas</i><i class="c c-ans">Jawapan</i><i class="c c-quiz">Kuiz online</i><i class="c c-doc">Bahan</i></span></p>',
            jan_box(slug, name) + summary_box(slug, name, en),
            missing_note(slug, name),
            state_index(slug, name),
            f'<nav class="tabs" aria-label="Bahagian">{tabs}</nav>',
            '<div class="filters" data-filters><input type="search" placeholder="Tapis dalam halaman ini (cth: johor, bab 3, kertas 2)" aria-label="Tapis">']
    if yrs:
        body.append('<select data-fy aria-label="Tahun"><option value="">Semua tahun</option>%s</select>' % "".join('<option>%d</option>' % y for y in yrs))
    if states:
        body.append('<select data-fs aria-label="Negeri"><option value="">Semua negeri</option>%s</select>' % "".join('<option>%s</option>' % E(x) for x in states))
    body.append('<span class="fcount" data-fcount></span></div>')
    body.append(ad("top"))
    for ti_, t in enumerate(types_present):
        n = count_links(slug, t)
        body.append(f'<section id="{t}" class="sec"><h2>{E(TYPES[t][0])} {E(name)} SPM</h2><p class="muted">{E(TYPES[t][1])}.</p>')
        if t in ("percubaan", "sebenar", "amali"):
            body.append(render_by_year(store[slug][t], slug, t) if store[slug].get(t) else "")
        else:
            body.append(render_generic(store[slug].get(t, []), slug))
        if articles[slug].get(t):
            body.append('<div class="src"><h3>Artikel penuh</h3>' + "".join(
                '<div class="row"><div class="rl">%s</div><div class="rc"><a class="c c-doc" href="%s" target="_blank" rel="noopener">Baca di laman asal</a></div></div>' % (E(ti), E(u))
                for ti, u in articles[slug][t]) + "</div>")
        body.append("</section>")
        if ti_ < len(types_present) - 1: body.append(ad("incontent"))
    body.append(ad("bottom"))
    if store[slug].get("percubaan"): body.append(study_guide(slug, name))
    body.append(exam_format(slug, name))
    body.append(topic_freq(slug, name))
    if slug in K2MAP: body.append(k2_map(slug, name))
    body.append(paper_compare(slug, name))
    body.append(topic_list(slug, name))
    body.append('<section class="sec faq"><h2>Soalan Lazim</h2>' + "".join(
        f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faqs) + "</section>")
    related = [x for x in subjects_live if x[3] == cat and x[0] != slug][:8]
    if related:
        body.append('<section class="sec"><h2>Subjek berkaitan</h2><div class="grid sm">' + "".join(
            f'<a class="card" href="/spm/{x[0]}/"><b>{E(x[1])}</b><span>{count_links(x[0])} pautan</span></a>' for x in related) + "</div></section>")
    path = f"/spm/{slug}/"
    lds = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "description": desc, "url": SITE_URL + path,
            "inLanguage": "ms-MY", "dateModified": TODAY, "isPartOf": WEB, "publisher": ORG,
            "about": {"@type": "Thing", "name": f"{name} SPM ({en})"},
            "audience": {"@type": "EducationalAudience", "educationalRole": "student"},
            "educationalLevel": "SPM (Sijil Pelajaran Malaysia), Tingkatan 4 & 5"},
           faq_ld(faqs)]
    kw = f"soalan percubaan spm {name.lower()}, {name.lower()} spm, skema jawapan {name.lower()}, trial spm {en.lower()}, nota {name.lower()} tingkatan 4, nota {name.lower()} tingkatan 5, buku teks {name.lower()}"
    page(path, (f"Soalan Percubaan SPM {yrs[0]} {name} + Skema Jawapan (Trial SPM {en})" if yrs else f"{name} SPM — {has} | {SITE_NAME}"),
         desc, "\n".join(body), crumbs=[("Utama", "/"), ("Subjek", "/#subjek"), (name, path)], lds=lds, keywords=kw, noindex=total == 0)   # nothing to open: not for Google
    # search index
    for t in store[slug]:
        for b in store[slug][t]:
            for r in b["rows"]:
                lab = (r["label"] or r["ctx"] or r["h3"] or r["h2"]).strip(" :")
                ctx = r["ctx"].strip(" :")
                full = (ctx + " › " + lab) if ctx and ctx != lab else lab
                search_index.append([slug, t, r["year"] or 0, full,
                                     " ".join(l["t"] for l in r["links"]), layout_json(r),
                                     r["rid"], r["state"] or ""])

# ---- year pages + state pages
PUBLISHED = set(_read("published-pages.txt").split())   # addresses that have been online: a page never disappears just because it lost some links
def slugify(x): return re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")
STATE_PAGES = defaultdict(list)   # year -> [(state, slug, n)]
NO_PAGE = {}   # year -> links to states with too few papers for a page of their own (they jump to the paper on the year page)

def collection_body(y, rows_by_subj, state=None):
    body = []
    for i, (s_, rs) in enumerate(rows_by_subj):
        body.append(f'<details class="yr" id="{s_[0]}" open><summary><span>{E(s_[1])} — Trial SPM {y}{(" " + E(state)) if state else ""}</span><em>{sum(len(r["links"]) for r in rs)} pautan</em></summary><div class="rows">')
        body.extend(row_html(r, s_[0], year_ctx=y) for r in rs)
        body.append(f'<p class="srcl"><a href="/spm/{s_[0]}/#percubaan">Semua tahun untuk {E(s_[1])} →</a></p></div></details>')
        if (i + 1) % 4 == 0 and i + 1 < len(rows_by_subj): body.append(ad("incontent"))
    return body

# older state pages that are really in Google's index (Search Console → URL Inspection, 2026-12-25): do not throw them out
KEEP_INDEXED = {f"/soalan-percubaan-spm-{x}/" for x in ("2022/terengganu", "2023/pahang")}

def year_summary(y, rows_by_subj, st_count):
    rows_by_subj = [(s_, [r for r in rs if is_set(r)]) for s_, rs in rows_by_subj]
    sets = sum(len(rs) for _, rs in rows_by_subj)
    ans = sum(1 for _, rs in rows_by_subj for r in rs if any(l["k"] == "ans" for l in r["links"]))
    big = sorted(rows_by_subj, key=lambda x: -len(x[1]))[:6]
    tops = sorted(st_count.items(), key=lambda x: -x[1])[:6]
    li = [f"<li><b>{sets}</b> set soalan percubaan SPM {y} untuk <b>{len(rows_by_subj)}</b> subjek; <b>{ans}</b> set ({round(100*ans/sets) if sets else 0}%) disertakan skema jawapan.</li>",
          "<li><b>Subjek paling lengkap:</b> " + ", ".join(f'<a href="/spm/{s_[0]}/">{E(s_[1])}</a> ({len(rs)})' for s_, rs in big) + ".</li>"]
    if tops: li.append("<li><b>Negeri/institusi paling banyak kertas:</b> " + ", ".join(E(x) for x, _ in tops) + ".</li>")
    li.append(f"<li>Semua pautan dibuka terus (Google Drive), percuma tanpa daftar. Kertas baharu disemak kali terakhir {CHECKED}.</li>")
    return '<section class="tldr" aria-label="Ringkasan"><h2>Ringkasan Trial SPM %s</h2><ul>%s</ul></section>' % (y, "".join(li))

for y in trial_years:
    path = f"/soalan-percubaan-spm-{y}/"
    rows_by_subj = []
    for s_ in subjects_live:
        rs = [r for b in store[s_[0]].get("percubaan", []) for r in b["rows"] if r["year"] == y]
        if rs: rows_by_subj.append((s_, rs))
    total = sum(len(r["links"]) for _, rs in rows_by_subj for r in rs)
    # states with enough material get their own page
    st_count = defaultdict(int)
    for _, rs in rows_by_subj:
        for r in rs:
            if r["state"]: st_count[r["state"]] += len(r["links"])
    states_here = [(st, slugify(st), n) for st, n in sorted(st_count.items(), key=lambda x: -x[1]) if n >= 15 or f"{path}{slugify(st)}/" in PUBLISHED]
    STATE_PAGES[y] = states_here
    many = len(rows_by_subj) >= 10          # "Semua Subjek" only when that is true; otherwise name the subjects
    what = "Semua Subjek" if many else " & ".join(s_[1] for s_, _ in rows_by_subj[:3])
    h1 = f"Soalan Percubaan SPM {y} (Trial SPM {y}) + Skema Jawapan {what}"
    top_st = [x for x, _ in sorted(st_count.items(), key=lambda x: -x[1])[:5]]
    desc = (f"Trial SPM {y}: {total} pautan kertas soalan percubaan SPM {y} + skema jawapan untuk {str(len(rows_by_subj)) + ' subjek' if many else what}"
            + (f", ikut negeri ({', '.join(top_st)}{'…' if len(st_count) > 5 else ''})" if top_st else "") + ". Buka terus, percuma.")
    toc = "".join(f'<a href="#{s_[0]}">{E(s_[1])} <em>{sum(len(r["links"]) for r in rs)}</em></a>' for s_, rs in rows_by_subj)
    stl = "".join(f'<a href="{path}{sl}/">{E(st)} <em>{n}</em></a>' for st, sl, n in states_here)
    _own = {st for st, _, _ in states_here}     # states with a few papers have no page of their own: jump to them on this page
    _few = "".join(f'<a href="#r-{E(next(r["rid"] for _, rs in rows_by_subj for r in rs if r["state"] == st))}">{E(st)} <em>{n}</em></a>'
                   for st, n in sorted(st_count.items(), key=lambda x: -x[1]) if st not in _own)
    stl += _few; NO_PAGE[y] = _few.replace('href="#', f'href="{path}#')
    body = [f"<h1>{E(h1)}</h1>",
            f'<p class="lead">Himpunan <strong>{total}</strong> pautan soalan percubaan (trial) SPM {y} untuk <strong>{len(rows_by_subj)}</strong> subjek'
            + (f' daripada <strong>{len(st_count)}</strong> negeri/institusi' if st_count else '') + f'. Dikemas kini {TODAY}.</p>',
            year_summary(y, rows_by_subj, st_count),
            year_matrix(y, rows_by_subj),
            (f'<h2 class="mini">Ikut negeri</h2><nav class="tabs wrapw" aria-label="Negeri">{stl}</nav>' if stl else ""),
            f'<h2 class="mini">Ikut subjek</h2><nav class="tabs wrapw" aria-label="Subjek">{toc}</nav>',
            '<div class="filters" data-filters><input type="search" placeholder="Tapis (cth: kimia johor, kertas 2)" aria-label="Tapis">',
            '<select data-fs aria-label="Negeri"><option value="">Semua negeri</option>%s</select><span class="fcount" data-fcount></span></div>' % "".join('<option>%s</option>' % x for x in STATES),
            ad("top")]
    body += collection_body(y, rows_by_subj)
    yl = " · ".join(f'<a href="/soalan-percubaan-spm-{x}/">Trial SPM {x}</a>' for x in trial_years if x != y)
    body.append(f'<p class="muted">Tahun lain: {yl}</p>')
    body.append(ad("bottom"))
    faqs = [(f"Di mana boleh download soalan trial SPM {y}?",
             f"Halaman ini mengumpulkan {total} pautan soalan percubaan (trial) SPM {y} beserta skema jawapan untuk {len(rows_by_subj)} subjek. Klik butang Kertas 1, Kertas 2 atau Jawapan untuk membuka fail terus di Google Drive tanpa pendaftaran."),
            (f"Negeri mana yang ada soalan percubaan SPM {y}?",
             (f"Antaranya {', '.join(st for st, _, _ in states_here[:10])}. Negeri/institusi yang mempunyai cukup banyak kertas ada halaman sendiri." if states_here else "Pautan ditambah apabila kertas dikongsi secara awam.")),
            (f"Bilakah soalan percubaan SPM {y} dikeluarkan?",
             "Peperiksaan percubaan SPM biasanya diadakan oleh jabatan pendidikan negeri, MRSM, SBP dan sekolah beberapa bulan sebelum SPM. Laman ini dikemas kini apabila kertas dan skema jawapan baharu dikongsi."),
            (f"Subjek apa yang ada untuk trial SPM {y}?", f"Terdapat {len(rows_by_subj)} subjek termasuk " + ", ".join(s_[1] for s_, _ in rows_by_subj[:12]) + ".")]
    body.append('<section class="sec faq"><h2>Soalan Lazim</h2>' + "".join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faqs) + "</section>")
    page(path, f"Soalan Percubaan SPM {y} + Skema Jawapan (Trial SPM {y}) {'Semua Subjek & Negeri' if many else what}", desc, "\n".join(body),
         crumbs=[("Utama", "/"), (f"Trial SPM {y}", path)],
         lds=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "description": desc, "url": SITE_URL + path, "inLanguage": "ms-MY", "dateModified": TODAY, "isPartOf": WEB, "publisher": ORG,
               "mainEntity": item_list([(f"Trial SPM {y} {s_[1]}", f"{path}#{s_[0]}") for s_, _ in rows_by_subj])}, faq_ld(faqs)],
         keywords=f"soalan percubaan spm {y}, trial spm {y}, skema jawapan percubaan spm {y}, soalan trial spm {y}{' semua subjek' if many else ''}, trial paper spm {y}")

    # ---- one page per state for this year
    for st, sl, n in states_here:
        spath = f"{path}{sl}/"
        rbs = [(s_, [r for r in rs if r["state"] == st]) for s_, rs in rows_by_subj]
        rbs = [x for x in rbs if x[1]]
        tot = sum(len(r["links"]) for _, rs in rbs for r in rs)
        sh1 = f"Soalan Percubaan SPM {y} {st} (Trial SPM {st} {y}) + Skema Jawapan"
        has = [s_ for s_, rs in rbs if any(r["links"] for r in rs)]   # subjects whose files still exist
        sdesc = f"Trial SPM {y} {st}: {tot} pautan soalan percubaan SPM {y} {st} + skema jawapan untuk {len(has)} subjek — " + ", ".join(s_[1] for s_ in has[:6]) + "."
        others = "".join(f'<a href="{path}{sl2}/">{E(st2)}</a>' for st2, sl2, _ in states_here if sl2 != sl)
        s_top, s_full = state_report(y, st, rbs, rows_by_subj)
        sb = [f"<h1>{E(sh1)}</h1>",
              f'<p class="lead"><strong>{tot}</strong> pautan kertas soalan percubaan SPM {y} keluaran <strong>{E(st)}</strong> untuk <strong>{len(rbs)}</strong> subjek, beserta skema jawapan. Dikemas kini {TODAY}.</p>',
              s_top,
              f'<nav class="tabs wrapw" aria-label="Subjek">' + "".join(f'<a href="#{s_[0]}">{E(s_[1])}</a>' for s_, _ in rbs) + "</nav>",
              '<div class="filters" data-filters><input type="search" placeholder="Tapis (cth: kimia, kertas 2, jawapan)" aria-label="Tapis"><span class="fcount" data-fcount></span></div>',
              ad("top")]
        sb += collection_body(y, rbs, state=st)
        sb.append(s_full)
        sb.append(f'<section class="sec"><h2>Negeri lain — Trial SPM {y}</h2><nav class="tabs wrapw">{others}</nav><p class="muted"><a href="{path}">← Semua negeri &amp; subjek Trial SPM {y}</a></p></section>')
        sb.append(ad("bottom"))
        _st = [r for _, rs in rbs for r in rs if is_set(r)]; _an = sum(1 for r in _st if any(l["k"] == "ans" for l in r["links"]))
        sfaq = [(f"Ada skema jawapan untuk soalan percubaan SPM {y} {st}?",
                 (f"Ya, kebanyakan kertas percubaan SPM {y} {st} di halaman ini disertakan" if _an * 2 > len(_st) else f"Sebahagian sahaja: {_an} daripada {len(_st)} set percubaan SPM {y} {st} di halaman ini disertakan")
                 + " butang Jawapan / Skema berwarna hijau. Butang biru ialah kertas soalan."),
                (f"Subjek apa yang ada untuk trial SPM {st} {y}?", ", ".join(s_[1] for s_, _ in rbs) + ".")]
        sb.append('<section class="sec faq"><h2>Soalan Lazim</h2>' + "".join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in sfaq) + "</section>")
        page(spath, f"Soalan Percubaan SPM {y} {st} + Skema Jawapan (Trial SPM {st} {y})", sdesc, "\n".join(sb),
             crumbs=[("Utama", "/"), (f"Trial SPM {y}", path), (st, spath)],
             lds=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": sh1, "description": sdesc, "url": SITE_URL + spath, "inLanguage": "ms-MY", "dateModified": TODAY, "isPartOf": WEB, "publisher": ORG,
                   "mainEntity": item_list([(f"Trial SPM {y} {st} {s_[1]}", f"{spath}#{s_[0]}") for s_, _ in rbs])}, faq_ld(sfaq)],
             keywords=f"soalan percubaan spm {y} {st.lower()}, trial spm {st.lower()} {y}, skema jawapan percubaan spm {y} {st.lower()}",
             noindex=y not in trial_years[:2] and spath not in KEEP_INDEXED)   # older state pages repeat the year/subject pages: kept for visitors, not for Google

# ---- soalan sebenar page
path = "/soalan-sebenar-spm/"
rows_by_subj = [(s, [r for b in store[s[0]].get("sebenar", []) for r in b["rows"]]) for s in subjects_live]
rows_by_subj = [x for x in rows_by_subj if x[1]]
total = sum(len(r["links"]) for _, rs in rows_by_subj for r in rs)
body = ["<h1>Soalan Sebenar SPM Tahun Lepas + Jawapan (Semua Subjek)</h1>",
        f'<p class="lead"><strong>{total}</strong> pautan kertas peperiksaan sebenar SPM untuk <strong>{len(rows_by_subj)}</strong> subjek, kebanyakannya dengan ulasan atau contoh jawapan.</p>',
        '<section class="tldr" aria-label="Tentang bahan ini"><h2>Sebelum anda guna</h2><ul><li><b>Kertas</b> = soalan peperiksaan sebenar SPM. <b>Jawapan / ulasan</b> biasanya disediakan oleh guru atau penerbit, bukan skema rasmi Lembaga Peperiksaan.</li>'
        f'<li>{E(SITE_NAME)} bukan laman rasmi Kementerian Pendidikan Malaysia. Maklumat rasmi: <a href="https://lp.moe.gov.my/" target="_blank" rel="noopener">Lembaga Peperiksaan</a>.</li>'
        f'<li>Mencari kertas percubaan negeri, MRSM atau SBP? Lihat <a href="/soalan-percubaan-spm-{trial_years[0]}/">Trial SPM {trial_years[0]}</a>.</li></ul></section>',
        '<nav class="tabs wrapw">' + "".join(f'<a href="#{s[0]}">{E(s[1])}</a>' for s, _ in rows_by_subj) + "</nav>",
        '<div class="filters" data-filters><input type="search" placeholder="Tapis (cth: 2024, kertas 2)" aria-label="Tapis"><span class="fcount" data-fcount></span></div>', ad("top")]
for i_, (s, rs) in enumerate(rows_by_subj):
    body.append(f'<details class="yr" id="{s[0]}" open><summary><span>{E(s[1])} — Soalan Sebenar SPM</span><em>{sum(len(r["links"]) for r in rs)} pautan</em></summary><div class="rows">')
    body.extend(row_html(r, s[0]) for r in rs)
    body.append("</div></details>")
    if (i_ + 1) % 4 == 0: body.append(ad("incontent"))
body.append(ad("bottom"))
desc = f"{total} pautan soalan peperiksaan sebenar SPM tahun-tahun lepas untuk {len(rows_by_subj)} subjek, dengan ulasan jawapan. Bahasa Melayu, English, Sejarah, Matematik, Sains dan lain-lain."
page(path, f"Soalan Sebenar SPM Tahun Lepas + Jawapan Semua Subjek | {SITE_NAME}", desc, "\n".join(body),
     crumbs=[("Utama", "/"), ("Soalan Sebenar SPM", path)],
     lds=[{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Soalan Sebenar SPM", "description": desc, "url": SITE_URL + path, "inLanguage": "ms-MY"}],
     keywords="soalan sebenar spm, soalan spm tahun lepas, kertas spm sebenar, jawapan soalan sebenar spm")

# ---- search page + index
os.makedirs(os.path.join(OUT, "cari"), exist_ok=True)
json.dump({"s": {s[0]: [s[1], s[2]] for s in subjects_live}, "t": {k: v[0] for k, v in TYPES.items()}, "r": [r for r in search_index if any(r[5][1:])]},
          open(os.path.join(OUT, "cari", "index.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
page("/cari/", f"Cari Bahan SPM — Soalan Percubaan, Nota, Buku Teks | {SITE_NAME}",
     f"Cari antara {TOTAL} pautan bahan SPM ikut subjek, tahun, negeri dan jenis bahan.",
     '<h1>Cari bahan SPM</h1><div class="bigsearch"><input id="q" type="search" autofocus placeholder="cth: kimia %d johor jawapan"' % trial_years[0] + ' aria-label="Kata carian">'
     '<select id="qt" aria-label="Jenis"><option value="">Semua jenis</option>' + "".join(f'<option value="{k}">{E(v[0])}</option>' for k, v in TYPES.items()) + '</select></div>' +
     ad("top") + '<noscript><p><b>Carian memerlukan JavaScript.</b> Tanpa JavaScript, pilih terus:</p><p>Subjek: ' + " · ".join(f'<a href="/spm/{s_[0]}/">{E(s_[1])}</a>' for s_ in subjects_live) + '</p><p>Tahun: ' + " · ".join(f'<a href="/soalan-percubaan-spm-{y}/">Trial SPM {y}</a>' for y in trial_years) + '</p></noscript>' + '<p class="muted" id="qinfo">Taip sekurang-kurangnya 2 huruf. Gunakan beberapa kata untuk carian lebih tepat.</p><div id="results" class="rows"></div>',
     crumbs=[("Utama", "/"), ("Cari", "/cari/")], noindex=True)   # search results page: nothing for Google to index

# ---- next year's trial page, before any of its papers exist (e.g. /soalan-percubaan-spm-2027/ while the latest is 2026).
# It sits on the same URL the real year page will use, so it starts ranking months early; once a paper for that year
# is added (source site or admin "Kertas sendiri"), the loop above builds the full page there instead.
NEXT_YEAR = trial_years[0] + 1
if NEXT_YEAR not in trial_years:
    ny, cy = NEXT_YEAR, trial_years[0]
    path = f"/soalan-percubaan-spm-{ny}/"
    n_cy = sum(len(r["links"]) for s_ in subjects_live for b in store[s_[0]].get("percubaan", []) for r in b["rows"] if r["year"] == cy)
    subj_cards = "".join(f'<a class="card" href="/spm/{s_[0]}/"><b>{E(s_[1])}</b><span>Trial {cy} + nota →</span></a>'
                         for s_ in subjects_live if any(r["year"] == cy for b in store[s_[0]].get("percubaan", []) for r in b["rows"]))
    h1 = f"Trial SPM {ny}: Soalan Percubaan SPM {ny} + Skema Jawapan (Akan Datang)"
    desc = (f"Soalan percubaan (trial) SPM {ny} belum dikeluarkan — biasanya keluar sekitar Ogos hingga Oktober {ny}. "
            f"Sertai kumpulan calon SPM {ny} untuk notis terus, dan ulang kaji dengan {n_cy} pautan trial SPM {cy} sementara menunggu.")
    faqs = [
        (f"Bilakah soalan percubaan SPM {ny} akan keluar?",
         f"Peperiksaan percubaan SPM biasanya diadakan oleh jabatan pendidikan negeri, MRSM, SBP dan sekolah sekitar 2–3 bulan sebelum SPM. "
         f"Kertas dan skema jawapan trial SPM {ny} dijangka mula dikongsi sekitar Ogos hingga Oktober {ny}. Halaman ini akan dikemas kini sebaik kertas pertama keluar."),
        (f"Siapa calon SPM {ny}?",
         f"Calon SPM {ny} ialah pelajar Tingkatan 4 pada tahun {ny - 1} yang akan berada di Tingkatan 5 pada tahun {ny}. Tarikh rasmi peperiksaan diumumkan oleh Lembaga Peperiksaan, KPM."),
        (f"Apa patut saya buat sekarang sebelum trial SPM {ny} keluar?",
         f"Gunakan soalan percubaan SPM {cy} dan soalan sebenar SPM tahun lepas — format kertas hampir sama. Mulakan dengan topik Tingkatan 4 yang sudah dipelajari, dan semak jawapan dengan skema."),
        (f"Bagaimana mahu dapat notis apabila trial SPM {ny} keluar?",
         f"Sertai kumpulan calon SPM {ny} di halaman ini. Kami hantar notis sebaik kertas percubaan baharu ditambah, ikut subjek dan negeri."),
        (f"Saya guru — boleh saya kongsi kertas percubaan SPM {ny}?",
         "Boleh. Tekan butang WhatsApp untuk guru di halaman ini dan nyatakan nama sekolah serta subjek anda. Kertas yang dikongsi akan disusun ikut subjek dan negeri untuk manfaat semua calon."),
        ("Perlukah saya mendaftar atau membayar?", "Tidak. Semua pautan percuma dan boleh dibuka terus tanpa log masuk."),
    ]
    body = [f"<h1>{E(h1)}</h1>",
            f'<p class="lead">Soalan percubaan (trial) SPM {ny} <strong>belum dikeluarkan</strong>. Biasanya kertas trial dan skema jawapan mula dikongsi sekitar <strong>Ogos – Oktober {ny}</strong>. '
            f'Halaman ini akan dikemas kini sebaik kertas pertama keluar — semua subjek, ikut negeri.</p>',
            f'<section class="tldr"><h2>Ringkasan: Trial SPM {ny}</h2><ul>'
            f'<li><b>Status:</b> belum keluar (dikemas kini {TODAY}).</li>'
            f'<li><b>Dijangka:</b> Ogos – Oktober {ny}, kira-kira 2–3 bulan sebelum SPM {ny}.</li>'
            f'<li><b>Calon SPM {ny}:</b> pelajar Tingkatan 4 tahun {ny - 1}.</li>'
            f'<li><b>Sementara menunggu:</b> {n_cy} pautan <a href="/soalan-percubaan-spm-{cy}/">trial SPM {cy}</a> + skema jawapan, dan <a href="/soalan-sebenar-spm/">soalan sebenar SPM</a>.</li></ul></section>',
            f'<section class="sec cm-big" id="sertai"><h2>Dapatkan notis trial SPM {ny}</h2><div data-cm-big>'
            f'<p>🎓 <b>Calon SPM {ny}:</b> sertai kumpulan kami — kami beritahu sebaik kertas percubaan SPM {ny} keluar.</p>'
            f'<p>👩‍🏫 <b>Guru:</b> kongsi kertas percubaan SPM dengan calon seluruh Malaysia — sertai kumpulan guru melalui WhatsApp.</p></div><p class="muted">Ada kertas untuk dikongsi? <a href="/kongsi/">Hantar pautan Drive di sini →</a></p></section>',
            f'<section class="sec"><h2>Jangkaan masa trial SPM {ny}</h2><div class="src">'
            + "".join(f'<div class="row"><div class="rl">{E(a)}</div><div class="rc">{E(b)}</div></div>' for a, b in [
                (f"Jan – Jun {ny}", f"Pembelajaran Tingkatan 5. Ulang kaji dengan trial SPM {cy} dan soalan sebenar SPM."),
                (f"Jul – Sep {ny}", "Peperiksaan percubaan negeri, MRSM, SBP dan sekolah diadakan."),
                (f"Ogos – Okt {ny}", f"Kertas soalan dan skema jawapan trial SPM {ny} mula dikongsi dan ditambah ke halaman ini."),
                ("Selepas itu", f"Peperiksaan SPM {ny} (tarikh rasmi oleh Lembaga Peperiksaan, KPM)."),
            ]) + "</div></section>",
            f'<section class="sec"><h2>Ulang kaji sekarang: trial SPM {cy} ikut subjek</h2><div class="grid sm">{subj_cards}</div></section>',
            '<section class="sec faq"><h2>Soalan Lazim</h2>' + "".join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in faqs) + "</section>"]
    page(path, f"Trial SPM {ny} — Soalan Percubaan SPM {ny} + Skema Jawapan (Bila Keluar?) | {SITE_NAME}", desc, "\n".join(body),
         crumbs=[("Utama", "/"), (f"Trial SPM {ny}", path)],
         lds=[{"@context": "https://schema.org", "@type": "WebPage", "name": h1, "description": desc, "url": SITE_URL + path, "inLanguage": "ms-MY", "dateModified": TODAY}, faq_ld(faqs)],
         keywords=f"trial spm {ny}, soalan percubaan spm {ny}, skema jawapan percubaan spm {ny}, bila trial spm {ny} keluar, spm {ny}",
         noindex=True)   # no papers yet: out of Google and the sitemap (27 Dec 2026). The real year page above is indexable again once the first approved paper exists
else:
    NEXT_YEAR = None

# ---- /kongsi/: visitors share papers (Drive links). Goes to the worker; only the owner sees it in /admin → "Kiriman".
_sopts = "".join(f'<option value="{s_[0]}">{E(s_[1])}</option>' for s_ in sorted(subjects_live, key=lambda x: x[1]))
_yopts = "".join(f'<option{" selected" if y == trial_years[0] else ""}>{y}</option>' for y in range(trial_years[0] + 1, trial_years[0] - 8, -1))
_stl = "".join(f'<option value="{E(x)}">' for x in STATES)
kongsi_body = f"""<h1>Kongsi Kertas Percubaan SPM</h1>
<p class="lead">Ada kertas soalan percubaan (trial) SPM atau skema jawapan? Kongsi pautan Google Drive di sini. Kami <strong>semak dahulu</strong> sebelum menyiarkannya — kertas yang diterima akan disusun ikut subjek, tahun dan negeri untuk manfaat semua calon SPM.</p>
<form id="kf" class="kform" novalidate>
  <div class="kgrid">
    <label>Tahun<select name="y" required>{_yopts}</select></label>
    <label>Jenis<select name="t"><option value="percubaan">Soalan percubaan (trial)</option><option value="sebenar">Soalan sebenar SPM</option></select></label>
    <label>Subjek<select name="s" required><option value="">— pilih subjek —</option>{_sopts}</select></label>
    <label>Negeri / institusi<input name="st" list="kst" maxlength="80" required placeholder="cth. Johor, MRSM, SBP, SMK ABC"></label>
  </div>
  <datalist id="kst">{_stl}</datalist>
  <fieldset><legend>Pautan Google Drive <span class="muted">(isi yang ada sahaja)</span></legend>
    <label>Kertas 1<input name="k1" type="url" placeholder="https://drive.google.com/…"></label>
    <label>Kertas 2<input name="k2" type="url" placeholder="https://drive.google.com/…"></label>
    <label>Skema jawapan K1<input name="j1" type="url" placeholder="https://drive.google.com/…"></label>
    <label>Skema jawapan K2<input name="j2" type="url" placeholder="https://drive.google.com/…"></label>
    <label>Pautan lain (cth. Kertas 3, folder)<input name="lain" type="url" placeholder="https://…"></label>
  </fieldset>
  <p class="muted">Pastikan fail Drive dikongsi sebagai <b>"Sesiapa yang mempunyai pautan" (Anyone with the link)</b>.</p>
  <div class="kgrid">
    <label>Nombor WhatsApp anda<input name="wa" type="tel" maxlength="20" required placeholder="cth. 012-345 6789"></label>
    <label>Nama (pilihan)<input name="name" maxlength="80"></label>
    <label>Sekolah (pilihan)<input name="school" maxlength="120" placeholder="cth. SMK Taman ABC"></label>
  </div>
  <label>Catatan (pilihan)<textarea name="note" rows="2" maxlength="500"></textarea></label>
  <label class="hp" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>
  <button type="submit" class="kbtn">Hantar untuk semakan</button>
  <p id="kmsg" role="status"></p>
</form>
<p class="muted">Nombor WhatsApp hanya digunakan untuk menghubungi anda jika ada pertanyaan tentang kertas yang dikongsi, dan tidak dipaparkan di laman. Lihat <a href="/privasi/">Dasar Privasi</a>.</p>
<script>(function(){{var f=document.getElementById("kf"),m=document.getElementById("kmsg");
f.addEventListener("submit",function(e){{e.preventDefault();var d={{}};new FormData(f).forEach(function(v,k){{d[k]=String(v).trim()}});
if(!d.s){{m.className="kerr";m.textContent="Pilih subjek.";return}}if(!d.st){{m.className="kerr";m.textContent="Isi negeri / institusi.";return}}
if(!d.k1&&!d.k2&&!d.j1&&!d.j2&&!d.lain){{m.className="kerr";m.textContent="Masukkan sekurang-kurangnya satu pautan.";return}}
if(d.wa.replace(/\\D/g,"").length<9){{m.className="kerr";m.textContent="Masukkan nombor WhatsApp yang sah.";return}}
var b=f.querySelector("button");b.disabled=true;m.className="";m.textContent="Menghantar…";
fetch((window.BASE||"")+"/api/kongsi",{{method:"POST",headers:{{"content-type":"application/json"}},body:JSON.stringify(d)}}).then(function(r){{return r.json().then(function(j){{if(!r.ok)throw new Error(j.error||r.status);return j}})}})
.then(function(){{f.reset();m.className="kok";m.textContent="✓ Terima kasih! Kertas anda diterima dan akan disemak sebelum disiarkan.";try{{gtag("event","kongsi_kertas",{{}})}}catch(x){{}}}})
.catch(function(x){{m.className="kerr";m.textContent="Gagal hantar: "+x.message}}).then(function(){{b.disabled=false}})}})}})();</script>"""
page("/kongsi/", f"Kongsi Kertas Percubaan SPM (Trial SPM) — Hantar Pautan Drive | {SITE_NAME}",
     "Kongsi kertas soalan percubaan SPM dan skema jawapan dengan calon SPM seluruh Malaysia. Hantar pautan Google Drive — kami semak sebelum disiarkan.",
     kongsi_body, crumbs=[("Utama", "/"), ("Kongsi kertas", "/kongsi/")])

# ---- home
cards = []
for cat in CATEGORIES:
    ss = [s for s in subjects_live if s[3] == cat]
    if not ss: continue
    cards.append(f'<h3 class="cat">{E(cat)}</h3><div class="grid">' + "".join(
        f'<a class="card" href="/spm/{s[0]}/"><b>{E(s[1])}</b><small>{E(s[2])}</small><span>{count_links(s[0])} pautan</span></a>' for s in ss) + "</div>")
home_faqs = [
    ("Apakah " + SITE_NAME + "?", f"{SITE_NAME} ialah direktori percuma yang menyusun {TOTAL}+ pautan bahan SPM yang dikongsi secara awam — soalan percubaan (trial) {trial_years[-1]}–{trial_years[0]} dengan skema jawapan, soalan sebenar SPM, nota ringkas, latihan dan buku teks Tingkatan 4 & 5 — ikut subjek, tahun dan negeri."),
    ("Bagaimana cara mencari soalan percubaan SPM ikut negeri?", "Buka halaman subjek, kemudian pilih tahun dan negeri pada penapis. Setiap baris memaparkan butang Kertas 1, Kertas 2 dan Jawapan yang dibuka terus di Google Drive."),
    ("Adakah bahan ini percuma?", "Ya. Semua pautan adalah fail yang dikongsi secara awam oleh pemilik asal. Tiada pendaftaran atau bayaran diperlukan."),
    ("Apakah beza soalan percubaan (trial) dan soalan sebenar SPM?", "Soalan percubaan (trial) disediakan oleh jabatan pendidikan negeri, MRSM, SBP atau sekolah sebagai latihan sebelum SPM, manakala soalan sebenar ialah kertas peperiksaan SPM rasmi tahun-tahun lepas. Kedua-duanya ada di laman ini."),
    ("Berapa banyak subjek SPM yang ada?", f"{len(subjects_live)} subjek SPM, termasuk subjek teras, sains, perdagangan, bahasa, agama dan teknikal/vokasional."),
]
body = f"""
<section class="hero">
  <h1>Soalan Percubaan SPM (Trial SPM) {trial_years[-1]}–{trial_years[0]} + Skema Jawapan, Ikut Subjek &amp; Negeri</h1>
  <p class="lead">{E(SITE_TAGLINE)}. <strong>{TOTAL:,}</strong> pautan soalan percubaan, soalan sebenar, nota dan buku teks untuk <strong>{len(subjects_live)}</strong> subjek — klik terus, percuma, tiada pendaftaran. Kertas baharu disemak kali terakhir {CHECKED}.</p>
  <form class="bigsearch" action="/cari/" role="search"><input type="search" name="q" placeholder="Cari subjek, tahun, negeri… cth: sejarah 2025 kedah" aria-label="Cari"><button>Cari</button></form>
  <div class="quick">
    <a href="/soalan-percubaan-spm-{trial_years[0]}/">📝 Percubaan SPM {trial_years[0]}</a>
    <a href="/soalan-percubaan-spm-{trial_years[1]}/">📝 Percubaan SPM {trial_years[1]}</a>
    <a href="/soalan-sebenar-spm/">📄 Soalan Sebenar SPM</a>
    <a href="/cari/?t=nota">📚 Nota Ringkas</a>
    <a href="/cari/?t=bukuteks">📘 Buku Teks</a>
  </div>
  <p class="muted">Bahasa Melayu · <a href="/zh/" hreflang="zh-Hans" lang="zh-Hans">中文：SPM 预考卷</a> · <a href="/en/" hreflang="en" lang="en">English: SPM trial papers</a></p>
</section>
{jan_home()}{ad("top")}
<section class="sec" id="negeri"><h2>Trial SPM {trial_years[0]} ikut negeri</h2><nav class="tabs wrapw">{''.join(f'<a href="/soalan-percubaan-spm-{trial_years[0]}/{sl}/">{E(st)} <em>{n}</em></a>' for st, sl, n in STATE_PAGES[trial_years[0]])}{NO_PAGE.get(trial_years[0], '')}</nav></section>
<!--promo-->
<section id="subjek" class="sec"><h2>Pilih subjek</h2>{''.join(cards)}</section>
{ad("incontent")}
<section class="sec"><h2>Soalan percubaan ikut tahun</h2><div class="grid sm">{(f'<a class="card" href="/soalan-percubaan-spm-{NEXT_YEAR}/"><b>Trial SPM {NEXT_YEAR}</b><span>Akan datang — dapatkan notis →</span></a>' if NEXT_YEAR else '')}{''.join(f'<a class="card" href="/soalan-percubaan-spm-{y}/"><b>Trial SPM {y}</b><span>{len([1 for s_ in subjects_live if any(r["year"] == y for b in store[s_[0]].get("percubaan", []) for r in b["rows"])])} subjek</span></a>' for y in trial_years)}</div></section>
<section class="sec"><h2>Panduan</h2><div class="grid sm"><a class="card" href="/panduan-trial-spm/"><b>Cara guna soalan trial SPM</b><span>Panduan lengkap →</span></a></div></section>
<section class="sec"><h2>Info penting SPM</h2><div class="src">{''.join(
    '<div class="row"><div class="rl">%s</div><div class="rc">%s<a class="c c-doc" href="%s" target="_blank" rel="noopener">Halaman asal</a></div></div>' % (
        E(re.sub(r"[~_]+$", "", t)), chips([{"t": link_label(l["t"], clean_url(l["u"])), "u": clean_url(l["u"]), "k": "doc"} for g in pages[u]["groups"] for l in g["links"]][:4]), E(u))
    for t, u in info_links if pages[u]["groups"] or "jadual" in u or "doa" in u)}</div></section>
{ad("bottom")}
<section class="sec faq"><h2>Soalan Lazim</h2>{''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q, a in home_faqs)}</section>
"""
page("/", f"Soalan Percubaan SPM (Trial SPM) {trial_years[-1]}–{trial_years[0]} + Skema Jawapan, Semua Negeri | {SITE_NAME}",
     f"Direktori bahan SPM tersusun: {TOTAL:,} pautan soalan percubaan {trial_years[-1]}–{trial_years[0]} + skema jawapan ikut negeri, soalan sebenar SPM, nota ringkas dan buku teks untuk {len(subjects_live)} subjek.",
     body, lds=[{"@context": "https://schema.org", **WEB, "inLanguage": "ms-MY", "publisher": ORG,
                 "potentialAction": {"@type": "SearchAction", "target": SITE_URL + "/cari/?q={search_term_string}", "query-input": "required name=search_term_string"}},
                {"@context": "https://schema.org", **ORG, "logo": SITE_URL + "/og.png", "email": CONTACT},
                faq_ld(home_faqs)],
     keywords=f"soalan percubaan spm {trial_years[0]}, trial spm, skema jawapan spm, soalan sebenar spm, nota spm, buku teks tingkatan 4, buku teks tingkatan 5")

LINKS_CHECKED = max(json.loads(_read("dead-links.json") or "{}").values(), default="")   # day the Drive files were last opened one by one
# ---- admin (hidden, noindex): every row with its source links + Allite quiz inputs
adm_rows, adm_years, adm_states = [], set(), set()
for s_ in subjects_live:
    for t in TYPES:
        for b in store[s_[0]].get(t, []):
            for r in b["rows"]:
                lab = (r["label"] or r["ctx"] or r["h3"] or r["h2"]).strip(" :")
                ctx = r["ctx"].strip(" :")
                adm_rows.append({"id": r["rid"], "s": s_[0], "sn": s_[1], "t": t, "tn": TYPES[t][0], "y": r["year"] or "",
                                 "st": r["state"] or "", "l": (ctx + " › " + lab) if ctx and ctx != lab else lab,
                                 "src": r.get("src", ""), "p": BASE + "/spm/%s/" % s_[0],
                                 "k": [[l["t"], l["u"], l["k"]] for l in r["links"]]})
                # for the owner only (this file is behind the login): one clean record per set
                if r["rid"] in TRIAL:
                    ps, a_, _ = paper_facts(r)
                    adm_rows[-1].update(kertas=ps, skema=a_, semak=LINKS_CHECKED, hak="milik sendiri" if r.get("own") else "belum disahkan")
                if r["year"]: adm_years.add(r["year"])
                if r["state"]: adm_states.add(r["state"])
os.makedirs(os.path.join(OUT, "admin"), exist_ok=True)
json.dump({"rows": adm_rows, "subjects": [[s_[0], s_[1]] for s_ in subjects_live], "types": [[k, v[0]] for k, v in TYPES.items()],
           "years": sorted(adm_years, reverse=True), "states": [x for x in STATES if x in adm_states]},
          open(os.path.join(OUT, "admin", "rows.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
_wait = [l for l in PENDING if l[0].strip().lower() not in ("ok", "x")]
_done = [l for l in PENDING if l[0].strip().lower() in ("ok", "x")]
open(os.path.join(OUT, "admin", "semakan.html"), "w", encoding="utf-8").write(
    '<!doctype html><html lang="ms"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Semakan pautan baharu</title>'
    '<style>body{font:16px/1.5 system-ui,sans-serif;max-width:900px;margin:0 auto;padding:16px}li{margin:10px 0}a{color:#0b6b63}small{color:#555}</style></head><body>'
    f'<p><a href="./">← Admin</a></p><h1>Pautan baharu menunggu semakan: {len(_wait)}</h1>'
    '<p>Pautan ini <b>belum ada di laman</b>. Buka halaman sumber, cari butang yang dinamakan, kemudian semak subjek, tahun, negeri, jawapan dan hak guna.</p>'
    '<ol><li><a href="https://github.com/allite88/spmtrial/edit/main/data/pending.txt" target="_blank" rel="noopener">Buka daftar di GitHub</a>.</li><li>Cari kod yang sama. Tukar <b>?</b> kepada <b>ok</b> (terbit) atau <b>x</b> (tolak). Jangan padam baris.</li><li>Tekan Commit. Pautan “ok” terbit selepas kemas kini berikutnya berjaya.</li></ol>'
    + ("<h2>Menunggu</h2><ol>" + "".join(f'<li><b>{E(t or "Pautan")}</b> — <a href="{E(pg)}" target="_blank" rel="noopener">halaman sumber</a><br><small>{E(dt)} · kod {E(c)}</small></li>' for _, c, dt, pg, t in _wait) + "</ol>" if _wait else "<p>Tiada pautan baharu.</p>")
    + (f"<h2>Sudah diputuskan: {len(_done)}</h2><ul>" + "".join(f'<li>{"Diluluskan" if s_.strip().lower() == "ok" else "Ditolak"}: {E(t)} <small>{E(dt)} · kod {E(c)}</small></li>' for s_, c, dt, pg, t in _done) + "</ul>" if _done else "")
    + "</body></html>")
json.dump(QUIZ, open(os.path.join(OUT, "admin", "quiz_links.json"), "w", encoding="utf-8"), ensure_ascii=False)
_ah = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin.html"), encoding="utf-8").read()
_av = hashlib.sha1(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin.js"), "rb").read()).hexdigest()[:8]
_ah = _ah.replace('src="admin.js"', 'src="admin.js?v=%s"' % _av).replace('src="admin-site.js"', 'src="admin-site.js?v=%s"' % hashlib.sha1(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin-site.js"), "rb").read()).hexdigest()[:8]).replace('src="admin-own.js"', 'src="admin-own.js?v=%s"' % hashlib.sha1(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin-own.js"), "rb").read()).hexdigest()[:8]).replace('src="admin-kiriman.js"', 'src="admin-kiriman.js?v=%s"' % hashlib.sha1(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin-kiriman.js"), "rb").read()).hexdigest()[:8]).replace('src="admin-pesanan.js"', 'src="admin-pesanan.js?v=%s"' % hashlib.sha1(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin-pesanan.js"), "rb").read()).hexdigest()[:8])
_ah = _ah.replace("__SITE_NAME__", E(SITE_NAME)).replace("__CFG__", json.dumps({"repo": CFG.get("github_repo", "")}))
open(os.path.join(OUT, "admin", "index.html"), "w", encoding="utf-8").write(_ah)
# ---- print service: page counts (data/pagecount.json, made by scripts/pagecount.py) → /cetak.json  {rowId: [name, subject, [[label, pages, driveId], ...]]}
CETAK = {}
for a in adm_rows:
    if a["t"] != "percubaan" and a["id"] not in MOVED: continue
    files = []
    for t_, u_, k_ in a["k"]:
        m_ = _did.search(u_) if k_ in ("paper", "ans") else None
        p_ = PC.get(m_.group(1), {}).get("p") if m_ else None
        if p_: files.append([t_, p_, m_.group(1)])
    if files:
        nm = a["l"].split("›")[-1].strip()
        if a["sn"].lower() not in nm.lower(): nm = a["sn"] + " " + nm
        CETAK[a["id"]] = [nm, a["sn"], files]
json.dump(CETAK, open(os.path.join(OUT, "cetak.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
cetak_body = f"""<h1>🖨 Cetak Kertas Percubaan SPM</h1>
<p class="lead">Pilih kertas di halaman subjek (butang <b>🖨 Cetak</b> di sebelah setiap kertas), semak senarai di sini, kemudian pesan melalui WhatsApp. Kami cetak dan pos ke rumah anda.</p>
<div class="ct-info"><b>🖨 Cara kiraan harga</b>
<ul><li>Setiap muka kertas A4 memuatkan <b>2 halaman PDF</b> (kiri &amp; kanan), dicetak <b>depan &amp; belakang</b> — jadi <b>1 helai A4 = 4 halaman PDF</b>.</li>
<li>Harga: <b>RM0.20 sehelai A4</b>, termasuk helai terakhir yang separuh kosong. Contoh: kertas 31 halaman → 8 helai → RM1.60.</li>
<li>Setiap kertas (K1, K2, Jawapan) dicetak <b>berasingan</b>.</li>
<li>Pos <b>RM6.00</b> · <b>Percuma</b> untuk cetakan RM150 ke atas.</li>
<li>Tempoh: kertas siap &amp; dipos dalam <b>10 hari bekerja</b> selepas bayaran disahkan.</li></ul>
<p class="muted">Bayaran ini ialah caj perkhidmatan cetakan dan penghantaran sahaja. Semua kertas boleh dimuat turun secara percuma di laman ini.</p></div>
<div id="ct-app"><p class="muted">Memuatkan senarai…</p></div>
<noscript><p>Sila hidupkan JavaScript untuk menggunakan senarai cetakan.</p></noscript>"""
page("/cetak/", f"Cetak Kertas Percubaan SPM — Servis Cetakan & Pos | {SITE_NAME}",
     "Servis cetakan kertas soalan percubaan SPM dan skema jawapan: RM0.20 sehelai A4 (4 halaman PDF sehelai, depan & belakang), pos ke seluruh Malaysia. Pesan melalui WhatsApp.",
     cetak_body, crumbs=[("Utama", "/"), ("Cetak", "/cetak/")])

shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin.js"), os.path.join(OUT, "admin", "admin.js"))
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin-site.js"), os.path.join(OUT, "admin", "admin-site.js"))
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin-own.js"), os.path.join(OUT, "admin", "admin-own.js"))
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin-kiriman.js"), os.path.join(OUT, "admin", "admin-kiriman.js"))
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "admin-pesanan.js"), os.path.join(OUT, "admin", "admin-pesanan.js"))
print("admin rows:", len(adm_rows), "with quiz:", sum(1 for r in adm_rows if r["id"] in QUIZ))

# ---- static content pages
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pages_static.py"), encoding="utf-8").read())
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pages_lang.py"), encoding="utf-8").read())

# ---- 404
_known = json.dumps(sorted(set(SITEMAP)))
_404 = f"""<script>(function(){{
  // fix common mistakes automatically: wrong capitals, missing trailing slash, ".html"
  var known={_known}, base=window.BASE||"", p=location.pathname.slice(base.length)||"/";
  var c=decodeURIComponent(p).toLowerCase().replace(/index\\.html$/,"").replace(/\\.html$/,"/").replace(/\\/+$/,"")+"/";
  if(c!==p && known.indexOf(c)>-1){{location.replace(base+c+location.search+location.hash);return;}}
  // otherwise suggest a search with words from the bad address
  var q=decodeURIComponent(p).replace(/[\\/_-]+/g," ").replace(/\\.html?/,"").trim();
  var i=document.getElementById("q404"); if(i&&q) i.value=q;
}})();</script>"""
_cards = "".join(f'<a class="card" href="/spm/{s_[0]}/"><b>{E(s_[1])}</b><span>{count_links(s_[0])} pautan</span></a>' for s_ in sorted(subjects_live, key=lambda x: -count_links(x[0]))[:12])
page("/404.html", f"Halaman tidak dijumpai | {SITE_NAME}", "Halaman tidak dijumpai.",
     '<h1>Halaman tidak dijumpai</h1><p class="lead">Maaf, alamat ini tiada. Cuba cari bahan yang anda perlukan:</p>'
     '<form class="bigsearch" action="/cari/" role="search"><input id="q404" type="search" name="q" placeholder="cth: kimia 2026 johor" aria-label="Cari"><button>Cari</button></form>'
     '<div class="quick">' + "".join(f'<a href="/soalan-percubaan-spm-{y}/">📝 Trial SPM {y}</a>' for y in trial_years[:3]) +
     '<a href="/soalan-sebenar-spm/">📄 Soalan Sebenar SPM</a><a href="/">🏠 Utama</a></div>'
     f'<section class="sec"><h2>Subjek popular</h2><div class="grid sm">{_cards}</div></section>' + _404)
SITEMAP.remove("/404.html")

# ---- sitemap, robots, llms.txt
sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for p_ in SITEMAP:
    pr = "1.0" if p_ == "/" else ("0.9" if "percubaan" in p_ else "0.8")
    sm.append(f"<url><loc>{SITE_URL}{p_}</loc><lastmod>{PAGE_DATES[p_][1]}</lastmod><changefreq>weekly</changefreq><priority>{pr}</priority></url>")
sm.append("</urlset>")
open(os.path.join(OUT, "sitemap.xml"), "w").write("\n".join(sm))
if AD_CLIENT:
    open(os.path.join(OUT, "ads.txt"), "w").write("google.com, %s, DIRECT, f08c47fec0942fa0\n" % AD_CLIENT.replace("ca-pub-", "pub-"))
for _f in ("og.png", "favicon.ico", "icon-192.png", "icon-180.png"):   # real icon files: Google cannot use an icon written inside the page
    shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), _f), os.path.join(OUT, _f))
_shp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shopee", "img")
if os.path.isdir(_shp): shutil.copytree(_shp, os.path.join(OUT, "shopee", "img"), dirs_exist_ok=True)   # Shopee listing images
if CFG.get("indexnow_key"):
    open(os.path.join(OUT, CFG["indexnow_key"] + ".txt"), "w").write(CFG["indexnow_key"])
open(os.path.join(OUT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nDisallow: /cari/index.json\nDisallow: /admin/\n\nSitemap: {SITE_URL}/sitemap.xml\n")
llms = [f"# {SITE_NAME}", "", f"> {SITE_TAGLINE}. Direktori percuma {TOTAL} pautan bahan SPM (Sijil Pelajaran Malaysia) yang dikongsi secara awam: soalan percubaan (trial) {trial_years[-1]}–{trial_years[0]} dengan skema jawapan ikut negeri, soalan sebenar SPM, nota ringkas, latihan dan buku teks KSSM Tingkatan 4 & 5.", "",
        "## Halaman utama", f"- [Soalan Sebenar SPM]({SITE_URL}/soalan-sebenar-spm/): kertas peperiksaan sebenar SPM tahun lepas, semua subjek"]
llms += [f"- [Soalan Percubaan SPM {y}]({SITE_URL}/soalan-percubaan-spm-{y}/): trial SPM {y} + skema jawapan, semua subjek" for y in trial_years]
llms += ([f"- [Trial SPM {NEXT_YEAR}]({SITE_URL}/soalan-percubaan-spm-{NEXT_YEAR}/): belum keluar; dijangka Ogos–Oktober {NEXT_YEAR}; sertai kumpulan untuk notis"] if NEXT_YEAR else [])
llms += [f"- [Panduan Trial SPM]({SITE_URL}/panduan-trial-spm/): apa itu trial SPM dan cara menggunakannya",
         f"- [SPM 预考卷（中文）]({SITE_URL}/zh/): 各科各州 SPM 预考卷、答案与历年试题的中文说明",
         f"- [SPM trial papers (English)]({SITE_URL}/en/): SPM trial papers with answers by subject and state, and which papers are bilingual"]
llms += ["", f"## Trial SPM {trial_years[0]} ikut negeri"]
llms += [f"- [Soalan Percubaan SPM {trial_years[0]} {st}]({SITE_URL}/soalan-percubaan-spm-{trial_years[0]}/{sl}/): {n} pautan" for st, sl, n in STATE_PAGES[trial_years[0]]]
_facts = ["", "## Fakta ringkas (dikira automatik)"]
for _y in trial_years[:3]:
    _rs = [r for s_ in subjects_live for b in store[s_[0]].get("percubaan", []) for r in b["rows"] if r["year"] == _y]
    if _rs:
        _rs = [r for r in _rs if is_set(r)]
        _a = sum(1 for r in _rs if any(l["k"] == "ans" for l in r["links"]))
        _subj = len({s_[0] for s_ in subjects_live for b in store[s_[0]].get("percubaan", []) for r in b["rows"] if r["year"] == _y})
        _facts.append(f"- Trial SPM {_y}: {len(_rs)} set soalan percubaan untuk {_subj} subjek; {_a} set ada skema jawapan. Halaman: {SITE_URL}/soalan-percubaan-spm-{_y}/")
_facts.append(f"- Kertas baharu disemak kali terakhir {CHECKED_DAY}. Semua fail dibuka terus di Google Drive, percuma tanpa pendaftaran.")
llms += _facts
llms += ["", "## Subjek"]
for s in subjects_live:
    yrs = sorted({r["year"] for b in store[s[0]].get("percubaan", []) for r in b["rows"] if r["year"]})
    llms.append(f"- [{s[1]} ({s[2]})]({SITE_URL}/spm/{s[0]}/): {count_links(s[0])} pautan" + (f"; percubaan {yrs[0]}–{yrs[-1]}" if yrs else "") +
                "; " + ", ".join(TYPES[t][0] for t in TYPES if store[s[0]].get(t)))
open(os.path.join(OUT, "llms.txt"), "w").write("\n".join(llms) + "\n")

json.dump(NEW_DATES, open(os.path.join(ROOT, "data", "page-dates.json"), "w"), indent=0, sort_keys=True)
open(os.path.join(_ROOT, "data", "published-pages.txt"), "w", encoding="utf-8").write("\n".join(sorted(PUBLISHED | {p_ for p_ in NEW_DATES if p_.endswith("/")})) + "\n")
print(f"Built {len(SITEMAP)} pages, {TOTAL} links, {len(subjects_live)} subjects, years {trial_years}")
for s in subjects_live:
    print(f"  {s[0]:20} {count_links(s[0]):5}  " + " ".join(f"{t}:{count_links(s[0], t)}" for t in TYPES if store[s[0]].get(t)))
print("unmatched pages:", len(info_links))
for t, u in info_links: print("   ", t[:70], u)
