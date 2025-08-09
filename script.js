(function () {
  const STORAGE_KEY = "gravitation_worksheet_v1";

  const qs = (sel, ctx = document) => ctx.querySelector(sel);
  const qsa = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));

  const yearEl = qs('#year');
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());

  // Elements
  const pdfMissing = qs('#pdf-missing');
  const pdfFrame = qs('#pdf-frame');
  const responseForm = qs('#response-form');
  const saveBtn = qs('#save-btn');
  const downloadBtn = qs('#download-btn');
  const printBtn = qs('#print-btn');
  const clearBtn = qs('#clear-btn');
  const imageUpload = qs('#imageUpload');
  const imagePreview = qs('#imagePreview');

  // PDF existence check using HEAD request
  async function checkPdfExists() {
    try {
      const res = await fetch('Gravitation.pdf', { method: 'HEAD' });
      const ok = res.ok && (res.headers.get('content-type') || '').includes('pdf');
      if (!ok) throw new Error('not pdf or not ok');
      pdfMissing?.classList.add('hidden');
    } catch (e) {
      pdfMissing?.classList.remove('hidden');
    }
  }
  checkPdfExists();

  // Restore from localStorage
  function restore() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (!saved) return;
      const data = JSON.parse(saved);
      for (const [name, value] of Object.entries(data.fields || {})) {
        const input = responseForm.elements.namedItem(name);
        if (input && 'value' in input) {
          input.value = value;
        }
      }
      if (Array.isArray(data.images) && imagePreview) {
        data.images.forEach(addImageThumb);
      }
    } catch (_) {}
  }

  function collectData() {
    const fields = {};
    qsa('input[name], textarea[name]', responseForm).forEach((el) => {
      fields[el.name] = el.value;
    });
    const images = qsa('.thumb img', imagePreview).map(img => img.src);
    return { fields, images, savedAt: new Date().toISOString() };
  }

  function save() {
    const data = collectData();
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
    saveBtn?.classList.add('saved');
    setTimeout(() => saveBtn?.classList.remove('saved'), 700);
  }

  function downloadTxt() {
    const data = collectData();
    const name = data.fields.studentName || 'student';
    const lines = [];
    lines.push(`# Gravitation – Response`);
    lines.push(`Name: ${data.fields.studentName || ''}`);
    lines.push(`Class/Section: ${data.fields.classSection || ''}`);
    lines.push(`Email: ${data.fields.email || ''}`);
    lines.push('');
    lines.push('Solution:');
    lines.push(data.fields.solution || '');
    lines.push('');
    if (data.images.length) {
      lines.push(`Attached images (base64):`);
      data.images.forEach((src, i) => lines.push(`Image ${i + 1}: ${src.substring(0, 80)}...`));
    }
    const blob = new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `${name.replace(/[^a-z0-9-_]+/gi, '_')}_gravitation_response.txt`;
    document.body.appendChild(a);
    a.click();
    URL.revokeObjectURL(a.href);
    a.remove();
  }

  function clearAll() {
    if (!confirm('Clear all fields and images?')) return;
    localStorage.removeItem(STORAGE_KEY);
    responseForm.reset();
    imagePreview.innerHTML = '';
  }

  function addImageThumb(dataUrl) {
    const wrapper = document.createElement('div');
    wrapper.className = 'thumb';
    const img = document.createElement('img');
    img.alt = 'Attachment preview';
    img.src = dataUrl;
    const removeBtn = document.createElement('button');
    removeBtn.className = 'btn danger ghost';
    removeBtn.type = 'button';
    removeBtn.textContent = 'Remove';
    removeBtn.addEventListener('click', () => {
      wrapper.remove();
      save();
    });
    wrapper.appendChild(img);
    wrapper.appendChild(removeBtn);
    imagePreview?.appendChild(wrapper);
  }

  async function handleImageUpload(files) {
    for (const file of files) {
      if (!file.type.startsWith('image/')) continue;
      const dataUrl = await fileToDataUrl(file);
      addImageThumb(dataUrl);
    }
    save();
  }

  function fileToDataUrl(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result));
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
  }

  // Events
  responseForm?.addEventListener('input', () => {
    // debounce save
    if (save._t) clearTimeout(save._t);
    save._t = setTimeout(save, 400);
  });
  saveBtn?.addEventListener('click', (e) => { e.preventDefault(); save(); });
  downloadBtn?.addEventListener('click', (e) => { e.preventDefault(); downloadTxt(); });
  printBtn?.addEventListener('click', (e) => { e.preventDefault(); window.print(); });
  clearBtn?.addEventListener('click', (e) => { e.preventDefault(); clearAll(); });
  imageUpload?.addEventListener('change', (e) => handleImageUpload(e.target.files || []));

  restore();
})();