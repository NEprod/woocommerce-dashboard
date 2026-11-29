// Run organisation_fixture.py on 7503. Writes are to its disposable registry only.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || '/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const origin='http://127.0.0.1:7503';
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BINARY || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try {
  for(const width of [1440,390]) {
    const page=await browser.newPage({viewport:{width,height:1000}});
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin ? r.continue() : r.abort());
    const key=`tag-browser-confirm-${width}`;
    await page.goto(`${origin}/taxonomy/edit/tags`);
    await page.locator('[name=key]').fill(key);
    await page.locator('[name=name]').fill(`Browser confirmation ${width}`);
    await page.locator('[name=slug]').fill(`browser-confirm-${width}`);
    await page.getByRole('button',{name:'Review changes',exact:true}).click();
    await page.locator('[name=acknowledge]').check();
    // Native navigation/form encoding, not a fabricated API confirmation.
    await page.getByRole('button',{name:'Confirm registry save',exact:true}).click();
    assert.ok((await page.locator('body').innerText()).includes('saved and verified'));
    await page.goto(`${origin}/taxonomy/edit/tags?key=${key}`);
    assert.equal(await page.locator('[name=key]').inputValue(),key);
    await page.getByRole('button',{name:'Review removal',exact:true}).click();
    await page.locator('[name=acknowledge]').check();
    await page.getByRole('button',{name:'Confirm registry save',exact:true}).click();
    assert.ok((await page.locator('body').innerText()).includes('saved and verified'));
    assert.equal((await page.goto(`${origin}/taxonomy/edit/tags?key=${key}`)).status(),404);
    console.log(`PASS ${width}px: native add and removal confirmations persist without copying JSON`);
    await page.close();
  }
} finally {await browser.close();}
