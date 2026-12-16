// StudyBrowser Guardian Service Worker v3.0.0
// Enforces: YouTube Study-Only Guard (No Shorts/Trending/Entertainment Search),
// Facebook 4-Group Policy, OTT/Gaming/Social Block, and Total Adult Eradication.

const ALLOWED_GROUPS = [
  'fabzoology27',
  'fabbotany27',
  '1612120089807832',
  'saikatvaisengineeringchemistryhsc26'
];

const SAFE_DOMAINS = [
  'to-do-task-842bb.web.app',
  'to-do-task-842bb.firebaseapp.com',
  'udvash.com',
  'udvash-unmesh.com',
  'acs.com.bd',
  'aparsclassroom.com',
  'shikho.com',
  '10minuteschool.com',
  'dinajpureducationboard.gov.bd',
  'nctb.gov.bd',
  'buet.ac.bd',
  'du.ac.bd',
  'google.com',
  'googleapis.com',
  'gstatic.com',
  'youtube.com',
  'youtu.be',
  'wikipedia.org',
  'wikimedia.org',
  'facebook.com',
  'fbcdn.net',
  'fbsbx.com',
  'whatsapp.com',
  'github.com',
  'githubusercontent.com',
  'stackoverflow.com',
  'khanacademy.org',
  'coursera.org',
  'edx.org',
  'mit.edu',
  'harvard.edu',
  'zoom.us',
  'microsoft.com',
  'apple.com',
  'cloudflare.com',
  'mozilla.org',
  'w3schools.com',
  'geeksforgeeks.org',
  'arxiv.org',
  'udemy.com',
  'physicswallah.live'
];

const DISTRACTION_DOMAINS = [
  'instagram.com',
  'threads.net',
  'tiktok.com',
  'twitter.com',
  'x.com',
  'snapchat.com',
  'twitch.tv',
  'pinterest.com',
  '9gag.com',
  'imgur.com',
  'discord.com',
  'netflix.com',
  'hotstar.com',
  'hoichoi.tv',
  'chorki.com',
  'primevideo.com',
  'disneyplus.com',
  'cricbuzz.com',
  'espncricinfo.com',
  'poki.com',
  'crazygames.com',
  'chess.com'
];

// M2: Educational keywords ALWAYS allowed in YouTube search (prevents false positives!)
const YT_EDU_ALLOW_RE = /\b(hsc|ssc|buet|ckruet|iut|udvash|acs|10ms|10 minute school|apar|physics|chemistry|chem|math|higher math|calculus|differentiation|integration|matrix|vector|binomial|biology|botany|zoology|ict|bangla (1st|2nd|first|second|paper|grammar|byakoron|prose|poem|goddo|poddo)|english (1st|2nd|grammar)|grammar|lalsalu|sirajuddaula|lecture|chapter|one shot|cq|mcq|question bank|admission|engineering|organic|inorganic|tutorial|programming|python|c programming|html|sql|esp32|arduino|linux|science|exam|revision|solution)\b/i;

// M2: Pure entertainment/time-waster YouTube search queries blocked unless educational override matches
const YT_ENTERTAINMENT_RE = /\b(natok|bangla natok|full movie|movie trailer|official trailer|teaser|prank|roast|funny video|comedy|stand up|vlog|gaming|gameplay|valorant|pubg|free fire|gta|minecraft|cricket highlights|football highlights|match highlights|ipl|bpl|music video|full song|item song|mrbeast|carryminati|tiktok compilation|shorts compilation|meme compilation|reaction video|web series|episode \d+|podcast clips)\b/i;

const ADULT_PATTERNS = [
  /mmsgram/i, /choti/i, /desimms/i, /banglasex/i, /desisex/i, /bhabhi/i,
  /mmsleak/i, /mmsbee/i, /antarchoti/i, /porn/i, /xxx/i, /xnxx/i, /xvideos/i,
  /xhamster/i, /redtube/i, /youporn/i, /pornhub/i, /spankbang/i, /beeg/i,
  /tnaflix/i, /eporner/i, /tube8/i, /stripchat/i, /chaturbate/i, /bongacams/i,
  /cam4/i, /camsoda/i, /livejasmin/i, /myfreecams/i, /streamate/i, /onlyfans/i,
  /fansly/i, /manyvids/i, /fapello/i, /erome/i, /coomer/i, /kemono/i,
  /thothub/i, /motherless/i, /rule34/i, /hentai/i, /brazzers/i, /bangbros/i,
  /naughtyamerica/i, /realitykings/i, /vixen/i, /blacked/i, /tushy/i
];

function hostMatches(host, domain) {
  return host === domain || host.endsWith('.' + domain);
}

function isAdultSite(urlStr) {
  try {
    const url = new URL(urlStr);
    const host = url.hostname.toLowerCase();
    for (const s of SAFE_DOMAINS) {
      if (hostMatches(host, s)) return false;
    }
    for (const pattern of ADULT_PATTERNS) {
      if (pattern.test(host)) return true;
    }
    return false;
  } catch (e) {
    return false;
  }
}

function isDistractionSite(urlStr) {
  try {
    const url = new URL(urlStr);
    const host = url.hostname.toLowerCase();
    for (const d of DISTRACTION_DOMAINS) {
      if (hostMatches(host, d)) return true;
    }
    return false;
  } catch (e) {
    return false;
  }
}

function isYouTubeEntertainmentSearch(urlStr) {
  try {
    const url = new URL(urlStr);
    const host = url.hostname.toLowerCase();
    if (!hostMatches(host, 'youtube.com')) return false;
    if (!url.pathname.toLowerCase().startsWith('/results')) return false;
    const query = (url.searchParams.get('search_query') || '').trim();
    if (!query) return false;
    if (YT_EDU_ALLOW_RE.test(query)) return false;
    return YT_ENTERTAINMENT_RE.test(query);
  } catch (e) {
    return false;
  }
}

