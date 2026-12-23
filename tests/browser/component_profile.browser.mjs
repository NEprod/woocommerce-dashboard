// Against component_profile_fixture.py only. All writes target disposable local SQLite.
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
    page.setDefaultTimeout(6000);
    await go('/production/item/new/manufactured');
    const type=field('profile_type'),method=field('method');
    const specs=page.locator('[data-part-specs]');
    const notes=page.locator('[data-material-description]');
    for(const code of ['printed','cut','assembly']){
      await type.selectOption(code);
      assert.equal(await method.inputValue(),({printed:'3D Printing',cut:'Laser Cutting'})[code]||'');
      assert.equal(await page.locator('[data-pick-colour],[name=profile_brand],[name=profile_hex],[name=profile_colour],[name=profile_range],[name=profile_finish]').count(),0);
      assert.ok(!await field('profile_weight').isVisible());
      await fits();
    }
    await type.selectOption('cut');
    await specs.locator('summary').press('Enter');
    await field('profile_width').fill('25');
    await fits();
    await field('material_id').selectOption({label:'Laser panel (sheet)'});
    assert.match(await notes.innerText(),/Birch · Plywood/);
    await method.selectOption('Laser Engraving');
    await type.selectOption('printed');
    assert.equal(await method.inputValue(),'Laser Engraving');
    assert.ok(await page.locator('[data-method-note].alert-warning').isVisible());
    await method.selectOption('3D Printing');
    await field('material_id').selectOption({label:'Uncoloured (g)'});
    assert.equal(await notes.innerText(),'PLA');
    await field('name').fill('Pair '+width);
    await field('sliced').fill('pair.3mf');
    await page.getByText('Read sliced 3MF',{exact:true}).click();
    const dialog=page.locator('[data-production-dialog]');
    await dialog.getByLabel('Printer profile').selectOption({index:1});
    await dialog.getByText('Apply plate to this run').click();
    await dialog.waitFor({state:'hidden'});
    const check=async()=>{
      assert.deepEqual(await notes.allTextContents(),['Fictional · PLA · #112233','Fictional · PLA · #445566']);
      assert.deepEqual(await page.locator('[name=material_qty]').evaluateAll(inputs=>inputs.map(i=>Number(i.value))),[20,5]);
      await fits();
    };
    await check();
    await page.getByText('Save manufactured component',{exact:true}).click();
    await page.waitForURL(/item\/\d+$/);
    await go(new URL(page.url()).pathname+'/edit');
    await check();
    assert.equal(await type.inputValue(),'printed');
    assert.equal(await field('profile_width').inputValue(),'25');
    assert.deepEqual(errors,[]);
    await page.close();
    console.log('PASS',width,'optional details, laser, manual override, plain stock, two-colour 3MF, save and reopen');
  }
} finally {await browser.close();}
