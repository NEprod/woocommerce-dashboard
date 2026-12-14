(() => {
  const choice = document.querySelector('#run-choice');
  if (choice) {
    const component = document.querySelector('#batch-component');
    function refresh() {
      for (const o of choice.options) o.hidden = o.disabled = !!o.value && o.dataset.item !== component.value;
      const first = [...choice.options].find(o => o.value && !o.disabled);
      choice.value = first?.value || '';
      choice.form.elements.planned_good.disabled = !!choice.value;
    }
    component.addEventListener('change', refresh);
    const count = choice.form.elements.count;
    const summary = document.createElement('p');
    summary.setAttribute('role','status');
    choice.parentElement.after(summary);
    function totals(){
      choice.form.elements.planned_good.disabled = !!choice.value;
      const selected = choice.selectedOptions[0]?.dataset;
      summary.textContent = choice.value && count.value ? (count.value * selected.pieces)+' pieces · '+Number((count.value * selected.minutes).toFixed(4))+' machine minutes' : '';
    }
    choice.onchange = totals;
    component.addEventListener('change', totals);
    count.addEventListener('input', totals);
    refresh(); totals();
  }
  const panel = document.querySelector('#manufacturing');
  if (!panel) return;
  const machines = JSON.parse(panel.dataset.machines);
  const {method, machine, alternatives} = panel.form.elements;
  const runs = JSON.parse(alternatives.value);
  const container = panel.querySelector('[data-runs]');
  const add = panel.querySelector('[data-add-run]');
  method.length = 1;
  for (const name of new Set([...machines.flatMap(m => m.methods), panel.dataset.method].filter(Boolean)))
    method.add(new Option(name, name));
  method.value = panel.dataset.method;
  function populate(select, value) {
    select.replaceChildren(new Option('Choose machine', ''));
    for (const m of machines.filter(m => m.methods.includes(method.value))) select.add(new Option(m.label, m.id));
    select.value = value || '';
    if (value && !select.value) {
      const prior = machines.find(m => String(m.id) === String(value));
      const text = prior && method.value === 'Other' && panel.dataset.method === 'Other'
        ? prior.label + ' (saved under Other)' : 'Unavailable — choose replacement';
      select.add(new Option(text, value, true, true));
    }
  }
  const save = () => { alternatives.value = JSON.stringify(runs); };
  function draw() {
    add.disabled = !method.value || runs.length >= 30;
    container.replaceChildren();
    runs.forEach((r, i) => {
      const section = document.createElement('fieldset');
      section.className = 'workshop-panel';
      const title = document.createElement('legend');
      title.textContent = 'Alternative run ' + (i + 1);
      const grid = document.createElement('div');
      grid.className = 'workshop-fields';
      section.append(title, grid);
      function field(label, key, type='text', target=r) {
        const wrap = document.createElement('label');
        wrap.textContent = label;
        const input = document.createElement(type === 'select' ? 'select' : 'input');
        if (type === 'select') populate(input, r.machine);
        else { input.type = type; input.value = target[key] ?? ''; input.checked = !!target[key]; }
        if (type !== 'checkbox') input.className = type === 'select' ? 'form-select' : 'form-control';
        input.oninput = () => { target[key] = type === 'checkbox' ? input.checked : input.value; save(); };
        wrap.append(input); grid.append(wrap);
        return input;
      }
      field('Pieces per run', 'pieces', 'number').min = 1;
      field('Machine', 'machine', 'select');
      field('Total minutes', 'duration').inputMode = 'decimal';
      field('Production file reference', 'reference');
      field('Save as draft', 'draft', 'checkbox');
      const amounts = {}, units = {};
      for (const line of panel.form.querySelectorAll('[data-recipe-line]')) {
        const select = line.querySelector('[name=material_id]');
        const key = select.value;
        if (!key) continue;
        units[key] = line.querySelector('[name=material_unit]').value;
        amounts[key] = units[key] === r.units[key] ? r.amounts[key] : '';
        field(select.selectedOptions[0].text + ' · whole run (' + units[key] + ')', key, 'text', amounts).inputMode = 'decimal';
      }
      r.amounts = amounts; r.units = units;
      const remove = document.createElement('button');
      remove.className = 'btn btn-outline-danger'; remove.type = 'button'; remove.textContent = 'Remove configuration';
      remove.onclick = () => { if (confirm('Remove this run when you save the component?')) { runs.splice(i,1); draw(); } };
      const copy = document.createElement('button');
      copy.type = 'button'; copy.className = 'btn btn-outline-primary';
      copy.textContent = 'Duplicate for another machine';
      copy.disabled = runs.length >= 30;
      copy.onclick = () => {
        runs.push({...structuredClone(r), machine:'', draft:true});
        draw(); container.lastElementChild.querySelector('select').focus();
      };
      section.append(copy, remove); container.append(section);
    });
    save();
  }
  const yieldInput = panel.form.elements.yield_qty;
  yieldInput.oninput = () => {
    yieldInput.closest('details').querySelector('summary').textContent =
      'Pricing run · ' + (yieldInput.value || '—') + (yieldInput.value === '1' ? ' piece' : ' pieces');
  };
  yieldInput.oninvalid = () => { yieldInput.closest('details').open = true; };
  populate(machine, machine.dataset.selected);
  method.onchange = () => { populate(machine, machine.value); draw(); };
  panel.form.addEventListener('change', e => { if (['material_id','material_unit'].includes(e.target.name)) draw(); });
  add.onclick = () => {
    runs.push({pieces:[5,10,15,20].find(n=>!runs.some(r=>Number(r.pieces)===n)),machine:machine.value,amounts:{},units:{}});
    draw(); container.lastElementChild.querySelector('input').focus();
  };
  draw();
})();
