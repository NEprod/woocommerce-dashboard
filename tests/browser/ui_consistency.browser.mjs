// Disposable fixture only; outbound and mutating requests blocked.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || '/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const origin='http://127.0.0.1:7514';
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BINARY || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try {
  for(const width of [1440,390]) {
    const page=await browser.newPage({viewport:{width,height:1000},reducedMotion:'reduce'});
    await page.route('**/*',route=>new URL(route.request().url()).origin===origin && ['GET','HEAD'].includes(route.request().method()) ? route.continue() : route.abort());
    for(const path of ['/', '/production/items/materials', '/production/items/components']) {
      const response=await page.goto(origin+path,{waitUntil:'networkidle'});
      assert.equal(response.status(),200);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`${width} ${path}: overflow`);
      if(path==='/') {
        assert.ok(await page.locator('.page-header').evaluate(el=>el.getBoundingClientRect().top < document.querySelector('.dashboard-stock').getBoundingClientRect().top));
        assert.equal(await page.locator('.dashboard-stock .dashboard-stat-card').count(),6);
      } else {
        for(const height of await page.locator('.inventory-list-filters input, .inventory-list-filters select, .inventory-list-filters button').evaluateAll(els=>els.map(el=>el.getBoundingClientRect().height))) assert.equal(height,44);
        for(const frame of await page.locator('.collection-card-media').evaluateAll(els=>els.map(el=>{const r=el.getBoundingClientRect();return [r.width,r.height,el.querySelector('img')&&getComputedStyle(el.querySelector('img')).objectFit];}))) {
          assert.ok(Math.abs(frame[0]-frame[1])<1);
          if(frame[2])assert.equal(frame[2],'contain');
        }
        const edit=page.locator('.icon-action').first();
        assert.ok((await edit.getAttribute('aria-label')).startsWith('Edit '));
        await page.keyboard.press('Tab');
        await edit.focus();
        await edit.locator('.icon-action-tooltip').waitFor({state:'visible'});
        assert.notEqual(await edit.evaluate(el=>getComputedStyle(el).outlineStyle),'none');
        assert.equal((await edit.boundingBox()).height,44);
        await page.screenshot({path:`/tmp/tlc-consistency-${width}-${path.split('/').at(-1)}.png`,fullPage:true});
        await page.locator('[name=q]').fill('no-such-item');
        await page.getByRole('button',{name:'Filter',exact:true}).click();
        await page.waitForLoadState('networkidle');
        assert.equal(await page.locator('.collection-card').count(),0);
        assert.equal(new URL(page.url()).searchParams.get('q'),'no-such-item');
      }
      if(path==='/')await page.screenshot({path:`/tmp/tlc-consistency-${width}-dashboard.png`,fullPage:true});
    }
    // Standard/editor-style controls use one height without shrinking textareas
    // or native checkbox/radio/multi-select controls.
    await page.evaluate(()=>{
      const el=document.createElement('section');
      el.innerHTML='<input id="standard" class="form-control"><select id="select" class="form-select"><option>One</option></select><div class="guided-field"><input id="guided" class="form-control"></div><textarea id="area" rows="4" class="form-control"></textarea><select id="multi" class="form-select" multiple size="4"><option>One</option></select><input id="check" class="form-check-input" type="checkbox">';
      document.querySelector('main').append(el);
    });
    for(const id of ['standard','select','guided'])assert.equal((await page.locator('#'+id).boundingBox()).height,44);
    for(const id of ['area','multi'])assert.ok((await page.locator('#'+id).boundingBox()).height>44);
    assert.ok((await page.locator('#check').boundingBox()).height<44);
    console.log(`PASS ${width}px: dashboard hierarchy, stock links, filters, square images, keyboard edit tooltip, 44px standard controls and native exceptions`);
    await page.close();
  }
} finally {await browser.close();}
