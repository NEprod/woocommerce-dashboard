// Additional audit states. All fixtures are fictional and outbound-blocked.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || '/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BINARY || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const paths={
  7503:['/collections/1','/collections','/relationships/mutual','/customisations/templates','/metadata-reference','/settings','/system/status','/scanner','/settings/commerce','/taxonomy/edit/storefront_collections','/taxonomy/edit/terms?attribute=attr-occasion'],
  7514:['/production/item/1','/production/item/2','/production/batch/1','/production/stock/move?item_id=1','/production/orders/replenishment?filter=low'],
  7528:['/image-preparation','/image-preparation/stage/group?path=Dogs%20Desktop','/image-preparation/stage/folders?path=Dogs%20Desktop','/image-preparation/stage/rename?path=Dogs%20Desktop','/image-preparation/stage/metadata?path=Folder%20Switch%20Target','/image-preparation/stage/handoff?path=Dogs%20Desktop'],
  7529:['/promotions/','/promotions/'+ 'f'.repeat(32)+'/edit','/promotions/'+ 'f'.repeat(32)+'/review'],
  7530:['/publishing/queue','/publishing/queue?page=2','/operations/events','/operations/events?page=2','/operations/fixture-event-0','/settings/tasks','/system/tasks'],
  7531:['/taxonomy?tab=collections'],
  7543:['/products/1','/products/1/shopify/review','/products/2/shopify/review','/products/5/shopify/review','/shopify/drafts/identity/2']
};
try {
 for(const width of [1440,390]) {
  let count=0;const errors=[];
  for(const [port,list] of Object.entries(paths)) {
   if(process.env.TLC_UI_AUDIT_PORTS && !process.env.TLC_UI_AUDIT_PORTS.split(',').includes(port))continue;
   const origin='http://127.0.0.1:'+port;
   const page=await browser.newPage({viewport:{width,height:1000},reducedMotion:'reduce'});
   page.on('pageerror',e=>errors.push(e.message));
   await page.route('**/*',r=>{
    const request=r.request(),url=new URL(request.url());
    const preview=port==='7543' && url.pathname.endsWith('/shopify/review') && new URLSearchParams(request.postData()||'').get('action')==='preview';
    return url.origin===origin && (['GET','HEAD'].includes(request.method()) || preview)?r.continue():r.abort();
   });
   for(const path of list) {
    const response=await page.goto(origin+path,{waitUntil:'networkidle'});
    assert.equal(response.status(),200,`${port} ${path}`);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`${width}px ${port}${path}: body overflow`);
    assert.equal(await page.locator('h1').count(),1,`${path}: one primary heading`);
    if(width===390)assert.equal(await page.locator('.mobile-bottom-nav').evaluate(e=>getComputedStyle(e).position),'fixed');
    if(path==='/collections/1')assert.equal(await page.locator('.collection-source-overview .ui-image-coverage').count(),1);
    if(path==='/settings')for(const open of await page.locator('.settings-inventory-panel').evaluateAll(els=>els.filter(e=>[...e.querySelectorAll('td')].some(td=>td.textContent.trim()==='Missing')).map(e=>e.closest('details').open)))assert.ok(open,'Missing configuration must remain visible');
    if(port==='7528' && path.includes('/stage/group'))assert.equal(await page.locator('.intake-direct-mappings thead th').count(),3);
    if(port==='7528' && path.includes('/stage/')) {
      const input=page.locator('[data-intake-folder-picker] input');
      assert.equal(await input.evaluate(e=>e.getBoundingClientRect().height),44);
      assert.equal(await input.evaluate(e=>getComputedStyle(e).borderRadius),'10px');
    }
    if(port==='7531') {
      const artwork=page.locator('.ui-taxonomy-image').first();
      await artwork.evaluate(e=>e.decode());
      assert.ok(await artwork.evaluate(e=>e.naturalWidth>0 && getComputedStyle(e).objectFit==='contain'));
      const box=await artwork.boundingBox();assert.equal(box.width,box.height);
    }
    if(port==='7514' && path.includes('filter=low'))assert.equal(await page.locator('[aria-label="Stock filters"] [aria-current=page]').getAttribute('href'),'/production/orders/replenishment?filter=low');
    if(['/collections/1','/customisations/templates','/system/status'].includes(path) || port==='7528' && path.includes('/stage/group') || port==='7529' && path.endsWith('/review') || port==='7531')await page.screenshot({path:`/tmp/tlc-audit-complete-${width}-${port}-${path.replace(/\W+/g,'-')}.png`,fullPage:true});
    count++;
   }
   if(port==='7503') {
    await page.goto(origin+'/collections',{waitUntil:'networkidle'});
    const more=page.locator('.ui-more-filters');
    assert.ok(!(await more.evaluate(e=>e.open)));
    await more.locator('summary').focus();await page.keyboard.press('Enter');
    assert.ok(await more.evaluate(e=>e.open));
    await more.locator('select[name="sort"]').selectOption('products');
    await page.getByRole('button',{name:'Apply filters',exact:true}).click();
    await page.waitForLoadState('networkidle');
    assert.equal(new URL(page.url()).searchParams.get('sort'),'products');
    assert.ok(await page.locator('.ui-more-filters').evaluate(e=>e.open));
    await page.goto(origin+'/metadata-reference',{waitUntil:'networkidle'});
    await page.getByRole('link',{name:'Field inventory',exact:true}).click();
    assert.equal(new URL(page.url()).hash,'#reference-fields');
   }
   await page.close();
  }
  assert.deepEqual(errors,[]);
  console.log(`PASS ${width}px: ${count} additional page/state views; headings, navigation, source/image grouping, actual artwork, before/after tables, selected filters, warnings and GET/disclosure controls`);
 }
} finally {await browser.close();}
