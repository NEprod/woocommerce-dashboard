// Rendering never launches a file. The operator selects a file or approves a plate.
function element(tag, text, style='') {
  const node = document.createElement(tag);
  node.className = style;
  if (text) node.textContent = text;
  return node;
}
export function button(text, action) {
  const node=element('button',text,'btn btn-outline-primary text-break');
  node.type='button';
  node.onclick=action;
  return node;
}
export function picker(host, select, sliced=false) {
  const dialog=(host.form || host).querySelector('[data-production-dialog]');
  const body=dialog.querySelector('[data-file-content]');
  dialog.querySelector('[data-file-close]').onclick=()=>dialog.close();
  async function show(folder) {
    body.textContent='Reading folder…';
    try {
      const res=await fetch(host.dataset.browser+'?'+new URLSearchParams({folder}));
      const data=await res.json();
      if(!res.ok)throw Error(data.error);
      body.replaceChildren(element('p','/production-files/'+folder,'text-break'));
      if(folder)body.append(button('Up a folder',()=>show(folder.split('/').slice(0,-1).join('/'))));
      const search=element('input','','form-control');
      search.type='search'; search.placeholder='Filter this folder'; search.setAttribute('aria-label',search.placeholder);
      if(!sliced)body.append(element('p','Link LightBurn (.lbrn or .lbrn2), Illustrator (.ai), Photoshop (.psd or .psb) and other production files. Reading project details is optional.','field-helper'));
      const list=element('div','','workshop-form');
      body.append(search,list);
      search.oninput=()=>{
        list.replaceChildren();
        for(const entry of data.entries) {
          if(!entry.name.toLowerCase().includes(search.value.toLowerCase()))continue;
          if(sliced&&!entry.folder&&!/\.(3mf|gcode)$/i.test(entry.name))continue;
          list.append(button((entry.folder?'Folder · ':'')+entry.name,()=>{
            if(entry.folder)return show(entry.path);
            select(entry.path);dialog.close();
          }));
        }
        if(!list.children.length)list.textContent='No matching production files.';
      };
      search.oninput();
    } catch(e) {body.textContent=e.message;}
  }
  dialog.showModal();show('');
}

function runReview(host, details, plate, current) {
  const profiles=JSON.parse(host.dataset.machines).filter(m=>m.methods.includes('3D Printing'));
  const model=text=>text.toLowerCase().trim().replace(/^(bambu( lab)?|bbl)\s+/,'').replace(/\s+/g,' ');
  const sameModel=m=>!!model(plate.printer) && model(m.model)===model(plate.printer);
  const matching=profiles.filter(m=>sameModel(m) && (!plate.nozzle ||
    Number(m.nozzle)===Number(plate.nozzle)));
  const printer=element('select','','form-select');
  printer.add(new Option('Choose a printer',''));
  for(const m of profiles) printer.add(new Option(m.label, m.id));
  printer.value=current.machine || '';
  if(!current.machine && matching.length===1 && plate.nozzle && matching[0].nozzle)
    printer.value=matching[0].id;
  const status=element('p');
  function explain(){
    const m=profiles.find(m=>String(m.id)===printer.value);
    let message='Choose a printer manually.';
    if(!m && matching.length>1) message='Several profiles match. Choose the physical printer.';
    if(m){
      if(plate.printer && !sameModel(m)) message='Printer model differs from the slice. Check before applying.';
      else if(plate.nozzle && m.nozzle && Number(m.nozzle)!==Number(plate.nozzle))
        message='Nozzle differs from the slice. Check before applying.';
      else if(!plate.printer || !plate.nozzle || !m.nozzle) message='Model or nozzle unverified. Check the printer profile.';
      else message='Model and nozzle match. Confirm the physical printer.';
    }
    status.className=message.startsWith('Model and')?'field-helper':'alert alert-warning';
    status.textContent=message;
  }
  printer.onchange=explain;
  explain();
  const pieces=element('input','','form-control');
  // Keep the modal input out of the surrounding component form's validation.
  pieces.setAttribute('form','');
  pieces.type='number';pieces.min='1';pieces.max='1000000';pieces.required=true;
  pieces.value=current.pieces || 1;
  const grid=element('div','','workshop-fields');
  for(const [name,input] of [['Printer profile',printer],['Finished pieces per run',pieces]]){
    const label=element('label',name);
    label.append(input);grid.append(label);
  }
  details.append(grid,status);
  if(plate.object_count){
    details.append(element('p',plate.object_count+' objects on this plate. One finished piece may contain several objects.','field-helper'));
    if(plate.object_count<=1000000) details.append(button('Use object count for finished pieces',()=>{
      pieces.value=plate.object_count;pieces.dispatchEvent(new Event('input',{bubbles:true}));
    }));
  }
  return {printer,pieces};
}

