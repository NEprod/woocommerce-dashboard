(() => {
  const choice = document.querySelector('#run-choice');
  if (choice) {
    const component = document.querySelector('#batch-component');
    const form = choice.form;
    const count = form.elements.count;
    const override = form.elements.planned_good;
    const submit = form.querySelector('[data-create-batches]');
    const summary = form.querySelector('[data-run-summary]');
    const options = Array.from(choice.options);
    let generation = 0;
    async function totals() {
      const current = ++generation;
      submit.disabled = true;
      summary.replaceChildren();
      if (!component.value || !count.value || !count.validity.valid) return;
      if (choice.disabled) {
        const link = document.createElement('a');
        link.href = component.selectedOptions[0].dataset.replace;
        link.textContent = 'Needs recreating';
        summary.append(link, ' · Legacy recipe. Confirm actual material consumption on completion.');
        submit.disabled = false;
        return;
      }
      if (!choice.value) {
        summary.textContent = 'Choose an available configuration. Check the machine and draft status if none are available.';
        return;
      }
      const params = new URLSearchParams({item_id:component.value, configuration:choice.value, count:count.value});
      summary.textContent = 'Checking materials…';
      try {
        const response = await fetch(choice.dataset.preview + '?' + params);
        if (response.redirected || !response.ok) throw new Error();
        const html = await response.text();
        if (generation !== current) return;
        summary.innerHTML = html;
        submit.disabled = false;
      } catch {
        if (generation === current) summary.textContent = 'Unable to check this configuration. Reload and review the saved run.';
      }
    }
    function refresh(previous) {
      const configured = component.selectedOptions[0]?.dataset.configured === 'yes';
      choice.disabled = choice.parentElement.hidden = !configured;
      override.disabled = override.parentElement.hidden = configured || !component.value;
      choice.replaceChildren(...options.filter(o => o.dataset.item === component.value));
      if (previous) choice.value = previous;
      totals();
    }
    component.addEventListener('change', () => { override.value = ''; refresh(); });
    choice.addEventListener('change', totals);
    count.addEventListener('input', totals);
    refresh(choice.dataset.previous);
  }
  const panel = document.querySelector('#manufacturing');
  if (!panel) return;
  const maintain = panel.form.elements.maintain;
  const targets = panel.form.querySelector('[data-maintain-fields]');
  maintain.onchange = () => targets.classList.toggle('d-none', !maintain.checked);
  maintain.onchange();
  const machines = JSON.parse(panel.dataset.machines);
  const {method, machine, alternatives} = panel.form.elements;
  const runs = JSON.parse(alternatives.value);
  const container = panel.form.querySelector('[data-runs]');
  const add = panel.form.querySelector('[data-add-run]');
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
  const type = panel.form.elements.profile_type;
  const methodNote = panel.form.querySelector('[data-method-note]');
  const descriptions = JSON.parse(panel.querySelector('[data-recipe-descriptions]').dataset.recipeDescriptions);
  let suggested = '';
  const expectedMethod = () => ({printed:'3D Printing', cut:'Laser Cutting'})[type.value];
  type.addEventListener('change', () => {
    const expected = expectedMethod();
    // Never replace a saved or manually chosen method, machine or alternative run.
    if (!machine.value && !runs.length && (!method.value || method.value === suggested)) {
      suggested = expected && machines.some(m => m.methods.includes(expected)) ? expected : '';
      method.value = suggested;
      populate(machine, '');
      return draw();
    }
    showMethod();
  });
  function showMethod() {
    const expected = expectedMethod();
    const message = !expected ? '' : method.value && method.value !== expected
      ? 'Pricing still uses '+method.value+'. Review the production method and machine below.'
      : !method.value ? 'Choose a production method below. Check your active machines if '+expected+' is unavailable.'
      : 'Pricing uses '+expected+'. You can change the method below.';
    methodNote.textContent = message;
    methodNote.hidden = !message;
    methodNote.className = expected && method.value && method.value !== expected ? 'alert alert-warning' : 'field-helper';
  }
  function showMaterials() {
    for (const line of panel.querySelectorAll('[data-recipe-line]')) {
      const option = line.querySelector('[name=material_id]').selectedOptions[0];
      const note = line.querySelector('[data-material-description]');
      note.textContent = descriptions[option?.value] || option?.dataset.description || '';
      note.hidden = !note.textContent;
    }
  }
  const save = () => { alternatives.value = JSON.stringify(runs); };
  const files = import('./production-files.js');
  function fileControls(input, sliced, run) {
    const controls=document.createElement('div');
    controls.className='workshop-actions';
    const slot=document.createElement('div');
    slot.className='workshop-file-actions';
    slot.append(controls);
    input.parentElement.after(slot);
    files.then(({button,picker,reviewPlate,inspectProject})=>{
      controls.append(button(sliced?'Browse sliced files':'Browse projects',()=>picker(panel, path=>{
        input.value=path;
        input.dispatchEvent(new Event('input',{bubbles:true}));
      },sliced)));
      if(!sliced){
        const inspect=button('Read project details',()=>inspectProject(panel,input.value,data=>{
          const form=panel.form.elements;
          if(run){
            if(data.minutes)run.duration=data.minutes;
            if(data.pieces)run.pieces=data.pieces;
          }else{
            if(data.minutes)form.duration.value=data.minutes;
            if(data.pieces){
              form.yield_qty.value=data.pieces;
              form.yield_qty.dispatchEvent(new Event('input'));
            }
          }
          draw();
        }));
        const sync=()=>{inspect.hidden=!/\.(lbrn2?|ps[db])$/i.test(input.value);};
        input.addEventListener('input',sync);sync();
        controls.append(inspect);
      }
      if(sliced)controls.append(button('Read sliced 3MF',()=>{
        const form=panel.form.elements;
        const current={
          pieces:run?run.pieces:form.yield_qty.value,
          machine:run?run.machine:machine.value,
          duration:run?run.duration:form.duration.value,
          allowance:form.allowance.value || (run?'':'0'),
          materials:[...panel.querySelectorAll('[data-recipe-line]')].map(line=>{
            const item=line.querySelector('[name=material_id]');
            const qty=run?run.amounts[item.value]:line.querySelector('[name=material_qty]').value;
            return item.value?item.selectedOptions[0].text+' × '+qty+' '+line.querySelector('[name=material_unit]').value:'';
          }).filter(Boolean).join(', ')
        };
        reviewPlate(panel,input.value,run?.plate||(!run?form.plate.value:''),(p,amounts,keys)=>{
          if(method.value && method.value!=='3D Printing')return 'Choose 3D Printing as the production method first.';
          if(!method.value && !machines.some(m=>m.methods.includes('3D Printing')))return 'Set up a 3D printer in Production & Costing first.';
          const lines=[...panel.querySelectorAll('[data-recipe-line]')];
          const ids=lines.map(line=>line.querySelector('[name=material_id]').value).filter(Boolean);
          if(run||runs.length){
            if(ids.length!==keys.length||ids.some(id=>!keys.includes(id))||
              lines.some(line=>line.querySelector('[name=material_id]').value&&line.querySelector('[name=material_unit]').value!=='g'))
              return 'Existing runs must share the same materials in grams. Check your matches or use another component.';
          }
          if(!method.value){method.value='3D Printing';populate(machine,'');}
          if(run){
            run.machine=p.machine;run.pieces=p.pieces;run.slice_revision=p.revision;
            run.amounts=amounts; run.units=Object.fromEntries(keys.map(k=>[k,'g']));
            run.duration=p.minutes; run.plate=p.index;
          } else {
            const anchor=lines[0];
            const template=anchor.cloneNode(true);
            for(const line of lines.slice(1))line.remove();
            let prior=anchor;
            keys.forEach((key,i)=>{
              const line=i?template.cloneNode(true):anchor;
              if(i)prior.after(line);
              line.querySelector('legend').textContent='Material '+(i+1);
              line.querySelector('[name=material_id]').value=key;
              line.querySelector('[name=material_qty]').value=amounts[key];
              line.querySelector('[name=material_unit]').value='g';
              prior=line;
            });
            machine.value=p.machine;
            form.slice_revision.value=p.revision;
            form.yield_qty.value=p.pieces;
            form.yield_qty.dispatchEvent(new Event('input'));
            if(p.pieces!=='1')form.yield_qty.closest('details').open=true;
            form.duration.value=p.minutes;form.plate.value=p.index;
            if(!form.allowance.value)form.allowance.value='0';
          }
          draw();
        },current,run?run.slice_revision:form.slice_revision.value);
      }));
    });
  }
  fileControls(panel.form.elements.reference,false);
  fileControls(panel.form.elements.sliced,true);
  function draw() {
    showMaterials();
    showMethod();
    add.disabled = !method.value || runs.length >= 30;
    container.replaceChildren();
    runs.forEach((r, i) => {
      const section = document.createElement('fieldset');
      section.className = 'alternative-run';
      const title = document.createElement('legend');
      title.textContent = 'Alternative run ' + (i + 1);
      section.append(title);
      function group(className) {
        const block = document.createElement('div');
        block.className = className;
        section.append(block);
        return block;
      }
      function field(group, label, key, type='text', target=r) {
        const wrap = document.createElement('label');
        if (type === 'checkbox') wrap.className = 'workshop-check';
        const input = document.createElement(type === 'select' ? 'select' : 'input');
        if (type === 'select') populate(input, r.machine);
        else { input.type = type; input.value = target[key] ?? ''; input.checked = !!target[key]; }
        if (type !== 'checkbox') input.className = type === 'select' ? 'form-select' : 'form-control';
        input.oninput = () => { target[key] = type === 'checkbox' ? input.checked : input.value; save(); };
        if (type === 'checkbox') wrap.append(input, label);
        else wrap.append(label, input);
        group.append(wrap);
        return input;
      }
      const settings = group('workshop-fields run-settings');
      field(settings, 'Pieces per run', 'pieces', 'number').min = 1;
      field(settings, 'Machine', 'machine', 'select');
      field(settings, 'Total minutes', 'duration').inputMode = 'decimal';
      const plate = field(settings, 'Plate number (optional)', 'plate', 'number');
      plate.min = 1;
      plate.max = 999999;
      const paths = group('workshop-fields run-files');
      fileControls(field(paths, 'Project file path (optional)', 'reference'), false, r);
      fileControls(field(paths, 'Sliced file path (optional)', 'sliced'), true, r);
      const materials = group('workshop-fields run-materials');
      const amounts = {}, units = {};
      for (const line of panel.form.querySelectorAll('[data-recipe-line]')) {
        const select = line.querySelector('[name=material_id]');
        const key = select.value;
        if (!key) continue;
        units[key] = line.querySelector('[name=material_unit]').value;
        amounts[key] = units[key] === r.units[key] ? r.amounts[key] : '';
        const option = select.selectedOptions[0];
        const label = units[key] && units[key] !== option.dataset.unit
          ? option.text + ' · enter in ' + units[key] : option.text;
        field(materials, label, key, 'text', amounts).inputMode = 'decimal';
      }
      if (materials.childElementCount) {
        const heading = document.createElement('h3');
        heading.textContent = 'Material quantities for the whole run';
        materials.before(heading);
      } else materials.remove();
      r.amounts = amounts; r.units = units;
      const actions = group('workshop-actions');
      field(actions, 'Save as draft', 'draft', 'checkbox');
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
      actions.append(copy, remove); container.append(section);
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
  method.onchange = () => { suggested = ''; populate(machine, machine.value); draw(); };
  panel.form.addEventListener('change', e => { if (['material_id','material_unit'].includes(e.target.name)) draw(); });
  add.onclick = () => {
    runs.push({pieces:[5,10,15,20].find(n=>!runs.some(r=>Number(r.pieces)===n)),machine:machine.value,amounts:{},units:{}});
    draw(); container.lastElementChild.querySelector('input').focus();
  };
  draw();
})();
