/* AbidRecon UI logic.
   Server-supplied text is always inserted with textContent — never innerHTML. */
(function () {
  'use strict';

  const tools = window.RECON_TOOLS || [];
  const results = [];
  let filter = 'all';

  const $ = (selector) => document.querySelector(selector);
  const toolGrid = $('#toolGrid');
  const resultsBox = $('#results');
  const resultsPanel = $('#console .console-output');
  const resultDock = $('#resultDock');
  const dockCount = $('#dockCount');
  const targetInput = $('#target');
  const consent = $('#consent');
  const toastBox = $('#toast');

  /* ---------------------------------------------------------- helpers */
  function toast(message, isError) {
    toastBox.textContent = message;
    toastBox.classList.toggle('error', !!isError);
    toastBox.classList.add('show');
    setTimeout(() => toastBox.classList.remove('show'), 3200);
  }

  function revealResults() {
    resultsPanel.scrollIntoView({ behavior: 'smooth', block: 'start' });
    resultsPanel.classList.remove('result-flash');
    void resultsPanel.offsetWidth;
    resultsPanel.classList.add('result-flash');
    setTimeout(() => resultsPanel.classList.remove('result-flash'), 1500);
  }

  function targetValue() {
    return (targetInput.value || '').trim();
  }

  function requireTarget() {
    if (!targetValue()) {
      $('#console').scrollIntoView({ behavior: 'smooth', block: 'start' });
      targetInput.focus({ preventScroll: true });
      toast('Enter a target first (e.g. example.com).', true);
      return false;
    }
    return true;
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function badge(className, text) {
    return el('span', 'badge ' + className, text);
  }

  function initNav() {
    const toggle = $('#navToggle');
    const links = $('#navLinks');
    if (!toggle || !links) return;
    toggle.addEventListener('click', () => {
      const open = links.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(open));
      toggle.textContent = open ? '×' : '☰';
    });
    links.addEventListener('click', (event) => {
      if (event.target.closest('a')) {
        links.classList.remove('open');
        toggle.setAttribute('aria-expanded', 'false');
        toggle.textContent = '☰';
      }
    });
  }

  /* ------------------------------------------------------- tool cards */
  function inlineResult(result) {
    const box = el('details', 'tool-inline-result');
    box.open = true;
    const summary = el('summary', 'inline-result-head');
    summary.appendChild(el('span', 'status-dot' + (result.status === 'ok' ? '' : ' error')));
    summary.appendChild(el('strong', '', 'Latest result'));
    if (result.summary) summary.appendChild(el('span', 'inline-result-summary', result.summary));
    box.appendChild(summary);
    if (result.error) box.appendChild(el('p', 'error-line', '⚠ ' + result.error));
    if (result.command) box.appendChild(el('p', 'muted', '$ ' + result.command));
    box.appendChild(el('pre', 'output', JSON.stringify(result.data || {}, null, 2)));
    if (result.raw) {
      const raw = el('details', 'inline-raw');
      raw.appendChild(el('summary', '', 'Raw output'));
      raw.appendChild(el('pre', 'output', result.raw));
      box.appendChild(raw);
    }
    return box;
  }

  function revealInlineResult(toolId) {
    const card = toolGrid.querySelector('[data-tool="' + toolId + '"]');
    const box = card && card.querySelector('.tool-inline-result');
    if (!box) return;
    // Scroll the window directly so the result is visible right under the card.
    requestAnimationFrame(() => {
      const header = document.querySelector('.site-header');
      const headerH = header ? header.getBoundingClientRect().height : 0;
      const rect = box.getBoundingClientRect();
      const top = window.scrollY + rect.top - headerH - 20;
      window.scrollTo({ top: Math.max(0, top), behavior: 'smooth' });
    });
  }

  function renderTools() {
    toolGrid.innerHTML = '';
    const visible = tools.filter((tool) => filter === 'all' || tool.category === filter);
    $('#toolCountLabel').textContent = visible.length + ' tool' + (visible.length === 1 ? '' : 's');

    visible.forEach((tool) => {
      const card = el('article', 'tool-card ' + tool.category);
      card.dataset.tool = tool.id;

      const top = el('div', 'tool-top');
      top.appendChild(el('div', 'tool-icon', tool.icon));
      top.appendChild(el('div', 'tool-name', tool.name));
      const badges = el('div', 'tool-badges');
      badges.appendChild(badge(tool.category, tool.category.toUpperCase()));
      top.appendChild(badges);

      const desc = el('p', 'tool-desc', tool.description);

      const foot = el('div', 'tool-foot');
      const link = el('a', 'tool-link', 'Setup details');
      link.href = '/setup#tool-' + encodeURIComponent(tool.id);
      const actions = el('div', 'tool-actions');
      const runBtn = el('button', 'run-btn', 'Run');
      runBtn.dataset.run = tool.id;
      actions.appendChild(runBtn);
      foot.append(link, actions);

      card.append(top, desc, foot);
      const latest = results.find((item) => item.tool === tool.id);
      if (latest) card.appendChild(inlineResult(latest));
      toolGrid.appendChild(card);
    });
  }

  /* ------------------------------------------------------------ scans */
  function updateStats() {
    $('#statDone').textContent = String(results.length);
    const findings = results.reduce((sum, r) => {
      const data = r.data || {};
      if (Array.isArray(data)) return sum + data.length;
      return sum + Object.keys(data).length;
    }, 0);
    $('#statFind').textContent = String(findings);
    $('#resultCount').textContent = results.length
      ? results.length + ' scan result' + (results.length === 1 ? '' : 's')
      : 'No scans yet.';
    if (dockCount) dockCount.textContent = String(results.length);
    if (resultDock) resultDock.classList.toggle('show', results.length > 0);
  }

  function setToolRunning(id, active) {
    const button = toolGrid.querySelector('[data-run="' + id + '"]');
    if (!button) return;
    button.disabled = active;
    button.textContent = active ? 'Running…' : 'Run';
  }

  async function runTool(toolId, source) {
    if (!requireTarget()) return;
    const tool = tools.find((item) => item.id === toolId);
    if (tool && tool.category === 'active' && !consent.checked) {
      $('#console').scrollIntoView({ behavior: 'smooth', block: 'start' });
      toast('Tick the permission checkbox to run an active tool.', true);
      return;
    }

    setToolRunning(toolId, true);
    try {
      const response = await fetch('/api/scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          tool: toolId,
          target: targetValue(),
          authorized: consent.checked,
        }),
      });
      const payload = await response.json();
      if (!response.ok) {
        toast(payload.error || 'Scan failed.', true);
        return;
      }
      results.unshift(payload);
      renderResults();
      renderTools();
      if (source === 'card') revealInlineResult(toolId);
      else revealResults();
      $('#statTime').textContent = payload.duration + 's';
      toast((tool ? tool.name : toolId) + ' complete — ' + (payload.summary || payload.status));
    } catch (error) {
      toast('Network error: ' + error.message, true);
    } finally {
      setToolRunning(toolId, false);
    }
  }

  async function runAll(category, source) {
    if (!requireTarget()) return;
    if (category === 'active' && !consent.checked) {
      toast('Tick the permission checkbox before running active scans.', true);
      return;
    }
    const selected = tools.filter((item) => category === 'all' || item.category === category);
    for (const tool of selected) {
      await runTool(tool.id, source || 'console');
    }
    toast(category === 'all' ? 'All scans complete.' : category + ' scans complete.');
  }

  function makePane(name, text, active) {
    const pane = el('div', 'pane' + (active ? ' active' : ''));
    pane.dataset.pane = name;
    const pre = el('pre', 'output', text || '(empty)');
    pane.appendChild(pre);
    return pane;
  }

  function renderResults() {
    resultsBox.innerHTML = '';
    if (!results.length) {
      const empty = el('div', 'empty-state');
      empty.appendChild(el('span', 'empty-icon', '🛰️'));
      empty.appendChild(el('strong', '', 'No scans yet'));
      empty.appendChild(el('p', '', 'Click Run on any tool above or start a batch scan. Results will appear here.'));
      resultsBox.appendChild(empty);
      updateStats();
      return;
    }

    results.forEach((result, index) => {
      const card = el('article', 'result-card' + (index === 0 ? ' open' : ''));
      const head = el('div', 'result-head');
      head.appendChild(el('span', 'status-dot' + (result.status === 'ok' ? '' : ' error')));
      head.appendChild(el('span', 'result-title', (result.icon || '•') + '  ' + (result.title || result.tool)));
      if (result.summary) head.appendChild(el('span', 'result-head-summary', result.summary));
      head.appendChild(el('span', 'result-meta', result.target + ' · ' + result.duration + 's · ' + (result.engine || 'native')));
      head.appendChild(el('span', 'chevron', '▶'));

      const body = el('div', 'result-body');
      if (result.error) body.appendChild(el('p', 'error-line', '⚠ ' + result.error));
      if (result.summary) body.appendChild(el('p', 'summary-line', '✦ ' + result.summary));
      if (result.command) body.appendChild(el('p', 'muted', '$ ' + result.command));

      const tabs = el('div', 'tabs');
      const parsedTab = el('button', 'tab active', 'Parsed');
      parsedTab.dataset.tab = 'parsed';
      const rawTab = el('button', 'tab', 'Raw output');
      rawTab.dataset.tab = 'raw';
      tabs.append(parsedTab, rawTab);

      const copy = el('button', 'btn btn-ghost copy-btn', 'Copy');
      const rawText = result.raw || JSON.stringify(result.data || {}, null, 2);
      copy.addEventListener('click', () => {
        navigator.clipboard.writeText(rawText).then(
          () => toast('Copied to clipboard.'),
          () => toast('Clipboard unavailable.', true)
        );
      });

      tabs.addEventListener('click', (event) => {
        const tab = event.target.closest('[data-tab]');
        if (!tab) return;
        tabs.querySelectorAll('.tab').forEach((item) => item.classList.remove('active'));
        tab.classList.add('active');
        body.querySelectorAll('.pane').forEach((pane) => pane.classList.remove('active'));
        const pane = body.querySelector('[data-pane="' + tab.dataset.tab + '"]');
        if (pane) pane.classList.add('active');
      });

      head.addEventListener('click', () => card.classList.toggle('open'));
      body.append(tabs, copy, makePane('parsed', JSON.stringify(result.data || {}, null, 2), true), makePane('raw', result.raw, false));
      card.append(head, body);
      resultsBox.appendChild(card);
    });
    updateStats();
  }

  async function downloadReportFile(endpoint, filename, label) {
    if (!results.length) {
      toast('Run a scan before downloading a report.', true);
      return;
    }
    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ results: results, target: targetValue() }),
      });
      if (!response.ok) {
        let message = 'HTTP ' + response.status;
        try {
          const data = await response.json();
          if (data && data.error) message = data.error;
        } catch (ignored) { /* keep HTTP status */ }
        throw new Error(message);
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = filename;
      anchor.click();
      URL.revokeObjectURL(url);
      toast(label + ' downloaded.');
    } catch (error) {
      toast(label + ' failed: ' + error.message, true);
    }
  }

  function downloadReport() {
    return downloadReportFile('/api/report', 'abidrecon_report.html', 'HTML report');
  }

  function downloadPdfReport() {
    return downloadReportFile('/api/report.pdf', 'abidrecon_report.pdf', 'PDF report');
  }

  /* ------------------------------------------------------------ events */
  toolGrid.addEventListener('click', (event) => {
    const run = event.target.closest('[data-run]');
    if (run) runTool(run.dataset.run, 'card');
  });

  document.querySelectorAll('#filters .chip').forEach((chip) => {
    chip.addEventListener('click', () => {
      document.querySelectorAll('#filters .chip').forEach((item) => item.classList.remove('active'));
      chip.classList.add('active');
      filter = chip.dataset.filter;
      renderTools();
    });
  });

  $('#runPassive').addEventListener('click', () => runAll('passive', 'console'));
  $('#runActive').addEventListener('click', () => runAll('active', 'console'));
  $('#downloadReport').addEventListener('click', downloadReport);
  $('#downloadPdf').addEventListener('click', downloadPdfReport);
  if (resultDock) resultDock.addEventListener('click', revealResults);
  $('#clearResults').addEventListener('click', () => {
    results.length = 0;
    renderResults();
    renderTools();
    toast('Results cleared.');
  });
  targetInput.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') runAll('passive', 'console');
  });

  /* -------------------------------------------------------------- init */
  initNav();
  renderTools();
  renderResults();
})();