function showEstimate(host, details, payload){
  const output=element('div','','text-break');
  output.setAttribute('aria-live','polite');
  details.append(output);
  let timer, version=0;
  function refresh(){
    clearTimeout(timer);
    const request=++version;
    const body=payload();
    if(!body){output.textContent='Match every filament to estimate the run.';return;}
    output.textContent='Estimating…';
    timer=setTimeout(async()=>{
      try {
        const response=await fetch(host.dataset.runPreview,{method:'POST',
          headers:{'Content-Type':'application/json','X-CSRFToken':host.form.elements.csrf_token?.value||''},
          body:JSON.stringify(body)});
        const result=await response.json();
        if(request!==version)return;
        if(!response.ok)throw Error(result.error || 'Estimate unavailable.');
        const parts=[];
        for(const [key,name] of [['material','Material'],['allowance','Allowance ('+result.percent+'%)'],['electricity','Electricity']])
          if(result[key]!=null)parts.push(name+' £'+result[key]);
        output.replaceChildren(element('strong',result.total!=null?
          'Estimated £'+result.total+' per run · £'+result.piece+' per piece':'Incomplete estimate'),
          element('p',parts.join(' · ')));
        if(result.extra!=null)output.append(element('p','With £'+result.extra+' machine time added · £'+result.adjusted+' per piece (preview only)'));
        for(const message of result.warnings)output.append(element('p',message,'field-helper'));
      }catch(e){if(request===version)output.textContent=e.message;}
    },200);
  }
  details.oninput=refresh;
  details.onchange=refresh;
  refresh();
}

