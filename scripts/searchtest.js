// node scripts/searchtest.js QUERIES.json OUT.json — runs the site's own search code (scripts/app.js) on real questions, no browser needed
const fs=require("fs"),path=require("path"),R=path.join(__dirname,"..");
const src=fs.readFileSync(path.join(__dirname,"app.js"),"utf8");
const {seek,norm}=new Function(src.slice(src.indexOf("var norm=function"),src.indexOf("var ev=window.spmEv=function"))+";return{seek,norm}")();
const D=JSON.parse(fs.readFileSync(path.join(R,"site/cari/index.json"),"utf8"));
D.r.forEach(r=>{r._t=norm(D.s[r[0]].join(" ")+" "+D.t[r[1]]+" "+(r[2]||"")+" "+r[3]+" "+r[4]+" "+(r[7]||"")).replace(/-/g," ")});
const out=JSON.parse(fs.readFileSync(process.argv[2],"utf8")).map(q=>{const k=seek(D,q,"");return{q,sub:k.c.sub,terms:k.terms,n:k.miss?0:k.res.length,miss:k.miss,note:k.note,shown:k.res.length,ids:k.res.map(r=>r[6])}});
fs.writeFileSync(process.argv[3],JSON.stringify(out));
