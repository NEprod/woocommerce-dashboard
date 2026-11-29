// Focused Production-section display checks. No live data or browser POSTs.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || '/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BINARY || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const origin='http://127.0.0.1:7514';
try {
  const context=await browser.newContext({reducedMotion:'reduce'});
  await context.route('**/*',r=>new URL(r.request().url()).origin===origin && ['GET','HEAD'].includes(r.request().method()) ? r.continue() : r.abort());
  const page=await context.newPage();
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const {pages}=await (await page.request.get(origin+'/__production-pages')).json();
  for(const width of [1440,390]) {
    await page.setViewportSize({width,height:1000});
    for(const path of pages) {
      assert.equal((await page.goto(origin+path,{waitUntil:'networkidle'})).status(),200,path);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`${width} ${path}: body overflow`);
      assert.equal(await page.locator('h1.page-title').count(),1,`${path}: shared heading`);
      const controls=await page.locator('.workshop input.form-control:not([type=hidden]):not([type=checkbox]):not([type=radio]), .workshop select.form-select:not([multiple]):not([size])').evaluateAll(els=>els.filter(e=>e.getClientRects().length).map(e=>({name:e.name,height:e.getBoundingClientRect().height})));
      for(const control of controls)assert.equal(control.height,44,`${width} ${path}: ${control.name}`);
      assert.equal(await page.locator('.workshop table:not(.table)').count(),0,`${path}: unthemed table`);
      if(path==='/production/items/materials' || path==='/production/items/components') {
        assert.ok(await page.locator('.collection-card').count()>0);
        for(const r of await page.locator('.collection-card-media').evaluateAll(els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.width,r.height];})))assert.ok(Math.abs(r[0]-r[1])<1);
      }
      if(['/production/item/2','/production/locations','/production/bom','/production/costing/settings','/production/batches/create'].includes(path))await page.screenshot({path:`/tmp/tlc-production-section-${width}-${path.replaceAll('/','-')}.png`,fullPage:true});
    }
    console.log(`PASS ${width}px: ${pages.length} Production page views; headings, control heights, themed tables, mini cards, no body overflow`);
  }
  assert.deepEqual(errors,[]);
  await browser.close();
} finally {await browser.close();}
