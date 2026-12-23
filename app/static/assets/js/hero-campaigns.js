/* Local progressive preview only; saving and validation remain server-owned. */
(() => {
  const form = document.querySelector('[data-hero-editor]');
  if (!form) return;
  let dirty = false;
  const previews = [...form.querySelectorAll('.hero-preview')];
  const savedImages = previews.map(p => p.querySelector('img')?.getAttribute('src') || '');
  const uploads = {};
  let recommendation = null;
  let lookup = 0;
  function occasionVisibility() {
    const linked = !!form.elements.occasion_id.value;
    form.querySelector('[data-custom-occasion]').hidden = linked;
    form.querySelector('[data-occasion-planner]').hidden = !linked;
  }
  async function loadRecommendation(prefill = false) {
    const key = form.elements.occasion_id.value;
    const year = form.elements.occasion_year.value;
    const sequence = ++lookup;
    recommendation = null;
    form.elements.recommendation_digest.value = '';
    form.elements.date_review.checked = false;
    form.elements.confirm_unverified.checked = false;
    occasionVisibility();
    if (!key) return;
    const message = form.querySelector('[data-recommendation-text]');
    message.textContent = 'Loading local recommendation…';
    try {
      const url = new URL(form.dataset.recommendationUrl, location.origin);
      url.searchParams.set('occasion',key); url.searchParams.set('year',year);
      const response = await fetch(url,{credentials:'same-origin',headers:{Accept:'application/json'}});
      if (!response.ok) throw new Error('Unavailable');
      const rec = await response.json();
      if (sequence !== lookup) return;
      recommendation = rec;
      form.elements.recommendation_digest.value = rec.digest;
      message.textContent = `${rec.label} · ${rec.status} · event ${rec.anchor || 'unconfirmed'} · recommended ${rec.start || 'unconfirmed'} → ${rec.end || 'unconfirmed'}. ${rec.moving ? 'Approve each year separately.' : 'Saved month/day dates repeat annually.'}`;
      if (prefill) applyRecommendation();
    } catch (error) {
      if (sequence === lookup) message.textContent = 'Recommendation unavailable. Retry loading before approving dates. Saved dates have not changed.';
    }
  }
  function applyRecommendation() {
    if (!recommendation) return;
    if (!recommendation.start || !recommendation.end) {
      form.querySelector('[data-recommendation-text]').textContent += ' Enter confirmed dates manually, or configure the school / organiser date in settings.';
      return;
    }
    form.elements.occasion_start.value = recommendation.start;
    form.elements.occasion_end.value = recommendation.end;
    form.elements.date_review.checked = false;
    dirty = true;
  }
  form.elements.occasion_id.addEventListener('change', () => loadRecommendation(form.dataset.existing === 'no'));
  form.elements.occasion_year.addEventListener('change', () => loadRecommendation(false));
  form.querySelector('[data-load-recommendation]').addEventListener('click', () => loadRecommendation(false));
  form.querySelector('[data-apply-recommendation]').addEventListener('click', async () => {
    if (!recommendation) await loadRecommendation(false);
    applyRecommendation();
  });
  form.addEventListener('input', event => {
    if (['occasion_start','occasion_end'].includes(event.target.name)) form.elements.date_review.checked = false;
  });
  form.querySelector('[data-build-link]').onclick=()=>{
    const type=form.querySelector('[data-link-type]').value;
    const value=form.querySelector('[data-link-handle]').value.trim();
    const message=form.querySelector('[data-link-message]');
    const handle=value.replace(new RegExp('^/'+type+'/'),'');
    if(!/^[a-z0-9][a-z0-9-]*$/i.test(handle)){
      message.textContent='Enter a handle or /'+type+'/handle path for the selected type.';
      return;
    }
    form.elements.cta_url.value='/'+type+'/'+handle;
    form.elements.cta_url.dispatchEvent(new Event('input',{bubbles:true}));
    message.textContent='Destination updated. Check the button text below.';
  };
  function refresh() {
    form.querySelector('[data-scheduled-options]').hidden=form.elements.kind.value==='fallback';
    form.querySelectorAll('[data-hero-type]').forEach(p => { p.hidden = p.dataset.heroType !== form.elements.kind.value; });
    form.querySelectorAll('[data-hero-copy]').forEach(node => {
      const name = node.dataset.heroCopy;
      node.textContent = form.elements[name].value;
      node.hidden = name !== 'heading' && !node.textContent;
    });
    previews.forEach((preview, i) => {
      const remove = form.elements.remove_mobile?.checked;
      const desktop = uploads.desktop || savedImages[0];
      const src = i === 0 ? desktop : uploads.mobile || (!remove && form.elements.remove_mobile ? savedImages[1] : desktop);
      let img = preview.querySelector('img');
      if (src && !img) { img = document.createElement('img'); preview.prepend(img); }
      if (img) { img.dataset.focus=form.elements[i?'mobile_focus':'desktop_focus'].value; img.hidden = !src; if (src) img.src = src; img.alt = form.elements.alt.value; }
    });
  }
  form.addEventListener('input', () => { dirty = true; refresh(); });
  ['desktop', 'mobile'].forEach(name => form.elements[name].addEventListener('change', () => {
    if (uploads[name]) URL.revokeObjectURL(uploads[name]);
    uploads[name] = form.elements[name].files[0] ? URL.createObjectURL(form.elements[name].files[0]) : '';
    dirty = true; refresh();
  }));
  form.addEventListener('submit', () => { dirty = false; });
  window.addEventListener('beforeunload', event => { if (dirty) { event.preventDefault(); event.returnValue = ''; } });
  refresh();
  occasionVisibility();
})();
