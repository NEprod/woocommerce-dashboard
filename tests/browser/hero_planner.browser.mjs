// Run hero_campaigns_fixture.py. Only its disposable local files may be changed.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require('/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const origin='http://127.0.0.1:7550';
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try {
  for(const width of [1440,390]){
    const page=await browser.newPage({viewport:{width,height:960}});
    page.setDefaultTimeout(6000);
    const errors=[];
    page.on('pageerror',error=>errors.push(error.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    const visit=async url=>assert.equal((await page.goto(origin+'/hero-campaigns'+url)).status(),200);
    const fits=async()=>{
      await page.waitForLoadState('load');
      await page.evaluate(async()=>{
        await document.fonts.ready;
        await Promise.allSettled(document.getAnimations().filter(a=>a.effect.getComputedTiming().endTime<Infinity).map(a=>a.finished));
      });
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),page.url());
    };
    const field=name=>page.locator('[name='+name+']').first();
    const button=name=>page.getByRole('button',{name,exact:true});
    const year=width===1440?'2032':'2033';
    const title='Launch '+year+' '+Date.now();
    await visit('?when=2026-12-06T12:00');
    const image=await page.locator('.hero-preview img').first().getAttribute('src');
    const buffer=await (await page.request.get(origin+image)).body();
    await visit('/new?start='+year+'-12-02');
    await field('name').fill(title);
    await field('heading').fill('Limited winter collection');
    await field('announcement').fill('Last orders for winter');
    await field('cta_label').fill('Shop now');
    await page.getByText('Link a product or collection').click();
    await page.locator('[data-link-handle]').fill('winter');
    await button('Use this destination').click();
    assert.equal(await field('cta_url').inputValue(),'/products/winter');
    await page.locator('[data-link-type]').selectOption('collections');
    await button('Use this destination').click();
    assert.equal(await field('cta_url').inputValue(),'/collections/winter');
    await field('desktop').setInputFiles({name:'winter.webp',mimeType:'image/webp',buffer});
    await field('mobile_focus').selectOption('left');
    await field('alt').fill('Winter selection');
    await field('promotion_end').fill(year+'-12-04');
    for(const name of ['featured','enabled','countdown'])await field(name).check();
    await fits();
    await button('Save campaign locally').click();
    await page.getByText(/Campaign saved locally/).waitFor();
    await visit('/calendar?month='+year+'-12');
    await fits();
    await page.screenshot({path:'/tmp/tlc-month-'+width+'.png',fullPage:true});
    const from=button(title).first();
    const form=page.locator('[data-move-form]');
    await from.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}));
    if(width===1440)await from.dragTo(page.locator('[data-drop-date="'+year+'-12-09"]'));
    else {await from.press('Enter');await field('start').fill(year+'-12-09');}
    assert.equal(await field('start').inputValue(),year+'-12-09');
    await form.locator('[name=confirm]').check();
    await button('Confirm move').click();
    await page.getByText(/Start date updated/).waitFor();
    for(const day of ['09','20']){
      await visit('/rehearsal?when='+year+'-12-'+day+'T12:00');
      await fits();
      if(day==='09'){
        await page.getByText(/2d 12h 0m remaining/).first().waitFor();
        assert.equal(await page.locator('.hero-preview-mobile img').first().getAttribute('data-focus'),'left');
      }
      await button('Stage this version locally').click();
      await page.getByText('Local rehearsal updated.',{exact:false}).waitFor();
      await fits();
    }
    await page.getByRole('button',{name:/Restore previous local Hero/}).click();
    await page.getByText('Staged · '+title,{exact:true}).waitFor();
    assert.equal(await page.locator('[aria-label="Staged field review"] tbody tr').count(),8);
    await fits();
    await page.screenshot({path:'/tmp/tlc-rehearse-'+width+'.png',fullPage:true});
    await visit('/calendar?month='+year+'-12');
    const duplicate=page.locator('form').filter({has:button('Create paused copy')});
    await duplicate.locator('[name=campaign]').selectOption({label:title});
    await button('Create paused copy').click();
    assert.equal(await field('enabled').isChecked(),false);
    assert.equal(await field('promotion_start').inputValue(),(Number(year)+1)+'-12-09');
    if(width===390)assert.equal(await page.locator('.mobile-bottom-nav').evaluate(e=>getComputedStyle(e).position),'fixed');
    assert.deepEqual(errors,[]);
    await page.close();
    console.log('PASS',width,'calendar, move, links, priority, countdown, rehearsal, restore, copy');
  }
} finally {await browser.close();}
