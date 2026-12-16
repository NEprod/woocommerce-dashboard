// Run with organisation_fixture.py and production_section_fixture.py on loopback.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const {chromium} = createRequire(import.meta.url)(process.env.PLAYWRIGHT_MODULE || 'playwright');
const browser = await chromium.launch({executablePath: process.env.CHROME_BINARY});
const production = 'http://127.0.0.1:7514/production/';
const dashboard = 'http://127.0.0.1:7503/';
const heading = element => {
  const style = getComputedStyle(element);
  return [style.fontSize, style.fontWeight, style.color, style.borderLeftWidth, style.paddingLeft];
};
const corners = element => getComputedStyle(element).borderRadius;
try {
  for (const width of [320, 390, 560, 768, 1024, 1280, 1680]) {
    const page = await browser.newPage({viewport: {width, height: 900}, reducedMotion: 'reduce'});
    await page.route('**/*', route => {
      const request = route.request();
      return request.method() === 'GET' && [dashboard, production].some(base =>
        new URL(request.url()).origin === new URL(base).origin) ? route.continue() : route.abort();
    });
    page.setDefaultTimeout(5000);
    await page.goto(production);
    if (width >= 768 && width < 1200) {
      const active = page.locator('.app-sidebar .sidebar-child.is-active');
      assert.ok(!await active.isVisible());
      await page.locator('.app-sidebar .sidebar-group.is-active summary').focus();
      await page.keyboard.press('Tab');
      assert.ok(await active.evaluate(link => document.activeElement === link &&
        link.querySelector('.sidebar-label').offsetWidth > 1));
    }
    const reference = await page.locator('#workshop-stock-title').evaluate(heading);
    const radius = await page.locator('.workshop-nav a').first().evaluate(corners);
    for (const path of ['item/new/manufactured', 'item/2/edit', 'item/new/material', 'item/new/purchased', 'components/new-group']) {
      await page.goto(production + path);
      if (await page.locator('#manufacturing').count()) {
        await page.getByRole('button', {name: 'Browse sliced files'}).first().waitFor();
      }
      const context = width + 'px ' + path;
      assert.deepEqual(await page.locator('.workshop-panel > legend').first().evaluate(heading), reference, context);
      assert.equal(await page.locator('.workshop-nav a').first().evaluate(corners), radius, context);
      const errors = await page.locator('.workshop-fields').evaluateAll(grids => {
        const problems = [];
        for (const grid of grids) {
          const rows = new Map();
          for (const child of grid.children) {
            const controls = child.querySelectorAll('.form-control, .form-select, [data-scan-open], .workshop-actions > button:first-child');
            for (const control of controls) {
              if (!control.offsetWidth) continue;
              const row = child.getBoundingClientRect().top;
              const {top, height} = control.getBoundingClientRect();
              if (!rows.has(row)) rows.set(row, top);
              if (Math.abs(rows.get(row) - top) > 1 || height !== 44)
                problems.push([control.name || control.textContent, top, rows.get(row), height]);
            }
          }
        }
        return problems;
      });
      assert.deepEqual(errors, [], context);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), context);
    }
    // Exercise a populated configuration, including long wrapping labels. Use
    // local DOM-only recipe options so the test never saves a component.
    await page.goto(production + 'item/2/edit');
    await page.evaluate(() => {
      const method = document.querySelector('#manufacturing select[name=method]');
      if (!method.value) {
        method.add(new Option('Fixture method', 'fixture', true, true));
        method.dispatchEvent(new Event('change'));
      }
      const first = document.querySelector('[data-recipe-line]');
      const names = ['PLA Matte Caramel', 'PLA Basic Sunflower Yellow with an extra long name', 'PLA Basic Black'];
      names.forEach((name, index) => {
        const line = index ? first.cloneNode(true) : first;
        if (index) first.parentNode.insertBefore(line, first.parentNode.querySelector('[value="add-line"]'));
        const select = line.querySelector('[name=material_id]');
        const option = new Option(name + ' (g)', String(index + 1), true, true);
        option.dataset.unit = 'g';
        select.replaceChildren(option);
        line.querySelector('[name=material_unit]').value = 'g';
      });
    });
    await page.locator('[data-add-run]').click();
    const run = page.locator('.alternative-run').last();
    await run.getByText('Browse sliced files').waitFor();
    const quantities = run.locator('.run-materials input');
    assert.equal(await quantities.count(), 3);
    for (const [index, amount] of ['49.22','2','0.16'].entries()) await quantities.nth(index).fill(amount);
    await run.getByLabel('Total minutes').fill('185.633333');
    await run.getByLabel('Plate number').fill('2');
    await run.getByLabel('Sliced file path').fill('/Example/Production/Sample.3mf');
    if (process.env.UI_PREVIEW_DIR) {
      const panel = page.locator('[data-alternatives]');
      const {height} = await panel.boundingBox();
      await page.setViewportSize({width, height: Math.ceil(height) + 320});
      await panel.evaluate(element => element.scrollIntoView({block: 'center'}));
      await panel.screenshot({path: process.env.UI_PREVIEW_DIR + '/runs-' + width + '.png'});
      await page.setViewportSize({width, height: 900});
    }
    const errors = await run.evaluate(section => {
      const issues = [];
      for (const grid of section.querySelectorAll('.workshop-fields')) {
        const rows = new Map();
        for (const field of grid.children) {
          const control = field.querySelector('input,select,button');
          const box = control.getBoundingClientRect();
          const y = field.getBoundingClientRect().top;
          if (!rows.has(y)) rows.set(y, box.top);
          if (Math.abs(box.top - rows.get(y)) > 1 || box.height !== 44) issues.push(field.textContent);
        }
      }
      const [copy, remove] = Array.from(section.querySelectorAll(':scope > .workshop-actions button'), b => b.getBoundingClientRect());
      if (remove.left - copy.right < 6 && remove.top - copy.bottom < 6) issues.push('touching actions');
      if (document.documentElement.scrollWidth > innerWidth) issues.push('overflow');
      return issues;
    });
    assert.deepEqual(errors, [], 'Alternative run at ' + width);
    await run.getByText('Duplicate for another machine').click();
    assert.ok(await run.getByLabel('Save as draft').isChecked());
    assert.equal(await quantities.first().inputValue(), '49.22');
    page.once('dialog', dialog => dialog.accept());
    await run.getByText('Remove configuration').click();
    assert.equal(await page.locator('.alternative-run').count(), 1);
    await page.goto(production + 'costing/settings');
    for (const id of ['equipment-modal','fee-modal']) {
      await page.locator('[data-costing-dialog="' + id + '"]').first().click();
      const dialog = page.locator('#' + id);
      assert.ok(await dialog.evaluate(el => el.open && el.scrollWidth <= el.clientWidth + 1), id + ' ' + width);
      assert.deepEqual(await dialog.locator('h2').evaluate(heading), reference);
      await dialog.locator('[data-cancel]').click();
    }
    await page.goto(dashboard);
    for (const selector of ['.dashboard-stock', '.orders-overview']) {
      assert.equal(await page.locator(selector).evaluate(section =>
        section.clientWidth === section.parentElement.clientWidth &&
        section.querySelector('.dashboard-stats').scrollWidth <= section.clientWidth &&
        !section.querySelector('h2:not(.visually-hidden)')), true, selector + ' ' + width);
    }
    await page.locator('.orders-overview summary').press('Enter');
    assert.ok(await page.locator('.orders-overview details').evaluate(details => details.open));
    console.log('PASS', width);
    await page.close();
  }
} finally {
  await browser.close();
}
