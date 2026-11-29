// Local-only checks for listing headers/filters; no publishing or status refresh.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || '/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BINARY || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const origin='http://127.0.0.1:7517';
try {
  for(const width of [1440,390]) {
    const page=await browser.newPage({viewport:{width,height:1000},reducedMotion:'reduce'});
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin && ['GET','HEAD'].includes(r.request().method()) ? r.continue() : r.abort());
    for(const path of ['/collections','/products']) {
      assert.equal((await page.goto(origin+path,{waitUntil:'networkidle'})).status(),200);
      if(path==='/products')await page.waitForFunction(()=>document.querySelector('#products-browser').getAttribute('aria-busy')==='false');
      assert.equal(await page.locator('h1.page-title').count(),1);
      const filters=page.locator('.catalogue-listing-filters');
      for(const height of await filters.locator('input:not([type=hidden]), select, .btn').evaluateAll(els=>els.map(e=>e.getBoundingClientRect().height)))assert.equal(height,44);
      for(const label of await filters.locator('label > span').evaluateAll(els=>els.map(e=>({text:e.textContent,hidden:e.classList.contains('visually-hidden')}))))assert.ok(label.text.trim() && !label.hidden);
      await filters.locator('input[type=search]').focus();
      assert.notEqual(await filters.locator('input[type=search]').evaluate(e=>getComputedStyle(e).boxShadow),'none');
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
      if(path==='/collections') {
        assert.ok(await page.locator('[data-collection-card]').count()>0);
        for(const r of await page.locator('.collection-card-media').evaluateAll(els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.width,r.height];})))assert.ok(Math.abs(r[0]-r[1])<1);
      } else {
        assert.ok(await page.locator('[data-products-groups] [role=table]').count()>0);
        for(const selector of ['[data-shopify-refresh-visible]','[data-shopify-refresh-all]']) {
          assert.ok((await page.locator(selector).textContent()).includes('Refresh'));
          assert.equal(await page.locator(selector+' svg').count(),1);
        }
      }
      await page.screenshot({path:`/tmp/tlc-listings-${width}-${path.slice(1)}.png`,fullPage:true});
      await filters.locator('input[type=search]').fill('no-such-fictional-item');
      await filters.getByRole('button',{name:'Apply filters',exact:true}).click();
      await page.waitForLoadState('networkidle');
      assert.equal(new URL(page.url()).searchParams.get('q'),'no-such-fictional-item');
      if(path==='/collections')assert.equal(await page.locator('[data-collection-card]').count(),0);
      else {
        await page.waitForFunction(()=>document.querySelector('#products-browser').getAttribute('aria-busy')==='false');
        assert.ok(await page.locator('[data-products-filtered-empty]').isVisible());
      }
    }
    console.log(`PASS ${width}px: listing headers, labelled 44px filters, focus, GET filtering, square collection cards, product tables and refresh scope labels`);
    await page.close();
  }
} finally {await browser.close();}
