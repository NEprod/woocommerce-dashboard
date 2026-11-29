// Dashboard/operations presentation only; disposable local fixture, no mutations.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || '/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BINARY || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const origin='http://127.0.0.1:7514';
try {
  for(const width of [1440,390]) {
    const page=await browser.newPage({viewport:{width,height:1000},reducedMotion:'reduce'});
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin && ['GET','HEAD'].includes(r.request().method()) ? r.continue() : r.abort());
    await page.goto(origin+'/',{waitUntil:'networkidle'});
    const style=selector=>page.locator(selector).first().evaluate(el=>{
      const s=getComputedStyle(el);return [s.backgroundColor,s.borderRadius,s.boxShadow,s.minHeight,s.padding];
    });
    const reference=await style('[aria-label="Catalogue summary"] .dashboard-stat-card');
    for(const selector of ['.orders-overview .dashboard-stat-card','.dashboard-stock .dashboard-stat-card'])assert.deepEqual(await style(selector),reference);
    const gridStyle=selector=>page.locator(selector).evaluate(el=>{const s=getComputedStyle(el);return [s.display,s.gridAutoFlow,s.gridAutoColumns,s.overflowX];});
    const gridReference=await gridStyle('[aria-label="Catalogue summary"]');
    assert.deepEqual(await gridStyle('.orders-overview .dashboard-stats'),gridReference);
    assert.deepEqual(await gridStyle('.dashboard-stock .dashboard-stats'),gridReference);
    assert.equal(await page.locator('.orders-overview .dashboard-stat-icon').count(),3);
    assert.equal(await page.locator('.dashboard-stock .dashboard-stat-icon').count(),6);
    assert.equal(await page.locator('.orders-overview.app-card, .dashboard-stock.app-card').count(),0);
    assert.equal(await page.getByRole('link',{name:'Open Orders',exact:true}).count(),1);
    await page.getByText('How these counts work',{exact:true}).click();
    assert.ok(await page.getByText('Outstanding counts include paid or partially refunded', {exact:false}).isVisible());
    await page.getByText('How these counts work',{exact:true}).click();
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    await page.screenshot({path:`/tmp/tlc-summary-${width}-dashboard.png`,fullPage:true});
    await page.goto(origin+'/production/',{waitUntil:'networkidle'});
    assert.equal(await page.locator('.workshop-home > section[aria-labelledby]').count(),3);
    assert.equal(await page.locator('.workshop-home a').count(),15);
    assert.equal(await page.locator('.workshop-home .workshop-tile').count(),13);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    assert.equal(await page.locator('h1.page-title').count(),1);
    await page.screenshot({path:`/tmp/tlc-summary-${width}-operations.png`,fullPage:true});
    console.log(`PASS ${width}px: identical catalogue/order/stock pill styling, icons, count help, operations groups and destinations, no overflow`);
    await page.close();
  }
} finally {await browser.close();}
