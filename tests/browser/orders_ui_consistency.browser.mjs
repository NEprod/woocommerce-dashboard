// Run orders_ui_fixture.py on 7518; no writes or external requests in this check.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || '/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const origin='http://127.0.0.1:7518';
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BINARY || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try {
  for(const width of [1440,390]) {
    const page=await browser.newPage({viewport:{width,height:1000},reducedMotion:'reduce'});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin && ['GET','HEAD'].includes(r.request().method())?r.continue():r.abort());
    for(const path of ['/','/orders/1','/production/orders/1']) {
      assert.equal((await page.goto(origin+path,{waitUntil:'networkidle'})).status(),200,path);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`${path}: overflow`);
      if(path==='/') {
        const table=page.locator('[aria-label="Recent saved orders"]');
        assert.equal(await table.locator('thead th').count(),3);
        assert.equal(await table.locator('tbody a[href="/orders/1"]').count(),1);
        assert.ok((await table.textContent()).includes('GBP'));
      }
      if(path==='/orders/1') {
        const link=page.locator('header.page-header a[href="/production/orders/1"]');
        assert.equal(await link.count(),1);
        assert.ok((await link.textContent()).includes('proof, picking'));
        await link.focus(); assert.ok(await link.evaluate(e=>e===document.activeElement));
        await page.waitForFunction(e=>['rgb(31, 61, 46)','rgb(41, 77, 59)'].includes(getComputedStyle(e).backgroundColor),await link.elementHandle());
        const focused=await link.evaluate(e=>({background:getComputedStyle(e).backgroundColor,ring:getComputedStyle(e).boxShadow}));
        assert.ok(['rgb(31, 61, 46)','rgb(41, 77, 59)'].includes(focused.background));
        assert.ok(focused.ring.includes('rgb(212, 181, 116)'));
        await page.screenshot({path:`/tmp/tlc-full-ui-${width}-populated-order.png`,fullPage:true});
        await link.click();await page.waitForLoadState('networkidle');
        assert.equal(new URL(page.url()).pathname,'/production/orders/1');
      }
    }
    assert.deepEqual(errors,[]);
    console.log(`PASS ${width}px: populated recent Orders table, saved order details, original fulfilment destination, keyboard focus and no overflow/errors`);
    await page.close();
  }
} finally {await browser.close();}
