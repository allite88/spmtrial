#!/usr/bin/env python3
"""Which KSSM chapters come up in the latest trial papers, state by state.
    python3 scripts/topics.py --ocr PATH_TO_OCR_TOOL --cache DIR [--subj addmath,fizik]
Downloads the question papers (not the answers) of the latest trial year, reads their text (PDF text layer, else macOS
Vision OCR through the small `ocr` tool), drops cover / formula / table pages, and counts chapter keywords.
Writes data/topics.json  {subject: {"y", "sets", "read", "ch": [[form, no, title, setsWithChapter, mentions], ...], "per": {...}}}.
Re-runs reuse the cached PDFs and texts."""
import json, os, re, sys, subprocess, urllib.request, collections
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "topics.json")
DL = "https://drive.usercontent.google.com/download?id=%s&export=download&confirm=t"
ID = re.compile(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:.*&)?id=)([\w-]{20,})")
SKIP_PAGE = re.compile(r"rumus-rumus berikut|following formulae|jadual kebarangkalian|probability table|maklumat untuk calon|"
                       r"information for candidates|arahan kepada calon|instructions? to candidates|kertas (soalan|peperiksaan) ini mengandungi|"
                       r"halaman kosong|blank page|jadual berkala unsur|periodic table of elements|join telegram", re.I)

