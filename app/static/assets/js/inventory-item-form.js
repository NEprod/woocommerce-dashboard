// Presentation and read-only previews only. No auto-save or stock requests.
import {batchMaterial} from './recipe-quantity.mjs';
const form=document.querySelector('[data-inventory-item-form]');
if(form) {
  const recipeLines=form.querySelectorAll('[data-recipe-line]');
  function recipeTotals(){
    if (form.elements.recipe_quantity_basis?.value === 'batch') return;
    for(const line of recipeLines){
      const quantity=line.querySelector('[name="material_qty"]').value.trim();
      const unit=line.querySelector('[name="material_unit"]').value;
      const original=JSON.parse(line.dataset.recipeOriginal);
      const total=batchMaterial(quantity, form.elements.namedItem('yield_qty').value.trim(), unit,
        original.material===line.querySelector('[name="material_id"]').value?original:{});
      line.querySelector('[data-recipe-total]').textContent=total===null?
        'Enter a positive per-component quantity, whole batch yield and recipe unit.':`Total expected batch material: ${total} ${unit}`;
    }
  }
  if(recipeLines.length){form.addEventListener('input',recipeTotals);form.addEventListener('change',recipeTotals);recipeTotals();}
  const value=name=>form.elements.namedItem(name)?.value||'';
  const photo=form.querySelector('[data-image-upload]'), preview=form.querySelector('[data-image-preview]'), status=form.querySelector('[data-image-status]');
  const original=preview.getAttribute('src');let objectUrl;
  function release(){if(objectUrl)URL.revokeObjectURL(objectUrl);objectUrl=undefined;}
  function restore(){if(original){preview.src=original;preview.hidden=false;}else{preview.removeAttribute('src');preview.hidden=true;}}
  photo.addEventListener('change',()=>{
    release();photo.setCustomValidity('');status.textContent='';const file=photo.files[0];if(!file){restore();return;}
    if(file.size>25*1024*1024){status.textContent='Original image exceeds 25 MB. Choose a smaller photograph.';photo.setCustomValidity(status.textContent);restore();return;}
    const allowed=['image/jpeg','image/png','image/webp',...(photo.accept.includes('image/heic')?['image/heic','image/heif']:[])];
    if(file.type&&!allowed.includes(file.type)){status.textContent='Unsupported image format. Use one of the types listed above; the server also validates actual image contents.';photo.setCustomValidity(status.textContent);restore();return;}
    objectUrl=URL.createObjectURL(file);preview.src=objectUrl;preview.hidden=false;
    status.textContent='Selected photograph preview. The server will optimise and validate the original when you save.';
  });
  preview.addEventListener('error',()=>{if(objectUrl&&preview.src===objectUrl){status.textContent='This browser cannot preview the selected photograph. The server will validate it when you save; unsupported or corrupt images will not replace the saved image.';preview.hidden=true;}});
  window.addEventListener('pagehide',release);
  const display=form.querySelector('[data-material-display]');
  if(display) {
    function showDetails(){
      let mode=display.value;
      if(mode==='auto') {
        const filament=['filament_type','filament_colour','spool_grams'].some(name=>value(name).trim());
        const sheet=['sheet_length','sheet_width','sheet_thickness'].some(name=>value(name).trim());
        const category=value('category').trim().toLowerCase();
        mode=filament&&sheet?'both':['filament','3d printing filament','pla','petg','abs','asa','tpu'].includes(category)?'filament':
          ['sheet','sheet stock','plywood','acrylic','wood','card stock'].includes(category)?'sheet':
          ['adhesive','adhesives','hardware','packaging','other'].includes(category)?'other':
          filament?'filament':sheet||(value('unit')||form.dataset.stockUnit)==='sheet'?'sheet':'other';
      }
      for(const group of form.querySelectorAll('[data-material-fields]'))group.hidden=mode!=='both'&&group.dataset.materialFields!==mode;
    }
    display.addEventListener('change',showDetails);form.elements.namedItem('category').addEventListener('input',showDetails);form.elements.namedItem('unit')?.addEventListener('change',showDetails);showDetails();
  }
  const cost=form.querySelector('[data-unit-cost]');
  if(cost) {
    let timer,generation=0;
    async function calculate(){
      if (!value('pack_qty').trim() && !value('pack_price').trim()) {
        cost.textContent='Enter purchase quantity and price to preview the cost per stock unit.';
        cost.title='';
        return;
      }
      const current=++generation;cost.textContent='Calculating purchase unit cost…';
      const body={pack_qty:value('pack_qty'),pack_unit:value('pack_unit'),pack_price:value('pack_price'),unit:value('unit')||form.dataset.stockUnit};
      try {
        const response=await fetch(form.dataset.costPreview,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-CSRFToken':value('csrf_token')},body:JSON.stringify(body)});
        const data=await response.json();if(current!==generation)return;
        cost.textContent=!response.ok?data.error:data.unit_cost===null?'Purchase cost is unknown — blank price is not £0.':`Purchase cost per stock unit: £${data.display_cost} per ${data.unit}.`;
        cost.title=data.unit_cost===null?'':`Unrounded unit cost: £${data.unit_cost} per ${data.unit}`;
      }catch{if(current===generation)cost.textContent='Unit-cost preview is unavailable. Saving still validates purchase quantities and compatible units.';}
    }
    for(const name of ['pack_qty','pack_unit','pack_price','unit'])form.elements.namedItem(name)?.addEventListener('input',()=>{++generation;clearTimeout(timer);timer=setTimeout(calculate,200);});
    calculate();
  }
}

// Profile selections control presentation only. Stock remains in the saved unit.
if (form?.querySelector('[data-profile]')) {
  const panel=form.querySelector('[data-profile]');
  const type=panel.querySelector('[name=profile_type]');
  const note=panel.querySelector('[data-profile-note]');
  const originalNote=note.textContent;
  const display=form.querySelector('[data-material-display]');
  const picker=panel.querySelector('[data-pick-colour]');
  const hex=panel.querySelector('[name=profile_hex]');
  const unit=form.elements.namedItem('unit');
  let unitChosen=false;
  unit?.addEventListener('change',()=>{unitChosen=true;});
  for (const name of ['supplier','category','filament_type','filament_colour']) {
    form.elements.namedItem(name)?.setAttribute('list','library-'+(name==='filament_colour'?'colour':name));
  }
  function refresh(changed=false) {
    const code=type.value;
    const sheet=['wood','acrylic','sheet'].includes(code);
    const confirm=panel.querySelector('[data-confirm-profile]');
    if(confirm) {
      confirm.hidden=code===type.dataset.original;
      if(changed)confirm.querySelector('input').checked=false;
    }
    for(const field of panel.querySelectorAll('[data-for-types]')) {
      field.hidden=!field.dataset.forTypes.split(' ').includes(code);
      field.querySelector('input').disabled=field.hidden;
    }
    const specs=panel.querySelector('[data-part-specs]');
    if(specs){
      specs.hidden=!code;
      return;
    }
    panel.querySelector('[data-swatch]').hidden=!hex || hex.disabled;
    if(!display){
      for(const name of ['category','specification']){
        const input=form.elements.namedItem(name);
        input.disabled=code!=='other_part';
        input.closest('label').hidden=input.disabled;
      }
      panel.querySelector('[data-profile-actions]').hidden=!panel.querySelector('[data-for-types] input[list]:enabled');
      const colour=panel.querySelector('[data-part-colour]');
      colour.hidden=panel.querySelector('[name=profile_colour]').disabled;
      const history=panel.querySelector('[data-saved-profile]');
      if(history)history.hidden=code!==type.dataset.original;
      note.textContent=!code ? (type.required ? 'Choose the closest type, or Other component for general details.' : 'Choose a type to add optional details.')
        : code==='adhesive' ? 'Optional details for one tube or bottle. Enter the quantity and price you buy under Purchasing.'
        : code==='magnet' ? 'For round magnets use diameter and thickness. For rectangular magnets use width, length and thickness.'
        : 'All details are optional. Fill in only what helps you identify this part.';
      return;
    }
    const help=panel.querySelector('[data-alias-help]');
    if(help)help.hidden=code!=='filament';
    note.textContent=!code?originalNote:sheet?'Use sheet stock for length, width and thickness in millimetres.':
      code==='filament'?'Record filament type, colour and spool weight in Material specifications. Temperatures are reference values only.':
      'Choose saved suggestions or enter your own values.';
    if(display) {
      if(changed && unit && !unitChosen && !form.elements.pack_qty.value && !form.elements.pack_price.value &&
         !form.elements.pack_unit.value && (sheet || code==='filament')) {
        unit.value=sheet?'sheet':'g';
        unit.dispatchEvent(new Event('input',{bubbles:true}));
      }
      display.value=sheet?'sheet':code==='filament'?'filament':'auto';
      display.dispatchEvent(new Event('change'));
    }
  }
  const details=panel.querySelector('[data-part-specs], [data-part-colour]');
  details?.addEventListener('invalid',()=>{details.open=true;},true);
  picker?.addEventListener('input',()=>{hex.value=picker.value.toUpperCase();hex.dispatchEvent(new Event('input'));});
  if(picker && hex)hex.addEventListener('input',()=>{
    if(/^#?[a-f0-9]{6}$/i.test(hex.value))picker.value='#'+hex.value.replace('#','');
  });
  type.addEventListener('change',()=>refresh(true));
  refresh();
}

const presetPanel=form?.querySelector('[data-material-presets]');
if(presetPanel){
  const field=key=>form.elements.namedItem(key);
  const choice=presetPanel.querySelector('[data-preset-choice]');
  const apply=presetPanel.querySelector('[data-fill-preset]');
  const feedback=presetPanel.querySelector('[data-preset-feedback]');
  const isNew=presetPanel.dataset.new==='yes';
  let automatic=isNew && !field('name').value;
  field('name').addEventListener('input',()=>{automatic=!field('name').value;});
  function suggestName(){
    if(!automatic)return;
    const filament=field('profile_type').value==='filament';
    const range=field('profile_range').value.trim();
    const polymer=filament?field('filament_type').value.trim():'';
    const base=polymer && range && !range.toLowerCase().includes(polymer.toLowerCase())?polymer+' '+range:range||polymer;
    const hex=field('profile_hex').value.trim();
    const colour=field(filament?'filament_colour':'profile_colour').value.trim() ||
      (/^#?[a-f0-9]{6}$/i.test(hex)?'#'+hex.replace('#','').toUpperCase():'');
    field('name').value=base && colour?(base+' - '+colour).slice(0,160):'';
  }
  for(const key of ['profile_range','filament_type','filament_colour','profile_colour','profile_type','profile_hex']){
    field(key).addEventListener('input',suggestName);
  }
  suggestName();
  apply.disabled=!choice.value;
  choice.addEventListener('change',()=>{apply.disabled=!choice.value;feedback.textContent='';});
  apply.addEventListener('click',()=>{
    if(!choice.value)return;
    const defaults=JSON.parse(choice.selectedOptions[0].dataset.defaults);
    if(!isNew && defaults.unit!==form.dataset.stockUnit)return;
    if(defaults.pack_qty && !defaults.pack_price && field('pack_price').value &&
       (Number(defaults.pack_qty)!==Number(field('pack_qty').value) ||
        defaults.pack_unit!==(field('pack_unit').value||defaults.unit))){
      feedback.textContent='This preset changes the pack size without a price. Clear the old pack price first or use a preset with a price.';
      return;
    }
    const changed=Object.entries(defaults).filter(([key,value])=>{
      const input=field(key);
      return input && input.value && input.value!==value && (key!=='unit'||input.dataset.edited);
    });
    if(changed.length){
      const diff=changed.map(([key,value])=>{
        const input=field(key);
        const label=input.labels?.[0]?.firstChild?.textContent.trim()||key;
        return label+' '+input.value+' → '+value;
      });
      if(!window.confirm('Replace these values on the form?\n'+diff.join('\n')))return;
    }
    for(const [key,value] of Object.entries(defaults)){
      const input=field(key);
      if(!input)continue;
      input.value=value;
      input.dispatchEvent(new Event('input',{bubbles:true}));
      input.dispatchEvent(new Event('change',{bubbles:true}));
    }
    suggestName();
    feedback.textContent='Preset applied to the form. Check the settings and pack price before saving.';
  });
  field('unit')?.addEventListener('change',event=>{event.target.dataset.edited='yes';});
}

if(presetPanel){
  const draft=presetPanel.querySelector('[data-draft-preset]');
  const reload=presetPanel.querySelector('[data-refresh-presets]');
  const feedback=presetPanel.querySelector('[data-preset-feedback]');
  draft.hidden=reload.hidden=false;
  draft.addEventListener('click',()=>{
    const type=form.elements.namedItem('profile_type');
    if(!type.value){
      feedback.textContent='Choose a material type to copy its settings.';
      type.focus();
      return;
    }
    // Leave the original form open. Only submit shared fields to the draft.
    const copy=document.createElement('form');
    copy.method='post';copy.action=draft.dataset.url;copy.target='_blank';copy.rel='noopener';
    const add=(name,value)=>{
      const input=document.createElement('input');
      input.type='hidden';input.name=name;input.value=value;
      copy.append(input);
    };
    add('action','draft');
    add('unit',form.elements.namedItem('unit')?.value||form.dataset.stockUnit);
    for(const input of form.querySelectorAll('[name]')){
      const key=input.name;
      if(input.disabled || ['profile_colour','profile_hex','profile_aliases'].includes(key))continue;
      if(key.startsWith('profile_') || ['csrf_token','category','filament_type','spool_grams',
         'sheet_length','sheet_width','sheet_thickness','supplier','pack_unit','pack_price','pack_qty'].includes(key))
        add(key,input.value);
    }
    document.body.append(copy);
    copy.submit();
    copy.remove();
  });
  reload.addEventListener('click',async()=>{
    reload.disabled=true;
    try{
      const response=await fetch(reload.dataset.url,{cache:'no-store'});
      if(!response.ok)throw Error();
      const {presets}=await response.json();
      const options=presets.map(p=>{
        const disabled=!!form.dataset.stockUnit && p.defaults.unit!==form.dataset.stockUnit;
        const option=new Option(p.name+' · '+p.defaults.unit+(disabled?' (different stock unit)':''),p.id);
        option.disabled=disabled;
        option.dataset.defaults=JSON.stringify(p.defaults);
        return option;
      });
      presetPanel.querySelector('[data-preset-choice]').replaceChildren(new Option('Choose a preset',''),...options);
      presetPanel.querySelector('[data-fill-preset]').disabled=true;
      feedback.textContent='Presets refreshed. Select a preset to apply it.';
    }catch{
      feedback.textContent='Could not refresh presets. Your form is unchanged.';
    }finally{reload.disabled=false;}
  });
}
