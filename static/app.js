/* AbidRecon UI logic.
   Server-supplied text is always inserted with textContent — never innerHTML. */
(function () {
  'use strict';

  const tools = window.RECON_TOOLS || [];
  let env = window.RECON_ENV || null;
  const results = [];
  const expandedCards = new Set();
  let filter = 'all';

  const $ = (selector) => document.querySelector(selector);
  const toolGrid = $('#toolGrid');
  const envGrid = $('#envGrid');
  const envSummary = $('#envSummary');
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

  function envFor(toolId) {
    return (env && env.tools ? env.tools : []).find((item) => item.tool === toolId) || null;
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

  /* ------------------------------------------------------- hero + nav */
  function renderHero() {
    if (!env) return;
    const summary = env.summary || {};
    $('#statToolCount').textContent = String(summary.total || tools.length);
    $('#statReadyCount').textContent = String(summary.ready ?? '—');
    $('#statFallbackCount').textContent = String(summary.fallback ?? '—');
    $('#miniPython').textContent = 'v' + (env.python || '?');
    $('#miniStatus').textContent = summary.fallback
      ? summary.fallback + ' tools in fallback mode'
      : 'all tools ready';
    renderAnalysis();
  }

  function renderAnalysis() {
    if (!env) return;
    const allTools = env.tools || [];
    const missing = [];
    const seen = new Set();
    allTools.forEach((item) => {
      (item.missing || []).forEach((name) => {
        const key = name.toLowerCase();
        if (!seen.has(key)) {
          seen.add(key);
          missing.push(name);
        }
      });
    });
    $('#analysisPython').textContent = 'v' + (env.python || '?');
    $('#analysisReady').textContent = String((env.summary || {}).ready ?? '—');
    $('#analysisFallback').textContent = String((env.summary || {}).fallback ?? '—');
    $('#analysisMissingCount').textContent = String(missing.length);
    $('#analysisPlatform').textContent = (env.platform || 'unknown').split(' ').slice(0, 2).join(' ');
    $('#auditStamp').textContent = 'Audited ' + (env.generated_at || 'just now');
    $('#missingList').textContent = missing.length
      ? ' On this machine, ' + missing.join(', ') + ' are absent — '
      : ' All optional binaries are present. ';
  }

  function initNav() {
    const toggle = $('#navToggle');
    const links = $('#navLinks');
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
  function detailRow(title, value, isCode) {
    const row = el('div', 'detail-row');
    row.appendChild(el('h5', '', title));
    row.appendChild(isCode ? el('code', '', value) : el('p', '', value));
    return row;
  }

  function stepsList(steps) {
    const list = el('ol', '');
    (steps || []).forEach((step) => list.appendChild(el('li', '', step)));
    return list;
  }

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
    // Scroll the window directly: the tool card clips overflow, so scrollIntoView()
    // can scroll the card itself instead of the page.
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
      const info = envFor(tool.id);
      const card = el('article', 'tool-card ' + tool.category);
      card.dataset.tool = tool.id;
      if (expandedCards.has(tool.id)) card.classList.add('expanded');

      const top = el('div', 'tool-top');
      top.appendChild(el('div', 'tool-icon', tool.icon));
      top.appendChild(el('div', 'tool-name', tool.name));
      const badges = el('div', 'tool-badges');
      badges.appendChild(badge(tool.category, tool.category.toUpperCase()));
      badges.appendChild(badge(info ? info.status : 'fallback', info ? info.status.toUpperCase() : 'UNKNOWN'));
      top.appendChild(badges);

      const desc = el('p', 'tool-desc', tool.description);

      const envLine = el('div', 'tool-env-line');
      const envStrong = el('strong', '', info && info.status === 'ready' ? 'Ready' : 'Fallback');
      envLine.append(envStrong, document.createTextNode(
        ' · ' + (info && info.path ? info.path : (info ? info.mode + ' engine' : 'not audited'))
      ));

      const foot = el('div', 'tool-foot');
      const tagBox = el('div', 'tags');
      (tool.tags || []).forEach((tag) => tagBox.appendChild(el('span', 'tag', tag)));
      const actions = el('div', 'tool-actions');
      const detailsBtn = el('button', 'details-btn', expandedCards.has(tool.id) ? 'Hide details' : 'Setup & steps');
      detailsBtn.dataset.details = tool.id;
      const runBtn = el('button', 'run-btn', 'Run');
      runBtn.dataset.run = tool.id;
      actions.append(detailsBtn, runBtn);
      foot.append(tagBox, actions);

      const details = el('div', 'tool-details');
      details.dataset.detailsBody = tool.id;
      if (info) {
        details.appendChild(detailRow('Requirement', info.requirement));
        details.appendChild(detailRow('Install · Windows', info.install_windows, true));
        details.appendChild(detailRow('Install · Linux', info.install_linux, true));
        details.appendChild(detailRow('If dependency missing', info.fallback));
        const stepWrap = el('div', 'detail-row');
        stepWrap.appendChild(el('h5', '', 'Process steps'));
        stepWrap.appendChild(stepsList(info.steps));
        details.appendChild(stepWrap);
      } else {
        details.appendChild(el('p', 'muted', 'Environment audit unavailable.'));
      }

      card.append(top, desc, envLine, foot, details);
      const latest = results.find((item) => item.tool === tool.id);
      if (latest) card.appendChild(inlineResult(latest));
      toolGrid.appendChild(card);
    });
  }

  /* -------------------------------------------------- environment area */
  function envStat(label, value, tone) {
    const box = el('div', 'env-stat' + (tone ? ' ' + tone : ''));
    box.appendChild(el('span', '', label));
    box.appendChild(el('strong', '', value));
    return box;
  }

  function renderEnvironment() {
    envSummary.innerHTML = '';
    envGrid.innerHTML = '';
    if (!env) {
      envSummary.appendChild(envStat('Audit', 'unavailable', 'warn'));
      envGrid.appendChild(el('p', 'empty-env', 'Environment audit could not be loaded.'));
      return;
    }

    const packages = env.packages || {};
    const installed = Object.values(packages).filter(Boolean).length;
    envSummary.appendChild(envStat('Python', 'v' + (env.python || '?')));
    envSummary.appendChild(envStat('Python packages', installed + '/' + Object.keys(packages).length + ' installed', 'good'));
    envSummary.appendChild(envStat('Tools ready', (env.summary || {}).ready ?? '—', 'good'));
    envSummary.appendChild(envStat('Fallback mode', (env.summary || {}).fallback ?? '—', 'warn'));
    envSummary.appendChild(envStat('Audited at', env.generated_at || '—'));

    (env.tools || []).forEach((item) => {
      const card = el('article', 'env-card');
      const head = el('div', 'env-card-head');
      head.appendChild(el('h3', '', item.name));
      head.appendChild(badge(item.status, item.status.toUpperCase()));
      card.appendChild(head);
      card.appendChild(el('div', 'env-path', item.path ? item.path : item.mode + ' engine (Python)'));

      const req = el('div', 'env-row');
      req.appendChild(el('span', '', 'Requirement'));
      req.appendChild(el('p', '', item.requirement));
      card.appendChild(req);

      const win = el('div', 'env-row');
      win.appendChild(el('span', '', 'Install · Windows'));
      win.appendChild(el('code', 'install-box', item.install_windows));
      card.appendChild(win);

      const lin = el('div', 'env-row');
      lin.appendChild(el('span', '', 'Install · Linux / macOS'));
      lin.appendChild(el('code', 'install-box', item.install_linux));
      card.appendChild(lin);

      const fb = el('div', 'env-row');
      fb.appendChild(el('span', '', 'Availability / fallback'));
      fb.appendChild(el('p', '', item.fallback));
      card.appendChild(fb);

      const steps = el('div', 'env-row');
      steps.appendChild(el('span', '', 'Process steps'));
      steps.appendChild(stepsList(item.steps));
      card.appendChild(steps);

      envGrid.appendChild(card);
    });
  }

  async function refreshEnvironment(silent) {
    try {
      const response = await fetch('/api/environment');
      if (!response.ok) throw new Error('HTTP ' + response.status);
      env = await response.json();
      renderHero();
      renderEnvironment();
      renderTools();
      if (!silent) toast('Environment audit refreshed.');
    } catch (error) {
      if (!silent) toast('Audit fail: ' + error.message, true);
    }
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
    const details = event.target.closest('[data-details]');
    if (details) {
      const id = details.dataset.details;
      if (expandedCards.has(id)) expandedCards.delete(id);
      else expandedCards.add(id);
      renderTools();
      return;
    }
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
  $('#refreshEnv').addEventListener('click', () => refreshEnvironment(false));
  targetInput.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') runAll('passive', 'console');
  });

  /* -------------------------------------------------------------- init */
  initNav();
  renderHero();
  renderTools();
  renderEnvironment();
  renderResults();
  refreshEnvironment(true);
})();
