const { chromium, firefox, webkit } = require("playwright");
const { injectAxe, getViolations } = require("axe-playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const base = process.env.SITE_URL || "http://127.0.0.1:8000";
const locales=["en","es","pt"];
const all=["index.html",...locales.flatMap(l=>fs.readdirSync(l).filter(f=>f.endsWith(".html")).sort().map(f=>l+"/"+f))];
const representative=["index.html",...locales.flatMap(l=>["index","Topics","Intro","ImmediateAftermath","NoContact","Health","Comments","YouAreNotAlone"].map(n=>l+"/"+n+".html"))];
const report=[];
const failures=[];
const snapshotDir=process.env.SCREENSHOT_DIR || "visual-artifacts";
fs.mkdirSync(snapshotDir,{recursive:true});
async function check(page, name, width, engine, capture){
 const response=await page.goto(base+"/"+name,{waitUntil:"load"});
 assert.equal(response.status(),200);
 await page.evaluate(async()=>{
   await document.fonts.ready;
   await Promise.all([...document.images].map(async img=>{img.loading="eager";try{await img.decode()}catch{}}));
 });
 const issues=await page.evaluate(()=>{
   const findings=[];
   const root=document.documentElement;
   if(root.scrollWidth>innerWidth+2)findings.push("Horizontal overflow: "+root.scrollWidth+" > "+innerWidth);
   if(document.compatMode!=="CSS1Compat")findings.push("Non-standards mode");
   if(document.querySelectorAll("h1").length!==1)findings.push("Unexpected H1 count");
   if(document.querySelectorAll("main").length!==1)findings.push("Unexpected main count");
   for(const panel of document.querySelectorAll("article .multiColumn")){
     const style=getComputedStyle(panel);
     if(style.columnCount!=="1")findings.push("Unexpected multicolumn fragmentation: "+style.columnCount);
     for(const p of panel.querySelectorAll("p")){
       const s=getComputedStyle(p);
       if(p.textContent.trim() && p.getBoundingClientRect().width && parseFloat(s.fontSize)<15.9)findings.push("Undersized article text: "+s.fontSize);
     }
   }
   for(const img of document.querySelectorAll("main img")){
     const r=img.getBoundingClientRect();
     if(!img.complete||img.naturalWidth===0){findings.push("Image failed to decode: "+img.getAttribute("src"));continue;}
     if(r.width===0||r.height===0)continue;
     if(img.closest("article")&&!img.closest(".commentPadder")&&r.height>385)findings.push("Oversized illustration: "+img.getAttribute("src")+" "+r.height);
     if(!img.closest(".commentPadder") && Math.abs((r.width/r.height)/(img.naturalWidth/img.naturalHeight)-1)>.1)findings.push("Distorted illustration: "+img.getAttribute("src"));
   }
   if(!document.fonts.check('17px Junge')||!document.fonts.check('20px "Marcellus SC"'))findings.push("Reading font not loaded");
   return findings;
 });
 if(engine==="chromium"&&width===390){
   await injectAxe(page);
   const violations=await getViolations(page);
   report.push({page:name,accessibility:violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary}))}))});
   for(const v of violations){
     if(v.id==="heading-order"||v.impact==="serious"||v.impact==="critical")issues.push("Accessibility: "+v.id+" ("+v.nodes.length+")");
   }
 }
 if(capture){
   const output=path.join(snapshotDir,String(width),name.replaceAll("/","__").replace(".html",".png"));
   fs.mkdirSync(path.dirname(output),{recursive:true});
   await page.screenshot({path:output,animations:"disabled"});
   if(name.includes("ImmediateAftermath")||name.includes("NoContact")||name.includes("Intro")){
     const title=page.locator("main h1");
     await title.evaluate(e=>e.scrollIntoView({block:"start"}));
     await page.screenshot({path:output.replace(".png","-article.png"),animations:"disabled"});
   }
 }
 for(const issue of issues)failures.push(engine+" "+width+" "+name+": "+issue);
}
(async()=>{
 for(const [name,engine] of [["chromium",chromium],["firefox",firefox],["webkit",webkit]]){
  const browser=await engine.launch({headless:true});
  try{
   for(const width of [320,390,768,1440]){
    const page=await browser.newPage({viewport:{width,height:900}});
    let current="";
    page.on("pageerror",e=>failures.push(name+" "+width+" "+current+": "+e.message));
    for(const file of (name==="chromium"?all:representative)){
      current=file;
      try{await check(page,file,width,name,name==="chromium"&&width!==320)}catch(e){failures.push(name+" "+width+" "+file+": "+e.message);}
    }
    await page.close();
   }
  }finally{await browser.close();}
 }
 fs.writeFileSync(path.join(snapshotDir,"accessibility.json"),JSON.stringify(report,null,2));
 fs.writeFileSync(path.join(snapshotDir,"failures.json"),JSON.stringify(failures,null,2));
 console.log("Visual/browser checks completed: "+all.length+" pages, "+failures.length+" failures");
 if(failures.length){console.error(failures.join("\n"));process.exitCode=1;}
})().catch(e=>{console.error(e);process.exit(1);});
