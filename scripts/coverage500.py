#!/usr/bin/env python3
"""Which of the 500 test questions can the built site answer, and is the answer right?

    python3 scripts/coverage500.py SPM-GEO-500.xlsx --out coverage.csv [--site site]

This tests OUR pages only. It says nothing about Google rankings or what an AI recommends.
State-paper questions: finds the subject page's rows for that state + year, and checks that the state × year table shows the same numbers.
"""
import argparse, collections, csv, html, os, re
import openpyxl
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUB = {"Matematik Tambahan": "addmath", "Matematik": "matematik", "Prinsip Perakaunan": "prinsip-perakaunan", "Bahasa Melayu": "bm", "Perniagaan": "perniagaan",
       "Kimia": "kimia", "Sejarah": "sejarah", "Fizik": "fizik", "Biologi": "biologi", "Ekonomi": "ekonomi", "Sains": "sains"}
STATES = ["Johor", "Selangor", "Kedah", "Pulau Pinang", "Perak"]
txt = lambda h: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()

def main():
    a = argparse.ArgumentParser(); a.add_argument("xlsx"); a.add_argument("--out", required=True); a.add_argument("--site", default=os.path.join(ROOT, "site")); a = a.parse_args()
    ws = openpyxl.load_workbook(a.xlsx, read_only=True)["模拟检索500"]
    Q = [(r[0], r[1], r[2]) for r in list(ws.iter_rows(values_only=True))[1:] if r[2]]
    pg = {}
    def page(slug):
        if slug not in pg: pg[slug] = open(os.path.join(a.site, "spm", slug, "index.html"), encoding="utf-8").read()
        return pg[slug]
    out = []
    for no, grp, q in Q:
        name = next((n for n in SUB if n in q), None); slug = SUB.get(name); res, note, url, ok = "", "", "", ""
        if grp == "州卷":
            st = next((s for s in STATES if s in q), None); y = re.search(r"20\d\d", q)[0]
            h = page(slug); url = f"/spm/{slug}/"
            sec = h[h.find('<section id="percubaan"'):]; sec = sec[:sec.find("</section>")]
            rows = re.findall(r'<div class="row" id="(r-[^"]+)" data-y="%s" data-s="%s"[^>]*>(.*?)</div></div>' % (y, st), sec, re.S)
            rows = [x for x in rows if re.search(r'class="c c-paper"|class="c c-ans"[^>]*title="(?:Kertas|Paper|Soalan)\b', x[1])]
            n = len(rows); an = sum('class="c c-ans"' in b for _, b in rows)
            m = re.search(r'title="Trial SPM %s %s %s: (\d+) set, (\d+) ada' % (re.escape(name), st, y), h)
            shown = (int(m[1]), int(m[2])) if m else (0, 0)
            ok = "一致" if shown == (n, an) else f"不一致 表格{shown} 实际{(n, an)}"
            if n: url += "#" + rows[0][0]
            res = "有卷且有答案" if an else ("有卷，缺答案" if n else "没有此卷（页面如实显示 –）")
            note = f"{n} 套，{an} 套有答案"
        elif grp == "章节":
            f, b = re.search(r"Tingkatan (\d) Bab (\d+)", q).groups(); h = page(slug); url = f"/spm/{slug}/"
            rx = re.compile(r"(?:T%s|Tingkatan %s|Form %s|F%s)\b.{0,12}?(?:Bab|Chapter) 0?%s\b|(?:Bab|Chapter) 0?%s\b.{0,12}?(?:T%s|Tingkatan %s|Form %s)\b" % (f, f, f, f, b, b, f, f, f), re.I)
            hits = len(rx.findall(txt(h[h.find("<main"):])))
            res = "部分：有该章资料，无在线即时对答案或中文讲解" if hits else "没有该章资料"; note = f"该章在页面出现 {hits} 次"
        elif grp == "解题":
            t = re.sub(r"^SPM |^Latihan objektif | (contoh soalan|中文解释|common mistakes|SPM jawapan).*$", "", q)
            t = re.sub(r"^SPM ", "", t); found = [s for s in set(SUB.values()) if re.search(r"\b" + re.escape(t) + r"\b", txt(page(s)), re.I)]
            res = "部分：课题有列出，无解题讲解" if found else "没有"; note = "课题：" + t; url = f"/spm/{found[0]}/" if found else ""
        else: res = "不在本站范围（升学咨询）"
        out.append([no, grp, q, res, note, ok, url])
    with open(a.out, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh); w.writerow(["题号", "组别", "问题", "站内结果", "依据", "表格与实际", "答案页面"]); w.writerows(out)
    for g in dict.fromkeys(o[1] for o in out): print(g, dict(collections.Counter(o[3] for o in out if o[1] == g)))
    print("表格核对:", dict(collections.Counter(o[5] for o in out if o[5])))
if __name__ == "__main__": main()
