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
async function waitForPaint(page){
 // An image can be decoded before Chromium has painted it to the compositor.
 await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
}
async function captureStable(page, target, output){
 // Never accept the first screenshot by itself: an earlier artifact had decoded
 // illustrations missing from the first tablet capture but visible in the next one.
 let previous;
 for(let attempt=0;attempt<5;attempt++){
   await waitForPaint(page);
   const current=await target.screenshot({animations:"disabled"});
   if(previous&&current.equals(previous)){
     fs.mkdirSync(path.dirname(output),{recursive:true});
     fs.writeFileSync(output,current);
     return;
   }
   previous=current;
 }
 throw new Error("Screenshot did not stabilize: "+output);
}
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

   const masthead=document.querySelector("header:has(> #Logo)");
   if(masthead){
     const bounds=masthead.getBoundingClientRect();
     const logo=masthead.querySelector("#Logo img");
     const logoRect=logo?.getBoundingClientRect();
     if(!logoRect||logoRect.width<50||logoRect.height<15||!logo.complete||!logo.naturalWidth)findings.push("Logo is not visible or failed to load");
     if(getComputedStyle(masthead.querySelector("#LogoMiddle")).backgroundColor!=="rgba(0, 0, 0, 0)")findings.push("Logo background is not transparent");
     const languages=[...masthead.querySelectorAll("#languages a")];
     if(languages.length!==3||languages.filter(a=>a.hasAttribute("aria-current")).length!==1)findings.push("Incorrect language selection");
     for(const a of languages){
       const r=a.getBoundingClientRect();
       if(r.height<43||r.top<bounds.top-1||r.bottom>bounds.bottom+1||r.left<bounds.left-1||r.right>bounds.right+1)findings.push("Clipped or undersized language control: "+a.textContent);
     }
     const nav=masthead.querySelector(".language-navigation")?.getBoundingClientRect();
     if(logoRect&&nav&&logoRect.right>nav.left+1&&logoRect.left<nav.right-1&&logoRect.bottom>nav.top+1&&logoRect.top<nav.bottom-1)findings.push("Logo overlaps language controls");
   }
   const first=document.querySelector("main > #Aftermath"), second=document.querySelector("main > #Full_BreakupRecovery_Guide");
   if(first&&second){
     const a=first.getBoundingClientRect(),b=second.getBoundingClientRect();
     if(Math.abs(a.width-b.width)>2)findings.push("Unequal homepage card widths");
     if(innerWidth>580){
       if(Math.abs(a.top-b.top)>2||Math.abs(a.height-b.height)>2)findings.push("Homepage cards not aligned");
       if(Math.abs((a.left+b.right)/2-innerWidth/2)>3)findings.push("Homepage cards not centered");
     }else if(b.top<a.bottom-1)findings.push("Homepage cards overlap on mobile");
   }
   for(const a of document.querySelectorAll("#bottomNav a")){
     const r=a.getBoundingClientRect();
     if(r.height<43||r.height>80)findings.push("Invalid topic button height: "+r.height+" "+a.textContent);
     if(r.left<0||r.right>innerWidth+1)findings.push("Topic button outside viewport");
   }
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
   await captureStable(page,page,output);
   if(/(?:ImmediateAftermath|Topics)\.html$/.test(name)){
     const nav=page.locator("#bottomNav");
     if(await nav.count()){
       await nav.scrollIntoViewIfNeeded();
       await captureStable(page,nav,output.replace(".png","-navigation.png"));
     }
   }
   if(name.includes("ImmediateAftermath")||name.includes("NoContact")||name.includes("Intro")){
     const title=page.locator("main h1");
     await title.evaluate(e=>e.scrollIntoView({block:"start"}));
     await captureStable(page,page,output.replace(".png","-article.png"));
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
