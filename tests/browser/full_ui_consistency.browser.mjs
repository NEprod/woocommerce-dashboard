// Presentation contract checks. Only disposable, outbound-blocked local fixtures.
// Run organisation_fixture on 7503 (updated) / 7504 (reference), and
// production_section_fixture on 7514 (updated) / 7515 (reference).
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require = createRequire(import.meta.url);
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || '/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const browser = await chromium.launch({headless:true, executablePath:process.env.CHROME_BINARY || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const catalogue = ['/', '/products', '/collections', '/collections/1', '/products/1',
  '/edit_products/1/edit/shared', '/edit_products/1/edit/override', '/relationships',
  '/relationships/mutual', '/image-preparation', '/taxonomy', '/taxonomy?tab=collections',
  '/taxonomy?tab=attributes', '/taxonomy?tab=navigation', '/taxonomy/edit/categories',
  '/taxonomy/edit/attributes', '/taxonomy/advanced', '/orders/', '/orders/settings',
  '/packaging/', '/packaging/new', '/promotions/', '/promotions/new', '/settings',
  '/settings/tasks', '/settings/commerce', '/settings/shopify-webhooks',
  '/settings/publishing', '/publishing/queue', '/shopify/discovery', '/system/status',
  '/system/tasks', '/scanner', '/operations', '/operations/events', '/operations/issues',
  '/metadata-reference'];
