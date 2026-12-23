// Against material_presets_fixture.py only. All writes target disposable local SQLite.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium}=createRequire(import.meta.url)(process.env.TLC_PLAYWRIGHT_MODULE || 'playwright');
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BINARY||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--disable-background-networking']});
const base='http://127.0.0.1:7513';
try {
  for(const width of [1440,390]) {
    const page=await browser.newPage({viewport:{width,height:900},serviceWorkers:'block'});
    const errors=[];
    page.on('pageerror',err=>errors.push(err.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
    const field=name=>page.locator('[name="'+name+'"]').first();
    const fits=async()=>assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),page.url());
    const go=async path=>{assert.equal((await page.goto(base+path)).status(),200);await fits();};
    page.setDefaultTimeout(7000);
    page.on('dialog',async d=>{console.log(d.message());await d.accept();});
    page.on('pageerror',err=>console.log(err.message));
    const click=async text=>page.getByText(text,{exact:true}).first().click();
    const load=go;
    await load('/production/item/new/material');
    assert.ok(await field('profile_type').evaluate(el=>el.required && !el.checkValidity()));
    assert.equal(await field('filament_type').isVisible(),false);
    await field('profile_type').selectOption('filament');
    for(const key of ['filament_type','filament_colour','spool_grams']){
      assert.ok(await field(key).evaluate(el=>!!el.closest('[data-profile]') && el.offsetWidth>0));
    }
    assert.equal(await field('sheet_length').isVisible(),false);
    const brand='Example '+width;
    for(const [key,value] of Object.entries({profile_brand:brand,profile_range:'PETG Basic',
      profile_hex:'000000',profile_aliases:'000001',filament_type:'PETG',profile_nozzle:'240',
      profile_bed:'80',pack_qty:'1000',pack_price:'20',filament_colour:'Black',code:'TEST-'+width})){
      await field(key).fill(value);
    }
    assert.equal(await field('name').inputValue(),'PETG Basic - Black');
    await click('Save material');
    await page.waitForURL(/item\/\d+$/);
    const original=page.url(), id=original.split('/').pop();
    await click('Save as preset');
    assert.equal(await field('profile_nozzle').inputValue(),'240');
    assert.equal(await field('name').inputValue(),brand+' PETG Basic');
    await fits();
    await click('Save preset');
    await page.waitForURL(/library\/presets$/);
    await fits();
    await click('Add material');
    await page.locator('[data-preset-choice]').selectOption({label:brand+' PETG Basic · g'});
    await page.locator('[data-fill-preset]:enabled').press('Enter');
    await page.locator('[data-preset-feedback]').getByText(/Preset applied/).waitFor();
    assert.equal(await field('profile_nozzle').inputValue(),'240');
    assert.equal(await field('pack_price').inputValue(),'20');
    for(const key of ['code','profile_hex','profile_aliases','filament_colour','name'])assert.equal(await field(key).inputValue(),'');
    await field('filament_colour').fill('Red');
    assert.equal(await field('name').inputValue(),'PETG Basic - Red');
    await field('name').fill('Custom');
    await field('filament_colour').fill('Bright red');
    assert.equal(await field('name').inputValue(),'Custom');
    await field('profile_bed').fill('77');
    const popup=page.context().waitForEvent('page');
    await click('Save current settings as preset');
    const extra=await popup;
    await extra.waitForLoadState('load');
    assert.equal(await extra.locator('[name=profile_bed]').inputValue(),'77');
    assert.equal(await extra.locator('[name=filament_colour]').count(),0);
    await extra.locator('[name=name]').fill('Other '+width);
    await extra.getByText('Save preset',{exact:true}).click();
    await extra.waitForURL(/library\/presets$/);
    await extra.close();
    await click('Refresh presets');
    await page.getByText(/Presets refreshed/).waitFor();
    assert.equal(await page.locator('[data-preset-choice] option').filter({hasText:'Other '+width}).count(),1);
    assert.equal(await field('name').inputValue(),'Custom');
    await fits();
    await page.goto(original);
    await click('Duplicate for another colour');
    assert.equal(await field('profile_brand').inputValue(),brand);
    for(const key of ['code','profile_hex','profile_aliases','filament_colour','name'])assert.equal(await field(key).inputValue(),'');
    await field('filament_colour').fill('Blue');
    await field('profile_hex').fill('0000FF');
    await page.waitForLoadState('load');
    assert.equal(await field('name').inputValue(),'PETG Basic - Blue');
    assert.deepEqual(await page.locator('form[data-inventory-item-form] :invalid').evaluateAll(els=>els.map(e=>e.name)),[]);
    await click('Save material');
    await page.waitForURL(/item\/\d+$/);
    assert.notEqual(page.url(),original);
    await load('/production/library/presets');
    const card=()=>page.locator('section.workshop-panel').filter({hasText:brand+' PETG Basic'});
    await card().getByText('Edit preset').click();
    await field('profile_nozzle').fill('245');
    await click('Save preset');
    await card().getByText('Review material updates').click();
    await page.locator('[name=material][value="'+id+'"]').check();
    await click('Compare settings');
    await page.getByText('245',{exact:true}).waitFor();
    await fits();
    await click('Apply reviewed changes');
    await page.waitForURL(/library\/presets$/);
    await page.goto(original+'/edit');
    assert.equal(await field('profile_nozzle').inputValue(),'245');
    await load('/production/item/new/manufactured');
    await field('method').selectOption('3D Printing');
    await field('sliced').fill(width+'.gcode.3mf');
    // An obsolete browser preference must not override the current match.
    await page.evaluate(({brand,width})=>{
      const option=[...document.querySelectorAll('[name=material_id] option')].find(o=>o.text.includes('Similar colour'));
      const key=JSON.stringify(['tlc-filament',brand,brand+' PETG Basic','#000001']);
      localStorage.setItem(key,JSON.stringify({id:option.value,name:option.text}));
    },{brand,width});
    await click('Read sliced 3MF');
    await page.getByText(/alternative HEX · Brand matched/).waitFor();
    await fits();
    await click('Apply plate to this run');
    await page.locator('[data-production-dialog]').waitFor({state:'hidden'});
    assert.equal(await field('material_id').inputValue(),id);
    assert.equal(await field('material_qty').inputValue(),'20');
    await fits();
    await load('/production/library/presets/new');
    await field('type').selectOption('wood');
    await click('Continue');
    for(const [key,value] of Object.entries({name:'Poplar '+width,profile_species:'Poplar',
      profile_board:'Plywood',sheet_length:'600',sheet_width:'400',sheet_thickness:'3'}))await field(key).fill(value);
    await fits();
    await click('Save preset');
    await click('Add material');
    await page.locator('[data-preset-choice]').selectOption({label:'Poplar '+width+' · sheet'});
    await page.locator('[data-fill-preset]').click();
    assert.equal(await field('unit').inputValue(),'sheet');
    assert.equal(await field('sheet_thickness').inputValue(),'3');
    assert.ok(await field('profile_species').isVisible());
    assert.ok(!await field('profile_aliases').isVisible());
    await fits();
    assert.deepEqual(errors,[]);
    console.log('PASS',width,'saved preset, autofill, naming, duplicate, bulk review, 3MF brand and alias, stale preference, wood');
    await page.close();
  }
} finally {await browser.close();}
