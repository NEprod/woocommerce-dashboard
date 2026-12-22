// Run hero_campaigns_fixture.py. Only its disposable local files may be changed.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require('/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const origin='http://127.0.0.1:7550';
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try {
  for (const width of [1440,390]) {
    const page=await browser.newPage({viewport:{width,height:1100}});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    await page.goto(origin+'/hero-campaigns?when=2026-12-06T12:00');
    assert.equal(await page.locator('h1').innerText(),'Hero Campaigns');
    const imageURL=await page.locator('.hero-preview > img').first().getAttribute('src');
    const artwork=await (await page.request.get(origin+imageURL)).body();
    await page.screenshot({path:`/tmp/tlc-hero-${width}-schedule.png`,fullPage:true});
    await page.getByRole('link',{name:'Create campaign',exact:true}).click();
    await page.locator('[name=name]').fill(`Browser launch ${width}`);
    await page.locator('[name=heading]').fill('Meet something new');
    await page.locator('[name=body]').fill('A new arrival for your home.');
    await page.locator('[name=cta_label]').fill('Explore the collection');
    await page.locator('[name=cta_url]').fill('/collections/new');
    await page.locator('[name=kind]').selectOption('release');
    assert.ok(await page.locator('[data-hero-type=release]').isVisible());
    assert.ok(!await page.locator('[data-hero-type=occasion]').isVisible());
    await page.locator('[name=starts]').fill('2026-12-06');
    await page.locator('[name=weeks]').selectOption('4');
    await page.locator('[name=alt]').fill('Local browser artwork');
    await page.locator('[name=desktop]').setInputFiles({name:'desktop.png',mimeType:'image/webp',buffer:artwork});
    await page.locator('[name=mobile]').setInputFiles({name:'mobile.png',mimeType:'image/webp',buffer:artwork});
    await page.locator('[name=enabled]').check();
    assert.equal(await page.locator('[data-hero-copy=heading]').first().innerText(),'Meet something new');
    assert.equal(await page.locator('[data-hero-copy=cta_label]').first().innerText(),'Explore the collection');
    for(const input of await page.locator('input:not([type=hidden]):not([type=checkbox]), select').all()) {
      if(await input.isVisible()) assert.ok(Math.abs((await input.boundingBox()).height-44)<2,'44px controls');
    }
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'No page overflow');
    await page.screenshot({path:`/tmp/tlc-hero-${width}-editor.png`,fullPage:true});
    await page.getByRole('button',{name:'Save campaign locally',exact:true}).click();
    assert.ok((await page.locator('body').innerText()).includes('Campaign saved locally'));
    assert.ok(await page.locator('[aria-label="Local display periods"] tbody tr').count());
    assert.ok(await page.locator('[aria-label="Artwork receipts"] tbody tr').count());
    const library = page.locator('section').filter({has:page.getByRole('heading',{name:'Campaign library & schedule'})});
    assert.ok((await library.locator('tbody').innerText()).includes(`Browser launch ${width}`));
    if(width===390) assert.equal(await page.locator('.mobile-bottom-nav').evaluate(e=>getComputedStyle(e).position),'fixed');
    assert.deepEqual(errors,[]);
    await page.close();
    console.log(`PASS ${width}px: schedule, live local preview, uploads, one-off dates, save, 44px controls and overflow`);
  }
} finally {await browser.close();}
