const { chromium, firefox, webkit } = require("playwright");
const { injectAxe, getViolations } = require("axe-playwright");
const assert = require("node:assert/strict");
const base = process.env.SITE_URL || "http://127.0.0.1:8000";
(async()=>{
 for(const engine of [chromium,firefox,webkit]){
  const browser=await engine.launch({headless:true});
  try{
   for(const width of [320,390,768,1440]){
    const page=await browser.newPage({viewport:{width,height:900}});
    const errors=[];
    page.on("pageerror",e=>errors.push(e.message));
    for(const locale of ["en","es","pt"]){
     for(const name of ["index","Topics","Intro","NoContact","Comments","YouAreNotAlone"]){
      const response=await page.goto(base+"/"+locale+"/"+name+".html",{waitUntil:"load"});
      assert.equal(response.status(),200);
      assert.equal(await page.locator("h1").count(),1);
      assert.equal(await page.locator("main").count(),1);
      assert.equal(await page.evaluate(()=>document.compatMode),"CSS1Compat");
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),"Horizontal overflow: "+locale+"/"+name+" "+width);
      if(engine===chromium && width===390){
       await injectAxe(page);
       const violations=await getViolations(page);
       if(violations.length) console.log("Accessibility review:",locale,name,violations.map(v=>v.id));
      }
     }
    }
    assert.deepEqual(errors,[]);
    await page.close();
   }
  }finally{await browser.close();}
 }
 console.log("Browser checks completed.");
})().catch(e=>{console.error(e);process.exit(1);});
