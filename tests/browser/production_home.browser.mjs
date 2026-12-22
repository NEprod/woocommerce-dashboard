// Presentation-only acceptance against the disposable stock-card fixture.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT_MODULE || '/Users/dalethomas/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_BINARY || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
const origin='http://127.0.0.1:7514';
try {
  for(const width of [1440,390]) {
    const page=await browser.newPage({viewport:{width,height:1000},reducedMotion:'reduce'});
    await page.route('**/*',r=>new URL(r.request().url()).origin===origin && ['GET','HEAD'].includes(r.request().method()) ? r.continue() : r.abort());
    assert.equal((await page.goto(origin+'/production/',{waitUntil:'networkidle'})).status(),200);
    const home=page.locator('.workshop-home');
    assert.equal(await home.locator(':scope > section[aria-labelledby]').count(),3);
    assert.equal(await home.locator('a').count(),16);
    assert.equal(await home.locator('.workshop-tile').count(),14);
    assert.equal(await home.getByRole('link',{name:/Adaptive Stock/}).count(),1);
    assert.equal(await home.locator('form,button').count(),0);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    const cards=await home.locator('.workshop-tile').evaluateAll(els=>els.map(el=>{
      const s=getComputedStyle(el),r=el.getBoundingClientRect();
      return {background:s.backgroundColor,prominent:el.classList.contains('is-primary-action'),title:el.querySelector('strong').textContent.trim(),
        description:el.querySelector('.workshop-tile-description').textContent.trim(),
        icons:[...el.querySelectorAll('svg')].every(svg=>svg.getAttribute('aria-hidden')==='true'),height:r.height};
    }));
    assert.equal(cards.filter(c=>c.prominent).length,3);
    for(const card of cards){assert.equal(card.background,card.prominent?'rgb(31, 61, 46)':'rgb(255, 255, 255)');assert.ok(card.title && card.description && card.icons);assert.ok(card.height>=44);}
    const sprites=await page.locator('.workshop-tile-icon use').evaluateAll(els=>els.map(e=>e.getAttribute('href')));
    assert.ok(new Set(sprites).size>=10,'Distinct task icons');
    const response=await page.request.get(origin+'/static/assets/img/icons/app-icons.svg');
    const sprite=await response.text();
    for(const href of sprites)assert.ok(sprite.includes('id="'+href.split('#')[1]+'"'));
    await page.keyboard.press('Tab');
    const first=home.locator('.workshop-tile').first();
    await first.focus();
    await page.waitForFunction(()=>document.activeElement?.matches('.workshop-tile:focus-visible'));
    assert.notEqual(await first.evaluate(e=>getComputedStyle(e).outlineStyle),'none');
    await page.waitForFunction(()=>getComputedStyle(document.querySelector('.workshop-tile:focus-visible .workshop-tile-arrow')).color==='rgb(212, 181, 116)');
    // Remove focus for the overview capture without triggering navigation.
    await first.evaluate(e=>e.blur());
    await page.screenshot({path:`${process.env.TLC_BROWSER_OUTPUT || '/tmp'}/tlc-production-home-${width}.png`,fullPage:true});
    console.log(`PASS ${width}px: 3 labelled groups, 16 destinations, 14 cards (3 forest highlights), task-specific SVGs, descriptions, keyboard focus and no overflow`);
    await page.close();
  }
} finally {await browser.close();}
