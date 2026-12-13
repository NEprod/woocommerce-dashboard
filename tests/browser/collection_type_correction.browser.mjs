// Fictional ui_foundation_fixture only; external requests and writes blocked.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || '/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const origin = 'http://127.0.0.1:7517';
const browser = await chromium.launch({headless:true, executablePath:process.env.CHROME_BINARY || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try {
  for (const width of [1440,390]) {
    const page = await browser.newPage({viewport:{width,height:1000}, reducedMotion:'reduce'});
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    let proposed;
    await page.route('**/*', async route => {
      const request = route.request();
      if (new URL(request.url()).origin !== origin) return route.abort();
      if (['GET','HEAD'].includes(request.method()) || request.url().endsWith('/api/metadata/validate')) return route.continue();
      if (request.url().endsWith('/save')) {
        proposed = request.postDataJSON();
        return route.fulfill({status:400, contentType:'application/json', body:JSON.stringify({error:'Browser fixture deliberately did not save'})});
      }
      return route.abort();
    });
    for (const [id, locked] of [[1,false],[3,true],[4,true]]) {
      assert.equal((await page.goto(`${origin}/edit_products/${id}/edit/shared`, {waitUntil:'networkidle'})).status(), 200);
      const type = page.locator('[data-field="collection_type"]');
      assert.equal(await type.isDisabled(), locked);
      assert.equal(Math.round((await type.boundingBox()).height),44);
      assert.equal(await page.locator('[data-field="sku_prefix"]').getAttribute('readonly'), '');
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth+1));
      if (!locked) {
        await type.focus();
        assert.equal(await type.evaluate(el => document.activeElement === el),true);
        await type.selectOption({label:'Variable Collection'});
        await page.locator('[data-acknowledge-shared]:visible').first().check();
        await page.locator('[data-save-metadata]:visible').first().click();
        await page.waitForFunction(() => document.querySelector('[data-metadata-feedback]')?.textContent.includes('Browser fixture deliberately did not save'));
        assert.equal(proposed.kind,'shared');
        assert.equal(proposed.data.collection_type,'Variable Collection');
        assert.equal(proposed.acknowledge_shared,true);
        assert.ok(proposed.revision);
        assert.equal(proposed.data.sku_prefix,undefined);
        await type.scrollIntoViewIfNeeded();
        await page.screenshot({path:`/tmp/tlc-collection-correction-${width}.png`});
      }
    }
    assert.deepEqual(errors,[]);
    console.log(`PASS ${width}px: enabled correction, protected configured modes, 44px controls, keyboard focus, save patch, no overflow/errors`);
    await page.close();
  }
} finally { await browser.close(); }