# (form, chapter, title, keyword regex) — a chapter counts in a set when its keywords appear at least MIN_HITS times
T = {
 "addmath": [
  (4, 1, "Fungsi", r"fungsi gubahan|fungsi songsang|composite function|inverse function|fungsi f\b|f\s*-\s*1\s*\(|\bfg\s*\(|\bgf\s*\("),
  (4, 2, "Fungsi Kuadratik", r"kuadratik|quadratic|punca-punca|pembezalayan|discriminant|b\s*2\s*-\s*4\s*ac"),
  (4, 3, "Sistem Persamaan", r"persamaan serentak|simultaneous equation|tiga pemboleh ubah|three variables|sistem persamaan|system of (linear )?equation"),
  (4, 4, "Indeks, Surd dan Logaritma", r"logaritma|logarithm|\blog|\bsurd|persamaan indeks"),
  (4, 5, "Janjang", r"janjang|progression|sebutan ke-|th term|ketakterhinggaan|to infinity|nisbah sepunya|beza sepunya|common ratio|common difference"),
  (4, 6, "Hukum Linear", r"hukum linear|linear law|penyuaian terbaik|best fit|tak linear|non-linear"),
  (4, 7, "Geometri Koordinat", r"lokus|locus|titik tengah|midpoint|tembereng garis|line segment|persamaan garis lurus|equation of (the )?straight line|serenjang|perpendicular|selari|parallel"),
  (4, 8, "Vektor", r"vektor|vector|kolinear|collinear"),
  (4, 9, "Penyelesaian Segi Tiga", r"petua sinus|petua kosinus|sine rule|cosine rule|berambiguiti|ambiguous|luas segi tiga|area of (the )?triangle"),
  (4, 10, "Nombor Indeks", r"nombor indeks|index number|indeks gubahan|composite index|pemberat|weightage|tahun asas|base year"),
  (5, 1, "Sukatan Membulat", r"radian|panjang lengkok|arc length|sektor|sector|tembereng|perimeter"),
  (5, 2, "Pembezaan", r"pembezaan|differentiat|dy\s*/\s*dx|d\s*y\s*d\s*x|tangen|tangent|titik pegun|turning point|stationary|kadar perubahan|rate of change|perubahan kecil|small change"),
  (5, 3, "Pengamiran", r"pengamiran|integrat|kamir|∫|luas rantau|area of (the )?region|isi padu|volume generated|dikisarkan|revolved"),
  (5, 4, "Pilih Atur dan Gabungan", r"pilih atur|permutation|gabungan|combination|bilangan cara|number of ways"),
  (5, 5, "Taburan Kebarangkalian", r"binomial|taburan normal|normal distribution|skor-z|z-score|pemboleh ubah rawak|random variable|sisihan piawai|standard deviation"),
  (5, 6, "Fungsi Trigonometri", r"\bsek\b|kosek|\bkot\b|\bsec\b|cosec|\bcot\b|identiti|identity|sudut berganda|double angle|sudut majmuk|compound angle|y\s*=\s*\d*\s*(sin|kos|cos|tan)"),
  (5, 7, "Pengaturcaraan Linear", r"pengaturcaraan linear|linear programming|kekangan|constraint|fungsi objektif|objective function"),
  (5, 8, "Kinematik Gerakan Linear", r"zarah|particle|halaju|velocity|pecutan|acceleration|sesaran|displacement|titik tetap|fixed point"),
 ],
 "matematik": [
  (4, 1, "Fungsi dan Persamaan Kuadratik", r"kuadratik|quadratic"),
  (4, 2, "Asas Nombor", r"asas (dua|lima|lapan|tiga|empat|enam|tujuh|sembilan|\d)|base (two|five|eight|\d)|nombor dalam asas|\)\s*[2-9]\b"),
  (4, 3, "Penaakulan Logik", r"pernyataan|statement|implikasi|implication|akas|songsangan|kontrapositif|converse|contrapositive|deduktif|induktif|deductive|inductive|hujah|argument"),
  (4, 4, "Operasi Set", r"venn|set semesta|universal set|pelengkap|complement|persilangan|intersection|kesatuan|union|ξ"),
  (4, 5, "Rangkaian dalam Teori Graf", r"teori graf|graph theory|bucu|vert(ex|ices)|subgraf|subgraph|berpemberat|weighted graph|graf terarah|directed graph|pokok|\btree\b|darjah|degree"),
  (4, 6, "Ketaksamaan Linear dalam Dua Pemboleh Ubah", r"ketaksamaan linear|linear inequalit|rantau berlorek|shaded region|ketaksamaan"),
  (4, 7, "Graf Gerakan", r"graf jarak-masa|distance-time|graf laju-masa|speed-time|laju purata|average speed|pecutan|acceleration|nyahpecutan|deceleration|laju seragam|uniform speed"),
  (4, 8, "Sukatan Serakan Data Tak Terkumpul", r"julat antara kuartil|interquartile|plot kotak|box plot|batang-dan-daun|stem-and-leaf|varians|variance|plot titik|dot plot|kuartil"),
  (4, 9, "Kebarangkalian Peristiwa Bergabung", r"kebarangkalian|probability|bersandar|dependent|saling eksklusif|mutually exclusive"),
  (4, 10, "Matematik Pengguna: Pengurusan Kewangan", r"pengurusan kewangan|financial management|pelan kewangan|financial plan|aliran tunai|cash flow|matlamat kewangan|financial goal|pendapatan aktif|pendapatan pasif"),
  (5, 1, "Ubahan", r"ubahan|variation|berubah secara|varies|secara langsung|directly|secara songsang|inversely|bergabung|jointly"),
  (5, 2, "Matriks", r"matriks|matri(x|ces)"),
  (5, 3, "Matematik Pengguna: Insurans", r"insurans|insurance|premium|deduktibel|deductible|ko-insurans|co-insurance"),
  (5, 4, "Matematik Pengguna: Percukaian", r"cukai|\btax|pelepasan|relief|rebat|rebate|pendapatan bercukai|chargeable income"),
  (5, 5, "Kekongruenan, Pembesaran dan Gabungan Transformasi", r"kongruen|congruen|pembesaran|enlargement|faktor skala|scale factor|transformasi|transformation|translasi|translation|pantulan|reflection|putaran|rotation|teselasi|tessellation"),
  (5, 6, "Nisbah dan Graf Fungsi Trigonometri", r"trigonometri|trigonometric|\bsin\b|\bkos\b|\bcos\b|\btan\b"),
  (5, 7, "Sukatan Serakan Data Terkumpul", r"data terkumpul|grouped data|histogram|poligon kekerapan|frequency polygon|ogif|ogive|kekerapan longgokan|cumulative frequency|selang kelas|class interval"),
  (5, 8, "Pemodelan Matematik", r"pemodelan|mathematical model|model matematik"),
 ],
 "fizik": [
  (4, 1, "Pengukuran", r"kuantiti asas|base quantit|kuantiti terbitan|derived quantit|kuantiti vektor|kuantiti skalar|ralat|error|pemboleh ubah dimanipulasikan|manipulated variable"),
  (4, 2, "Daya dan Gerakan I", r"momentum|impuls|impulse|inersia|inertia|jatuh bebas|free fall|hukum gerakan newton|newton's (first|second|third)|pecutan|acceleration|halaju|velocity"),
  (4, 3, "Kegravitian", r"kegravitian|gravitation|satelit|satellite|halaju lepas|escape velocity|kepler|orbit"),
  (4, 4, "Haba", r"muatan haba tentu|specific heat|haba pendam|latent heat|keseimbangan terma|thermal equilibrium|boyle|charles|gay-lussac|hukum gas|gas law"),
  (4, 5, "Gelombang", r"gelombang|\bwaves?\b|interferens|interference|pembelauan|diffraction|amplitud|amplitude|frekuensi|frequency|panjang gelombang|wavelength|elektromagnet|electromagnetic spectrum"),
  (4, 6, "Cahaya dan Optik", r"kanta|\blens|indeks biasan|refractive index|pantulan dalam penuh|total internal reflection|sudut genting|critical angle|cermin|mirror|mikroskop|microscope|teleskop|telescope"),
  (5, 1, "Daya dan Gerakan II", r"daya paduan|resultant force|leraian|resolution of (a )?force|keseimbangan daya|equilibrium of force|kekenyalan|elasticity|hooke|pemalar spring|spring constant"),
  (5, 2, "Tekanan", r"tekanan|pressure|pascal|archimedes|bernoulli|manometer|apungan|buoyan"),
  (5, 3, "Elektrik", r"beza keupayaan|potential difference|rintangan|resistance|daya gerak elektrik|electromotive|e\.?m\.?f|kuasa elektrik|electrical power|litar selari|parallel circuit|litar sesiri|series circuit|ammeter|voltmeter"),
  (5, 4, "Keelektromagnetan", r"keelektromagnetan|electromagnet|aruhan|induction|transformer|motor|faraday|lenz|fleming|penjana|generator|solenoid"),
  (5, 5, "Elektronik", r"sinar katod|cathode ray|termion|thermionic|diod|diode|rektifikasi|rectification|transistor|semikonduktor|semiconductor"),
  (5, 6, "Fizik Nuklear", r"radioaktif|radioactiv|separuh hayat|half-life|alfa|alpha|gama|gamma|pembelahan|fission|pelakuran|fusion|cacat jisim|mass defect|nukleus|nucleus"),
  (5, 7, "Fizik Kuantum", r"kuantum|quantum|foton|photon|fotoelektrik|photoelectric|fungsi kerja|work function|frekuensi ambang|threshold frequency|planck"),
 ],
 "kimia": [
  (4, 2, "Jirim dan Struktur Atom", r"struktur atom|atomic structure|nombor proton|proton number|nombor nukleon|nucleon number|isotop|isotope|susunan elektron|electron arrangement|takat lebur|melting point|takat beku|freezing point|lengkung pemanasan|heating curve|lengkung penyejukan|cooling curve"),
  (4, 3, "Konsep Mol, Formula dan Persamaan Kimia", r"\bmol\b|\bmoles?\b|jisim molar|molar mass|formula empirik|empirical formula|formula molekul|molecular formula|avogadro|isi padu molar|molar volume|jisim atom relatif|relative atomic mass|jisim formula relatif"),
  (4, 4, "Jadual Berkala Unsur", r"jadual berkala|periodic table|kumpulan 1\b|group 1\b|kumpulan 17|group 17|kumpulan 18|group 18|unsur peralihan|transition element|halogen|logam alkali|alkali metal|kala 3|period 3"),
  (4, 5, "Ikatan Kimia", r"ikatan ion|ionic bond|ikatan kovalen|covalent bond|ikatan hidrogen|hydrogen bond|ikatan datif|dative bond|ikatan logam|metallic bond|van der waals"),
  (4, 6, "Asid, Bes dan Garam", r"\basid\b|\bacid|alkali|nilai ph|ph value|peneutralan|neutrali[sz]ation|pentitratan|titration|garam|\bsalt|larutan piawai|standard solution|mendakan|precipitate"),
  (4, 7, "Kadar Tindak Balas", r"kadar tindak balas|rate of reaction|teori perlanggaran|collision theory|mangkin|catalyst|tenaga pengaktifan|activation energy"),
  (4, 8, "Bahan Buatan dalam Industri", r"aloi|alloy|\bkaca\b|\bglass|seramik|ceramic|komposit|composite|gangsa|bronze|keluli|steel|duralumin|piuter|pewter"),
  (5, 1, "Keseimbangan Redoks", r"redoks|redox|pengoksidaan|oxidation|penurunan|reduction|sel kimia|chemical cell|elektrolisis|electrolysis|siri elektrokimia|electrochemical series|pengaratan|rusting|elektrod|electrode"),
  (5, 2, "Sebatian Karbon", r"hidrokarbon|hydrocarbon|alkana|alkane|alkena|alkene|alkohol|alcohol|asid karboksilik|carboxylic|\bester|siri homolog|homologous|isomer|iupac"),
  (5, 3, "Termokimia", r"termokimia|thermochemi|haba tindak balas|heat of|haba peneutralan|haba pembakaran|haba penyesaran|haba pemendakan|eksotermik|exothermic|endotermik|endothermic|aras tenaga|energy level|δh|ΔH"),
  (5, 4, "Polimer", r"polimer|polymer|monomer|getah|rubber|pemvulkanan|vulcani[sz]|lateks|latex"),
  (5, 5, "Kimia Konsumer dan Industri", r"sabun|\bsoap|detergen|detergent|minyak dan lemak|oils and fats|bahan tambah makanan|food additive|\bubat|medicine|kosmetik|cosmetic|nanoteknologi|nanotechnology|teknologi hijau|green technology"),
 ],
 "sejarah": [
  (4, 1, "Warisan Negara Bangsa", r"negara bangsa|kesultanan melayu melaka|kerajaan alam melayu|hukum kanun|undang-undang laut|warisan"),
  (4, 2, "Kebangkitan Nasionalisme", r"nasionalisme|nationalism|kesatuan melayu muda|\bkmm\b|kaum muda|al-imam|pan-islam|kesatuan melayu singapura"),
  (4, 3, "Konflik Dunia dan Pendudukan Jepun", r"jepun|japan|perang dunia|world war|bintang tiga|mpaja|force 136|kempeitai"),
  (4, 4, "Era Peralihan Kuasa British", r"malayan union|macmichael|kongres melayu|pentadbiran tentera british|british military administration|\bbma\b"),
  (4, 5, "Persekutuan Tanah Melayu 1948", r"persekutuan tanah melayu 1948|perjanjian persekutuan tanah melayu|jawatankuasa kerja|jawatankuasa perundingan|federation of malaya agreement"),
  (4, 6, "Ancaman Komunis dan Pengisytiharan Darurat", r"komunis|communis|darurat|emergency|rancangan briggs|briggs|kampung baru|\bpkm\b|rundingan baling"),
  (4, 7, "Usaha ke Arah Kemerdekaan", r"sistem ahli|member system|hubungan antara kaum|\bclc\b|pakatan murni|parti perikatan|rundingan kemerdekaan"),
  (4, 8, "Pilihan Raya", r"pilihan raya|election|majlis perundangan persekutuan|pilihan raya perbandaran"),
  (4, 9, "Perlembagaan Persekutuan Tanah Melayu 1957", r"suruhanjaya reid|reid commission|perlembagaan persekutuan tanah melayu"),
  (4, 10, "Pemasyhuran Kemerdekaan", r"pemasyhuran kemerdekaan|proclamation of independence|31 ogos 1957|stadium merdeka"),
  (5, 1, "Kedaulatan Negara", r"kedaulatan|sovereignty"),
  (5, 2, "Perlembagaan Persekutuan", r"perlembagaan persekutuan|federal constitution|kontrak sosial|social contract|kewarganegaraan|citizenship|kedudukan istimewa|perkara \d+"),
  (5, 3, "Raja Berperlembagaan dan Demokrasi Berparlimen", r"raja berperlembagaan|constitutional monarch|demokrasi berparlimen|parliamentary democracy|yang di-pertuan agong|parlimen|parliament|dewan rakyat|dewan negara|pengasingan kuasa|separation of powers"),
  (5, 4, "Sistem Persekutuan", r"sistem persekutuan|federal system|senarai persekutuan|federal list|senarai negeri|state list|senarai bersama|concurrent list"),
  (5, 5, "Pembentukan Malaysia", r"pembentukan malaysia|formation of malaysia|cobbold|jawatankuasa setia kawan|perjanjian malaysia|malaysia agreement|gagasan malaysia|konfrontasi|confrontation|tuntutan filipina|philippine claim"),   # textbook 5.3 and 5.6
  (5, 6, "Cabaran Selepas Pembentukan Malaysia", r"pemisahan singapura|separation of singapore|13 mei"),
  (5, 7, "Membina Kesejahteraan Negara", r"rukun negara|kesejahteraan|perpaduan|integrasi nasional|dasar pendidikan kebangsaan|dasar kebudayaan kebangsaan"),
  (5, 8, "Membina Kemakmuran Negara", r"dasar ekonomi baru|new economic policy|\bdeb\b|rancangan malaysia|malaysia plan|felda|wawasan 2020|vision 2020|kemakmuran"),
  (5, 9, "Dasar Luar Malaysia", r"dasar luar|foreign policy|asean|komanwel|commonwealth|\bpbb\b|united nations|\boic\b|\boki\b|zopfan|negara berkecuali|non-aligned"),
  (5, 10, "Kecemerlangan Malaysia di Persada Dunia", r"persada dunia|pengaman|peacekeep|angkasawan|astronaut|kecemerlangan"),
 ],
}
MIN_HITS = 2

