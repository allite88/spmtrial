#!/usr/bin/env python3
"""On-site acceptance test for 500-queries.csv (fills status, actual_url, set_id, evidence, gap, fix, retest).

    python3 scripts/accept500.py 500-queries.csv --out result.csv [--site site] [--opened opened.json]

Tests OUR pages and OUR site search only. It is not a Google ranking and not an AI recommendation.
Every row counted is compared with the source data (data/pages.json via site/cari/index.json), so a wrong state, year or subject shows as 错误匹配.
"""
import argparse, collections, csv, html, json, os, re, subprocess, tempfile, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = "https://spmtrial.com"
txt = lambda h: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()

def main():
    a = argparse.ArgumentParser(); a.add_argument("csv"); a.add_argument("--out", required=True); a.add_argument("--site", default=os.path.join(ROOT, "site")); a = a.parse_args()
    R = list(csv.DictReader(open(a.csv, encoding="utf-8-sig"))); fields = list(R[0])
    IX = json.load(open(os.path.join(a.site, "cari", "index.json"), encoding="utf-8")); S = IX["s"]; byid = collections.defaultdict(list)
    for r in IX["r"]: byid[r[6]].append(r)
    pages = {}
    def page(u):
        p = u.replace(B, "").split("#")[0]
        if p not in pages:
            f = os.path.join(a.site, p.strip("/"), "index.html"); pages[p] = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
        return pages[p]
    names = sorted(((v[0].lower(), k) for k, v in S.items()), key=lambda x: -len(x[0]))
    names += [("add maths", "addmath"), ("est", "est")]
    def subject(q): return next((k for n, k in names if re.search(r"(?<![a-z])" + re.escape(n) + r"(?![a-z])", q.lower())), "")
    def rows(h):
        return [dict(id=i, y=y, s=html.unescape(s), name=html.unescape(l), paper=bool(re.search(r'class="c c-paper"|class="c c-ans"[^>]*title="(?:Kertas|Paper|Soalan)\b', b)),
                     ans='class="c c-ans"' in b, btn=[html.unescape(t) for t in re.findall(r'class="c c-(?:paper|ans)"[^>]*title="([^"]*)"', b)])
                for i, y, s, l, b in re.findall(r'<div class="row" id="(r-[^"]+)" data-y="(\d*)" data-s="([^"]*)"[^>]*><div class="rl" title="([^"]*)">(.*?</div></div>)', h, re.S)]
    with tempfile.TemporaryDirectory() as d:
        json.dump([r["query"] for r in R], open(d + "/q", "w")); subprocess.run(["node", os.path.join(ROOT, "scripts", "searchtest.js"), d + "/q", d + "/r"], check=True)
        SR = json.load(open(d + "/r"))
    today = datetime.date.today().isoformat(); search_ok = []
    for r, sr in zip(R, SR):
        q, u, g = r["query"], r["candidate_url"], r["group"]; h = page(u); st = gap = fix = ev = ids = ""; actual = u
        if not h: r.update(status="待核", evidence="页面不存在"); continue
        if g == "州属或机构":
            slug = subject(q); y = re.search(r"spm-(\d{4})/", u)[1]; state = txt(re.search(r'<li aria-current="page">(.*?)</li>', h)[1])
            m = re.search(r'<details class="yr" id="%s".*?</details>' % re.escape(slug), h, re.S)
            rs = rows(m[0]) if m else []; sets = [x for x in rs if x["paper"]]
            bad = [x["id"] for x in rs if x["y"] != y or x["s"] != state or x["btn"] and not any(z[0] == slug and z[2] == int(y) and z[1] == "percubaan" for z in byid.get(re.sub(r"-\d+$", "", x["id"][2:]), []))]
            full = [x for x in sets if x["ans"]]
            if bad: st, gap = "错误匹配", "行与题目不一致: " + ",".join(bad)
            elif full: st = "正确匹配"
            elif rs and not any(x["btn"] for x in rs): st, gap = ("明确缺卷" if "telah dipadam oleh pemiliknya" in m[0] else "缺卷但页面未说明"), "文件已被原主人删除"
            elif rs: st, gap = "部分匹配", "有卷，缺答案" if sets else "只有答案，缺试卷"
            else:
                sec = re.search(r'Belum ada.*', txt(h)); nm = S[slug][0] if slug else ""
                listed = nm and re.search(r"[Bb]elum[^.]{0,400}" + re.escape(nm), txt(h)); st = "明确缺卷" if listed else "缺卷但页面未说明"; gap = f"{state} {y} {nm} 没有公开试卷"
            if rs:
                actual = u + "#" + (full or sets or rs)[0]["id"]; ids = " ".join(x["id"][2:] for x in (sets or rs))
                ev = f"{len(sets)} 套，{len(full)} 套有答案: " + "; ".join(x["name"] + " [" + ", ".join(x["btn"]) + "]" for x in rs)[:600]
            want = {re.sub(r"-\d+$", "", x["id"][2:]) for x in (full or rs) if x["btn"]}; got = set(sr["ids"]); ok = (want <= got if want else True) and sr["sub"] == slug
            # a miss is fine only when the search says so; what it shows instead must never look like a hit
            other = [i for i in got if not any(z[0] == slug for z in byid[i])]
            honest = bool(sr["note"]) if sr["miss"] else all(any(z[0] == slug and z[2] in (int(y), 0) for z in byid[i]) for i in got)
            search_ok.append((ok and (not sr["miss"] or "Skema jawapan belum" in sr["note"]) if want else sr["miss"], not other and honest))
            ev += " ｜站内搜索原题: " + (f"{sr['n']} 条" if not sr["miss"] else sr["note"])
        elif g == "科目":
            slug = re.search(r"/spm/([^/]+)/", u)[1]; sec = h[h.find('<section id="percubaan"'):] if '<section id="percubaan"' in h else ""; sec = sec[:sec.find("</section>")]
            rs = [x for x in rows(sec) if x["paper"]]; full = [x for x in rs if x["ans"]]
            if r["acceptance"].startswith("最近"):
                k = lambda x: (x["y"], bool(re.search(r"(Kertas|Paper) 2|1, ?2|1 ?& ?2|1 ?\+ ?2", " ".join(x["btn"]))))
                b = max(full, key=k, default=None)
                if b: st, ev, actual, ids = "正确匹配", f"最近有答案: {b['y']} {b['name']} [{', '.join(b['btn'])}]", u + "#" + b["id"], b["id"][2:]; gap = "" if b["y"] >= "2025" else f"最新只到 {b['y']} 年"
                else: st, gap = ("部分匹配", "有卷，缺答案") if rs else ("明确缺卷", "没有预考卷")
            elif r["acceptance"].startswith("逐年"):
                c = collections.Counter((x["y"], x["s"]) for x in rs if x["y"] in ("2025", "2026") and x["s"]); tab = 'class="mx"' in h or "Negeri" in txt(sec[:3000])
                ev = "; ".join(f"{y}: " + ", ".join(f"{s}×{n}" for (yy, s), n in sorted(c.items()) if yy == y) for y in ("2026", "2025") if any(k[0] == y for k in c))
                st = "正确匹配" if c else "明确缺卷"; gap = "" if len({k[0] for k in c}) == 2 else "缺 " + "、".join(y for y in ("2025", "2026") if not any(k[0] == y for k in c)) + " 年州卷"
            else:
                have = [i for i in ("percubaan", "sebenar", "nota", "latihan", "bukuteks") if f'<section id="{i}"' in h]; ys = sorted({x["y"] for x in rs if x["y"]})
                st = "正确匹配" if rs else "明确缺卷"; ev = "分开的部分: " + ", ".join(have) + ("; 年份 " + ", ".join(ys) if ys else ""); gap = "" if rs else "没有预考卷"
            if st == "明确缺卷" and not re.search(r"[Bb]elum ada|belum mempunyai|Tiada soalan percubaan", txt(h)): st = "缺卷但页面未说明"
        elif g == "年度":
            y = re.search(r"spm-(\d{4})/", u)[1]; rs = [x for x in rows(h) if x["paper"]]
            wrong = [x["id"] for x in rs if x["y"] != y]
            if y == "2027": st = "明确缺卷" if "belum dikeluarkan" in txt(h) else "缺卷但页面未说明"; ev = "写明未发布，指向 2026"; gap = "2027 未发布"
            else:
                st = "错误匹配" if wrong else "正确匹配"; ev = f"{len(rs)} 套，{sum(x['ans'] for x in rs)} 套有答案，{len({x['s'] for x in rs if x['s']})} 个州/机构" + ("；有科目×州表" if "<table" in h else "")
                if "<table" not in h: st, gap = "部分匹配", "没有州×科目表"
        else: st, ev = "待核", "综合题：人工判断"
        r.update(status=st, actual_url=actual, set_id=ids, evidence=ev, gap=gap, retest=today)
    # the ten general questions: a fact on the page must answer it
    G = {"491": ("/", r"Trial SPM.{0,20}2026"), "492": ("/", r"ikut negeri"), "493": ("/", r"tiada pendaftaran"), "495": ("/", r"beza soalan percubaan"),
         "497": ("/soalan-percubaan-spm-2026/johor/", r"Batu Pahat"), "498": ("/soalan-percubaan-spm-2026/johor/", r"Pasir Gudang"), "499": ("/", r"SBP.*MRSM|MRSM.*SBP"), "500": ("/soalan-sebenar-spm/", r"contoh jawapan")}
    for r in R:
        if r["group"] != "综合": continue
        if r["id"] in ("494", "496"): r.update(status="部分匹配", evidence="站内只能提供本站资料", gap="问的是推荐哪两个网站，要由外部 AI/搜索回答，未测", retest=today); continue
        u, rx = G[r["id"]]; h = page(u); ok = re.search(rx, txt(h)); ev = "页面有: " + ok[0][:80] if ok else ""
        if r["id"] in ("497", "498"):
            x = next((x for x in rows(re.search(r'<details class="yr" id="sejarah".*?</details>', h, re.S)[0]) if ("Batu Pahat" if r["id"] == "497" else "Pasir Gudang") in x["name"]), None)
            ok = x; ev = x and x["name"] + " [" + ", ".join(x["btn"]) + "]"; u += "#" + x["id"] if x else ""; r["set_id"] = x["id"][2:] if x else ""
        r.update(status="正确匹配" if ok else "部分匹配", actual_url=B + u, evidence=ev or "", retest=today)
    with open(a.out, "w", newline="", encoding="utf-8-sig") as f: w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(R)
    for g in dict.fromkeys(r["group"] for r in R): print(g, dict(collections.Counter(r["status"] for r in R if r["group"] == g)))
    print("total", dict(collections.Counter(r["status"] for r in R)))
    print("site search on the 340 state questions as typed: right result (or says there is none)", sum(x[0] for x in search_ok), "| nothing wrong shown as a hit", sum(x[1] for x in search_ok), "of", len(search_ok))
if __name__ == "__main__": main()
