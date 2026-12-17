// JSON-owner adapter only. Row modals, timing and all arithmetic are shared.
import {productFiles} from './production-files.js';
import {initBomRows} from './bom-planner-rows.js';
const keys=['component_timing','labour_minutes','fee_profile','price_rounding','labour_rate','buffer','print_waste_rate','markup','other','etsy_price'];
const clone=value=>structuredClone(value);
const make=(tag,text)=>{const el=document.createElement(tag);if(text!=null)el.textContent=text;return el;};
const id=()=> 'line-'+crypto.randomUUID().replaceAll('-','').slice(0,24);
const values=row=>Object.fromEntries([...row.querySelectorAll('input,select')].map(c=>[c.name,c.value]));
function restore(control,value){
  if(control.tagName==='SELECT'&&value!=null&&value!==''&&![...control.options].some(o=>o.value===String(value)))control.add(new Option('Unavailable retained reference: '+value,String(value)));
  control.value=value??'';
}
const token=()=>document.querySelector('meta[name="csrf-token"]')?.content||'';
async function post(url,body){const r=await fetch(url,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-CSRFToken':token()},body:JSON.stringify(body)});const data=await r.json();if(!r.ok)throw new Error(data.error||'Unable to validate BOM.');return data;}
function reviewTable(parent,title,headings,rows){
  parent.append(make('h3',title));if(!rows.length){parent.append(make('p','None recorded.'));return;}
  const wrap=make('div');wrap.className='table-responsive';const table=make('table');table.className='table';
  const header=table.createTHead().insertRow();for(const text of headings)header.append(make('th',text));
  const body=table.createTBody();for(const row of rows){const tr=body.insertRow();for(const value of row)tr.insertCell().textContent=value??'Not recorded';}wrap.append(table);parent.append(wrap);
}

export async function mountCatalogueEditor(editor,box,view,generation) {
  try {
    editor.workspaceMarkup ??= fetch(editor.workspaceUrl,{credentials:'same-origin'}).then(async r=>{if(!r.ok)throw new Error('BOM workspace unavailable.');return r.text();});
    const html=await editor.workspaceMarkup;
    if(generation!==editor.renderGeneration)return;
    box.innerHTML=html;
    const scope=box.querySelector('[data-catalogue-costing]'), local=editor.value;
    const preferences = ['adaptive','maintain','seasonal','files'];
    const product=editor.kind==='override', selected=local.mode||(Object.keys(local).some(key=>key!=='mode' && (key!=='workflow'||Object.keys(local.workflow).some(k=>!preferences.includes(k))))?'add':'inherit');
    const writable=!product||selected!=='inherit';
    const stock = make('fieldset');
    stock.className = 'workshop-panel';
    stock.append(make('legend','Inventory · Made to order'), make('p','Planning preferences only. These do not create stock or production jobs.'));
    for (const [key,title] of [['adaptive','Adaptive stock eligible'],['maintain','Maintain stock levels'],['seasonal','Seasonal stock eligible']]) {
      const inherited = editor.shared?.workflow?.[key] ?? false;
      const label = make('label');
      label.className = 'workshop-check';
      const input = make('input');
      input.type = 'checkbox';
      input.checked = local.workflow?.[key] ?? inherited;
      // Inventory preferences can override a fully inherited BOM.
      const reset = make('button','Use collection');
      reset.type = 'button';
      reset.className = 'btn btn-outline-primary btn-sm';
      reset.hidden = !product || local.workflow?.[key] == null;
      reset.title = 'Restore the collection preference';
      input.onchange = () => {
        local.workflow ??= {};
        local.workflow[key] = input.checked;
        reset.hidden = !product;
        editor.changed(false);
      };
      reset.onclick = () => {
        delete local.workflow[key];
        if (!Object.keys(local.workflow).length) delete local.workflow;
        input.checked = inherited;
        reset.hidden = true;
        editor.changed(false);
      };
      label.append(input, ' ' + title);
      stock.append(label, reset);
    }
    scope.prepend(stock);
    productFiles(scope, editor, product);
    const policyDetails=make('details');policyDetails.append(make('summary','Advanced inventory / legacy production defaults'));
    const policy=make('fieldset');policy.className='workshop-fields';policy.append(make('legend','Optional reference metadata — not required to process orders'));
    for(const [key,label,choices] of [
      ['type','Manufacturing reference (optional)',[['','Inherited / unspecified'],['card','Greeting card'],['print','Direct 3D production'],['assembly','3D component assembly'],['laser','Laser production'],['stock','Ready-made stock'],['mixed','Multi-process production']]],
      ...['personalised','needs_picking'].map(key=>[key,({personalised:'Genuinely personalised / bespoke',needs_picking:'Legacy pre-production picking preference'})[key],[['','Inherited / unspecified'],['true','Yes'],['false','No']]])]) {
      const labelEl=make('label',label),select=make('select');select.className='form-select';select.dataset.workflow=key;
      for(const [value,text]of choices)select.add(new Option(text,value));restore(select,local.workflow?.[key]);select.disabled=!writable;
      select.onchange=()=>{const next={...(local.workflow||{})};if(select.value==='')delete next[key];else next[key]=key==='type'?select.value:select.value==='true';if(Object.keys(next).length)local.workflow=next;else delete local.workflow;editor.changed(false);};
      labelEl.append(select);policy.append(labelEl);
    }
    policyDetails.append(policy);scope.prepend(policyDetails);
    const stockLabel=make('label','Finished inventory to pick (optional — replaces component picking only)'),stockPicker=make('select');stockPicker.className='form-select';stockPicker.dataset.workflow='stock_item_id';
    stockPicker.add(new Option('Use effective BOM requirements / inherited selection',''));
    for(const item of editor.items.filter(i=>i.kind!=='material'&&i.unit==='piece'))stockPicker.add(new Option(item.name,String(item.id)));
    restore(stockPicker,local.workflow?.stock_item_id);stockPicker.disabled=!writable;
    stockPicker.onchange=()=>{local.workflow??={};if(stockPicker.value)local.workflow.stock_item_id=Number(stockPicker.value);else delete local.workflow.stock_item_id;editor.changed(false);};stockLabel.append(stockPicker);policy.append(stockLabel);
    const status=make('p');status.setAttribute('role','status');scope.prepend(status);
    if(product) {
      const label=make('label','Product BOM inheritance'), mode=make('select');mode.className='form-select';mode.dataset.productBomMode='';
      for(const [v,label]of [['inherit','Inherit All'],['add','Inherit Plus'],['replace','Rewrite']])mode.add(new Option(label,v));mode.value=selected;label.append(mode);scope.prepend(label);
      mode.addEventListener('change',()=>{
        const next=mode.value;editor.modeDrafts??={};
        const carry=selected==='replace'&&next==='add';
        const message=carry?'Switch to Inherit Plus with the current Rewrite entries? Collection requirements will be added alongside them. Review overlaps to avoid double-counting. This replaces any previous unsaved Inherit Plus draft; your Rewrite draft is retained. Nothing is saved until Save Metadata.':'Switch BOM mode? Your current working BOM will be retained as an unsaved draft for this editor session; only the selected mode is saved.';
        if((Object.keys(local.lines||{}).length||local.costing)&&!confirm(message)){mode.value=selected;return;}
        editor.modeDrafts[selected]=clone(Object.fromEntries(Object.entries(local).filter(([key])=>key!=='mode')));
        const draft=clone(editor.modeDrafts[carry?'replace':next]||{});
        // A replacement can reuse collection line IDs. Keep both requirements
        // when adding inheritance, rather than turning a collision into a merge.
        if(carry&&draft.lines){const shared=window.TLCProduction.rows([editor.shared||{}]);for(const key of Object.keys(draft.lines))if(shared.has(key)&&draft.lines[key].op==='add'){
          const nextId=id();draft.lines[nextId]=draft.lines[key];delete draft.lines[key];
          for(const layer of [...Object.values(draft.variants||{}),...Object.values(draft.options||{}).flatMap(Object.values)])if(Object.hasOwn(layer.lines||{},key)){layer.lines[nextId]=layer.lines[key];delete layer.lines[key];}
        }}
        const flags = Object.fromEntries(preferences.filter(k=>local.workflow?.[k]!=null).map(k=>[k,local.workflow[k]]));
        if(draft.workflow){
          for(const k of preferences)delete draft.workflow[k];
          if(!Object.keys(draft.workflow).length)delete draft.workflow;
        }
        for(const key of Object.keys(local))delete local[key];local.mode=next;
        if(next!=='inherit')Object.assign(local,draft);
        if(Object.keys(flags).length)local.workflow={...local.workflow,...flags};
        editor.changed();
      });
    }
    const costLabel=make('label','Shopify Cost per item source'),cost=make('select');cost.className='form-select';
    for(const [v,label]of [['','Automatic / inherited full BOM production cost'],['unconfigured','Unconfigured — leave Shopify unchanged'],['calculated','Calculated from full BOM production cost'],['manual','Manual cost override']])cost.add(new Option(label,v));cost.value=local.cost?.mode||'';costLabel.append(cost);scope.append(costLabel);
    const manual=make('input');manual.className='form-control';manual.inputMode='decimal';manual.value=local.cost?.amount??'';manual.setAttribute('aria-label','Manual Shopify cost £');manual.hidden=cost.value!=='manual';scope.append(manual);
    cost.disabled=!writable;manual.disabled=!writable;
    cost.onchange=()=>{manual.hidden=cost.value!=='manual';if(cost.value)local.cost=cost.value==='manual'?{mode:'manual',amount:manual.value}:{mode:cost.value};else delete local.cost;editor.changed(false);};
    manual.oninput=()=>{local.cost={mode:'manual',amount:manual.value};editor.changed(false);};
    // Packaging remains inventory-backed; no hypothetical entry controls exist.
    for(const select of scope.querySelectorAll('[data-bom-rows="packaging"] [name=item_id],template[data-row-template="packaging"]')) {
      const picker=select.tagName==='TEMPLATE'?select.content.querySelector('[name=item_id]'):select;
      for(const option of [...picker.options])if(option.value&&option.dataset.kind!=='purchased')option.remove();
    }
    const preserved={}, baseLines=window.TLCProduction.rows([editor.shared||{}]);
    // Display the inherited source in its normal section, never as local JSON.
    if(product&&selected!=='replace')for(const [key,line]of baseLines){
      if(line.excluded||(writable&&Object.hasOwn(local.lines||{},key)))continue;
      const kind=line.purpose==='packaging'?'packaging':'inventory';
      const row=scope.querySelector(`template[data-row-template="${kind}"]`).content.firstElementChild.cloneNode(true);
      row.dataset.inherited='yes';row.dataset.lineId=key;
      row.dataset.runKey=line.run_key||'';
      for(const control of row.querySelectorAll('input,select'))restore(control,line[control.name]);
      scope.querySelector(`[data-bom-rows="${kind}"] tbody`).append(row);
    }
    for(const [key,line]of Object.entries(writable?local.lines||{}:{})) {
      if(line.op==='remove'||line.op==='modify'&&!baseLines.has(key)){preserved[key]=clone(line);continue;}
      const displayed=line.op==='modify'?{...baseLines.get(key),...line}:line;
      const kind=displayed.purpose==='packaging'?'packaging':'inventory';
      const row=scope.querySelector(`template[data-row-template="${kind}"]`).content.firstElementChild.cloneNode(true);row.dataset.lineId=key;
      row.dataset.operation=line.op;
      row.dataset.runKey=displayed.run_key||'';
      for(const control of row.querySelectorAll('input,select'))restore(control,displayed[control.name]);
      scope.querySelector(`table[data-bom-rows="${kind}"] tbody`).append(row);
    }
    const inheritedProcesses=product&&selected!=='replace'?editor.shared?.costing?.equipment||[]:[];
    for(const [line,isInherited]of [...inheritedProcesses.map(line=>[line,true]),...(writable?local.costing?.equipment||[]:[]).map(line=>[line,false])]) {
      const row=scope.querySelector('template[data-row-template="process"]').content.firstElementChild.cloneNode(true);
      if(isInherited)row.dataset.inherited='yes';
      for(const c of row.querySelectorAll('input,select'))restore(c,line[c.name]??c.value);
      scope.querySelector('[data-bom-rows="process"] tbody').append(row);
    }
    for(const key of keys){
      const control=scope.querySelector(`[name="${key}"]`);
      const newRecipe = !product && !Object.keys(local).some(k=>k!=='workflow');
      restore(control,(!writable?editor.shared:local)?.costing?.[key] ?? (key==='component_timing' && newRecipe ? 'inherit' : ''));
      if(product&&selected!=='replace'&&editor.shared?.costing?.[key]!=null){
        const note=make('small',`Inherited: ${control.tagName==='SELECT'?[...control.options].find(o=>o.value===String(editor.shared.costing[key]))?.textContent||editor.shared.costing[key]:editor.shared.costing[key]} (read-only)`);
        note.dataset.inheritedValue=key;control.closest('label').append(note);
      }
    }
    function overrideCount(){scope.querySelector('[data-override-count]').textContent=`(${writable?[...scope.querySelectorAll('[data-override]')].filter(c=>c.value.trim()!=='').length:0} active overrides)`;}
    overrideCount();
    const inherited=scope.querySelector('[data-inherited-costing]');
    const show=result=>{
      status.textContent=product&&!writable?'Inherit All: collection requirements and costing are read-only. No inherited copy is saved in this product override.':'';
      if(product&&selected==='add'){
        const rows=(result?.rows||[]).filter(r=>!r.excluded),processes=result?.costing_inputs?.equipment||[];
        const repeated=rows.some((r,i)=>rows.slice(0,i).some(other=>other.item_id===r.item_id));
        const equipment=processes.some((p,i)=>processes.slice(0,i).some(other=>other.equipment_id===p.equipment_id));
        if(repeated||equipment)status.textContent='Review overlapping requirements: '+[repeated?'the same inventory item appears more than once':null,equipment?'the same equipment profile appears more than once':null].filter(Boolean).join('; ')+'. Inherited and product quantities/runtime are added together. Remove unwanted product entries before saving to avoid double-counting.';
      }
      inherited.replaceChildren();
      const linked=scope.querySelector('[data-component-files]');
      linked.replaceChildren();
      const ids=[...new Set((result?.rows||[]).filter(r=>!r.excluded&&r.item_id).map(r=>r.item_id))];
      const query=ids.join(',');
      linked.dataset.ids=query;
      if(ids.length)fetch(scope.dataset.browser+'?items='+query).then(r=>r.json()).then(data=>{
        if(linked.dataset.ids!==query)return;
        if(!data.files)throw Error();
        for(const f of data.files){
          const row=make('p',f.label+' · '+f.path+' ');row.className='text-break';
          if(f.link){const a=make('a','Open on Mac');a.href=f.link.url;row.append(a);}
          linked.append(row);
        }
      }).catch(()=>{if(linked.dataset.ids===query)linked.textContent='Could not load component files.';});
      const h=make('h4',product?(selected==='replace'?'Effective replacement BOM':'Effective BOM — inherited lines are read-only'):'Effective collection BOM');inherited.append(h);
      if(product&&!writable&&result?.legacy_costing){
        status.textContent='Legacy local processing assumptions are retained for compatibility. Explicitly confirm Inherit All below to use only collection processing/defaults, or choose Inherit Plus / Rewrite to author JSON costing.';
        const confirmAll=make('button','Confirm Inherit All — use collection costing');confirmAll.type='button';confirmAll.className='btn btn-outline-primary';
        confirmAll.onclick=()=>{if(!confirm('Use only collection costing/defaults? The legacy local profile is retained, but will no longer apply to this explicit Inherit All mode.'))return;editor.value={...editor.value,mode:'inherit'};editor.changed();};inherited.append(confirmAll);
      }
      const wrap=make('div');wrap.className='table-responsive';const table=make('table');table.className='table bom-lines';
      const items = new Map(editor.items.map(item => [item.id,item]));
      const hasRuns = result?.rows?.some(row => !row.excluded && (row.run_key || items.get(row.item_id)?.runs?.length));
      if (hasRuns) {
        const help = make('p', 'Select the batch used for each component. A selected run includes its materials, allowance and electricity per piece. Quantity is the number used in one product.' +
          (writable ? ' Save Metadata to keep your choices.' : ' Choose Inherit Plus to change a batch on this product.'));
        help.className='field-helper';
        inherited.append(help);
      }
      const head=table.createTHead().insertRow();
      for(const name of ['Requirement','Quantity','Unit','Source','Material cost'])head.append(make('th',name));
      if (hasRuns) head.append(make('th','Production run'));
      const body=table.createTBody();
      let lineIndex=0;
      for(const row of result?.rows||[]){
        const tr=body.insertRow();
        const estimate=row.excluded?null:result.profitability?.lines?.[lineIndex++];
        const cells=[row.name||'Inventory #'+row.item_id,row.quantity,row.unit,row.excluded?'Excluded':row.origin||'Inherited',row.problem||(row.cost==null?'Unknown':'£'+row.cost)];
        for(const [i,text] of cells.entries()){
          const cell=tr.insertCell();
          cell.textContent=text;
          cell.dataset.column=head.cells[i].textContent;
        }
        if (!hasRuns) continue;
        const cell=tr.insertCell(), item=items.get(row.item_id);
        cell.dataset.column='Production run';
        cell.className='run-choice';
        if (row.excluded || (!row.run_key && !item?.runs?.length)) {cell.textContent='—';continue;}
        const picker=window.TLCProduction.runPicker(item,row.run_key);
        picker.disabled=!writable;
        picker.onchange=()=>{
          const key=row.line_id, change={...(local.lines?.[key] || {op:'modify'})};
          const original=change.op==='add'?'':baseLines.get(key)?.run_key||'';
          if (picker.value===original) delete change.run_key;
          else change.run_key=picker.value;
          editor.change(null,key,Object.keys(change).length>1?change:null);
        };
        cell.append(picker);
        if(estimate?.run_each)cell.append(make('strong',estimate.run_each+' each including electricity'));
      }
      wrap.append(table);inherited.append(wrap);
      if(product&&selected!=='replace'&&editor.shared?.costing){
        const heading=make('h4','Inherited collection processing — read-only');inherited.append(heading);
        const equipmentPicker=scope.querySelector('[name=equipment_id]')||scope.querySelector('template[data-row-template=process]').content.querySelector('[name=equipment_id]');
        const assumptions=make('ul');for(const process of editor.shared.costing.equipment||[]){const option=[...equipmentPicker.options].find(o=>o.value===String(process.equipment_id));assumptions.append(make('li',`${option?.textContent||'Equipment #'+process.equipment_id} · ${process.minutes} minutes · ${process.timing_mode==='batch'?'whole batch, '+process.usable_units+' usable items, '+process.allocation:'one finished item'}`));}
        for(const [key,value]of Object.entries(editor.shared.costing))if(key!=='equipment')assumptions.append(make('li',`${key.replaceAll('_',' ')}: ${value}`));inherited.append(assumptions);
      }
      if(Object.keys(preserved).length){inherited.append(make('p','Retained exclusions/conflicts remain unchanged unless explicitly reset.'));
        for(const [key,line]of Object.entries(preserved)){const note=make('p',`${key} · ${line.op} `);if(writable){const reset=make('button','Reset to inherited');reset.type='button';reset.className='btn btn-sm btn-outline-primary';reset.onclick=()=>{delete editor.value.lines[key];editor.changed();};note.append(reset);}inherited.append(note);}}
      const resultBox=scope.querySelector('[data-catalogue-results]');
      if(result?.profitability_html)resultBox.innerHTML=result.profitability_html;
      else resultBox.textContent=[...(result?.warnings||[]),...(result?.profitability?.missing||[])].join(' ')||'Add registered requirements to calculate the effective BOM.';
    };
    view.workspace=show;
    view.workspaceError=message=>{status.textContent=message;scope.querySelector('[data-catalogue-advanced]').open=true;scope.querySelector('[data-catalogue-results]').textContent='Costing preview unavailable until the inputs above are valid.';};
    show(editor.result(null));
    if(!writable) {
      initBomRows(scope,{readOnly:true});
      for(const key of keys)scope.querySelector(`[name="${key}"]`).disabled=true;
      scope.querySelector('[data-import-test]').disabled=true;
      scope.querySelector('[data-import-scenario]').disabled=true;
    } else {
      initBomRows(scope);
      scope.addEventListener('bom:before-apply',event=>{
        const {row,values:v}=event.detail;
        const sameItem=v.item_id&&(editor.result(null)?.rows||[]).some(r=>!r.excluded&&String(r.item_id)===v.item_id&&r.line_id!==row.dataset.lineId);
        const sameProcess=v.equipment_id&&(editor.result(null)?.costing_inputs?.equipment||[]).filter(p=>String(p.equipment_id)===v.equipment_id).length>(row.isConnected?1:0);
        if((sameItem||sameProcess)&&!confirm('This inventory item or equipment profile is already in the effective BOM. This adds another requirement and its cost. Continue only if the extra quantity/runtime is intentional.'))event.preventDefault();
      });
      function serialize(){
        const lines=clone(preserved);
        for(const kind of ['inventory','packaging'])for(const row of scope.querySelectorAll(`[data-bom-rows="${kind}"] tbody tr:not([data-inherited])`)){
          row.dataset.lineId ||= id();const v=values(row), line={item_id:Number(v.item_id),quantity:v.quantity,unit:v.unit};
          if(kind==='packaging')line.purpose='packaging';
          if (row.dataset.runKey || row.dataset.operation==='modify' && baseLines.get(row.dataset.lineId)?.run_key) line.run_key=row.dataset.runKey||'';
          if(v.print_material)line.print_material=v.print_material;
          if(row.dataset.operation==='modify'){
            const base=baseLines.get(row.dataset.lineId);line.print_material=v.print_material||'';
            for(const key of Object.keys(line))if(String(line[key])===String(base[key]??''))delete line[key];
            if(Object.keys(line).length)lines[row.dataset.lineId]={op:'modify',...line};
          }else lines[row.dataset.lineId]={op:'add',...line};
        }
        local.lines=lines;
        const costing={};for(const key of keys){const c=scope.querySelector(`[name="${key}"]`);if(c.value.trim()!=='')costing[key]=c.value;}
        costing.equipment=[...scope.querySelectorAll('[data-bom-rows="process"] tbody tr:not([data-inherited])')].map(row=>{const v=values(row);return {...v,equipment_id:Number(v.equipment_id)};});
        local.costing=costing;
        overrideCount();
        editor.changed(false);
      }
      scope.addEventListener('input',event=>{if(event.target.closest('table[data-bom-rows]')||keys.includes(event.target.name))serialize();});
      scope.addEventListener('change',event=>{if(keys.includes(event.target.name))serialize();});
    }
    scope.querySelector('[data-import-test]').onclick=async()=>{
      const scenario=Number(scope.querySelector('[data-import-scenario]').value);if(!scenario){status.textContent='Choose a saved test BOM first.';return;}
      try {
        const data=await post(editor.importUrl,{kind:editor.kind,scenario_id:scenario,production:editor.value});
        const dialog=make('dialog');dialog.className='packaging-dialog bom-dialog';dialog.setAttribute('aria-label','Review saved test BOM import');
        dialog.append(make('h2',data.scenario.name),make('p',`Saved revision ${data.scenario.version}. ${data.notice}`));
        if(data.inputs._snapshot?.result?.cost!=null)dialog.append(make('p',`Retained historical manufacturing snapshot: £${data.inputs._snapshot.result.cost}. The reviewed import below uses current costs, not a rewrite of that snapshot.`));
        const eligibility=make('p',data.eligible?'Eligible — review and explicitly apply to the unsaved working BOM.':'Import blocked — no changes will be applied.');eligibility.className=data.eligible?'alert alert-info':'alert alert-warning';dialog.append(eligibility);
        const problems=make('ul');for(const reason of data.problems)problems.append(make('li',reason));dialog.append(problems);
        const name=line=>editor.items.find(i=>i.id===line.item_id)?.name||line.name||'Unresolved inventory #'+line.item_id;
        const lines=Array.isArray(data.inputs.lines)?data.inputs.lines.filter(line=>line&&typeof line==='object'):[];
        for(const packaging of [false,true])reviewTable(dialog,packaging?'Packaging':'Materials & components',['Requirement','Quantity','Unit','Source'],lines.filter(line=>(line.purpose==='packaging')===packaging).map(line=>[name(line),line.quantity,line.unit,line.source==='manual'?'Hypothetical — cannot import':'Inventory #'+line.item_id]));
        const picker=scope.querySelector('template[data-row-template=process]').content.querySelector('[name=equipment_id]');
        reviewTable(dialog,'Production processes',['Equipment / profile','Total minutes','Timing / allocation'],(Array.isArray(data.inputs.equipment)?data.inputs.equipment:[]).filter(line=>line&&typeof line==='object').map(line=>[[...picker.options].find(o=>o.value===String(line.equipment_id))?.textContent||'Unresolved equipment #'+line.equipment_id,line.minutes,line.timing_mode==='batch'?`${line.usable_units} usable items · ${line.allocation}${line.allocation==='share'?' · '+line.share_percent+'%':''}`:'One finished item']));
        const assumptions=make('dl');assumptions.className='workshop-facts';dialog.append(make('h3','Labour, allowances and overrides'));
        for(const key of keys){assumptions.append(make('dt',key.replaceAll('_',' ')),make('dd',data.inputs[key]??'Inherited / default'));}dialog.append(assumptions);
        if(data.effective)reviewTable(dialog,'Resulting effective BOM',['Requirement','Quantity','Unit','Source'],data.effective.rows.filter(line=>!line.excluded).map(line=>[name(line),line.quantity,line.unit,line.origin]));
        if(data.result)dialog.append(make('p',`Current manufacturing estimate: ${data.result.cost===null?'Incomplete':'£'+data.result.cost} · ${data.result.state}. Suggested selling price: ${data.result.recommended_price===null?'Not calculated':'£'+data.result.recommended_price}.`));
        dialog.append(make('p','Scenario selling prices are not imported. Collection/product exceptions and the separate Shopify Cost source are retained.'));
        const actions=make('div');actions.className='page-actions';const apply=make('button','Apply Import'),cancel=make('button','Cancel');apply.type=cancel.type='button';apply.className='btn btn-primary';cancel.className='btn btn-ghost';apply.disabled=!data.eligible;
        cancel.onclick=()=>dialog.close();apply.onclick=()=>{if((Object.keys(editor.value.lines||{}).length||editor.value.costing)&&!confirm('Apply this reviewed import to the working BOM? This replaces or adds to the selected mode only. Nothing is saved until Save Metadata.'))return;editor.value=clone(data.production);dialog.close();editor.changed();};
        actions.append(apply,cancel);dialog.append(actions);dialog.addEventListener('close',()=>dialog.remove());dialog.addEventListener('click',e=>{if(e.target===dialog){const b=dialog.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)dialog.close();}});document.body.append(dialog);dialog.showModal();
      }catch(error){status.textContent=error.message;}
    };
    // Existing fixed navigation is retained; measure its real viewport footprint.
    const nav=document.querySelector('.mobile-bottom-nav');if(nav){const measure=()=>{if(!scope.isConnected)return;scope.style.setProperty('--bom-nav-clearance',getComputedStyle(nav).position==='fixed'?`${Math.max(0,innerHeight-nav.getBoundingClientRect().top)}px`:'0px');};measure();}
  }catch(error){if(generation===editor.renderGeneration)box.textContent=error.message;}
}