export function reviewPlate(host, path, preferred, apply, current, previous) {
  const dialog=(host.form || host).querySelector('[data-production-dialog]');
  const body=dialog.querySelector('[data-file-content]');
  dialog.querySelector('[data-file-close]').onclick=()=>dialog.close();
  if(!dialog.open)dialog.showModal();
  const ticket=Symbol();
  body.review=ticket;
  dialog.onclose=()=>{body.review=null;};
  if(!path){body.textContent='Select a sliced 3MF first.';return;}
  body.textContent='Reading plate metadata…';
  fetch(host.dataset.browser+'?'+new URLSearchParams({file:path})).then(r=>r.json()).then(data=>{
    if(body.review!==ticket || !dialog.open)return;
    if(data.error)throw Error(data.error);
    const select=element('select','','form-select');
    select.setAttribute('aria-label','Plate to import');
    select.add(new Option('Choose a plate',''));
    for(const p of data.plates)select.add(new Option('Plate '+p.index+' · '+p.objects.join(', '),p.index));
    select.value=preferred || (data.plates.length===1?data.plates[0].index:'');
    const details=element('div','','workshop-form');
    body.replaceChildren(element('p',path,'text-break'),select,details);
    select.onchange=()=>{
      details.replaceChildren();
      const p=data.plates.find(x=>x.index===select.value);
      if(!p){details.textContent='Select the plate to review.';return;}
      details.oninput=details.onchange=null;
      if(previous && previous!==data.revision)
        details.append(element('p','The sliced file has changed. Review the new plate before applying.','alert alert-warning'));
      details.append(element('p',(p.printer||'Printer unknown')+(p.nozzle?' · '+p.nozzle+' mm nozzle':'')+' · '+Math.floor(p.seconds/3600)+'h '+Math.floor(p.seconds%3600/60)+'m '+p.seconds%60+'s'+(p.weight?' · '+p.weight+' g':'')));
      details.append(element('p','Applying updates the printer, finished pieces, material totals, plate and duration. Check the allowance to avoid counting waste twice.'));
      if(current.duration)details.append(element('p','Current run · '+current.duration+' min · '+current.pieces+' pieces · '+current.materials,'text-break'));
      const {printer,pieces}=runReview(host,details,p,current);
      const choices=p.materials.map(f=>{
        const label=element('label','Slot '+f.slot+' · '+(f.vendor?f.vendor+' · ':'')+f.profile+' · '+f.color+' · '+f.grams+' g','text-break');
        const input=element('select','','form-select');
        input.add(new Option('Match to inventory',''));
        const candidates=document.createElement('optgroup');
        candidates.label='Matching colours';
        const others=document.createElement('optgroup');
        others.label='Other materials';
        for(const option of data.choices){
          const group=f.match.candidates.includes(option.id)?candidates:others;
          group.append(new Option(option.name+' ('+option.unit+')',option.id));
        }
        if(candidates.children.length)input.append(candidates);
        if(others.children.length)input.append(others);
        const key=JSON.stringify(['tlc-filament',f.vendor||'',f.profile,f.color]);
        const source=f.identity;
        const compatible=(record,id)=>record && !f.match.blocked.includes(id) && !source.conflict && !record.conflict &&
          (!record.polymer || !source.polymer || record.polymer===source.polymer) &&
          (!record.hex || !source.hex || record.hex===source.hex || record.aliases.includes(source.hex));
        let status=f.match.status;
        input.value=f.match.id;
        try {
          const old=JSON.parse(localStorage.getItem(key));
          if(old && old.id===f.match.id && compatible(data.filaments[old.id],old.id) &&
             Array.from(input.options).some(o=>o.value===old.id&&o.text===old.name)){
            input.value=old.id;
            status='remembered';
          }
        } catch {}
        const initial=input.value;
        const badge=element('span');
        const display=()=>{
          const selected=data.filaments[input.value];
          let state=status;
          if(!input.value)state=status==='ambiguous'?'ambiguous':(source.conflict||f.match.blocked.length)?'mismatch':'missing';
          else if(!compatible(selected,input.value))state='conflict';
          else if(input.value!==initial)state='manual';
          const texts={
            exact:'Exact match · material, range and HEX',
            suggested:'Suggested match · check range ('+(selected?.series||'unknown')+')',
            alternative:'Suggested match · alternative HEX',
            remembered:'Remembered match',
            ambiguous:'Multiple matches · choose manually',
            missing:'Manual selection required',
            manual:'Manually selected',
            mismatch:'Check brand, range and colour · choose manually',
            conflict:'Check selection · material, brand, range or HEX differs'
          };
          badge.className='status-badge '+(['exact','remembered','manual'].includes(state)?'status-healthy':'status-issues');
          badge.textContent=texts[state]+(input.value===f.match.id && f.match.brand_match?' · Brand matched':'');
        };
        input.onchange=display;
        display();
        label.append(input,badge);details.append(label);
        return {input,key,grams:f.grams};
      });
      const remember=element('input');remember.type='checkbox';
      const save=element('label','','workshop-check');save.append(remember,' Remember matches on this browser');
      const error=element('p','','field-error');error.setAttribute('role','alert');
      const add=element('a','Add material from a preset (new tab)');
      add.href=host.dataset.newFilament;add.target='_blank';add.rel='noopener';
      const links=element('div','','workshop-actions');
      links.append(add,button('Refresh matches',()=>{
        reviewPlate(host,path,p.index,apply,{...current,machine:printer.value,pieces:pieces.value},data.revision);
      }));
      details.append(links,element('small','Refreshing checks the file again and resets filament choices.'));
      function payload(){
        const amounts={};
        for(const {input,grams} of choices) {
          if(!input.value)return null;
          amounts[input.value]=(amounts[input.value]||0)+Math.round(Number(grams)*1e6);
        }
        for(const id of Object.keys(amounts))amounts[id]=String(amounts[id]/1e6);
        return {amounts,machine:printer.value,pieces:pieces.value,minutes:p.minutes,allowance:current.allowance};
      }
      showEstimate(host,details,payload);
      const accept=button('Apply plate to this run',async()=>{
        if(current.machine && !printer.value){error.textContent='Select a replacement for the existing printer.';return;}
        if(!pieces.reportValidity())return;
        const run=payload();
        if(!run){error.textContent='Match every filament before applying.';return;}
        accept.disabled=true;
        try{
          const response=await fetch(host.dataset.browser+'?'+new URLSearchParams({file:path,verify:data.revision}));
          const check=await response.json();
          if(!check.unchanged)throw Error(check.error||'The file changed. Refresh matches before applying.');
        }catch(e){error.textContent=e.message;return;}
        finally{accept.disabled=false;}
        if(!dialog.open||!accept.isConnected||body.review!==ticket||JSON.stringify(payload())!==JSON.stringify(run))return;
        for(const line of host.querySelectorAll('[name=material_id]')){
          for(const option of data.choices){
            if(!run.amounts[option.id]||Array.from(line.options).some(o=>o.value===option.id))continue;
            const entry=new Option(option.name+' ('+option.unit+')',option.id);
            const info=data.filaments?.[option.id];
            if(info && !info.conflict)entry.dataset.description=[info.polymer,info.series,info.hex].filter(Boolean).join(' · ');
            entry.dataset.unit=option.unit;line.add(entry);
          }
        }
        const issue=apply({...p,machine:run.machine,pieces:run.pieces,revision:data.revision},run.amounts,[...new Set(choices.map(c=>c.input.value))]);
        if(issue){error.textContent=issue;return;}
        if(remember.checked)for(const {input,key} of choices)try {
          localStorage.setItem(key,JSON.stringify({id:input.value,name:input.selectedOptions[0].text}));
        } catch {}
        dialog.close();
      });
      details.append(save,error,accept);
    };
    select.onchange();
  }).catch(e=>{if(body.review===ticket)body.textContent=e.message;});
}

