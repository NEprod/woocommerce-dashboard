// Only the disposable hero_campaigns_fixture.py instance may be changed.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require('/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const origin='http://127.0.0.1:7550';
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try {
  for (const width of [1440,390]) {
    const campaignName=`Easter date review ${width} ${Date.now()}`;
    const page=await browser.newPage({viewport:{width,height:1100}});
    const errors=[]; page.on('pageerror',e=>errors.push(e.message));
    page.on('dialog',dialog=>dialog.accept());
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin?r.continue():r.abort());
    const noOverflow=async()=>assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'No page overflow');
    const checkControls=async()=>{
      for(const input of await page.locator('input:not([type=hidden]):not([type=checkbox]), select').all()) {
        if(await input.isVisible()) assert.ok(Math.abs((await input.boundingBox()).height-44)<2,'44px controls');
      }
    };
    await page.goto(origin+'/hero-campaigns?when=2026-12-06T12:00');
    const imageURL=await page.locator('.hero-preview > img').first().getAttribute('src');
    const artwork=await(await page.request.get(origin+imageURL)).body();
    await page.goto(origin+'/hero-campaigns/settings?year=2027');
    assert.equal(await page.locator('details.ui-guidance').count(),33);
    const settings=page.locator('form').filter({has:page.locator('[name=action][value=timers]')});
    await settings.locator('[name=school_name]').fill('Fictional North East school');
    await settings.locator('[name=school_source]').fill('https://example.org/school-calendar');
    await settings.getByRole('button',{name:'Save calendar settings',exact:true}).click();
    const school=page.locator('form').filter({has:page.locator('[name=occasion_id][value=teacher-summer]')});
    if(!await school.locator('[name=event_date]').isVisible()) await school.locator('..').locator('summary').click();
    await school.locator('[name=event_date]').fill('2027-07-23');
    await school.getByRole('button').click();
    const rec=await(await page.request.get(origin+'/hero-campaigns/occasion-recommendation?occasion=leavers&year=2027')).json();
    assert.equal(rec.anchor,'2027-07-23');
    await checkControls(); await noOverflow();
    await page.screenshot({path:`/tmp/tlc-occasions-${width}-settings.png`,fullPage:true});
    await page.getByRole('button',{name:'Check dates now · reads official sources',exact:true}).click();
    assert.ok((await page.locator('body').innerText()).includes('source unavailable / needs manual verification'));
    await page.getByRole('link',{name:'Create campaign',exact:true}).click();
    await page.locator('[name=name]').fill(campaignName);
    await page.locator('[name=heading]').fill('A little Easter magic');
    await page.locator('[name=alt]').fill('Fictional Easter preview');
    await page.locator('[name=desktop]').setInputFiles({name:'preview.webp',mimeType:'image/webp',buffer:artwork});
    await page.locator('[name=occasion_id]').selectOption('easter');
    await page.waitForFunction(()=>document.querySelector('[name=recommendation_digest]').value.length===64);
    assert.equal(await page.locator('[name=occasion_start]').inputValue(),'2027-02-14');
    await page.locator('[name=occasion_start]').fill('2027-02-01');
    await page.locator('[name=date_review]').check();
    await page.locator('[name=enabled]').check();
    await checkControls(); await noOverflow();
    await page.screenshot({path:`/tmp/tlc-occasions-${width}-editor.png`,fullPage:true});
    await page.getByRole('button',{name:'Save campaign locally',exact:true}).click();
    const row=page.locator('tbody tr').filter({hasText:campaignName,has:page.getByText('Edit & preview',{exact:true})});
    await row.getByRole('link',{name:'Edit & preview',exact:true}).click();
    assert.equal(await page.locator('[name=occasion_start]').inputValue(),'2027-02-01');
    await page.getByRole('button',{name:'Load latest recommendation',exact:true}).click();
    await page.waitForFunction(()=>document.querySelector('[name=recommendation_digest]').value.length===64);
    assert.equal(await page.locator('[name=occasion_start]').inputValue(),'2027-02-01','Loading cannot overwrite saved dates');
    await page.locator('[name=occasion_year]').fill('2028');
    await page.locator('[name=occasion_year]').blur();
    await page.waitForFunction(()=>document.querySelector('[data-recommendation-text]').textContent.includes('2028-04-16'));
    assert.equal(await page.locator('[name=occasion_start]').inputValue(),'2027-02-01');
    await page.getByRole('button',{name:'Use recommended dates',exact:true}).click();
    assert.equal(await page.locator('[name=occasion_start]').inputValue(),'2028-03-05');
    assert.equal(await page.locator('[name=date_review]').isChecked(),false);
    await page.locator('[name=date_review]').check();
    await page.getByRole('button',{name:'Save campaign locally',exact:true}).click();
    const saved=page.locator('tbody tr').filter({hasText:campaignName,has:page.getByText('Edit & preview',{exact:true})});
    assert.ok((await saved.innerText()).includes('2027-02-01'));
    assert.ok((await saved.innerText()).includes('2028-03-05'));
    await noOverflow();
    if(width===390) assert.equal(await page.locator('.mobile-bottom-nav').evaluate(e=>getComputedStyle(e).position),'fixed');
    if(width===390) {
      await page.goto(origin+'/hero-campaigns/settings?year=2027');
      const easter=page.locator('form').filter({has:page.locator('[name=occasion_id][value=easter]')});
      if(!await easter.locator('[name=lead]').isVisible()) await easter.locator('..').locator('summary').click();
      await easter.locator('[name=lead]').fill('35');
      await easter.getByRole('button').click();
      await page.goto(origin+'/hero-campaigns');
      const notices=page.getByRole('region',{name:'Occasion date reviews'});
      assert.ok((await notices.innerText()).includes('Recommendation changed — saved dates unchanged'));
      assert.ok((await page.locator('tbody tr').filter({hasText:campaignName,has:page.getByText('Edit & preview',{exact:true})}).innerText()).includes('2027-02-01'));
      await page.screenshot({path:'/tmp/tlc-occasions-390-reviews.png',fullPage:true});
    }
    assert.deepEqual(errors,[]);
    console.log(`PASS ${width}px: settings, school anchor, source failure, recommendations, custom dates retained, additive year approval, 44px controls, fixed nav and overflow`);
    await page.close();
  }
} finally {await browser.close();}