const errors = [];
async function pageFor(port, width) {
  const page = await browser.newPage({viewport:{width,height:1000},reducedMotion:'reduce'});
  const origin = `http://127.0.0.1:${port}`;
  await page.route('**/*', route => new URL(route.request().url()).origin === origin && ['GET','HEAD'].includes(route.request().method()) ? route.continue() : route.abort());
  page.on('pageerror', error => errors.push(`${port}: ${error.message}`));
  return page;
}
async function controls(page) {
  return page.locator('.app-content').evaluate(el => {
    const normal = value => value?.replace(/http:\/\/127\.0\.0\.1:\d+/g,'LOCAL');
    return [...el.querySelectorAll('form, input, select, textarea, button')].map(e => ({
      tag:e.tagName,
      attrs:Object.fromEntries(['id','name','type','method','action','form','formaction','disabled','readonly','required','min','max','step','multiple','size'].map(a=>[a,normal(e.getAttribute(a))])),
      hooks:[...e.attributes].filter(a=>a.name.startsWith('data-')).map(a=>a.name).sort(),
      options:e.tagName==='SELECT'?[...e.options].map(o=>[o.value,o.selected,o.disabled]):null,
      label:e.tagName==='BUTTON'?e.textContent.replace(/\s+/g,' ').trim():null,
    }));
  });
}
async function layout(page, path, width) {
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1), `${path} ${width}: document overflow`);
  const heights = await page.locator('.app-content input:not([type]), .app-content input:is([type=text],[type=search],[type=number],[type=email],[type=url],[type=password]), .app-content select:not([multiple]):not([size])').evaluateAll(els=>els.filter(e=>e.getClientRects().length).map(e=>({id:e.id||e.name,h:e.getBoundingClientRect().height})));
  for (const {id,h} of heights) assert.equal(Math.round(h),44,`${path} ${width}: ${id} control height`);
  if(width===390) {
    assert.equal(await page.locator('.mobile-bottom-nav').evaluate(e=>getComputedStyle(e).position),'fixed');
    const navTop=await page.locator('.mobile-bottom-nav').evaluate(e=>e.getBoundingClientRect().top);
    for(const bottom of await page.locator('.metadata-mobile-savebar').evaluateAll(els=>els.filter(e=>e.getClientRects().length).map(e=>e.getBoundingClientRect().bottom)))assert.ok(bottom<=navTop+1,`${path}: save controls overlap fixed navigation`);
  }
}
async function geometry(page, selector) {
  return page.locator(selector).evaluateAll(els=>els.map(e=>{
    const r=e.getBoundingClientRect(), c=getComputedStyle(e);
    return {box:[r.x,r.y,r.width,r.height].map(n=>Math.round(n*100)/100),background:c.backgroundColor,color:c.color,radius:c.borderRadius,position:c.position,fit:c.objectFit};
  }));
}
try {
  const sourcePage=await pageFor(7514,1440);
  const production=(await (await sourcePage.request.get('http://127.0.0.1:7514/__production-pages')).json()).pages.filter(p=>p!=='/__production-preview' && !p.startsWith('/production/history/'));
  await sourcePage.close();
  for(const width of [1440,390]) {
    for(const [updatedPort, referencePort, paths] of [[7503,7504,catalogue],[7514,7515,production]]) {
      const updated=await pageFor(updatedPort,width), reference=await pageFor(referencePort,width);
      let checked=0;
      for(const path of paths) {
        // Receipt identities are fixture-specific. Their presentation is covered
        // separately by production_section.browser.mjs.
        if(path.includes('/transaction/'))continue;
        const original=await reference.goto(`http://127.0.0.1:${referencePort}${path}`,{waitUntil:'networkidle'});
        const response=await updated.goto(`http://127.0.0.1:${updatedPort}${path}`,{waitUntil:'networkidle'});
        assert.equal(original.status(),200,`reference ${path}`);
        assert.equal(response.status(),200,`updated ${path}`);
        if(path==='/products')for(const page of [reference,updated])await page.waitForFunction(()=>document.querySelector('#products-browser')?.getAttribute('aria-busy')==='false');
        assert.deepEqual(await controls(updated),await controls(reference),`${path} ${width}: form/control contract changed`);
        await layout(updated,path,width);
        if(['/production/','/production/items/materials','/production/items/components'].includes(path)) {
          const selector=path==='/production/'?'.workshop-home, .workshop-home .workshop-tile':'.collection-card, .collection-card-media, .collection-card-media img';
          assert.deepEqual(await geometry(updated,selector),await geometry(reference,selector),`${path}: protected geometry changed`);
        }
        if(['/','/settings','/taxonomy','/collections','/edit_products/1/edit/override','/production/orders/replenishment','/production/costing/settings','/packaging/'].includes(path))await updated.screenshot({path:`/tmp/tlc-full-ui-${width}-${path.replace(/\W+/g,'-')||'dashboard'}.png`,fullPage:true});
        checked++;
      }
      console.log(`PASS ${width}px ${updatedPort}: ${checked} pages; controls unchanged, 44px fields, fixed mobile navigation, no overflow; protected cards/reference identical`);
      // Exercise only changed presentation controls, never remote/store actions.
      if(updatedPort===7503) {
        await updated.goto(`http://127.0.0.1:${updatedPort}/packaging/`,{waitUntil:'networkidle'});
        const guidance=updated.locator('.ui-guidance');
        await guidance.locator('summary').focus(); await updated.keyboard.press('Enter');
        assert.ok(await guidance.evaluate(e=>e.open));
        await updated.keyboard.press('Enter'); assert.ok(!(await guidance.evaluate(e=>e.open)));
        await updated.getByLabel('Search packages').fill('fictional-empty');
        await updated.getByRole('button',{name:'Search',exact:true}).click();
        await updated.waitForLoadState('networkidle'); assert.equal(new URL(updated.url()).searchParams.get('q'),'fictional-empty');
        await updated.goto(`http://127.0.0.1:${updatedPort}/`,{waitUntil:'networkidle'});
        assert.equal(await updated.locator('[aria-label="Recent saved orders"] thead th').count(),3);
        assert.ok(await updated.locator('[aria-label="Recent saved orders"]').textContent().then(t=>t.includes('No saved')));
      } else {
        await updated.goto(`http://127.0.0.1:${updatedPort}/production/orders/replenishment`,{waitUntil:'networkidle'});
        const stock=updated.locator('[aria-label="Stock filters"]');
        assert.equal(await stock.locator('a').count(),6);
        await stock.locator('a[href$="filter=low"]').click();
        await updated.waitForLoadState('networkidle'); assert.equal(new URL(updated.url()).searchParams.get('filter'),'low');
      }
      await updated.close(); await reference.close();
    }
  }
  // Print-only geometry must remain identical, not merely look plausible.
  const updated=await pageFor(7514,1440), reference=await pageFor(7515,1440);
  for(const path of ['/production/item/1/stock-card','/production/label/1','/production/batch/1/label']) {
    for(const [page,port] of [[updated,7514],[reference,7515]]) {
      await page.emulateMedia({media:'print'});
      const response=await page.goto(`http://127.0.0.1:${port}${path}`,{waitUntil:'networkidle'});
      assert.equal(response.status(),200,path);
    }
    assert.deepEqual(await geometry(updated,'main, .stock-card, .stock-card img, .label-card, svg, img'),await geometry(reference,'main, .stock-card, .stock-card img, .label-card, svg, img'),`${path}: print/barcode geometry changed`);
  }
  await updated.close();await reference.close();
  assert.deepEqual(errors,[], 'Browser JavaScript errors');
  console.log('PASS changed disclosures/filter links, empty Orders table, print/barcode geometry and no JavaScript errors');
} finally {await browser.close();}
