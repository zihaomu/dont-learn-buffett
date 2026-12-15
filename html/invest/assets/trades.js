(() => {
  const form = document.getElementById('stock-filter');
  const count = document.getElementById('stock-count');
  const groups = [...document.querySelectorAll('.stock-company')];
  const filters = ['q', 'year', 'letter', 'side', 'who'];
  const compact = text => text.toLowerCase().replace(/[\s·’'\-]/g, '');

  function apply(updateUrl) {
    const values = Object.fromEntries(new FormData(form));
    const query = compact(values.q);
    let rows = 0, companies = 0;
    for (const group of groups) {
      const match = compact(group.dataset.name).includes(query);
      let hits = 0;
      for (const row of group.querySelectorAll('.stock-row')) {
        row.hidden = Boolean(!match ||
          (values.year && !row.dataset.years.split(' ').includes(values.year)) ||
          (values.letter && !row.dataset.letters.split(' ').includes(values.letter)) ||
          (values.side && row.dataset.side !== values.side) ||
          (values.who && row.dataset.who !== values.who));
        if (!row.hidden) hits++;
      }
      group.hidden = hits === 0;
      if (hits) companies++;
      rows += hits;
    }
    count.textContent = rows ? `${companies} 组投资 · ${rows} 条记录` : '这个组合没有已整理的记录。试试清空筛选。';
    if (updateUrl && location.protocol !== 'file:') {
      const url = new URL(location.href);
      url.search = '';
      url.hash = '';
      for (const key of filters) if (values[key]) url.searchParams.set(key, values[key]);
      history.replaceState(null, '', url);
    }
  }

  function restore() {
    const params = new URLSearchParams(location.search);
    const target = document.getElementById(location.hash.slice(1));
    // A company or trade deep link always shows the full sequence, even after filtering.
    const full = target?.matches('.stock-company, .stock-row');
    for (const key of filters) {
      const input = form.elements[key];
      if (input.type === 'checkbox') {
        input.checked = !full && params.get(key) === input.value;
        continue;
      }
      input.value = full ? '' : (params.get(key) || '');
      if (input.selectedIndex === -1) input.selectedIndex = 0;
    }
    apply(false);
    if (full) {
      document.querySelector('.stock-bar details').open = false;
      target.scrollIntoView({behavior: 'instant'});
    }
  }

  form.hidden = false;
  form.addEventListener('input', () => apply(true));
  form.addEventListener('submit', event => { event.preventDefault(); apply(true); });
  // The reset event fires before the browser has restored the control defaults.
  form.addEventListener('reset', () => requestAnimationFrame(() => apply(true)));
  window.addEventListener('pageshow', restore);
  window.addEventListener('hashchange', restore);
  restore();

  // Keep the original links usable without JavaScript or a built-in PDF viewer.
  const reader = document.getElementById('stock-reader');
  if (!reader.showModal || navigator.pdfViewerEnabled === false) return;
  let frame = reader.querySelector('iframe');
  const choice = document.getElementById('reader-choice');
  const refs = [...document.querySelectorAll('.letter-ref a[data-letter]')];
  const rowFor = link => link.closest('.stock-row');

  function showPage(link) {
    const row = rowFor(link);
    document.getElementById('reader-title').textContent = link.dataset.letter + ' 年股东信';
    for (const key of ['fact', 'limit']) {
      document.getElementById('reader-' + key).textContent = row.querySelector('.stock-' + key).textContent;
    }
    document.getElementById('reader-actor').textContent =
      choice.selectedOptions[0].textContent + ' · ' + row.querySelector('.stock-date span').textContent;
    document.getElementById('reader-phrase').textContent = link.parentElement.querySelector('[lang=en]').textContent;
    const pdf = document.getElementById('reader-pdf');
    pdf.href = link.href;
    pdf.textContent = '另开原文 · ' + link.textContent;
    const page = link.href + '&toolbar=0&view=FitH';
    // PDF viewers can ignore fragment-only navigation within the same document.
    if (frame.src !== page) {
      const next = frame.cloneNode(false);
      next.src = page;
      frame.replaceWith(next);
      frame = next;
    }
    reader.querySelector('.reader-notes').scrollTop = 0;
  }

  function compare(link) {
    choice.replaceChildren();
    for (const ref of refs) {
      if (ref.dataset.letter !== link.dataset.letter) continue;
      const row = rowFor(ref);
      const name = row.closest('.stock-company').querySelector('h2').textContent;
      const period = row.querySelector('.stock-period').textContent;
      const action = row.querySelector('.stock-date b').textContent;
      const page = ref.hash.split('=')[1];
      choice.add(new Option(`${name} · ${period} ${action} · 第 ${page} 页`, refs.indexOf(ref), false, ref === link));
    }
    showPage(link);
    reader.showModal();
  }

  choice.addEventListener('change', () => showPage(refs[choice.value]));
  reader.addEventListener('close', () => frame.removeAttribute('src'));
  for (const ref of refs) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'compare-letter';
    button.textContent = '对照原信';
    button.addEventListener('click', () => compare(ref));
    ref.parentElement.append(button);
  }
})();
