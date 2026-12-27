// Run with hero_preview_fixture.py only.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)(process.env.TLC_PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({executablePath:process.env.CHROME_BINARY || chromium.executablePath()});
const root = 'http://127.0.0.1:7550/hero-campaigns';
try {
  for (const width of [1440,390]) {
    const page = await browser.newPage({viewport:{width,height:960}});
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route('**/*', route => route.request().url().startsWith('http://127.0.0.1:7550/') ? route.continue() : route.abort());
    const fits = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'overflow '+width);
    await page.goto(root+'/shopify-preview');
    for (const action of ['check','send','enable','pause','restore']) {
      const button = page.locator('button[name=action][value='+action+']');
      const box = button.locator('xpath=ancestor::form').locator('[name=confirm]');
      if (await box.count()) await box.check();
      await button.focus();
      await Promise.all([page.waitForNavigation(),button.press('Enter')]);
      assert.equal(await page.locator('.alert-danger').count(),0);
      await fits();
    }
    await page.goto(root+'/new?start=2027-06-10');
    await page.fill('[name=name]','Early launch '+width);
    await page.fill('[name=heading]','Early launch');
    await page.fill('[name=start_time]','09:15');
    await page.fill('[name=stop_time]','11:45');
    await page.uncheck('[name=enabled]');
    await fits();
    await page.click('button[name=local_only]');
    await page.getByRole('row').filter({hasText:'Early launch '+width}).getByRole('link').click();
    assert.equal(await page.inputValue('[name=start_time]'),'09:15');
    assert.equal(await page.inputValue('[name=stop_time]'),'11:45');
    assert.deepEqual(errors,[]);
    console.log('Preview controls and promotion times passed',width);
    await page.close();
  }
} finally { await browser.close(); }
