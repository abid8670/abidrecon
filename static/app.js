/* ReconDesk UI logic — all server output is inserted with textContent. */
(function () {
  'use strict';

  const tools = window.RECON_TOOLS || [];
  const results = [];
  let filter = 'all';
  let running = 0;

  const $ = (selector) => document.querySelector(selector);
  const grid = $('#toolGrid');
  const resultsBox = $('#results');
  const targetInput = $('#target');
  const consent = $('#consent');
  const toastBox = $('#toast');

  function toast(message, isError) {
    toastBox.textContent = message;
    toastBox.classList.toggle('error', !!isError);
    toastBox.classList.add('show');
    setTimeout(() => toastBox.classList.remove('show'), 3200);
  }

  function targetValue() {
    return (targetInput.value || '').trim();
  }

  function requireTarget() {
    if (!targetValue()) {
      targetInput.focus();
      toast('Pehle target likho (e.g. example.com).', true);
      return false;
    }
    return true;
  }

  function renderTools() {
    grid.innerHTML = '';
    tools
      .filter((tool) => filter === 'all' || tool.category === filter)
      .forEach((tool) => {
        const card = document.createElement('article');
        card.className = 'tool-card ' + tool.category;
        card.dataset.tool = tool.id;

        const top = document.createElement('div');
        top.className = 'tool-top';
        const icon = document.createElement('div');
        icon.className = 'tool-icon';
        icon.textContent = tool.icon;
        const name = document.createElement('div');
        name.className = 'tool-name';
        name.textContent = tool.name;
        const badge = document.createElement('span');
        badge.className = 'badge ' + tool.category;
        badge.textContent = tool.category.toUpperCase();
        top.append(icon, name, badge);

        const desc = document.createElement('p');
        desc.className = 'tool-desc';
        desc.textContent = tool.description;

        const foot = document.createElement('div');
        foot.className = 'tool-foot';
        const tagBox = document.createElement('div');
        tagBox.className = 'tags';
        tool.tags.forEach((tag) => {
          const t = document.createElement('span');
          t.className = 'tag';
          t.textContent = tag;
          tagBox.appendChild(t);
        });
        const button = document.createElement('button');
        button.className = 'run-btn';
        button.textContent = 'Run';
        button.dataset.run = tool.id;
        foot.append(tagBox, button);

        card.append(top, desc, foot);
        grid.appendChild(card);
      });
  }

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
      : 'Abhi tak koi scan nahi hua.';
  }

  function setToolRunning(id, active) {
    const button = grid.querySelector('[data-run="' + id + '"]');
    if (!button) return;
    button.disabled = active;
    button.textContent = active ? 'Running…' : 'Run';
  }

  async function runTool(toolId) {
    if (running && false) return;
    if (!requireTarget()) return;

    const tool = tools.find((t) => t.id === toolId);
    if (tool.category === 'active' && !consent.checked) {
      toast('Active tool chalane ke liye permission checkbox tick karo.', true);
      return;
    }

    running++;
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
        toast(payload.error || 'Scan fail ho gaya.', true);
        return;
      }
      results.unshift(payload);
      renderResults();
      $('#statTime').textContent = payload.duration + 's';
      toast(tool.name + ' complete — ' + (payload.summary || payload.status));
    } catch (error) {
      toast('Network error: ' + error.message, true);
    } finally {
      running--;
      setToolRunning(toolId, false);
    }
  }

  async function runAll(category) {
    if (!requireTarget()) return;
    if (category === 'active' && !consent.checked) {
      toast('Active scans ke liye pehle permission tick karo.', true);
      return;
    }
    const selected = tools.filter((t) => category === 'all' || t.category === category);
    for (const tool of selected) {
      await runTool(tool.id);
    }
    toast(category === 'all' ? 'Sab scans complete.' : category + ' scans complete.');
  }

  function makePane(label, text, active) {
    const pane = document.createElement('div');
    pane.className = 'pane' + (active ? ' active' : '');
    pane.dataset.pane = label;
    const pre = document.createElement('pre');
    pre.className = 'output';
    pre.textContent = text || '(empty)';
    pane.appendChild(pre);
    return pane;
  }

  function renderResults() {
    resultsBox.innerHTML = '';

    results.forEach((result, index) => {
      const card = document.createElement('article');
      card.className = 'result-card' + (index === 0 ? ' open' : '');

      const head = document.createElement('div');
      head.className = 'result-head';
      const dot = document.createElement('span');
      dot.className = 'status-dot' + (result.status === 'ok' ? '' : ' error');
      const title = document.createElement('span');
      title.className = 'result-title';
      title.textContent = (result.icon || '•') + '  ' + (result.title || result.tool);
      const meta = document.createElement('span');
      meta.className = 'result-meta';
      meta.textContent = result.target + ' · ' + result.duration + 's · ' + (result.engine || 'native');
      const chevron = document.createElement('span');
      chevron.className = 'chevron';
      chevron.textContent = '▶';
      head.append(dot, title, meta, chevron);

      const body = document.createElement('div');
      body.className = 'result-body';

      if (result.error) {
        const errorLine = document.createElement('p');
        errorLine.className = 'error-line';
        errorLine.textContent = '⚠ ' + result.error;
        body.appendChild(errorLine);
      }
      if (result.summary) {
        const summary = document.createElement('p');
        summary.className = 'summary-line';
        summary.textContent = '✦ ' + result.summary;
        body.appendChild(summary);
      }
      if (result.command) {
        const command = document.createElement('p');
        command.className = 'muted';
        command.textContent = '$ ' + result.command;
        body.appendChild(command);
      }

      const tabs = document.createElement('div');
      tabs.className = 'tabs';
      const parsedTab = document.createElement('button');
      parsedTab.className = 'tab active';
      parsedTab.textContent = 'Parsed';
      parsedTab.dataset.tab = 'parsed';
      const rawTab = document.createElement('button');
      rawTab.className = 'tab';
      rawTab.textContent = 'Raw output';
      rawTab.dataset.tab = 'raw';
      tabs.append(parsedTab, rawTab);

      const copy = document.createElement('button');
      copy.className = 'btn btn-ghost copy-btn';
      copy.textContent = 'Copy';
      const rawText = result.raw || JSON.stringify(result.data || {}, null, 2);
      copy.addEventListener('click', () => {
        navigator.clipboard.writeText(rawText).then(
          () => toast('Copied to clipboard.'),
          () => toast('Clipboard unavailable.', true)
        );
      });

      const parsedPane = makePane('parsed', JSON.stringify(result.data || {}, null, 2), true);
      const rawPane = makePane('raw', result.raw, false);

      tabs.addEventListener('click', (event) => {
        const tab = event.target.closest('[data-tab]');
        if (!tab) return;
        tabs.querySelectorAll('.tab').forEach((t) => t.classList.remove('active'));
        tab.classList.add('active');
        body.querySelectorAll('.pane').forEach((p) => p.classList.remove('active'));
        body.querySelector('[data-pane="' + tab.dataset.tab + '"]').classList.add('active');
      });

      head.addEventListener('click', () => card.classList.toggle('open'));

      body.append(tabs, copy, parsedPane, rawPane);
      card.append(head, body);
      resultsBox.appendChild(card);
    });

    updateStats();
  }

  async function downloadReport() {
    if (!results.length) {
      toast('Report ke liye pehle koi scan chalayein.', true);
      return;
    }
    try {
      const response = await fetch('/api/report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ results: results, target: targetValue() }),
      });
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = 'recondesk_report.html';
      anchor.click();
      URL.revokeObjectURL(url);
      toast('Report download ho gaya.');
    } catch (error) {
      toast('Report fail: ' + error.message, true);
    }
  }

  grid.addEventListener('click', (event) => {
    const button = event.target.closest('[data-run]');
    if (button) runTool(button.dataset.run);
  });

  document.querySelectorAll('#filters .chip').forEach((chip) => {
    chip.addEventListener('click', () => {
      document.querySelectorAll('#filters .chip').forEach((c) => c.classList.remove('active'));
      chip.classList.add('active');
      filter = chip.dataset.filter;
      renderTools();
    });
  });

  $('#runPassive').addEventListener('click', () => runAll('passive'));
  $('#runActive').addEventListener('click', () => runAll('active'));
  $('#downloadReport').addEventListener('click', downloadReport);
  $('#clearResults').addEventListener('click', () => {
    results.length = 0;
    renderResults();
    toast('Results clear.');
  });

  renderTools();
  renderResults();
})();
