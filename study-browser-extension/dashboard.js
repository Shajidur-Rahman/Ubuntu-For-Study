// StudyBrowser v3.0.1 — External MV3-CSP-Compliant Dashboard Controller
// Reads local http://127.0.0.1:49152/chronos.json (0 Firebase reads per new tab!)

(function () {
  'use strict';

  const CHRONOS_URL = 'http://127.0.0.1:49152/chronos.json';
  const REFRESH_URL = 'http://127.0.0.1:49152/refresh';

  function renderCountdown(targetStr, title) {
    const now = new Date();
    const parts = String(targetStr || '2027-01-03').split('-').map(Number);
    const target = parts.length === 3
      ? new Date(parts[0], parts[1] - 1, parts[2])
      : new Date('2027-01-03T00:00:00');
    const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    const days = Math.max(0, Math.round((target - today) / 86400000));

    const cdDays = document.getElementById('cdDays');
    const cdDate = document.getElementById('cdDate');
    const cdTitle = document.getElementById('cdTitle');
    if (cdDays) cdDays.textContent = days + (days === 1 ? ' day' : ' days');
    if (cdDate) cdDate.textContent = 'Target: ' + (targetStr || '2027-01-03');
    if (cdTitle && title) cdTitle.textContent = '🎯 ' + title;
  }

  function extractSubject(displayTitle) {
    const str = String(displayTitle || '');
    const parts = str.split('•');
    return parts.length > 1 ? parts[0].trim() : 'Study';
  }

  function extractTaskName(displayTitle) {
    const str = String(displayTitle || '');
    const parts = str.split('•');
    return parts.length > 1 ? parts.slice(1).join('•').trim() : str;
  }

  function renderSlices(data) {
    renderCountdown(data.targetDate || '2027-01-03', data.examTitle || 'HSC Test Exam');

    const streakBadge = document.getElementById('streakBadge');
    if (streakBadge) {
      streakBadge.textContent = '🔥 Lv ' + (data.level || 1) + ' • ' + (data.streakDays || 0) + 'd streak';
    }

    const slices = data.slices || [];
    const done = slices.filter(s => s.isCompleted).length;
    const total = slices.length;
    const pct = total ? Math.round((done / total) * 100) : 0;

    const label = data.previewDate ? ('Upcoming (' + data.previewDate + ')') : "Today's Chronos Tasks";
    const clTitle = document.getElementById('clTitle');
    const clSub = document.getElementById('clSub');
    const clBar = document.getElementById('clBar');
    if (clTitle) clTitle.textContent = '📋 ' + label + ' — ' + done + '/' + total + ' Done (' + pct + '%)';
    if (clSub) clSub.textContent = 'Auto-syncs every 30 min • Last synced: ' + (data.updatedAtIso || 'local') + ' • 0 Firebase reads per tab';
    if (clBar) clBar.style.width = pct + '%';

    const list = document.getElementById('sliceList');
    if (!list) return;
    list.innerHTML = '';

    if (!slices.length) {
      const empty = document.createElement('div');
      empty.className = 'slice-item';
      empty.textContent = '🎉 All scheduled slices completed! Great work.';
      list.appendChild(empty);
      return;
    }

    let markedNext = false;
    slices.forEach(s => {
      const div = document.createElement('div');
      let cls = 'slice-item';
      if (s.isCompleted) {
        cls += ' done';
      } else if (!markedNext) {
        cls += ' next';
        markedNext = true;
      }
      div.className = cls;

      const icon = document.createElement('span');
      icon.className = 'slice-icon';
      icon.textContent = s.isCompleted ? '✓' : (cls.includes('next') ? '▶' : '☐');

      const body = document.createElement('div');
      body.className = 'slice-body';

      const subj = document.createElement('div');
      subj.className = 'slice-subj';
      subj.textContent = extractSubject(s.displayTitle) + (s.shortBadge ? '  •  ' + s.shortBadge : '');

      const task = document.createElement('div');
      task.className = 'slice-task';
      task.textContent = extractTaskName(s.displayTitle);

      body.appendChild(subj);
      body.appendChild(task);
      div.appendChild(icon);
      div.appendChild(body);
      list.appendChild(div);
    });
  }

  function loadChronos() {
    return fetch(CHRONOS_URL, { cache: 'no-store' })
      .then(r => (r.ok ? r.json() : null))
      .then(data => {
        if (!data) throw new Error('empty');
        renderSlices(data);
      })
      .catch(() => {
        const badge = document.getElementById('streakBadge');
        if (badge) badge.textContent = '⏳ Local Study Mode';
        const list = document.getElementById('sliceList');
        if (list) {
          list.innerHTML = '';
          const div = document.createElement('div');
          div.className = 'slice-item';
          div.textContent = 'Click "🔄 Refresh Firebase" above to load your Chronos tasks.';
          list.appendChild(div);
        }
      });
  }

  function initPomodoro() {
    let remaining = 25 * 60;
    let timer = null;
    const disp = document.getElementById('pomoDisplay');
    const status = document.getElementById('pomoStatus');
    const render = () => {
      if (!disp) return;
      const m = String(Math.floor(remaining / 60)).padStart(2, '0');
      const s = String(remaining % 60).padStart(2, '0');
      disp.textContent = m + ':' + s;
    };
    const setMins = (m) => {
      clearInterval(timer);
      timer = null;
      remaining = m * 60;
      if (status) status.textContent = 'Ready for ' + m + ' minutes of uninterrupted focus.';
      render();
    };
    const bind = (id, fn) => { const el = document.getElementById(id); if (el) el.addEventListener('click', fn); };
    bind('btn25', () => setMins(25));
    bind('btn50', () => setMins(50));
    bind('btnPause', () => { clearInterval(timer); timer = null; if (status) status.textContent = 'Paused.'; });
    bind('btnStart', () => {
      if (timer) return;
      if (status) status.textContent = 'Deep focus running — stay on the highlighted slice!';
      timer = setInterval(() => {
        remaining--;
        if (remaining <= 0) {
          clearInterval(timer);
          timer = null;
          remaining = 0;
          if (status) status.textContent = '🎉 Session complete! Take a 5-min water break.';
        }
        render();
      }, 1000);
    });
    render();
  }

  document.addEventListener('DOMContentLoaded', () => {
    renderCountdown('2027-01-03', 'HSC Test Exam');
    initPomodoro();
    loadChronos();

    const btnRefresh = document.getElementById('btnRefreshFb');
    if (btnRefresh) {
      btnRefresh.addEventListener('click', () => {
        btnRefresh.disabled = true;
        btnRefresh.textContent = '⏳ Syncing...';
        fetch(REFRESH_URL, { cache: 'no-store' })
          .then(() => loadChronos())
          .catch(() => {})
          .finally(() => {
            btnRefresh.disabled = false;
            btnRefresh.textContent = '🔄 Refresh Firebase';
          });
      });
    }

    // Light local cache re-read every 60s (0 Firebase reads — picks up 30-min background sync automatically)
    setInterval(loadChronos, 60000);
  });
})();
