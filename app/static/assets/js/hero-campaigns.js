/* Local progressive preview only; saving and validation remain server-owned. */
(() => {
  const form = document.querySelector('[data-hero-editor]');
  if (!form) return;
  let dirty = false;
  const previews = [...form.querySelectorAll('.hero-preview')];
  const savedImages = previews.map(p => p.querySelector('img')?.getAttribute('src') || '');
  const uploads = {};
  function refresh() {
    form.querySelectorAll('[data-hero-type]').forEach(p => { p.hidden = p.dataset.heroType !== form.elements.kind.value; });
    form.querySelectorAll('[data-hero-copy]').forEach(node => {
      const name = node.dataset.heroCopy;
      node.textContent = form.elements[name].value;
      node.hidden = name !== 'heading' && !node.textContent;
    });
    previews.forEach((preview, i) => {
      const remove = form.elements.remove_mobile?.checked;
      const desktop = uploads.desktop || savedImages[0];
      const src = i === 0 ? desktop : uploads.mobile || (!remove && savedImages[1] !== savedImages[0] ? savedImages[1] : desktop);
      let img = preview.querySelector('img');
      if (src && !img) { img = document.createElement('img'); preview.prepend(img); }
      if (img) { img.hidden = !src; if (src) img.src = src; img.alt = form.elements.alt.value; }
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
})();
