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

export function reviewPlate(host, path, preferred, apply) {
  const dialog=(host.form || host).querySelector('[data-production-dialog]');
  const body=dialog.querySelector('[data-file-content]');
  dialog.querySelector('[data-file-close]').onclick=()=>dialog.close();
  dialog.showModal();
  if(!path){body.textContent='Select a sliced 3MF first.';return;}
  body.textContent='Reading plate metadata…';
  fetch(host.dataset.browser+'?'+new URLSearchParams({file:path})).then(r=>r.json()).then(data=>{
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
      details.append(element('p',p.printer+' · '+Math.floor(p.seconds/3600)+'h '+Math.floor(p.seconds%3600/60)+'m '+p.seconds%60+'s'+(p.weight?' · '+p.weight+' g':'')));
      details.append(element('p','Check the machine, finished quantity and allowance. Applying replaces this run’s material totals, plate and duration. Use zero additional allowance if waste is included.'));
      const choices=p.materials.map(f=>{
        const label=element('label','Slot '+f.slot+' · '+(f.vendor?f.vendor+' · ':'')+f.profile+' · '+f.color+' · '+f.grams+' g','text-break');
        const input=element('select','','form-select');
        input.add(new Option('Match to inventory',''));
        const candidates=document.createElement('optgroup');
        candidates.label='Matching colours';
        const others=document.createElement('optgroup');
        others.label='Other materials';
        for(const option of host.querySelector('[name=material_id]').options){
          if(!data.filaments[option.value])continue;
          const group=f.match.candidates.includes(option.value)?candidates:others;
          group.append(new Option(option.text, option.value));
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
      details.append(save,error,button('Apply plate to this run',()=>{
        const amounts={};
        for(const {input,grams} of choices) {
          if(!input.value){error.textContent='Match every filament before applying.';return;}
          amounts[input.value]=(amounts[input.value]||0)+Math.round(Number(grams)*1e6);
        }
        for(const id of Object.keys(amounts))amounts[id]=String(amounts[id]/1e6);
        const issue=apply(p,amounts,[...new Set(choices.map(c=>c.input.value))]);
        if(issue){error.textContent=issue;return;}
        if(remember.checked)for(const {input,key} of choices)try {
          localStorage.setItem(key,JSON.stringify({id:input.value,name:input.selectedOptions[0].text}));
        } catch {}
        dialog.close();
      }));
    };
    select.onchange();
  }).catch(e=>{body.textContent=e.message;});
}

export function productFiles(scope, editor, product) {
  const local=editor.value;
  const area=scope.querySelector('[data-attachments]');
  const inherited=product ? editor.shared?.workflow?.files||[] : [];
  function paint(){
    area.replaceChildren();
    const files=local.workflow?.files||[];
    for(const path of [...new Set([...inherited,...files])]){
      const line=element('p',(inherited.includes(path)?'Collection · ':'')+path+' ','text-break');
      if(/\.(lbrn2?|ps[db])$/i.test(path))line.append(button('Read project details',()=>inspectProject(scope,path)));
      if(files.includes(path))line.append(button('Remove link',()=>{
        local.workflow.files=files.filter(f=>f!==path);
        if(!local.workflow.files.length)delete local.workflow.files;
        if(!Object.keys(local.workflow).length)delete local.workflow;
        editor.changed(false);paint();
      }));
      area.append(line);
    }
    if(files.length<30)area.append(button('Attach production file',()=>picker(scope,path=>{
      if(files.includes(path)||inherited.includes(path))return;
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
