for (const panel of document.querySelectorAll('[data-library-picker]')) {
  const input = panel.querySelector('[data-lookup-workshop]');
  const output = panel.querySelector('[data-lookup-result]');
  const choices = panel.querySelector('[data-lookup-choices]');
  const materials = panel.dataset.materials === 'yes';
  let generation = 0;
  function include(item) {
    const targets = materials ? [...document.querySelectorAll('[data-recipe-line] select[name=material_id]')]
      : [...document.querySelectorAll('[data-bom-rows=inventory] select[name=item_id]'),
         ...document.querySelector('template[data-row-template=inventory]').content.querySelectorAll('select[name=item_id]')];
    for (const target of targets) {
      if ([...target.options].some(o=>o.value===String(item.id))) continue;
      const option = new Option(item.name+' · '+item.barcode+' ('+item.unit+')', String(item.id));
      if(materials)option.dataset.description=[item.brand,item.colour].filter(Boolean).join(' · ');
      option.dataset.unit=item.unit;
      option.dataset.kind=item.kind;
      target.add(option);
    }
    output.textContent=item.name+' is available. Choose it in the '+(materials?'raw material list.':'inventory row editor.');
  }
  async function lookup() {
    const version=++generation;
    choices.replaceChildren();
    output.textContent='Searching active stock…';
    try {
      const params=new URLSearchParams({q:input.value, materials:panel.dataset.materials});
      const response=await fetch(panel.dataset.url+'?'+params,{credentials:'same-origin'});
      if (!response.ok) throw new Error();
      const data=await response.json();
      if (generation!==version) return;
      output.textContent=data.more?'Showing the first 30 matches. Refine the search.':
        data.items.length?'Choose a record to make it available.':'No matching active items.';
      for (const item of data.items) {
        const button=document.createElement('button');
        button.type='button';
        button.className='btn btn-outline-primary';
        button.textContent=[item.name,item.brand,item.colour,item.barcode,item.balance+' '+item.unit].filter(Boolean).join(' · ');
        button.addEventListener('click',()=>include(item));
        choices.append(button);
      }
    } catch {
      if (version===generation) output.textContent='Search unavailable. Your entries have been kept.';
    }
  }
  input.addEventListener('input',()=>{generation++;choices.replaceChildren();output.textContent='';});
  input.addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();lookup();}});
  panel.querySelector('[data-find-workshop]').addEventListener('click',lookup);
}