export function productFiles(scope, editor, product) {
  const local=editor.value;
  const area=scope.querySelector('[data-attachments]');
  const inherited=product ? editor.shared?.workflow?.files||[] : [];
  function paint(){
    area.replaceChildren();
    const files=local.workflow?.files||[];
    for(const path of [...new Set([...inherited,...files])]){
      const line=element('div','','workshop-actions');
      const source=inherited.includes(path)||!product?'Collection':'Product';
      const type=/[.]lbrn2?$/i.test(path)?'LightBurn':/[.]ai$/i.test(path)?'Illustrator':/[.]ps[db]$/i.test(path)?'Photoshop':'';
      line.append(element('span',[source,type,path].filter(Boolean).join(' · '),'text-break'));
      if(/\.(lbrn2?|ps[db])$/i.test(path))line.append(button('Read project details',()=>inspectProject(scope,path)));
      if(files.includes(path))line.append(button('Remove link',()=>{
        local.workflow.files=files.filter(f=>f!==path);
        if(!local.workflow.files.length)delete local.workflow.files;
        if(!Object.keys(local.workflow).length)delete local.workflow;
        editor.changed(false);paint();
      }));
      area.append(line);
    }
    if(product)area.prepend(element('p','Attach artwork or machine files to this product even without a component. Collection links are shared.','field-helper'));
    if(files.length<30)area.append(button('Attach production file',()=>picker(scope,path=>{
      if(files.includes(path)||inherited.includes(path)){
        area.prepend(element('p','Already linked · '+path,'alert alert-warning text-break'));
        return;
      }
      local.workflow??={}; local.workflow.files=[...files,path];editor.changed(false);paint();
    })));
  }
  paint();
}

export function inspectProject(host,path,apply) {
  const dialog=(host.form||host).querySelector('[data-production-dialog]');
  const body=dialog.querySelector('[data-file-content]');
  dialog.querySelector('[data-file-close]').onclick=()=>dialog.close();
  dialog.showModal();
  body.textContent='Reading project details…';
  fetch(host.dataset.browser+'?'+new URLSearchParams({project:path})).then(r=>r.json()).then(data=>{
    if(data.error)throw Error(data.error);
    body.replaceChildren(element('h3',data.title));
    for(const text of data.lines)body.append(element('p',text,'text-break'));
    if(apply&&(data.minutes||data.pieces)){
      body.append(element('p','Check material totals and machine after applying. Material and thickness are for reference only.'));
      body.append(button('Apply '+[data.minutes&&'minutes',data.pieces&&'pieces'].filter(Boolean).join(' and '),()=>{
        apply(data);dialog.close();
      }));
    }
  }).catch(e=>{body.textContent=e.message;});
}
