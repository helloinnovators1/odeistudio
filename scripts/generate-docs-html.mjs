#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
const root=path.resolve(process.argv[2]||process.cwd());
const docs=path.join(root,"docs"),out=path.join(docs,"html");
function assertRealDirectory(directory,label){
 const stat=fs.lstatSync(directory);
 if(stat.isSymbolicLink()||!stat.isDirectory())throw new Error(label+" must be a real directory: "+path.relative(root,directory));
}
assertRealDirectory(root,"Repository root");
assertRealDirectory(docs,"Documentation root");
const exts=new Set([".md",".mdx",".rst",".txt"]),skip=new Set([".git","node_modules"]);
const publicDocs=path.join(docs,"public"),restrictedNames=/^\.?(?:internal|private|confidential|restricted|secret|sensitive|non[-_.]?public)(?:[-_.]|$)/i;
function walk(dir){
 if(!fs.existsSync(dir))return[];
 const dirStat=fs.lstatSync(dir);
 if(dirStat.isSymbolicLink()||!dirStat.isDirectory())throw new Error("Public documentation input must be a real directory: "+path.relative(docs,dir));
 return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>{
  const p=path.join(dir,e.name);
  if(e.isSymbolicLink())throw new Error("Symbolic links are not allowed in public documentation: "+path.relative(docs,p));
  if(restrictedNames.test(e.name))throw new Error("Restricted publication path rejected: "+path.relative(docs,p));
  if(e.isDirectory())return skip.has(e.name)?[]:walk(p);
  return e.isFile()&&exts.has(path.extname(e.name).toLowerCase())?[p]:[];
 });
}
function validatePublicLinks(source,file){
 const expression=/!?\[[^\]]+\]\((<[^>]+>|[^)\s]+)(?:\s+["'][^)]*["'])?\)/g;
 let match;
 while((match=expression.exec(source))!==null){
  const raw=match[1].replace(/^<|>$/g,"");
  if(!raw||/^(?:[a-z][a-z0-9+.-]*:|\/\/|#)/i.test(raw))continue;
  let decoded;
  try{decoded=decodeURIComponent(raw);}catch{throw new Error("Invalid local documentation link encoding: "+path.relative(publicDocs,file)+" -> "+raw);}
  const target=decoded.split("#",1)[0].split("?",1)[0];
  if(!target||!exts.has(path.extname(target).toLowerCase()))continue;
  const absolute=path.resolve(path.dirname(file),target);
  const relative=path.relative(publicDocs,absolute);
  if(relative.startsWith("..")||path.isAbsolute(relative)){
   throw new Error("Public documentation link escapes docs/public: "+path.relative(publicDocs,file)+" -> "+raw);
  }
  let current=publicDocs;
  for(const part of relative.split(path.sep).filter(Boolean)){
   current=path.join(current,part);
   if(!fs.existsSync(current))throw new Error("Public documentation link target does not exist: "+path.relative(publicDocs,file)+" -> "+raw);
   if(fs.lstatSync(current).isSymbolicLink())throw new Error("Public documentation links may not traverse symlinks: "+path.relative(publicDocs,file)+" -> "+raw);
  }
  if(!fs.statSync(absolute).isFile())throw new Error("Public documentation link target is not a file: "+path.relative(publicDocs,file)+" -> "+raw);
 }
}
function rewriteLocalLinks(source){
 return source.replace(/\]\(([^)\s]+)\.(?:md|mdx|rst|txt)([?#][^)]*)?\)/gi,(match,target,suffix="")=>{
  if(/^(?:[a-z]+:|\/\/|#)/i.test(target))return match;
  return "]("+target+".html"+suffix+")";
 });
}
function esc(s){return s.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function makePage(source,rel,title,back){
 const payload=Buffer.from(rewriteLocalLinks(source),"utf8").toString("base64"),t=esc(title),p=esc(rel.split(path.sep).join("/"));
 return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+t+' · ODEI Studio Docs</title>'+
 '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap" rel="stylesheet">'+
 '<style>:root{color-scheme:light;--ink:#182538;--line:#dce4ed;--accent:#087e70}*{box-sizing:border-box}body{margin:0;background:#f3f6fa;color:var(--ink);font:16px/1.7 "DM Sans",sans-serif}.bar{position:sticky;top:0;background:#101c2d;color:#f4f8ff;padding:12px max(18px,calc((100vw - 1080px)/2));display:flex;justify-content:space-between;gap:12px}.brand{font:800 13px Manrope}.actions{display:flex;gap:8px}.actions a,.actions button{color:#fff;background:#1b3049;border:1px solid #38516c;border-radius:8px;padding:7px 11px;text-decoration:none;font:inherit;font-size:12px}.page{max-width:1080px;margin:28px auto;padding:0 20px}.doc{background:white;border:1px solid var(--line);border-radius:16px;padding:clamp(22px,5vw,58px);box-shadow:0 12px 38px #16263b0d;overflow-wrap:anywhere}.doc h1,.doc h2,.doc h3{font-family:Manrope;line-height:1.25;color:#14243a}.doc h1{font-size:2.1rem;margin-top:0}.doc h2{font-size:1.55rem;border-bottom:1px solid var(--line);padding-bottom:9px;margin-top:2em}.doc h3{font-size:1.2rem;margin-top:1.6em}.doc a{color:#087e70}.doc pre{overflow:auto;background:#101c2d;color:#e8f1fc;padding:16px;border-radius:10px}.doc code{font-family:ui-monospace,monospace}.doc :not(pre)>code{background:#edf1f5;padding:2px 5px;border-radius:4px}.doc blockquote{border-left:3px solid #65a99e;padding-left:16px}.doc table{border-collapse:collapse;width:100%;display:block;overflow:auto}.doc td,.doc th{border:1px solid var(--line);padding:8px;text-align:left}.doc img{max-width:100%;height:auto}@media(max-width:600px){.bar{align-items:flex-start}.page{margin:14px auto;padding:0 10px}.doc{padding:20px 16px}.doc h1{font-size:1.7rem}}@media print{body{background:#fff}.bar{display:none}.page{max-width:none;margin:0;padding:0}.doc{border:0;box-shadow:none;padding:0;font:11pt/1.5 Georgia,serif}.doc pre{white-space:pre-wrap;word-break:break-word;color:#111;background:#f3f3f3}.doc tr{break-inside:avoid}}</style></head><body>'+
 '<header class="bar"><div class="brand">ODEI STUDIO · DOCUMENTATION</div><div class="actions"><a href="'+back+'">⌂ Library</a><button onclick="window.print()">▣ Print</button></div></header><main class="page"><article class="doc" id="document">Loading document…</article></main><footer style="max-width:1080px;margin:0 auto;padding:0 20px 28px;color:#607080;font-size:12px">Source: '+p+' · ODEI Studio</footer>'+
 '<script src="https://cdn.jsdelivr.net/npm/marked@18.4.5/lib/marked.umd.js"><'+'/script><script src="https://cdn.jsdelivr.net/npm/dompurify@3.5.2/dist/purify.min.js"><'+'/script><script>const source=decodeURIComponent(escape(atob("'+payload+'")));document.getElementById("document").innerHTML=window.marked&&window.DOMPurify?DOMPurify.sanitize(marked.parse(source,{gfm:true})):("<pre>"+source.replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]))+"</pre>");document.querySelectorAll("#document a").forEach(a=>{a.target="_blank";a.rel="noopener noreferrer"});<'+'/script></body></html>';
}
// Clear stale generated pages before validating inputs; a failed boundary check leaves no publishable output.
fs.rmSync(out,{recursive:true,force:true});
fs.mkdirSync(out,{recursive:true});
if(!fs.existsSync(publicDocs))throw new Error("Public documentation directory is missing: docs/public");
const files=walk(publicDocs).sort();
if(files.length===0)throw new Error("No public documentation sources were selected");
for(const file of files)validatePublicLinks(fs.readFileSync(file,"utf8"),file);
let bytes=0;
for(const file of files){const top=path.dirname(file)===root,rel=top?path.basename(file):path.relative(docs,file),dest=path.join(out,rel.replace(/\.[^.]+$/,".html")),source=fs.readFileSync(file,"utf8");bytes+=Buffer.byteLength(source);fs.mkdirSync(path.dirname(dest),{recursive:true});fs.writeFileSync(dest,makePage(source,rel,path.basename(rel).replace(/\.[^.]+$/,"").replace(/[_-]+/g," "),path.relative(path.dirname(dest),path.join(docs,"index.html")).split(path.sep).join("/")),"utf8");}
console.log(JSON.stringify({generated:files.length,sourceBytes:bytes,output:path.relative(root,out)},null,2));
