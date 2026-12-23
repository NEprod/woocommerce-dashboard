// Isolated catalogue_bom_fixture.py only.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium}=createRequire(import.meta.url)(process.env.TLC_PLAYWRIGHT_MODULE || 'playwright');
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BINARY||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--disable-background-networking']});
const base='http://127.0.0.1:7516';
try {
  for(const width of [1440,390]){
    const page=await browser.newPage({viewport:{width,height:900},serviceWorkers:'block'});
    await page.route('**/*',r=>new URL(r.request().url()).origin===base?r.continue():r.abort());
    page.setDefaultTimeout(8000);
    const seed=await (await page.request.get(base+'/fixture')).json();
    const pid=width===1440?seed.pid:seed.mobile_pid;
    await page.goto(base+'/edit_products/'+pid+'/edit/override');
    const area=page.locator('[data-attachments]');
    const files=['Cut.lbrn','Engrave.lbrn2','Artwork.ai','Layout.psd','Large.psb'];
    for(const file of files){
      await area.getByText('Attach production file').click();
      await page.locator('[data-production-dialog]').getByText(file,{exact:true}).click();
    }
    const saved=page.waitForResponse(r=>r.url().includes('/save')&&r.request().method()==='POST');
    await page.locator('[data-save-metadata]').first().click();
    assert.equal((await saved).status(),200);
    await page.reload();
    for(const file of files)await area.getByText(file).waitFor();
    assert.equal(await area.getByText('Read project details').count(),4);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    await area.getByText('Read project details').first().click();
    await page.getByText('Could not read the LightBurn project.').waitFor();
    await page.keyboard.press('Escape');
    await area.getByText('Cut.lbrn').waitFor();
    console.log('PASS',width,'link five formats, save, reopen and keep unreadable artwork');
    await page.close();
  }
} finally {await browser.close();}
