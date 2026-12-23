// Against production_bom_fixture.py only. All writes target disposable local SQLite.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium}=createRequire(import.meta.url)(process.env.TLC_PLAYWRIGHT_MODULE || 'playwright');
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BINARY||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--disable-background-networking']});
const base='http://127.0.0.1:7513';
try {
  for(const width of [1440,390]) {
    const page=await browser.newPage({viewport:{width,height:900},serviceWorkers:'block'});
    const errors=[];
    page.setDefaultTimeout(7500);
    page.on('pageerror',err=>errors.push(err.message));
    await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
    const field=name=>page.locator('[name="'+name+'"]').first();
    const fits=async()=>assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),page.url());
    const go=async path=>{assert.equal((await page.goto(base+path)).status(),200);await fits();};
    await go('/production/library/settings');
    await field('label').fill('Example '+width);
    await page.getByText('Save choice',{exact:true}).click();
    await page.getByText('Example '+width,{exact:true}).first().waitFor();
    await go('/production/item/new/material');
    await field('profile_type').selectOption('filament');
    assert.ok(await field('profile_diameter').isVisible());
    assert.ok(!await field('profile_board').isVisible());
    assert.equal(await page.locator('#library-brand option[value="Example '+width+'"]').count(),1);
    await field('profile_brand').fill('Example '+width);
    await field('profile_hex').fill('0033cc');
    await field('filament_type').fill('PLA');
    await field('filament_colour').fill('Blue');
    await field('name').fill('PLA blue '+width);
    await field('code').fill('BLUE-'+width);
    await fits();
    await page.getByText('Save material',{exact:true}).click();
    await page.getByText('#0033CC',{exact:true}).first().waitFor();
    await fits();
    await page.getByRole('link',{name:'Price history & machine trials'}).click();
    await page.getByText('Record 3D Printing trial',{exact:true}).press('Enter');
    await field('machine').selectOption({index:1});
    for(const [key,value] of Object.entries({preset:'Test profile '+width,bed:'55',nozzle:'210',nozzle_size:'0.4',speed:'90',layer:'0.2'}))await field(key).fill(value);
    await field('outcome').selectOption('retest');
    await fits();
    await page.getByRole('button',{name:'Record trial'}).click();
    await page.getByRole('heading',{name:'Test profile '+width}).waitFor();
    await page.locator('article').getByText('Needs retest',{exact:true}).waitFor();
    await fits();
    await go('/production/library?hex=0033cc&brand=Example+'+width);
    await page.getByRole('link',{name:'PLA blue '+width,exact:true}).waitFor();
    await go('/production/item/new/material');
    await field('profile_type').selectOption('wood');
    assert.equal(await field('unit').inputValue(),'sheet');
    assert.ok(await field('sheet_width').isVisible());
    assert.ok(!await field('filament_type').isVisible());
    for(const [key,value] of Object.entries({name:'Poplar '+width,code:'BOARD-'+width,profile_species:'Poplar',sheet_length:'600',sheet_width:'400',sheet_thickness:'3'}))await field(key).fill(value);
    await fits();
    await page.getByText('Save material',{exact:true}).click();
    await page.getByText('600 × 400 × 3 mm',{exact:true}).first().waitFor();
    await go('/production/item/new/purchased');
    assert.ok(await field('profile_type').evaluate(el=>el.required && !el.checkValidity()));
    assert.ok(!await field('specification').isVisible());
    const purchased={
      switch:'brand part rating switch_type colour', magnet:'shape grade diameter width length depth',
      fastener:'thread diameter length finish', electronic:'brand part rating',
      fitting:'part diameter size finish', packaging:'size colour weight part_material',
      printed:'part size colour hex finish part_material', cut:'part width length depth finish colour part_material',
      assembly:'brand part', other_part:'brand part size', adhesive:'brand adhesive_type container_size'
    };
    for(const [code,keys] of Object.entries(purchased)){
      await field('profile_type').selectOption(code);
      assert.equal(await field('category').isVisible(),code==='other_part');
      assert.equal(await field('specification').isVisible(),code==='other_part');
      const enabled=await page.locator('[data-for-types] input:enabled').evaluateAll(inputs=>inputs.map(i=>i.name.slice(8)));
      assert.deepEqual(enabled.sort(),keys.split(' ').sort());
      const details=page.locator('[data-part-colour]');
      assert.equal(await details.isVisible(),keys.includes('colour'));
      if(keys.includes('colour') && !await details.evaluate(d=>d.open))await details.locator('summary').press('Enter');
      assert.equal(await page.locator('[data-swatch]').isVisible(),code==='printed');
      assert.equal(await page.locator('[data-for-types]:visible').count(),enabled.length);
      await fits();
    }
    for(const [key,value] of Object.entries({name:'Glue '+width,code:'GLUE-'+width,
        profile_adhesive_type:'Flexible',profile_container_size:'15 ml'}))await field(key).fill(value);
    await field('unit').selectOption('ml');
    const attach=async()=>{
      await page.getByText(/Certificate attachments/).click();
      for(const slot of [1,2])await field('certificate_'+slot).setInputFiles({
        name:'example-'+slot+'.pdf',mimeType:'application/pdf',buffer:Buffer.from('%PDF-1.4\n%fixture\n%%EOF')
      });
      await fits();
    };
    await attach();
    await page.getByText('Save purchased component',{exact:true}).click();
    await page.waitForURL(/item\/\d+$/);
    await go(new URL(page.url()).pathname+'/edit');
    assert.equal(await field('profile_type').inputValue(),'adhesive');
    assert.equal(await field('profile_container_size').inputValue(),'15 ml');
    assert.ok(!await field('profile_hex').isVisible());
    assert.equal(await page.getByText(/Download example-/).count(),2);
    await fits();
    await go('/production/library/presets/new?type=filament');
    await field('name').fill('Attachments '+width);
    await field('profile_brand').fill('Example');
    await attach();
    await page.getByText('Save preset',{exact:true}).click();
    await page.waitForURL(/library\/presets$/);
    await page.locator('section.workshop-panel').filter({hasText:'Attachments '+width}).getByText('Edit preset',{exact:true}).click();
    await page.getByText('Download example-2.pdf').waitFor();
    await fits();
    await go('/production/item/new/manufactured');
    await field('name').fill('Unsaved component');
    await page.locator('[data-library-picker] summary').click();
    const popup=page.waitForEvent('popup');
    await page.getByRole('link',{name:'Add material in new tab'}).click();
    const extra=await popup;
    await extra.locator('[name=profile_type]').selectOption('other');
    await extra.locator('[name=name]').fill('Inline item '+width);
    await extra.locator('[name=code]').fill('INLINE-'+width);
    await extra.getByText('Save material',{exact:true}).click();
    await extra.waitForURL(/item\/\d+$/);
    await extra.close();
    await page.locator('[data-lookup-workshop]').fill('INLINE-'+width);
    await page.getByText('Find stock',{exact:true}).click();
    await page.locator('[data-lookup-choices] button').click();
    assert.equal(await field('name').inputValue(),'Unsaved component');
    assert.equal(await field('material_id').inputValue(),'');
    assert.equal(await field('material_id').locator('option').filter({hasText:'Inline item'}).count()>=1,true);
    await fits();
    await go('/production/bom');
    await page.locator('[data-library-picker] summary').click();
    await page.locator('[data-lookup-workshop]').fill('INLINE-'+width);
    await page.getByText('Find stock',{exact:true}).click();
    await page.locator('[data-lookup-choices] button').click();
    await fits();
    assert.deepEqual(errors,[]);
    console.log('PASS',width,'brand, filament, trial, colour search, wood, component, overflow');
    await page.close();
  }
} finally {await browser.close();}
