(() => {
  const app = document.querySelector('[data-case-id]');
  if (!app) return;
  const form = document.getElementById('decision-form');
  const reveal = document.getElementById('review');
  if (!form || !reveal) return;
  const key = `dont-learn-buffett:v1:${app.dataset.caseId}`;
  const status = document.getElementById('save-status');
  const summary = document.getElementById('saved-summary');
  const revealButton = document.getElementById('reveal-button');
  const reflection = document.getElementById('choice-reflection');
  let saved = null;
  const data = JSON.parse(document.getElementById('option-feedback').textContent);
  function displaySaved() {
    summary.hidden = false;
    const option = data[saved.choice];
    summary.textContent = `当时的选择：${option.label}\n\n依据：${saved.reason}\n\n最大风险：${saved.risk}\n\n改变决定的条件：${saved.change}`;
    revealButton.disabled = false;
  }
  function showReview(direct = false) {
    if (!direct && !saved) return;
    reveal.hidden = false;
    if (saved) {
      reflection.textContent = data[saved.choice].reflection;
      reflection.hidden = false;
    }
    document.getElementById('review-title').focus({preventScroll: true});
    reveal.scrollIntoView({behavior: 'auto', block: 'start'});
  }
  try {
    const stored = JSON.parse(localStorage.getItem(key) || 'null');
    if (stored && data[stored.choice] && ['reason', 'risk', 'change'].every(k => typeof stored[k] === 'string' && stored[k].trim())) {
      saved = stored;
      form.elements.choice.value = saved.choice;
      for (const name of ['reason', 'risk', 'change']) form.elements[name].value = saved[name];
      displaySaved();
      status.textContent = '已恢复本机上次保存的判断。复盘仍需你主动展开。';
    }
  } catch (_) { status.textContent = '本机存储不可用；仍可完成练习，本次输入只保留在当前页面。'; }
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const values = new FormData(form);
    const next = Object.fromEntries(['choice', 'reason', 'risk', 'change'].map(k => [k, String(values.get(k) || '').trim()]));
    if (!data[next.choice] || ['reason', 'risk', 'change'].some(k => !next[k])) {
      status.textContent = '请填写选择、依据、风险和改变决定的条件，空格不算作回答。';
      return;
    }
    saved = {...next, savedAt: new Date().toISOString()};
    try { localStorage.setItem(key, JSON.stringify(saved)); status.textContent = '已保存到本机。现在可以展开复盘，也可以先修改判断。'; }
    catch (_) { status.textContent = '已在当前页面保留判断；浏览器不允许本机保存。仍可展开复盘。'; }
    displaySaved();
    revealButton.focus();
  });
  form.addEventListener('input', () => {
    revealButton.disabled = true;
    status.textContent = '判断已修改，请先保存再展开复盘。';
  });
  revealButton.addEventListener('click', () => showReview());
  document.getElementById('direct-review').addEventListener('click', () => showReview(true));
  document.getElementById('clear-judgment').addEventListener('click', () => {
    try { localStorage.removeItem(key); } catch (_) {}
    saved = null; form.reset(); summary.hidden = true; revealButton.disabled = true;
    reveal.hidden = true; reflection.hidden = true;
    status.textContent = '本案例在本机保存的判断已清除。';
  });
})();

// Available on both the practice page and the standalone, static review.
(() => {
  const transfer = document.getElementById('transfer-form');
  if (transfer) {
    const key = `dont-learn-buffett:transfer:v1:${transfer.dataset.case}`;
    const field = transfer.elements.transfer;
    const feedback = document.getElementById('transfer-feedback');
    const status = document.getElementById('transfer-status');
    try {
      const answer = localStorage.getItem(key);
      if (answer) {
        field.value = answer;
        status.textContent = '已恢复上次换条件后的回答。';
      }
    } catch { status.textContent = '本机存储不可用，仍可查看提示。'; }
    function clearTransfer() {
      field.value = '';
      feedback.hidden = true;
      try {
        localStorage.removeItem(key);
        status.textContent = '已清除换条件后的回答。';
      } catch { status.textContent = '本次回答已清除，无法访问本机存储。'; }
    }
    document.getElementById('clear-transfer').addEventListener('click', clearTransfer);
    document.getElementById('clear-judgment')?.addEventListener('click', clearTransfer);
    field.addEventListener('input', () => {
      feedback.hidden = true;
      status.textContent = '查看提示时将更新本机记录。';
    });
    transfer.addEventListener('submit', event => {
      event.preventDefault();
      const answer = field.value.trim();
      if (!answer) {
        status.textContent = '请先写下你的新判断，空格不算回答。';
        field.focus();
        return;
      }
      try {
        localStorage.setItem(key, answer);
        status.textContent = '已保存到本机。';
      } catch { status.textContent = '本次回答只在当前页面保留。'; }
      feedback.hidden = false;
    });
  }
  // Following an evidence link opens its disclosure before positioning it.
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#evidence-"]');
    if (!link) return;
    const target = document.getElementById(link.hash.slice(1));
    if (target) target.open = true;
  });
})();
