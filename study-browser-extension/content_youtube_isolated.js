// StudyBrowser v3.0: YouTube Isolated World Purifier & Study-Only DOM Guard
// Strips Shorts, Homepage Feed, Side Recommendations, Comments, Live Chat & End-Screen Cards.

(function() {
  'use strict';

  try {
    const s = document.createElement('script');
    s.src = chrome.runtime.getURL('content_youtube_main.js');
    (document.head || document.documentElement).appendChild(s);
    s.onload = () => s.remove();
  } catch (e) {}

  const purgeSelectors = [
    'ytd-reel-shelf-renderer',
    'ytd-rich-shelf-renderer[is-shorts]',
    'ytd-rich-section-renderer:has(ytd-reel-shelf-renderer)',
    'ytd-rich-section-renderer:has(ytd-rich-shelf-renderer[is-shorts])',
    'ytd-reel-item-renderer',
    'ytd-rich-item-renderer:has(a[href*="/shorts/"])',
    'ytd-video-renderer:has(a[href*="/shorts/"])',
    'a[title="Shorts"]',
    'a[href*="/shorts/"]',
    'ytd-mini-guide-entry-renderer[aria-label="Shorts"]',
    'ytd-guide-entry-renderer:has(a[title="Shorts"])',
    'tp-yt-paper-item:has(a[title="Shorts"])',
    'yt-chip-cloud-chip-renderer:has(yt-formatted-string[title="Shorts"])',
    'grid-subheader-renderer:has(yt-formatted-string[title="Shorts"])',
    'ytd-engagement-panel-section-list-renderer[target-id="engagement-panel-shorts-comments"]',
    // M2: End-screen video cards, live chat, merch shelves
    '.ytp-ce-element',
    '.ytp-endscreen-content',
    'ytd-live-chat-frame',
    'ytd-merch-shelf-renderer'
  ];

  function purgeShortsDOM() {
    for (const selector of purgeSelectors) {
      try {
        document.querySelectorAll(selector).forEach(el => el.remove());
      } catch (e) {}
    }
  }

  function enforceLectureMode() {
    const path = window.location.pathname;

    // 1. YouTube Shorts: Zero Tolerance Redirect
    if (path.startsWith('/shorts/')) {
      document.querySelectorAll('video').forEach(v => {
        try { v.pause(); v.muted = true; v.src = ''; v.load(); } catch (e) {}
      });
      try { window.stop(); } catch (e) {}
      window.location.replace('https://www.youtube.com/');
      return;
    }

    // 2. YouTube Homepage / Explore / Trending: Erase feed recommendations
    if (path === '/' || path === '' || path === '/feed/explore' || path === '/feed/trending' || path === '/gaming') {
      const grid = document.querySelector('ytd-rich-grid-renderer');
      if (grid) { grid.style.setProperty('display', 'none', 'important'); grid.remove(); }
      const chips = document.querySelector('ytd-feed-filter-chip-bar-renderer') || document.getElementById('chips');
      if (chips) { chips.style.setProperty('display', 'none', 'important'); chips.remove(); }
      document.querySelectorAll('ytd-rich-section-renderer, ytd-rich-item-renderer, ytd-rich-grid-row').forEach(el => el.remove());
    }

    // 3. YouTube Watch Page: Hide sidebar recommendations & distracting comments ONLY.
    // NEVER hide or remove #secondary (it holds #panels for descriptions/chapters and #playlist for lecture playlists!)
    if (path.startsWith('/watch')) {
      for (const id of ['related', 'comments']) {
        const node = document.getElementById(id);
        if (node) { node.style.setProperty('display', 'none', 'important'); }
      }
      document.querySelectorAll('ytd-watch-next-secondary-results-renderer, ytd-comments').forEach(el => {
        el.style.setProperty('display', 'none', 'important');
      });
    }
  }

  enforceLectureMode();
  purgeShortsDOM();

  setInterval(() => {
    enforceLectureMode();
    purgeShortsDOM();
  }, 80);

  const observer = new MutationObserver(() => {
    purgeShortsDOM();
    enforceLectureMode();
  });

  if (document.body) {
    observer.observe(document.body, { childList: true, subtree: true });
  } else {
    document.addEventListener('DOMContentLoaded', () => {
      if (document.body) observer.observe(document.body, { childList: true, subtree: true });
    });
  }
})();
