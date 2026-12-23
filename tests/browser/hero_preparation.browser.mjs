// Only hero_preparation_fixture.py is allowed; all Shopify calls are fake.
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
    await page.goto(origin+'/hero-campaigns/shopify-preparation');
    assert.ok((await page.locator('body').innerText()).includes('never writes hero metafield values'));
    const setup=page.locator('form').filter({has:page.locator('[name=action][value=setup]')});
    await setup.locator('[name=confirm]').check();
    await setup.getByRole('button').click();
    assert.ok((await page.locator('body').innerText()).includes('Eight hero definitions verified'));
    const desktop=page.locator('form').filter({has:page.locator('[name=role][value=desktop]')}).first();
    await desktop.locator('[name=confirm]').check();
    await desktop.getByRole('button',{name:'Prepare desktop',exact:true}).click();
    assert.ok((await page.locator('body').innerText()).includes('Artwork verified in Shopify Files'));
    await page.getByRole('button',{name:'Check staged files · read only'}).click();
    assert.ok((await page.locator('body').innerText()).includes('Definitions and staged file IDs checked'));
    const afterFirst=await page.getByRole('link',{name:'View uploaded image',exact:true}).count();
    assert.ok(afterFirst>=1);
    assert.ok((await page.locator('tbody').first().innerText()).includes('2200 × 800'));
    const again=page.locator('form').filter({has:page.locator('[name=role][value=desktop]')}).first();
    await again.locator('[name=confirm]').check();
    await again.getByRole('button').click();
    assert.equal(await page.getByRole('link',{name:'View uploaded image',exact:true}).count(),afterFirst,'No duplicate file');
    const mobile=page.locator('form').filter({has:page.locator('[name=role][value=mobile]')}).first();
    assert.ok(await mobile.locator('[name=use_preview]').isVisible(),'Legacy source warning/consent remains visible');
    const automatic=page.locator('form').filter({has:page.locator('[name=action][value=automatic]')});
    await automatic.locator('[name=enabled]').check();
    await automatic.locator('[name=confirm]').check();
    await automatic.getByRole('button').click();
    await page.getByRole('link',{name:'Edit campaign',exact:true}).first().click();
    assert.ok((await page.locator('body').innerText()).includes('linked to this campaign'));
    await page.locator('[name=heading]').fill(`Remembered image ${width}`);
    await page.getByRole('button',{name:'Save and upload changed artwork to Shopify Files',exact:true}).click();
    await page.goto(origin+'/hero-campaigns/shopify-preparation');
    assert.equal(await page.getByRole('link',{name:'View uploaded image',exact:true}).count(),afterFirst,'Text save reuses file');
    await page.getByRole('link',{name:'Edit campaign',exact:true}).first().click();
    const replacement=await(await page.request.get(origin+`/__fixture/artwork/${width}`)).body();
    await page.locator('[name=desktop]').setInputFiles({name:'changed-hero.png',mimeType:'image/png',buffer:replacement});
    await page.getByRole('button',{name:'Save without uploading artwork',exact:true}).click();
    await page.goto(origin+'/hero-campaigns/shopify-preparation');
    assert.equal(await page.getByRole('link',{name:'View uploaded image',exact:true}).count(),afterFirst,'Local override retains artwork offline');
    await page.getByRole('link',{name:'Edit campaign',exact:true}).first().click();
    await page.getByRole('button',{name:'Save and upload changed artwork to Shopify Files',exact:true}).click();
    await page.goto(origin+'/hero-campaigns/shopify-preparation');
    assert.equal(await page.getByRole('link',{name:'View uploaded image',exact:true}).count(),afterFirst+1,'Changed image uploads exactly once');
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'No page overflow');
    for(const button of await page.locator('button').all()) {
      if(await button.isVisible()) assert.ok((await button.boundingBox()).height>=43,'44px touch targets');
    }
    if(width===390) assert.equal(await page.locator('.mobile-bottom-nav').evaluate(e=>getComputedStyle(e).position),'fixed');
    await page.screenshot({path:`/tmp/tlc-hero-preparation-${width}.png`,fullPage:true});
    assert.deepEqual(errors,[]);
    console.log(`PASS ${width}px: definition consent, remembered IDs, text-only reuse, upload changed image on save, legacy source warning, theme map, fixed nav and overflow`);
    await page.close();
  }
} finally {await browser.close();}
