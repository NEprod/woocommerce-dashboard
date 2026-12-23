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
    await go('/production/costing/settings');
    await click('Add Equipment');
    const modal=page.locator('#equipment-modal');
    const code='T-'+width;
    for(const [name,value] of Object.entries({name:'Printer '+width,category:'3D Printing',asset_code:code,
      make_model:'Example '+width,nozzle_mm:'0.4',watts:'200',hourly_rate:'1.2',profile:'Normal'}))
      await modal.locator('[name="'+name+'"]').fill(value);
    await fits();
    await click('Save Equipment');
    await page.getByText('Saved successfully.').waitFor();
    const row=page.locator('tr').filter({hasText:code}).first();
    await row.getByText('Add profile').click();
    assert.equal(await modal.locator('[name=asset_code]').inputValue(),code);
    await modal.locator('[name=nozzle_mm]').fill('0.6');
    await modal.locator('[name=profile]').fill('Fast');
    await Promise.all([page.waitForNavigation(),click('Save Equipment')]);
    await page.locator('select[name=asset_code]').selectOption(code);
    await field('hours').fill('42');
    await field('note').fill('Cleaned '+width);
    await click('Add history entry');
    await page.getByText(/View history/).click();
    await page.getByText('Cleaned '+width).waitFor();
    await fits();
    await go('/production/item/new/manufactured');
    await field('name').fill('Example run '+width);
    await field('sliced').fill('run-'+width+'.3mf');
    await click('Read sliced 3MF');
    const dialog=page.locator('[data-production-dialog]');
    await dialog.getByText(/Model and nozzle match/).waitFor();
    await dialog.getByText('Use object count for finished pieces').press('Enter');
    await dialog.getByText(/Estimated £0.45 per run · £0.23 per piece/).waitFor();
    await dialog.getByText(/£0.83 per piece/).waitFor();
    await fits();
    assert.ok(await dialog.evaluate(d=>d.scrollWidth<=d.clientWidth+1));
    await click('Apply plate to this run');
    await dialog.waitFor({state:'hidden'});
    assert.equal(await field('method').inputValue(),'3D Printing');
    assert.equal(await field('yield_qty').inputValue(),'2');
    assert.match(await field('machine').locator('option:checked').innerText(),/0.4 mm/);
    assert.equal(await field('material_qty').inputValue(),'20');
    await click('Save manufactured component');
    await page.waitForURL(/item\/\d+$/);
    await page.goto(page.url()+'/edit');
    assert.equal(await field('yield_qty').inputValue(),'2');
    assert.equal((await field('slice_revision').inputValue()).length,64);
    await click('Add production configuration');
    const run=page.locator('.alternative-run').first();

    await run.getByLabel('Sliced file path (optional)').fill('run-'+width+'.3mf');
    await run.getByText('Read sliced 3MF').click();
    await dialog.getByText(/Model and nozzle match/).waitFor();
    await click('Apply plate to this run');
    await dialog.waitFor({state:'hidden'});
    assert.equal(JSON.parse(await field('alternatives').inputValue())[0].duration,'60.000000');
    await fits();
    await go('/production/costing/settings');
    await click('Add Equipment');
    for(const [name,value] of Object.entries({name:'Another printer',category:'3D Printing',
      make_model:'Example '+width,nozzle_mm:'0.4'}))
      await modal.locator('[name="'+name+'"]').fill(value);
    await Promise.all([page.waitForNavigation(),click('Save Equipment')]);
    await go('/production/item/new/manufactured');
    await field('sliced').fill('run-'+width+'.3mf');
    await click('Read sliced 3MF');
    await dialog.getByText(/Several profiles match/).waitFor();
    assert.equal(await dialog.getByLabel('Printer profile').inputValue(),'');
    await dialog.getByLabel('Finished pieces per run').fill('');
    await page.keyboard.press('Escape');
    await dialog.waitFor({state:'hidden'});
    assert.equal(await field('machine').inputValue(),'');
    assert.equal(await field('material_id').inputValue(),'');
    await click('Read sliced 3MF');
    await dialog.getByText(/Several profiles match/).waitFor();
    await page.route('**/production/files?file=*&verify=*',route=>route.fulfill({json:{unchanged:false}}));
    await click('Apply plate to this run');
    await dialog.getByText(/file changed/).waitFor();
    assert.equal(await field('material_id').inputValue(),'');
    await click('Refresh matches');
    await dialog.getByText(/Several profiles match/).waitFor();
    await fits();
    assert.deepEqual(errors,[]);
    console.log('PASS',width,'profiles, meter, matching, preview, apply, save and alternative');
    await page.close();
  }
} finally {await browser.close();}