function isYouTubeBlocked(urlStr) {
  try {
    const url = new URL(urlStr);
    const host = url.hostname.toLowerCase();
    if (!hostMatches(host, 'youtube.com') && !hostMatches(host, 'youtu.be')) {
      return false;
    }
    const path = url.pathname.toLowerCase();
    if (
      path.startsWith('/shorts') ||
      path.startsWith('/feed/explore') ||
      path.startsWith('/feed/trending') ||
      path.startsWith('/gaming')
    ) {
      return true;
    }
    return isYouTubeEntertainmentSearch(urlStr);
  } catch (e) {
    return false;
  }
}

function isFacebookAllowed(urlStr) {
  try {
    const url = new URL(urlStr);
    const host = url.hostname.toLowerCase();
    if (!hostMatches(host, 'facebook.com')) return true;

    const path = url.pathname.toLowerCase();
    const authEndpoints = [
      '/login', '/checkpoint', '/two_factor', '/recover',
      '/security', '/auth', '/logout', '/cookie'
    ];
    for (const ep of authEndpoints) {
      if (path.startsWith(ep)) return true;
    }
    const apiEndpoints = ['/api/', '/ajax/', '/graphql', '/async/', '/privacy/'];
    for (const ep of apiEndpoints) {
      if (path.startsWith(ep)) return true;
    }
    for (const g of ALLOWED_GROUPS) {
      const prefix = '/groups/' + g.toLowerCase();
      if (path === prefix || path.startsWith(prefix + '/')) return true;
    }
    return false;
  } catch (e) {
    return false;
  }
}

function isBreakExemptUrl(urlStr) {
  try {
    const host = new URL(urlStr).hostname.toLowerCase();
    return hostMatches(host, 'facebook.com') || hostMatches(host, 'instagram.com');
  } catch (e) {
    return false;
  }
}

function evaluateNavigation(urlStr, breakActive = false) {
  if (!urlStr || urlStr.startsWith('chrome://') || urlStr.startsWith('chrome-extension://') || urlStr.startsWith('file://')) {
    return { action: 'allow' };
  }
  if (isAdultSite(urlStr)) {
    return { action: 'block_adult', target: 'blocked_adult.html?site=' + encodeURIComponent(urlStr) };
  }
  if (breakActive && isBreakExemptUrl(urlStr)) {
    return { action: 'allow' };
  }
  if (isYouTubeBlocked(urlStr)) {
    return { action: 'block_shorts', target: 'blocked_shorts.html' };
  }
  if (isDistractionSite(urlStr)) {
    return { action: 'block_distraction', target: 'blocked_shorts.html?site=' + encodeURIComponent(urlStr) };
  }
  if (urlStr.toLowerCase().includes('facebook.com') && !isFacebookAllowed(urlStr)) {
    return { action: 'block_fb', target: 'blocked_fb.html?attempt=' + encodeURIComponent(urlStr) };
  }
  return { action: 'allow' };
}

if (typeof chrome !== 'undefined' && chrome.webNavigation && chrome.tabs) {
  let breakUntilMs = 0;

  const fetchBreakStatus = async () => {
    try {
      const r = await fetch('http://127.0.0.1:49152/break-status.json', { cache: 'no-store' });
      if (r.ok) {
        const d = await r.json();
        breakUntilMs = d && d.active ? Number(d.untilMs || 0) : 0;
      }
    } catch (_e) {
      breakUntilMs = 0;
    }
    return Date.now() < breakUntilMs;
  };

  fetchBreakStatus();
  setInterval(fetchBreakStatus, 3000);

  const handleNav = async (details) => {
    if (details.frameId !== 0) return;
    let isBreak = Date.now() < breakUntilMs;
    if (!isBreak && isBreakExemptUrl(details.url)) {
      isBreak = await fetchBreakStatus();
    }
    const verdict = evaluateNavigation(details.url, isBreak);
    if (verdict.action !== 'allow') {
      chrome.tabs.update(details.tabId, { url: chrome.runtime.getURL(verdict.target) });
    }
  };

  chrome.webNavigation.onBeforeNavigate.addListener(handleNav);
  chrome.webNavigation.onHistoryStateUpdated.addListener(handleNav);

  chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message.action === 'get_break_status') {
      fetchBreakStatus().then((active) => sendResponse({ active }));
      return true;
    }
    if (!sender.tab || !sender.tab.id) return true;
    if (message.action === 'redirect_blocked_fb') {
      fetchBreakStatus().then((active) => {
        if (!active) {
          chrome.tabs.update(sender.tab.id, {
            url: chrome.runtime.getURL('blocked_fb.html?attempt=' + encodeURIComponent(message.url || ''))
          });
        }
      });
    } else if (message.action === 'redirect_blocked_shorts') {
      chrome.tabs.update(sender.tab.id, { url: chrome.runtime.getURL('blocked_shorts.html') });
    } else if (message.action === 'redirect_blocked_adult') {
      chrome.tabs.update(sender.tab.id, {
        url: chrome.runtime.getURL('blocked_adult.html?site=' + encodeURIComponent(message.url || ''))
      });
    }
    return true;
  });

  chrome.runtime.onInstalled.addListener(() => {
    console.log('StudyBrowser Guardian Engine 3.0.3 loaded.');
  });
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    ALLOWED_GROUPS,
    SAFE_DOMAINS,
    DISTRACTION_DOMAINS,
    isAdultSite,
    isDistractionSite,
    isYouTubeEntertainmentSearch,
    isYouTubeBlocked,
    isFacebookAllowed,
    evaluateNavigation
  };
}
