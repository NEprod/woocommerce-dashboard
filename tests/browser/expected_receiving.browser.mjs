// Against expected_receiving_fixture.py only. All writes target disposable local SQLite.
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
    await go('/production/orders/replenishment');
    const name=width===1440?'Delivery example':'Bought part';
    const row=page.locator('tr').filter({hasText:name}).first();
    await row.getByText('Receive delivery').click();
    await page.getByText(/^Receive 20 /).click();
    assert.equal(await field('qty').inputValue(),'20');
    await field('qty').fill('6');
    await field('unassigned').check();
    await fits();
    await click('Review receipt');
    await page.getByText(/Expected incoming 20 → 14/).waitFor();
    await fits();
    await click('Confirm receipt');
    await page.getByText(/outstanding at receipt/).waitFor();
    await fits();
    await go('/production/orders/replenishment');
    assert.match(await row.innerText(),/14 (g|piece)/);
    await row.getByText(name,{exact:true}).click();
    await page.getByText(/^Receive 14 /).waitFor();
    await fits();
    await click('Receive Stock');
    await field('qty').fill('14');
    await field('unassigned').check();
    await click('Review receipt');
    await click('Confirm receipt');
    await field('confirmed').check();
    await fits();
    await click('Link existing receipt');
    await page.waitForURL(/orders\/replenishment/);
    assert.equal(await row.getByText('Receive delivery').count(),0);
    await row.getByText(name,{exact:true}).click();
    await click('Receive Stock');
    await page.getByText('Total on hand').waitFor();
    assert.match(await page.locator('.workshop-facts').first().innerText(),/20 (g|piece)/);
    assert.deepEqual(errors,[]);
    console.log('PASS',width,'planned delivery, partial receipt and existing receipt link');
    await page.close();
  }
} finally {await browser.close();}
