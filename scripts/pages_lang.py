# Chinese and English landing pages (/zh/, /en/). Run by build.py via exec, after pages_static.py.
# Numbers come from the link data, so they follow the site. Fixed on purpose: the bilingual counts and the exam formats (read from 2025/2026 papers).
def _lang_pages():
    sets_of = lambda y: [(s_[0], r) for s_ in subjects_live for b in store[s_[0]].get("percubaan", []) for r in b["rows"] if r["year"] == y and is_set(r)]
    has_ans = lambda r: any(l["k"] == "ans" for l in r["links"])
    # newest year that already has a full collection: the first few papers of a new year must not empty these pages
    Y = next((y for y in trial_years if len(sets_of(y)) >= 100), trial_years[0])
    Q = sets_of(Y); n = len(Q); a = sum(has_ans(r) for _, r in Q); k = len({s for s, _ in Q})
    names = {s_[0]: s_[1] for s_ in subjects_live}
    def sub(s): q = [r for x, r in Q if x == s]; return len(q), sum(map(has_ans, q)), len({r["state"] for r in q if r["state"]})
    def state(name): q = [r for _, r in Q if r["state"] == name]; return len(q), sum(map(has_ans, q))
    STATES = [("johor","Johor","柔佛"),("selangor","Selangor","雪兰莪"),("perak","Perak","霹雳"),("pahang","Pahang","彭亨"),("melaka","Melaka","马六甲"),("negeri-sembilan","Negeri Sembilan","森美兰"),("kedah","Kedah","吉打"),("kelantan","Kelantan","吉兰丹"),("perlis","Perlis","玻璃市"),("terengganu","Terengganu","登嘉楼"),("kuala-lumpur","Kuala Lumpur","吉隆坡"),("sarawak","Sarawak","砂拉越"),("pulau-pinang","Pulau Pinang","槟城"),("sabah","Sabah","沙巴"),("putrajaya","Putrajaya","布城"),("mrsm","MRSM","MRSM（玛拉初级理科学院）"),("sbp","SBP","SBP（全寄宿学校）")]
    live_states = {sl for _, sl, _ in STATE_PAGES[Y]}
    STATES = sorted((x for x in STATES if x[0] in live_states), key=lambda x: -state(x[1])[0])
    ZH = {"bm":"国文","bi":"英文","sejarah":"历史","matematik":"数学","addmath":"高级数学（高数）","fizik":"物理","kimia":"化学","biologi":"生物","sains":"科学","pendidikan-moral":"道德教育","bahasa-cina":"华文","prinsip-perakaunan":"会计","perniagaan":"商业","ekonomi":"经济","geografi":"地理","sains-komputer":"电脑科学"}
    yl = f"/soalan-percubaan-spm-{Y}/"
    def tbl(head, rows): return '<div class="tblw"><table class="cmp"><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join((f"<th>{c}</th>" if i == 0 else f"<td>{c}</td>") for i, c in enumerate(r)) + "</tr>" for r in rows) + "</tbody></table></div>"
    def years(t): return " · ".join(f'<a href="/soalan-percubaan-spm-{y}/">{y}</a>{t % len(sets_of(y))}' for y in trial_years if y <= Y and y > 2018)
    faq = lambda h, qs: f'<section class="sec faq"><h2>{h}</h2>' + "".join(f"<details open><summary>{q}</summary><p>{x}</p></details>" for q, x in qs) + "</section>"
    cina = [r for x, r in Q if x == "bahasa-cina"]; cst = {r["state"] for r in cina if r["state"]}
    czh = "、".join(z.split("（")[0] for _, m, z in STATES if m in cst)
    
    # ---------------- Chinese
    zfaq = [("SPM 预考卷要钱吗？","下载免费，也不用注册。只有请我们代印和邮寄才收费。"),
     ("预考卷和 SPM 真题有什么不同？","预考卷（Percubaan / Trial）由各州教育局、MRSM、SBP 或学校出题，在 SPM 之前考。真题（Soalan Sebenar）是考试局正式考试用过的卷子。"),
     ("每份卷子都有答案吗？",f"不是。{Y} 年 {n} 套中有 {a} 套附答案。有的只附其中一张卷的答案，请看绿色按钮的名称，例如 Jawapan K1 就是 Kertas 1 的答案。"),
     ("数学和理科卷有中文版吗？","这里没有中文版。数学、高数、物理、化学、生物和科学的预考卷，很多是马来文和英文双语。"),
    ] + ([(f"{NEXT_YEAR} 年的预考卷什么时候有？",f'预计 {NEXT_YEAR} 年 8 月至 10 月陆续出现，日期由各州决定。进度看 <a href="/soalan-percubaan-spm-{NEXT_YEAR}/">Trial SPM {NEXT_YEAR}</a>。')] if NEXT_YEAR else [])
    zh = f"""<article class="prose"><h1>SPM 预考卷 {Y} 与历年试题：各州试卷和答案，免费下载</h1>
<p class="lead">SPMTrial 收集了 <strong>{n} 套 {Y} 年 SPM 预考卷</strong>，包括 {k} 个科目，其中 {a} 套附答案。你可以按科目或州属找，点一下就打开，免费，不用注册。</p>
<p>网站的其他页面是马来文，因为试卷名称也是马来文。这一页用中文告诉你怎么找、怎么看。</p>
<h2>按科目找 {Y} 年预考卷</h2>
{tbl(["科目","马来文名称","试卷套数","附答案"],[[f'<a href="/spm/{s}/">{z}</a>',names[s],sub(s)[0],sub(s)[1]] for s,z in ZH.items() if s in names and sub(s)[0]])}
<p class="muted">一套 = 一个州或学校的一科试卷，可能有 Kertas 1、Kertas 2 和答案。其他科目看 <a href="/#subjek">全部科目</a>。</p>
<h2>按州属找 {Y} 年预考卷</h2>
{tbl(["州属 / 学校","试卷套数","附答案"],[[f'<a href="{yl}{sl}/">{z}</a>',*state(m)] for sl,m,z in STATES])}
<h2>华文（Bahasa Cina）预考卷</h2>
<p>{Y} 年目前有 <strong>{len(cina)} 套</strong>华文预考卷，{sum(map(has_ans,cina))} 套附答案，来自{czh}{"等地" if any(not r["state"] for r in cina) else ""}。都放在 <a href="/spm/bahasa-cina/">华文科页面</a>。</p>
<h2>看懂按钮上的马来文</h2>
{tbl(["按钮","意思"],[["Kertas 1 / Kertas 2","试卷一 / 试卷二"],["Jawapan / Skema","答案 / 评分标准"],["Jawapan K1 K2","试卷一和试卷二的答案"],["Soalan Percubaan","预考卷（Trial）"],["Soalan Sebenar","SPM 真题"],["Nota / Latihan","笔记 / 练习"],["Negeri / Tahun","州属 / 年份"]])}
<h2>国文和历史考什么？</h2>
{tbl(["试卷","时间","分数","内容"],[["国文 Kertas 1（1103/1）","2 小时","100","作文：A 组必答，写 150–200 字；B 组 4 题选 1 题，写 350–500 字"],["国文 Kertas 2（1103/2）","2 小时 30 分钟","100","语法与应用 35 分，理解 35 分，摘要（rumusan）30 分"],["历史 Kertas 1（1249/1）","1 小时","40","40 题选择题，全部作答"],["历史 Kertas 2（1249/2）","2 小时 30 分钟","100","A 组结构题 40 分，全部作答；B 组作文题 60 分，答 3 题"]])}
<p class="muted">根据 2026 年预考卷整理，正式规定以考试局为准。</p>
<h2>预考卷怎么用才有效</h2>
<ol><li>先做 {Y} 年的卷子，再做旧年份。</li><li>按照真正的考试时间做，不看笔记。</li><li>对答案时，看评分标准里哪些关键词和步骤有分。</li><li>把错的题按课题记下来，先复习错最多的课题。</li><li>再做另一个州的同科试卷，看看有没有进步。</li></ol>
<h2>往年预考卷和 SPM 真题</h2>
<p>预考卷：{years("（%d 套）")}</p>
<p>真题：<a href="/soalan-sebenar-spm/">SPM 历年真题（Soalan Sebenar）</a>。各科有的年份不同，不是每年每科都齐全。</p>
<h2>不方便打印？</h2>
<p>我们可以代印和邮寄。每张 A4 纸 RM0.20（一张可印 4 页 PDF），邮费 RM6，印刷满 RM150 免邮费，付款确认后 10 个工作日内寄出。<a href="/cetak/">查看打印服务</a></p>
<h2>试卷从哪里来？</h2>
<p>文件由原主人公开分享，大多放在 Google Drive，我们只整理链接。标签可能有错，做题前请先看试卷封面。发现错误，可以电邮 <a href="mailto:sgece88@gmail.com">sgece88@gmail.com</a>。</p></article>""" + faq("常见问题", zfaq)
    
    # ---------------- English
    BI = [("matematik","Mathematics",43,60),("addmath","Additional Mathematics",55,82),("fizik","Physics",50,129),("kimia","Chemistry",44,69),("sains","Science",32,53),("biologi","Biology",19,68)]
    EN = {"bm":"Malay Language (Bahasa Melayu)","bi":"English","sejarah":"History (Sejarah)","matematik":"Mathematics","addmath":"Additional Mathematics","fizik":"Physics","kimia":"Chemistry","biologi":"Biology","sains":"Science","sains-komputer":"Computer Science","prinsip-perakaunan":"Principles of Accounting","perniagaan":"Business","ekonomi":"Economics","geografi":"Geography","pendidikan-moral":"Moral Education","pendidikan-islam":"Islamic Education","bahasa-cina":"Chinese Language","bahasa-tamil":"Tamil Language"}
    # subject x year and state x year, so an English reader can go straight to e.g. English 2021 or Melaka 2024
    EY = [y for y in trial_years if y <= Y and y > 2018]
    ALL = {y: sets_of(y) for y in EY}
    def cnt(q): return f"{len(q)}" + (f" ({sum(map(has_ans, q))})" if q else "")
    sy = tbl(["Subject", *EY], [[f'<a href="/spm/{s}/">{e}</a>', *(cnt([r for x, r in ALL[y] if x == s]) if any(x == s for x, _ in ALL[y]) else "–" for y in EY)] for s, e in EN.items() if s in names])
    SLY = {y: {sl for _, sl, _ in STATE_PAGES.get(y, [])} for y in EY}
    def sc(y, sl, m):
        q = [r for _, r in ALL[y] if r["state"] == m]
        return "–" if not q else f'<a href="/soalan-percubaan-spm-{y}/{sl}/" title="{m} {y}">{len(q)}</a>' if sl in SLY[y] else str(len(q))
    sty = tbl(["State / school group", *EY], [[m, *(sc(y, sl, m) for y in EY)] for sl, m, _ in STATES])
    def past(s): return sorted({r["year"] for b in store[s].get("sebenar", []) for r in b["rows"] if r["year"] and any(l["k"] == "paper" for l in r["links"])}, reverse=True)
    PY = [(s, e, past(s)) for s, e in EN.items() if s in names]
    pyt = tbl(["Subject", "Years listed"], [[f'<a href="/spm/{s}/#sebenar">{e}</a>', ", ".join(map(str, v))] for s, e, v in PY if v])
    bi21 = [r for x, r in ALL.get(2021, []) if x == "bi"]; mel = {y: [r for _, r in ALL[y] if r["state"] == "Melaka"] for y in EY}; biz = [r for y in EY for x, r in ALL[y] if x == "perniagaan"]
    efaq = [("Are SPM trial papers available in English?","Many Mathematics, Additional Mathematics, Physics, Chemistry, Biology and Science papers print each question in Malay and English. We found no bilingual note on the History papers we read."),
     ("Do the papers come with answers?",f"Most do. {a} of the {n} sets for {Y} include an answer scheme. Some schemes cover only one paper, so read the green button: “Jawapan K1” means answers for Paper 1."),
     ("Where are the answer schemes for a certain subject and year?",f"Open the subject page and look for the year heading. For example, the English page lists {len(bi21)} sets for 2021 and {sum(map(has_ans, bi21))} of them have at least one answer file. The green buttons are the answers."),
     ("Are there Business trial papers from different states?",f"Yes. Business is called Perniagaan in Malay. We list {len(biz)} sets from {min(EY)} to {max(EY)}, from several states."),
     ("Where can I find Melaka SPM trial papers?",f'We list {sum(len(v) for v in mel.values())} Melaka sets from {min(EY)} to {max(EY)}. The {Y} ones are on the <a href="{yl}melaka/">Melaka {Y} page</a>.'),
     ("Is it free?","Yes. Every link opens without payment or sign-up. Only our optional printing and postage service is paid."),
     ("Are trial papers the same as past-year SPM papers?","No. Trial papers are set by state education departments, MRSM, SBP or schools and are taken before the SPM. Past-year papers are the ones used in the real exam."),
    ] + ([(f"When will the {NEXT_YEAR} trial papers be out?",f'We expect them between August and October {NEXT_YEAR}. Each state sets its own dates. Check <a href="/soalan-percubaan-spm-{NEXT_YEAR}/">Trial SPM {NEXT_YEAR}</a>.')] if NEXT_YEAR else [])
    en = f"""<article class="prose"><h1>SPM Trial Papers {Y} with Answers, by Subject and State</h1>
<p class="lead">SPMTrial lists <strong>{n} sets of {Y} SPM trial papers</strong> in {k} subjects. {a} sets include an answer scheme. Every link opens directly, free, with no sign-up.</p>
<p>The rest of the site is in Malay because the papers are named in Malay. This page helps you find what you need in English.</p>
<h2>Which SPM trial papers are in English?</h2>
<p>We read the first page of 2025 and 2026 trial papers and counted those that say they are bilingual (<em>dwibahasa</em>, Malay and English).</p>
{tbl(["Subject","Papers read","Say they are bilingual"],[[f'<a href="/spm/{s}/">{e}</a>',t,b] for s,e,b,t in BI])}
<p class="muted">The real number may be higher: some papers print this note on a later page, or not at all. In bilingual papers the Malay question usually comes first.</p>
<h2>{Y} trial papers by subject</h2>
{tbl(["Subject","Sets","With answers","States / school groups"],[[f'<a href="/spm/{s}/">{e}</a>',*sub(s)] for s,e in EN.items() if s in names and sub(s)[0]])}
<p class="muted">One set is one subject from one state or school. It may hold Paper 1, Paper 2 and answers. See <a href="/#subjek">all subjects</a>.</p>
<h2>{Y} trial papers by state</h2>
<nav class="tabs wrapw">{"".join(f'<a href="{yl}{sl}/">{m} <em>{state(m)[0]}</em></a>' for sl,m,_ in STATES)}</nav>
<p class="muted">Numbers are sets. MRSM and SBP are groups of residential schools that set their own papers.</p>
<h2>Trial papers by subject and year</h2>
<p>The first number is how many sets we list. The number in brackets is how many of those sets have at least one answer file. A dash means we have none.</p>
{sy}
<h2>Trial papers by state and year</h2>
<p>Tap a number to open the papers from that state and year.</p>
{sty}
<h2>How to read the buttons</h2>
{tbl(["Button","Meaning"],[["Kertas 1 / Kertas 2","Paper 1 / Paper 2"],["Jawapan or Skema","Answers or marking scheme"],["Jawapan K1 K2","Answers for Papers 1 and 2"],["Soalan Percubaan","Trial paper"],["Soalan Sebenar","Past-year SPM paper"],["Nota / Latihan","Notes / exercises"]])}
<h2>Additional Mathematics paper format</h2>
{tbl(["Paper","Time","Marks","What to answer"],[["Paper 1 (3472/1)","2 hours","80","Section A: all 12 questions, 64 marks. Section B: 2 of 3 questions, 16 marks"],["Paper 2 (3472/2)","2 hours 30 minutes","100","Section A: all 7 questions, 50 marks. Section B: 3 of 4 questions, 30 marks. Section C: 2 of 4 questions, 20 marks"]])}
<p class="muted">Taken from 2026 trial papers. The Examinations Syndicate has the official format.</p>
<h2>Earlier trial papers and past-year SPM papers</h2>
<p>Trial papers: {years(" (%d sets)")}</p>
<p>Real exam papers: <a href="/soalan-sebenar-spm/">past-year SPM papers</a>. Coverage differs by subject, and some years are missing. These are the years we list. Some collections cover more years than the heading shows:</p>
{pyt}
<h2>Need printed copies?</h2>
<p>We can print and post papers within Malaysia. It costs RM0.20 per A4 sheet (one sheet holds 4 PDF pages) plus RM6 postage, free when printing reaches RM150. Orders are posted within 10 working days after payment is confirmed. <a href="/cetak/">See the print service</a></p>
<h2>Where the papers come from</h2>
<p>The files were shared publicly by their owners, mostly on Google Drive. We organise the links and do not host the files. Labels can be wrong, so check the cover before you start. Report a mistake to <a href="mailto:sgece88@gmail.com">sgece88@gmail.com</a>.</p></article>""" + faq("Common questions", efaq)
    sw = lambda c: '<p class="muted">' + " · ".join(f"<b>{t}</b>" if u == c else f'<a href="{u}" hreflang="{h}">{t}</a>' for u, t, h in (("/", "Bahasa Melayu", "ms"), ("/zh/", "中文", "zh-Hans"), ("/en/", "English", "en"))) + "</p>"
    def ld(path, lang, title, desc): return {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "description": desc, "inLanguage": lang, "url": SITE_URL + path, "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": SITE_URL + "/"}}
    plain = lambda qs: [(q, re.sub("<[^>]+>", "", x)) for q, x in qs]
    t, d = f"SPM 预考卷 {Y} + 答案：各州各科免费下载，附历年试题 | {SITE_NAME}", f"免费下载 {Y} 年 SPM 预考卷（Trial）：{n} 套试卷，{k} 个科目，{a} 套附答案。按科目和州属找，附华文卷、历年真题和马来文按钮说明。"
    page("/zh/", t, d, sw("/zh/") + zh, crumbs=[("首页", "/"), ("中文", "/zh/")], lds=[ld("/zh/", "zh-Hans", t, d), faq_ld(plain(zfaq))])
    t, d = f"SPM Trial Papers {Y} with Answers: Free, by Subject & State | {SITE_NAME}", f"Free {Y} SPM trial papers: {n} sets in {k} subjects, {a} with answers. Find papers by subject or state, and see which ones are bilingual in English and Malay."
    page("/en/", t, d, sw("/en/") + en, crumbs=[("Home", "/"), ("English", "/en/")], lds=[ld("/en/", "en", t, d), faq_ld(plain(efaq))])
_lang_pages()