def fetch(fid, cache):
    p = os.path.join(cache, fid + ".pdf")
    if not os.path.exists(p) or os.path.getsize(p) < 1000:
        req = urllib.request.Request(DL % fid, headers={"User-Agent": "Mozilla/5.0"})
        b = urllib.request.urlopen(req, timeout=180).read()
        if not b.startswith(b"%PDF"): raise ValueError("not a pdf")
        open(p, "wb").write(b)
    return p

def text_of(fid, cache, ocr):
    tp = os.path.join(cache, fid + ".txt")
    if os.path.exists(tp): return open(tp, encoding="utf-8").read()
    p = fetch(fid, cache)
    t = subprocess.run([ocr, p], capture_output=True, text=True, timeout=900).stdout
    open(tp, "w", encoding="utf-8").write(t)
    return t

def clean(t):
    pages = t.split("\fPAGE ")
    return "\fPAGE ".join(pg for pg in pages if not SKIP_PAGE.search(pg[:1500]))

def main():
    ocr = sys.argv[sys.argv.index("--ocr") + 1]
    cache = sys.argv[sys.argv.index("--cache") + 1]
    only = sys.argv[sys.argv.index("--subj") + 1].split(",") if "--subj" in sys.argv else list(T)
    os.makedirs(cache, exist_ok=True)
    rows = json.load(open(os.path.join(ROOT, "site", "admin", "rows.json"), encoding="utf-8"))["rows"]
    res = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for s in only:
        rs = [r for r in rows if r["s"] == s and r["t"] == "percubaan" and str(r["y"]).isdigit()]
        y = max(int(r["y"]) for r in rs)
        rs = [r for r in rs if int(r["y"]) == y]
        jobs = []
        for r in rs:
            if r["l"].startswith("Koleksi"): continue          # a list of collections, not one set
            ids = [ID.search(l[1]).group(1) for l in r["k"] if l[2] == "paper" and ID.search(l[1])]
            if ids: jobs.append((r, ids))
        allids = sorted({i for _, ids in jobs for i in ids})
        print("%s %d: %d sets, %d question papers" % (s, y, len(jobs), len(allids)), flush=True)
        texts = {}
        def work(fid):
            try: texts[fid] = clean(text_of(fid, cache, ocr))
            except Exception as e: print("  skip", fid, type(e).__name__, flush=True)
        with ThreadPoolExecutor(4) as ex: list(ex.map(work, allids))
        regs = [(f, n, title, re.compile(rx, re.I)) for f, n, title, rx in T[s]]
        per, read = {}, 0
        for r, ids in jobs:
            txt = "\n".join(texts.get(i, "") for i in ids)
            if len(txt) < 2000: continue          # unreadable set
            read += 1
            # each question page goes to the chapter whose keywords it mentions most (a page holds about one question)
            pg = collections.Counter()
            for page in txt.split("\fPAGE "):
                hits = [(len(rx.findall(page)), "%d-%d" % (f, n)) for f, n, _, rx in regs]
                best = max(hits)
                if best[0] >= MIN_HITS: pg[best[1]] += 1
            per[r["id"]] = {"l": r["l"], "c": {"%d-%d" % (f, n): len(rx.findall(txt)) for f, n, _, rx in regs}, "pg": dict(pg)}
        ch = []
        for f, n, title, _ in regs:
            k = "%d-%d" % (f, n)
            ch.append([f, n, title, sum(1 for v in per.values() if v["c"][k] >= MIN_HITS), sum(v["c"][k] for v in per.values()),
                       sum(v["pg"].get(k, 0) for v in per.values())])
        res[s] = {"y": y, "sets": len(jobs), "read": read, "ch": ch, "per": per}
        tp = sum(c[5] for c in ch) or 1
        print("  read %d sets; " % read + ", ".join("%s %d%%" % (c[2][:18], round(100 * c[5] / tp)) for c in sorted(ch, key=lambda c: -c[5])), flush=True)
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)

if __name__ == "__main__":
    main()
