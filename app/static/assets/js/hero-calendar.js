(() => {
  const form=document.querySelector('[data-move-form]');
  if(!form)return;
  const {campaign,start,confirm}=form.elements;
  const status=form.querySelector('[data-move-review]');
  function review(){
    confirm.checked=false;
    const from=campaign.selectedOptions[0]?.dataset.date;
    status.textContent=from && start.value ? 'Start moves from '+from+' to '+start.value+'. Check overlapping campaigns before confirming.' : '';
  }
  function select(id,date){
    campaign.value=id;
    start.value=date||'';
    review();
    start.focus();
  }
  campaign.addEventListener('change',review);
  start.addEventListener('input',review);
  let dragged;
  for(const control of document.querySelectorAll('[data-move-id]')){
    control.onclick=()=>select(control.dataset.moveId);
    control.ondragstart=e=>{
      dragged=control.dataset.moveId;
      e.dataTransfer.setData('text/plain',dragged);
    };
    control.ondragend=()=>{dragged=null;};
  }
  for(const day of document.querySelectorAll('[data-drop-date]')){
    day.ondragover=e=>{if(dragged)e.preventDefault();};
    day.ondrop=e=>{
      if(!dragged)return;
      e.preventDefault();
      select(dragged,day.dataset.dropDate);
      dragged=null;
    };
  }
})();
