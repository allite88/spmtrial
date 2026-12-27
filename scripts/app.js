(function(){
// ---- Allite online quiz buttons (links managed in /admin, served by the Cloudflare worker)
var QZ={},QZP=fetch((window.BASE||"")+"/quiz-links.json",{cache:"no-cache"}).then(function(r){return r.ok?r.json():{}}).catch(function(){return {}}).then(function(j){QZ=j||{};return QZ});
function alliteFor(id){var q=QZ[id]||{},o=[];if(q.k1)o.push([q.k1b?"Allite K1 Bhg A Quiz":"Allite K1 Online Quiz",q.k1,"allite"]);if(q.k1b)o.push(["Allite K1 Bhg B Quiz",q.k1b,"allite"]);if(q.k2)o.push(["Allite K2 Online Quiz",q.k2,"allite"]);if(q.s1)o.push(["K1 Step-by-step",q.s1,"allite c-step"]);if(q.s2)o.push(["K2 Step-by-step",q.s2,"allite c-step"]);return o}
window.alliteFor=alliteFor;
function applyAllite(){
  Object.keys(QZ).forEach(function(id){
    var row=document.getElementById("r-"+id); if(!row)return;
    var rc=row.querySelector(".rc"); if(!rc)return;
    var have={};[].forEach.call(rc.querySelectorAll(".c-allite"),function(a){have[a.getAttribute("href")]=1});
    alliteFor(id).forEach(function(l){if(have[l[1]])return;var a=document.createElement("a");a.className="c c-"+l[2];a.href=l[1];a.target="_blank";a.rel="noopener";a.textContent=l[0];rc.appendChild(a)});
  });
}
QZP.then(applyAllite);
// ---- support QR + sponsor slot (edited in /admin, served by the Cloudflare worker as /site-config.json)
(function(){
  var B=window.BASE||"",K="spmtrial-site";
  var esc=function(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})};
  var src=function(u){return /^\/media\//.test(u)?B+u:u};
  var ga=function(n,p){try{if(window.gtag)gtag("event",n,p)}catch(e){}};
  function draw(c){
    c=c||{};var s=c.support||{},pg=document.body.getAttribute("data-pg")||"other";
    var strip=document.getElementById("sup-strip"),card=document.getElementById("sup-card"),spx=document.getElementById("spx");
    if(strip&&card){
      if(s.on&&s.img){
        var t=esc(s.title||"Sokong SPMTrial"),tx=esc(s.text||"");
        strip.innerHTML='<div class="sup-s"><div class="sup-s-in"><span>❤️ <b>'+t+'</b> <span class="sup-s-t">— laman belajar percuma &amp; bersih, dikekalkan bersama pelajar.</span></span><button type="button" class="sup-btn" data-sup>Imbas QR untuk sokong</button></div></div>';
        card.innerHTML='<section class="sup-c" id="sokong"><div class="sup-c-txt"><h2>❤️ '+t+'</h2><p>'+tx+'</p>'+(s.link?'<p><a class="sup-link" href="'+esc(s.link)+'" target="_blank" rel="noopener">Sokong melalui pautan ini ↗</a></p>':'')+(s.note?'<p class="muted">'+esc(s.note)+'</p>':'')+'</div><button type="button" class="sup-qr" data-sup aria-label="Besarkan kod QR"><img src="'+esc(src(s.img))+'" alt="Kod QR sokongan '+t+'" loading="lazy" width="180" height="180"></button></section>';
      }else{strip.innerHTML="";card.innerHTML=""}
    }
    if(spx){
      var L=(c.sponsors||[]).filter(function(x){return x.on&&x.img}),m=L.filter(function(x){return x.where===pg});
      if(!m.length)m=L.filter(function(x){return x.where==="all"||(x.where==="s:*"&&pg.indexOf("s:")===0)});
      var a=m.length?m[Math.floor(Math.random()*m.length)]:null,ph=c.placeholder||{};
      var wa=ph.wa?"https://wa.me/"+ph.wa+"?text="+encodeURIComponent(ph.waText||"Hello, I would like to advertise on the SPMTrial website. I am "):"";
      var waNum=ph.wa?ph.wa.replace(/^60/,"0").replace(/^(\d{3})(\d{3,4})(\d{4})$/,"$1-$2 $3"):"";
      var waBtn=wa?'<a class="spx-wa" href="'+esc(wa)+'" target="_blank" rel="noopener" data-wa>💬 Iklankan di sini · WhatsApp '+esc(waNum)+'</a>':"";
      if(a){
        spx.innerHTML='<div class="spx-h"><span class="adl">Iklan · Penaja</span>'+waBtn+'</div>'+(a.url?'<a href="'+esc(a.url)+'" target="_blank" rel="sponsored noopener" data-spx="'+esc(a.name||a.id)+'">':'<div>')+'<img src="'+esc(src(a.img))+'" alt="'+esc(a.name||"Iklan")+'">'+(a.url?'</a>':'</div>');
        spx.className="spx on";
      }else if(ph.on){
        spx.innerHTML='<a class="spx-ph" href="'+esc(wa||("mailto:"+(window.CONTACT||"")+"?subject=Iklan%20di%20SPMTrial"))+'"'+(wa?' target="_blank" rel="noopener" data-wa':'')+'><b>Ruang iklan</b><span>'+esc(ph.text||"Universiti / kolej / pusat tuisyen: iklankan di sini")+'</span>'+(wa?'<span class="spx-wa">💬 WhatsApp '+esc(waNum)+'</span>':'')+'</a>';
        spx.className="spx on";
      }else{spx.innerHTML="";spx.className="spx"}
    }
    // SPM community band (students' group + teachers' WhatsApp), right under the ad slot
    var cm=c.community||{},cb=document.getElementById("cmx");
    if(!cb&&spx){cb=document.createElement("div");cb.id="cmx";spx.parentNode.insertBefore(cb,spx.nextSibling)}
    if(cb){
      var yr=cm.year||"",T=function(x){return esc(String(x||"").replace(/\{tahun\}/g,yr))};
      var tw=cm.tchWa?"https://wa.me/"+cm.tchWa+"?text="+encodeURIComponent(String(cm.tchMsg||"").replace(/\{tahun\}/g,yr)):"";
      var parts=[];
      if(cm.stuLink)parts.push('<div class="cmx-i"><span>🎓 '+T(cm.stuText||"Calon SPM {tahun}: sertai kumpulan — dapat notis sebaik kertas percubaan keluar")+'</span><a class="cmx-b cmx-s" href="'+esc(cm.stuLink)+'" target="_blank" rel="noopener" data-cm="pelajar">'+T(cm.stuBtn||"Sertai kumpulan")+' →</a></div>');
      if(tw)parts.push('<div class="cmx-i"><span>👩‍🏫 '+T(cm.tchText||"Guru: kongsi kertas percubaan SPM — sertai kumpulan guru")+'</span><span class="cmx-bs"><a class="cmx-b cmx-k" href="'+(window.BASE||"")+'/kongsi/" data-cm="borang">📤 Kongsi kertas</a><a class="cmx-b cmx-t" href="'+esc(tw)+'" target="_blank" rel="noopener" data-cm="guru">💬 WhatsApp</a></span></div>');
      cb.innerHTML=cm.on&&parts.length?'<div class="cmx">'+parts.join("")+'</div>':"";
    }
    var big=document.querySelector("[data-cm-big]");
    if(big&&cm.on&&parts.length){big.innerHTML='<div class="cmx cmx-big">'+parts.join("")+'</div>';if(cb)cb.innerHTML=""}
  }
  var cached=null;try{cached=JSON.parse(localStorage.getItem(K)||"null")}catch(e){}
  if(cached)draw(cached);
  fetch(B+"/site-config.json",{cache:"no-cache"}).then(function(r){return r.ok?r.json():null}).then(function(c){
    if(!c)return;var j=JSON.stringify(c);if(!cached||j!==JSON.stringify(cached))draw(c);try{localStorage.setItem(K,j)}catch(e){}
  }).catch(function(){});
  document.addEventListener("click",function(e){
    var q=e.target.closest&&e.target.closest("[data-sup]");
    if(q){e.preventDefault();var im=document.querySelector(".sup-qr img");if(!im)return;ga("sokong_qr",{});
      var d=document.createElement("div");d.className="sup-modal";d.innerHTML='<div class="sup-m-in"><img src="'+im.src+'" alt="'+esc(im.alt)+'"><p class="sup-m-t"><b>Jom bersama kekalkan sumber belajar percuma yang bersih &amp; kemas.</b><br>Let\u2019s keep this free learning resource clean &amp; tidy — together.</p><button type="button">Tutup</button></div>';
      d.addEventListener("click",function(ev){if(ev.target===d||ev.target.tagName==="BUTTON")d.remove()});document.body.appendChild(d);return}
    var s=e.target.closest&&e.target.closest("[data-spx]");if(s)ga("klik_iklan",{penaja:s.getAttribute("data-spx")});if(e.target.closest&&e.target.closest("[data-wa]"))ga("whatsapp_iklan",{});var g=e.target.closest&&e.target.closest("[data-cm]");if(g)ga("sertai_komuniti",{jenis:g.getAttribute("data-cm")});
  });
  document.addEventListener("keydown",function(e){if(e.key==="Escape"){var m=document.querySelector(".sup-modal");if(m)m.remove()}});
})();

// ---- owner's own papers (added in /admin → "Kertas sendiri"); shown at once, baked into the page at the next build
(function(){
  var pg=document.body.getAttribute("data-pg")||"",slug=pg.indexOf("s:")===0?pg.slice(2):"";
  if(!slug)return;
  var esc=function(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})};
  var kind=function(t){t=(t||"").toLowerCase();return /^(jawapan|skema|answer|marking)/.test(t)?"ans":/^(kertas|paper|soalan)/.test(t)?"paper":"doc"};
  var TN={percubaan:"Soalan Percubaan",sebenar:"Soalan Sebenar SPM",amali:"Amali"};
  fetch((window.BASE||"")+"/custom-rows.json",{cache:"no-cache"}).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(list){if(!Array.isArray(list))return;
    var added=0,live={};
    (list||[]).forEach(function(c){if(c.on!==false)live[c.id]=1});
    // own papers baked in at the last build but since deleted / switched off in admin: hide them now
    [].forEach.call(document.querySelectorAll('.row[data-own]'),function(r){if(!live[r.id.slice(2)]){var y=r.closest("details.yr");r.remove();if(y&&!y.querySelector(".row"))y.remove()}});
    (list||[]).forEach(function(c){
      if(c.on===false||c.s!==slug||document.getElementById("r-"+c.id))return;
      var sec=document.getElementById(c.t);if(!sec)return;
      var chips=(c.links||[]).map(function(l){return '<a class="c c-'+kind(l.t)+'" href="'+esc(l.u)+'" target="_blank" rel="noopener nofollow">'+esc(l.t)+'</a>'}).join("");
      var html='<div class="row" data-own="1" id="r-'+esc(c.id)+'" data-y="'+(c.y||"")+'" data-s="'+esc(c.st||"")+'"><div class="rl">'+esc(c.label||c.st||"Kertas")+'</div><div class="rc">'+chips+'</div></div>';
      var box=null;
      if(c.y){
        box=sec.querySelector('details.yr[data-year="'+c.y+'"] .rows');
        if(!box){
          var d=document.createElement("details");d.className="yr";d.setAttribute("data-year",c.y);d.open=true;
          d.innerHTML='<summary><span>'+(TN[c.t]||"")+' SPM '+c.y+'</span><em>baharu</em></summary><div class="rows"></div>';
          var first=sec.querySelector("details.yr");
          var newer=[].slice.call(sec.querySelectorAll("details.yr")).filter(function(x){return +x.getAttribute("data-year")>c.y});
          var after=newer.length?newer[newer.length-1]:null;
          if(after)after.parentNode.insertBefore(d,after.nextSibling);else if(first)first.parentNode.insertBefore(d,first);else sec.appendChild(d);
          box=d.querySelector(".rows");
        }
      }
      if(!box)box=sec.querySelector(".rows")||sec;
      box.insertAdjacentHTML("afterbegin",html);added++;
    });
    if(added)QZP.then(applyAllite);
  }).catch(function(){});
})();
// ---- a link to one set (#r-…): open the year it sits in, then scroll to it
var openHash=function(){var h=location.hash;if(h.indexOf("#r-")!==0)return;var el=document.getElementById(decodeURIComponent(h.slice(1)));if(!el)return;var d=el.closest("details");if(d&&!d.open)d.open=true;setTimeout(function(){el.scrollIntoView({block:"center"})},30)};
window.addEventListener("hashchange",openHash);openHash();
var norm=function(s){return (s||"").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"")};
// words students type (BM / English / 中文 / short forms) → the words used on this site
var SJ=[["matematik tambahan","addmath","add ?maths?|additional mathematics|a\\.?maths?|addmate|高级数学|高数"],["bahasa melayu","bm","bm|malay|国文|國文|马来文|馬來文"],["bahasa inggeris","bi","bi|english|inggeris|英文|英语"],["sejarah","sejarah","sej|history|历史|歷史"],["fizik","fizik","physics|fiz|phy|物理"],["kimia","kimia","chemistry|chem|kim|化学|化學"],["biologi","biologi","biology|bio|生物"],["sains tambahan","sains-tambahan","add ?science|additional science"],["prinsip perakaunan","prinsip-perakaunan","akaun|perakaunan|accounts?|accounting|poa|会计|會計"],["ekonomi","ekonomi","economics?|econ|经济|經濟"],["perniagaan","perniagaan","business|niaga|商业|商業"],["geografi","geografi","geography|geo|地理"],["pendidikan moral","pendidikan-moral","moral|道德"],["pendidikan islam","pendidikan-islam","pai|agama islam|islamic studies"],["bahasa cina","bahasa-cina","bc|chinese|华文|華文|华语|中文"],["bahasa tamil","bahasa-tamil","tamil|淡米尔文"],["bahasa arab","bahasa-arab","arab|arabic"],["pendidikan seni visual","psv","psv|seni visual|seni|visual art|美术|美術"],["sains komputer","sains-komputer","sk|computer science|sc?ien?ce? komputer|电脑科学"],["sains sukan","sains-sukan","sport science"],["sains rumah tangga","srt","srt"],["pendidikan syariah islamiah","psi","psi|syariah islamiah"],["pendidikan al quran dan al sunnah","pqs","pqs|quran sunnah"],["english for science and technology","est","est"],["kesusasteraan melayu komunikatif","kmk","kmk"],["grafik komunikasi teknikal","gkt","gkt"],["al lughah al arabiah al muasirah","lam","lam"],["usul al din","usul-al-din","usuluddin|usul al ?din"],["sains","sains","science|科学|科學"],["matematik","matematik","maths?|mathematics|mate|数学|數學"]];
var WD=[["negeri sembilan","n\\.?9|ns|nsembilan|n sembilan|森美兰|森美蘭"],["pulau pinang","penang|ppg|png|pinang|槟城|檳城"],["kuala lumpur","kl|wpkl|wp kuala lumpur|吉隆坡"],["johor bahru","jb|新山"],["johor","柔佛"],["selangor","雪兰莪|雪蘭莪"],["perak","霹雳|霹靂"],["pahang","彭亨"],["kedah","吉打"],["kelantan","吉兰丹|吉蘭丹"],["terengganu","ganu|tganu|登嘉楼|登嘉樓"],["perlis","玻璃市"],["melaka","malacca|马六甲|馬六甲"],["sabah","沙巴"],["sarawak","swk|砂拉越|砂劳越"],["putrajaya","布城"],["mrsm","maktab rendah sains mara|玛拉"],["sbp","sekolah berasrama penuh|全寄宿学校"],["yik","yayasan islam kelantan"],["mpsm","mpsm"],["juj","juj"],["kertas 1","k1|p1|paper ?1|kertas1|卷一"],["kertas 2","k2|p2|paper ?2|kertas2|卷二"],["kertas 3","k3|p3|paper ?3|卷三"],["jawapan","skema|jwpn|jwp|answers?|marking scheme|scheme|答案"],["soalan sebenar","real paper|past ?years?|sebenar|真题|历年真题"],["soalan percubaan","trials?|percubaan|预考卷|预考|預考卷"],["nota","notes?|笔记|筆記"],["buku teks","text ?book|课本|課本"]];
var FILL=/^(spm|soalan|papers?|kertas|dan|dengan|dgn|untuk|the|for|with|and|of|ada|cari|nak|download|muat|turun|pdf|free|percuma|semua|subjek|negeri|tahun|tingkatan|form|di|mana|berserta|beserta|where|can|find|which|ada|kalau|saya|nak)$/;
var isY=function(x){return /^20\d\d$/.test(x)};
var cjk=/[\u4e00-\u9fff]/,rxOf=function(a){return new RegExp(cjk.test(a)?"("+a+")":"(^| )("+a+")(?= |$)","g")};
// canon("sej jb k2 skema 2026") → {sub:"sejarah", terms:["johor bahru","kertas 2","jawapan","2026"]}
var canon=function(q){
  var t=" "+norm(q).replace(/([\u4e00-\u9fff]+)/g," $1 ").replace(/[^a-z0-9.\u4e00-\u9fff]+/g," ").replace(/\s+/g," ").trim()+" ",terms=[],sub="",subN="",i;
  var take=function(rx,put){var hit=false;t=t.replace(rx,function(){hit=true;return " "}).replace(/\s+/g," ");if(hit&&put)terms.push(put);return hit};
  // full names first, longest first, then the short forms
  var full=SJ.slice().sort(function(a,b){return b[0].length-a[0].length});
  for(i=0;i<full.length&&!sub;i++)if(take(rxOf(full[i][0]))){sub=full[i][1];subN=full[i][0]}
  for(i=0;i<SJ.length&&!sub;i++)if(take(rxOf(cjk.test(SJ[i][2])?SJ[i][2].split("|").filter(function(x){return !cjk.test(x)}).join("|"):SJ[i][2]))||take(rxOf(SJ[i][2].split("|").filter(function(x){return cjk.test(x)}).join("|")||"\u4e00\u4e00\u4e00"))){sub=SJ[i][1];subN=SJ[i][0]}
  WD.forEach(function(w){var al=w[1].split("|"),la=al.filter(function(x){return !cjk.test(x)}).join("|"),zh=al.filter(function(x){return cjk.test(x)}).join("|");
    if((take(rxOf(w[0]))|(la?take(rxOf(la)):0)|(zh?take(rxOf(zh)):0)))terms.push(w[0])});
  var known=terms.slice();
  t.split(" ").forEach(function(x){if(x&&!FILL.test(x)&&terms.indexOf(x)<0){terms.push(x);if(isY(x))known.push(x)}});
  return{sub:sub,name:subN,terms:terms,known:known};
};
// search the index D (rows with ._t): exact first; then without filler words; then without "jawapan"; then other years; then the subject. Always says what was changed.
var seek=function(D,q,t){
  var c=canon(q),skip=[],note="",miss=false;
  var match=function(ts,sb){return D.r.filter(function(r){return(!t||r[1]===t)&&(!sb||r[0]===sb)&&ts.every(function(x){return isY(x)&&r[2]?String(r[2])===x:r._t.indexOf(x)>-1})})};
  var terms=c.terms.filter(function(x){if(isY(x)||D.r.some(function(r){return r._t.indexOf(x)>-1}))return true;skip.push(x);return false});
  var res=!terms.length&&!c.sub&&!t?[]:match(terms,c.sub),y=terms.filter(isY)[0];
  var core=terms.filter(function(x){return c.known.indexOf(x)>-1});
  if(!res.length&&core.length<terms.length&&(core.length||c.sub)){var r1=match(core,c.sub);if(r1.length||core.length+(c.sub?1:0)>1){terms.forEach(function(x){if(core.indexOf(x)<0)skip.push(x)});terms=core;res=r1}}
  if(!res.length&&(terms.length||c.sub)){
    miss=true;var what=(c.name?c.name+" ":"")+terms.join(" "),drop=function(f){return terms.filter(function(x){return !f(x)})};
    var na=terms.indexOf("jawapan")>-1?match(drop(function(x){return x==="jawapan"}),c.sub):[],near=!na.length&&y?match(drop(function(x){return x===y}),c.sub):[];
    if(na.length){res=na;note="Skema jawapan belum ada untuk “"+drop(function(x){return x==="jawapan"}).concat(c.name||[]).join(" ")+"”. Kertas soalan yang ada:"}
    else if(near.length){near.sort(function(a,b){return Math.abs((a[2]||0)-y)-Math.abs((b[2]||0)-y)});note="Tiada “"+what+"” dalam koleksi ini. Yang ada untuk tahun lain:";res=near}
    else if(c.sub){res=y?match([y],c.sub):[];note="Tiada “"+what+"” dalam koleksi ini. Bahan "+c.name+(res.length?" "+y:"")+" yang ada:";if(!res.length)res=match([],c.sub)}
    if(y&&+y>Math.max.apply(null,D.r.map(function(r){return r[2]||0})))note="Kertas SPM "+y+" belum dikeluarkan."+(res.length?" Yang terkini dalam koleksi ini:":"");
  }else res.sort(function(a,b){return (b[2]||0)-(a[2]||0)});
  return{c:c,terms:terms,skip:skip,note:note,res:res,miss:miss,y:y};
};
var ev=window.spmEv=function(n,p){try{if(typeof gtag==="function")gtag("event",n,p)}catch(e){}};
// ---- in-page filters
var f=document.querySelector("[data-filters]");
if(f){
  var inp=f.querySelector("input"),fy=f.querySelector("[data-fy]"),fs=f.querySelector("[data-fs]"),cnt=f.querySelector("[data-fcount]");
  var rows=[].slice.call(document.querySelectorAll("main .row"));
  var fa=null,sent=false;
  if(document.querySelector("main .row .c-ans")){fa=document.createElement("select");fa.setAttribute("aria-label","Skema jawapan");fa.innerHTML='<option value="">Semua kertas</option><option value="a">Ada skema jawapan</option><option value="b">Kertas 1 + Kertas 2 + skema</option>';f.insertBefore(fa,cnt)}
  var full=function(r,k){if(!r.querySelector(".c-ans"))return false;if(k==="a")return true;var t=[].map.call(r.querySelectorAll(".c-paper,.c-ans"),function(a){return a.textContent}).join(" ");return /(Kertas|Paper) 1/i.test(t)&&/(Kertas|Paper) 2|(Kertas|Paper) 1 ?(,|&|dan|\+) ?2/i.test(t)};
  rows.forEach(function(r){r._t=norm(r.textContent+" "+(r.closest("details")?r.closest("details").querySelector("summary").textContent:"")+" "+(r.dataset.s||"")).replace(/-/g," ")});
  var run=function(){
    var raw=norm(inp.value).split(/\s+/).filter(Boolean),c=canon(inp.value),al=(c.name?[c.name]:[]).concat(c.terms),y=fy?fy.value:"",s=fs?fs.value:"",k=fa?fa.value:"",shown=0,active=raw.length||y||s||k;
    rows.forEach(function(r){
      var has=function(t){return r._t.indexOf(t)>-1},ok=(raw.every(has)||al.length&&al.every(has))&&(!y||r.dataset.y===y)&&(!s||r.dataset.s===s)&&(!k||full(r,k));
      r.classList.toggle("hide",!ok);if(ok)shown++;
    });
    document.querySelectorAll("main details.yr, main .src").forEach(function(d){
      var any=d.querySelector(".row:not(.hide)");d.classList.toggle("hide",!any&&!!active);
      if(active&&any&&d.tagName==="DETAILS")d.open=true;
    });
    document.querySelectorAll("main .sub").forEach(function(h){
      var n=h.nextElementSibling,vis=false;while(n&&n.classList.contains("row")){if(!n.classList.contains("hide")){vis=true;break}n=n.nextElementSibling}
      h.classList.toggle("hide",!vis&&!!active);
    });
    document.querySelectorAll("main section.sec[id]").forEach(function(sec){
      sec.classList.toggle("hide",!!active&&!sec.querySelector(".row:not(.hide)"));
    });
    cnt.textContent=active?(shown?shown+" baris sepadan":"Tiada padanan di halaman ini — cuba buang satu tapisan"):"";
    if(active&&!sent){sent=true;ev("filter_apply",{halaman:location.pathname,tahun:y,negeri:s,skema:k})}
  };
  var tm;inp.addEventListener("input",function(){clearTimeout(tm);tm=setTimeout(run,120)});
  [fy,fs,fa].forEach(function(x){x&&x.addEventListener("change",run)});
  var q=new URLSearchParams(location.search);
  if(q.get("f")){inp.value=q.get("f");run()}
}
// ---- global search
var box=document.getElementById("q");
if(box){
  var sel=document.getElementById("qt"),out=document.getElementById("results"),info=document.getElementById("qinfo"),D=null;
  var esc=function(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})};
  var p=new URLSearchParams(location.search);box.value=p.get("q")||"";if(p.get("t"))sel.value=p.get("t");
  fetch((window.BASE||"")+"/cari/index.json").then(function(r){return r.json()}).then(function(d){
    D=d;d.r.forEach(function(r){r._t=norm(d.s[r[0]].join(" ")+" "+d.t[r[1]]+" "+(r[2]||"")+" "+r[3]+" "+r[4]+" "+(r[7]||"")).replace(/-/g," ")});QZP.then(go);
  });
  var ch=function(ls){return ls.map(function(l){return '<a class="c c-'+l[2]+'" href="'+esc(l[1])+'" target="_blank" rel="noopener nofollow">'+esc(l[0])+'</a>'}).join("")};
  var lay=function(L){
    if(L[0]==="i")return '<div class="rc">'+ch(L[1])+'</div>';
    if(L[0]==="g")return '<div class="rc rc-grid">'+ch(L[1])+'</div>';
    return '<div class="rc rc-chap">'+L[1].map(function(c){return '<div class="ch"><div class="chn"><b>'+esc(c[0])+'</b>'+(c[1]?" "+esc(c[1]):"")+'</div><div class="chl">'+ch(c[2])+'</div></div>'}).join("")+
      (L[2].length?'<div class="rc rc-grid">'+ch(L[2])+'</div>':"")+'</div>';
  };
  var withAllite=function(h,A){return (A&&A.length)?h.slice(0,-6)+ch(A)+'</div>':h};
  var go=function(){
    if(!D)return;var t=sel.value;
    history.replaceState(null,"","?q="+encodeURIComponent(box.value)+(t?"&t="+t:""));
    if(!box.value.trim()&&!t){out.innerHTML="";info.textContent="Taip sekurang-kurangnya 2 huruf. Gunakan beberapa kata untuk carian lebih tepat.";return}
    if(box.value.trim().length<2&&!t){out.innerHTML="";return}
    var k=seek(D,box.value,t),res=k.res,note=k.note,skip=k.skip;
    clearTimeout(go.z);if(k.miss)go.z=setTimeout(function(){ev("zero_result",{subjek:k.c.sub||"-",tahun:k.y||"-"})},1500);
    info.textContent=(skip.length?"Perkataan tidak digunakan: "+skip.join(", ")+". ":"")+(note||res.length+" hasil"+(res.length>300?" (memaparkan 300 teratas — tambah kata carian untuk tapis)":""));
    if(!res.length){out.innerHTML='<p>Tiada padanan. Cuba <a href="'+(window.BASE||"")+'/#subjek">pilih subjek</a> atau <a href="'+(window.BASE||"")+'/#negeri">pilih negeri</a>.</p>';return}
    out.innerHTML=res.slice(0,300).map(function(r){
      return '<div class="row"><div class="rl"><div class="res-h"><b><a href="'+(window.BASE||"")+'/spm/'+r[0]+'/">'+esc(D.s[r[0]][0])+'</a></b> · '+esc(D.t[r[1]])+(r[2]?" · "+r[2]:"")+'</div>'+esc(r[3])+'</div>'+withAllite(lay(r[5]),alliteFor(r[6]))+'</div>'}).join("");
  };
  var tm2;box.addEventListener("input",function(){clearTimeout(tm2);tm2=setTimeout(go,150)});sel.addEventListener("change",go);
}
})();
// analytics: count which papers students open (shows up in GA4 as event "buka_fail")
document.addEventListener("click",function(e){
  var a=e.target.closest&&e.target.closest("a.c");if(!a||typeof gtag!=="function")return;
  var row=a.closest(".row"),lab=row&&row.querySelector(".rl")?(row.querySelector(".rl").firstChild||row).textContent.trim():"";
  gtag("event","buka_fail",{jenis:a.className.replace(/.*c-(\w+).*/,"$1"),label:(lab+" | "+a.textContent.trim()).slice(0,100),halaman:location.pathname});
  // paper / scheme / practice opens per set; "paired" = question paper and its scheme of one set opened in the same visit (once per set)
  var id=row&&row.id?row.id.slice(2):"";if(!id)return;
  var sb=(document.body.getAttribute("data-pg")||"").replace(/^s:/,"");if(sb==="other"){var dt=row.closest("details.yr");sb=dt&&dt.id||"other"}
  var p={set_id:id,tahun:row.dataset.y||"",negeri:row.dataset.s||"",subjek:sb,kertas:a.textContent.trim().slice(0,40)};
  var kd=/c-(allite|quiz)/.test(a.className)?"practice":/c-ans/.test(a.className)?"scheme":/c-paper/.test(a.className)?"paper":"";if(!kd)return;
  spmEv(kd==="practice"?"practice_click":kd+"_open",p);if(kd==="practice")return;
  try{var K="spm-pair",m=JSON.parse(sessionStorage.getItem(K)||"{}"),o=m[id]||"";if(o.indexOf(kd[0])<0)o+=kd[0];if(o.length===2&&o.indexOf("!")<0){o+="!";spmEv("paired_open",p)}m[id]=o;sessionStorage.setItem(K,JSON.stringify(m))}catch(x){}
});
document.addEventListener("click",function(e){if(e.target.closest&&e.target.closest("[data-lapor]"))spmEv("broken_link_report",{halaman:location.pathname})});
// ---- 🖨 print service: cart in localStorage, page counts from /cetak.json, order saved by the worker then sent on WhatsApp
(function(){
  var B=window.BASE||"",K="spm-cetak",WA="601145339989",CT=null,D={};
  var esc=function(s){return String(s==null?"":s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})};
  var ga=function(n,p){try{if(window.gtag)gtag("event",n,p)}catch(e){}};
  function ld(){try{var c=JSON.parse(localStorage.getItem(K));return Array.isArray(c)?c:[]}catch(e){return[]}}
  function sv(){try{localStorage.setItem(K,JSON.stringify(cart))}catch(e){}}
  var cart=ld();   // [{id, f:[driveId,...]}]
  var muka=function(p){return Math.ceil(p/2)},helai=function(p){return Math.ceil(p/4)};
  var rm=function(sen){return "RM"+(sen/100).toFixed(2)};
  function find(id){for(var i=0;i<cart.length;i++)if(cart[i].id===id)return i;return -1}
  function data(){if(!CT)CT=fetch(B+"/cetak.json").then(function(r){return r.ok?r.json():{}}).catch(function(){return{}}).then(function(j){D=j||{};for(var k in D){cart=cart.filter(function(c){return D[c.id]});break}return D});return CT}   // file not loaded: keep the list
  function totals(){var m=0,h=0,n=0;cart.forEach(function(c){var r=D[c.id];if(!r)return;var any=0;r[2].forEach(function(f){if(c.f.indexOf(f[2])>-1){m+=muka(f[1]);h+=helai(f[1]);any=1}});n+=any});
    var ct=h*20,pos=!h||ct>=15000?0:600;return{n:n,m:m,h:h,ct:ct,pos:pos,tot:ct+pos}}
  function chip(b,id){var on=find(id)>-1;b.textContent=on?"✓ Dalam senarai cetak":"🖨 Cetak";b.classList.toggle("on",on)}
  function bar(){
    var el=document.getElementById("ctbar");if(document.getElementById("ct-app"))return;
    var t=totals();if(!t.n){if(el)el.remove();return}
    if(!el){el=document.createElement("div");el.id="ctbar";document.body.appendChild(el)}
    el.innerHTML='<div class="wrap ctbar-in"><span>🖨 <b>'+t.n+'</b> kertas · '+t.h+' helai · <b>'+rm(t.ct)+'</b></span><a class="ctbar-go" href="'+B+'/cetak/">Semak &amp; pesan →</a></div>';
  }
  function rows(){
    [].forEach.call(document.querySelectorAll('.row[id^="r-"]'),function(row){
      var id=row.id.slice(2),rc=row.querySelector(".rc");if(!D[id]||!rc||rc.querySelector(".c-print"))return;
      var b=document.createElement("button");b.type="button";b.className="c c-print";b.setAttribute("data-ct",id);chip(b,id);rc.appendChild(b);
    });
  }
  document.addEventListener("click",function(e){
    var b=e.target.closest&&e.target.closest("button.c-print");if(!b)return;
    var id=b.getAttribute("data-ct"),i=find(id);
    if(i>-1)cart.splice(i,1);else{cart.push({id:id,f:D[id][2].map(function(f){return f[2]})});ga("cetak_tambah",{label:D[id][0].slice(0,100)})}
    sv();chip(b,id);bar();
  });
  // ---- /cetak/ page
  function page(app){
    if(!cart.length){app.innerHTML='<div class="ct-empty"><p><b>Senarai cetakan anda kosong.</b></p><p>Buka halaman subjek, contohnya <a href="'+B+'/spm/addmath/">Matematik Tambahan</a> atau <a href="'+B+'/spm/sejarah/">Sejarah</a>, dan tekan <b>🖨 Cetak</b> di sebelah kertas yang anda mahu.</p></div>';return}
    var t=totals(),h="";
    cart.forEach(function(c,ci){var r=D[c.id];if(!r)return;var sm=0;
      h+='<div class="ct-item"><div class="ct-h"><b>'+(ci+1)+'. '+esc(r[0])+'</b><button type="button" class="ct-del" data-del="'+ci+'">Buang</button></div>';
      r[2].forEach(function(f){var on=c.f.indexOf(f[2])>-1;if(on)sm+=helai(f[1]);
        h+='<label class="ct-f'+(on?"":" off")+'"><input type="checkbox" data-ci="'+ci+'" data-f="'+esc(f[2])+'"'+(on?" checked":"")+'> <span class="ct-fl">'+esc(f[0])+'</span><span class="ct-fm">'+f[1]+' ms → '+helai(f[1])+' helai · '+rm(helai(f[1])*20)+'</span></label>'});
      h+='<div class="ct-sub">'+sm+' helai · <b>'+rm(sm*20)+'</b></div></div>'});
    var need=15000-t.ct;
    h+='<div class="ct-sum"><table>'+
      '<tr><td>Cetakan</td><td>'+t.h+' helai A4 × RM0.20</td><td>'+rm(t.ct)+'</td></tr>'+
      '<tr><td>Pos</td><td>'+(t.pos?'Percuma untuk cetakan RM150 ke atas':'✓ Pos percuma')+'</td><td>'+rm(t.pos)+'</td></tr>'+
      '<tr class="ct-tot"><td>Jumlah</td><td></td><td>'+rm(t.tot)+'</td></tr></table>'+
      (t.h?'<button type="button" class="ct-wa" id="ct-wa">💬 Pesan melalui WhatsApp</button>':'<p class="kerr">Tandakan sekurang-kurangnya satu kertas.</p>')+
      '<p class="muted ct-note">Mesej WhatsApp dengan senarai ini akan dibuka — tekan <b>Hantar</b>. Kami akan sahkan jumlah dan cara bayaran. Kertas siap &amp; dipos dalam <b>10 hari bekerja</b> selepas bayaran disahkan.</p>'+
      '<p id="ct-msg" role="status"></p><button type="button" class="ct-clear" id="ct-clear">Kosongkan senarai</button></div>';
    app.innerHTML=h;
  }
  function message(o){
    var L=["Salam, saya nak cetak kertas SPMTrial."];if(o.no)L.push("No. pesanan: #"+o.no);L.push("");
    o.items.forEach(function(it,i){var m=0;it.files.forEach(function(f){m+=f.h});
      L.push((i+1)+". "+it.name);L.push("   "+it.files.map(function(f){return f.t+" "+f.p+" ms ("+f.h+" helai)"}).join(" · "));L.push("   = "+m+" helai → "+rm(m*20))});
    L.push("","Format: A4, 4 halaman PDF sehelai (2 kiri-kanan, depan & belakang), setiap kertas berasingan");
    L.push("Cetakan: "+o.helai+" helai × RM0.20 = "+rm(o.cetak));
    L.push("Pos: "+(o.pos?rm(o.pos)+" (percuma untuk cetakan RM150 ke atas)":"PERCUMA"));
    L.push("JUMLAH: "+rm(o.jumlah),"Tempoh: siap & dipos dalam 10 hari bekerja selepas bayaran disahkan","","Nama:","Alamat:","No. telefon:");
    var s=L.join("\n");
    if(s.length>1800&&o.no){   // very long lists: one line per paper, full list is saved under the order number
      L=["Salam, saya nak cetak kertas SPMTrial.","No. pesanan: #"+o.no,""];
      o.items.forEach(function(it,i){var m=0;it.files.forEach(function(f){m+=f.h});L.push((i+1)+". "+it.name+" ("+m+" helai)")});
      L.push("","Cetakan: "+o.helai+" helai = "+rm(o.cetak)+" · Pos: "+(o.pos?rm(o.pos):"PERCUMA")+" · JUMLAH: "+rm(o.jumlah),"","Nama:","Alamat:","No. telefon:");s=L.join("\n");
    }
    return s;
  }
  function local(){var items=[],m=0,h=0;cart.forEach(function(c){var r=D[c.id];if(!r)return;
      var fs=r[2].filter(function(f){return c.f.indexOf(f[2])>-1}).map(function(f){m+=muka(f[1]);h+=helai(f[1]);return{t:f[0],p:f[1],m:muka(f[1]),h:helai(f[1]),d:f[2]}});
      if(fs.length)items.push({id:c.id,name:r[0],files:fs})});
    var ct=h*20,pos=ct>=15000?0:600;return{items:items,muka:m,helai:h,cetak:ct,pos:pos,jumlah:ct+pos}}
  function order(btn,msg){
    btn.disabled=true;msg.className="";msg.textContent="Menyediakan pesanan…";
    fetch(B+"/api/cetak",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({items:cart})})
      .then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.error||r.status);return j})})
      .catch(function(){return local()})   // still let the student order if the server is unreachable
      .then(function(o){ga("cetak_pesan",{value:o.jumlah/100,currency:"MYR"});if(o.no){cart=[];sv()}   // empty the list so the next person on a shared computer starts clean
        msg.className="kok";msg.innerHTML="✓ "+(o.no?"No. pesanan <b>#"+esc(o.no)+"</b>. ":"")+"Membuka WhatsApp… Jika tidak terbuka, <a id=\"ct-open\" href=\"#\">tekan di sini</a>.";
        var u="https://wa.me/"+WA+"?text="+encodeURIComponent(message(o));
        document.getElementById("ct-open").href=u;btn.disabled=false;location.href=u});
  }
  function init(){
    var app=document.getElementById("ct-app");
    // 238 KB: not loaded on pages without papers (home, /zh/, /en/, about…) unless there is a print list
    if(app||cart.length||document.querySelector('.row[id^="r-"]')||/^s:/.test(document.body.getAttribute("data-pg")||""))
      data().then(function(){sv();rows();bar();if(app)page(app)});
    if(!app)return;
    app.addEventListener("change",function(e){var x=e.target;if(!x.dataset||x.dataset.ci==null)return;var c=cart[+x.dataset.ci],f=x.dataset.f,i=c.f.indexOf(f);
      if(x.checked&&i<0)c.f.push(f);if(!x.checked&&i>-1)c.f.splice(i,1);sv();page(app)});
    app.addEventListener("click",function(e){var t=e.target;
      if(t.dataset&&t.dataset.del!=null){cart.splice(+t.dataset.del,1);sv();page(app)}
      else if(t.id==="ct-clear"){if(confirm("Kosongkan senarai cetakan?")){cart=[];sv();page(app)}}
      else if(t.id==="ct-wa")order(t,document.getElementById("ct-msg"))});
  }
  if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
  window.addEventListener("storage",function(e){if(e.key===K){cart=ld();data().then(bar)}});
})();
