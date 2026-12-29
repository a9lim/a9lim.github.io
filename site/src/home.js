// The home page's live parts: the three latest blog posts (posts.json), the deploy
// marker in the footer (home-data.json), and the keyboard cheatsheet. Every
// card's copy is already in index.html, rendered there from content/home/ by
// tools/build.mjs. Everything rendered here goes through
// createElement/textContent — no innerHTML.

let _homeInited = false;
let _homeRendered = false;

// Resolves once the post list is in the DOM (or failed to load), so code that
// positions against the page (the /#fits deep link) can wait.
let _homeDone;
export const homeReady = new Promise((resolve) => { _homeDone = resolve; });

function el(tag, attrs, children) {
    const n = document.createElement(tag);
    if (attrs) {
        for (const k in attrs) {
            if (k === 'class') n.className = attrs[k];
            else if (k === 'text') n.textContent = attrs[k];
            else if (k === 'html') { /* disallowed — use children */ }
            else if (attrs[k] !== undefined && attrs[k] !== null) n.setAttribute(k, attrs[k]);
        }
    }
    if (children) {
        for (const c of children) {
            if (c == null) continue;
            n.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
        }
    }
    return n;
}

function clear(node) {
    while (node && node.firstChild) node.removeChild(node.firstChild);
}

function relTime(iso) {
    if (!iso) return '';
    const then = new Date(iso).getTime();
    if (!Number.isFinite(then)) return '';
    const s = Math.max(0, Math.floor((Date.now() - then) / 1000));
    if (s < 60)       return s + 's ago';
    if (s < 3600)     return Math.floor(s / 60) + 'm ago';
    if (s < 86400)    return Math.floor(s / 3600) + 'h ago';
    if (s < 2592000)  return Math.floor(s / 86400) + 'd ago';
    if (s < 31536000) return Math.floor(s / 2592000) + 'mo ago';
    return Math.floor(s / 31536000) + 'y ago';
}

function renderPosts(posts) {
    const root = document.getElementById('home-posts');
    if (!root || !Array.isArray(posts)) return;
    clear(root);
    // The home list is the blog's; slop has only its own page.
    const recent = posts.filter(p => p.section === 'blog').slice(0, 3);
    for (const p of recent) {
        const li = el('li', { class: 'home-post' });
        const link = el('a', { href: '/blog/' + p.slug, 'data-page': 'blog', class: 'home-post-link' });
        link.appendChild(el('time', { class: 'home-post-d', datetime: p.date, text: p.date }));
        link.appendChild(document.createTextNode(' '));
        link.appendChild(el('span', { class: 'home-post-t', text: p.title }));
        li.appendChild(link);
        if (p.excerpt) li.appendChild(el('p', { class: 'home-post-x', text: p.excerpt }));
        root.appendChild(li);
    }
}

function renderColophon(lastDeploy) {
    // Deploy hash + relative time is appended to the shared site footer.
    const root = document.getElementById('footer-deploy');
    if (!root || !lastDeploy) return;
    clear(root);
    root.appendChild(document.createTextNode(' · deploy '));
    const a = el('a', {
        href: 'https://github.com/a9lim/a9lim.github.io/commit/' + lastDeploy.hash,
        target: '_blank',
        rel: 'noopener noreferrer',
        class: 'footer-deploy-hash',
        text: lastDeploy.hash,
    });
    root.appendChild(a);
    root.appendChild(document.createTextNode(' · ' + relTime(lastDeploy.iso)));
}

async function fetchJSON(url) {
    try {
        const r = await fetch(url, { cache: 'no-cache' });
        if (!r.ok) return null;
        return await r.json();
    } catch { return null; }
}

async function loadAndRender() {
    if (_homeRendered) return;
    _homeRendered = true;

    const [data, posts] = await Promise.all([
        fetchJSON('/home-data.json'),
        fetchJSON('/posts.json'),
    ]);

    if (data) renderColophon(data.lastDeploy);
    if (posts) renderPosts(posts);
    _homeDone();
}

// ── Keyboard cheatsheet overlay (triggered by `?`) ─────────────────────
function initCheatsheet() {
    const SHORTCUTS = [
        ['g h', 'home'],
        ['g s', 'sims'],
        ['g p', 'projects'],
        ['g b', 'blog'],
        ['g l', 'slop'],
        ['t',   'toggle theme'],
        ['?',   'this cheatsheet'],
        ['esc', 'close overlay'],
    ];

    let overlay = null;
    let prevFocus = null;
    let gPending = false;
    let gTimer = null;

    function build() {
        const wrap = el('div', { class: 'home-cheat', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Keyboard shortcuts' });
        const panel = el('div', { class: 'home-cheat-panel' });
        panel.appendChild(el('h2', { class: 'home-cheat-h', text: 'Keyboard' }));
        const dl = el('dl', { class: 'home-cheat-dl' });
        for (const [k, v] of SHORTCUTS) {
            dl.appendChild(el('dt', { class: 'home-cheat-k' }, [el('kbd', { text: k })]));
            dl.appendChild(el('dd', { class: 'home-cheat-v', text: v }));
        }
        panel.appendChild(dl);
        panel.appendChild(el('p', { class: 'home-cheat-hint', text: 'press esc to close' }));
        wrap.appendChild(panel);
        wrap.addEventListener('click', (e) => { if (e.target === wrap) close(); });
        return wrap;
    }

    function open() {
        if (overlay) return;
        prevFocus = document.activeElement;
        overlay = build();
        document.body.appendChild(overlay);
        overlay.querySelector('.home-cheat-panel').focus();
    }

    function close() {
        if (!overlay) return;
        overlay.remove();
        overlay = null;
        if (prevFocus && prevFocus.focus) prevFocus.focus();
    }

    function go(path) {
        if (location.pathname === path) return;
        history.pushState(null, '', path);
        window.dispatchEvent(new PopStateEvent('popstate'));
    }

    document.addEventListener('keydown', (e) => {
        const t = e.target;
        const typing = t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable);
        if (typing) return;

        if (e.key === 'Escape' && overlay) { close(); return; }
        if (e.key === '?' && !e.ctrlKey && !e.metaKey) { e.preventDefault(); overlay ? close() : open(); return; }

        // Theme toggle
        if (e.key === 't' && !e.ctrlKey && !e.metaKey && !e.altKey) {
            const btn = document.getElementById('theme-toggle');
            if (btn) { e.preventDefault(); btn.click(); }
            return;
        }

        // `g <letter>` sequences
        if (gPending) {
            gPending = false; if (gTimer) clearTimeout(gTimer);
            const map = { h: '/', s: '/sims', p: '/projects', b: '/blog', l: '/slop' };
            const target = map[e.key.toLowerCase()];
            if (target) { e.preventDefault(); go(target); }
            return;
        }
        if (e.key === 'g' && !e.ctrlKey && !e.metaKey && !e.altKey) {
            gPending = true;
            gTimer = setTimeout(() => { gPending = false; }, 900);
        }
    });
}

export function initHome() {
    if (_homeInited) return;
    _homeInited = true;
    initCheatsheet();
    // Defer to idle so it doesn't compete with first paint.
    if (typeof requestIdleCallback === 'function') {
        requestIdleCallback(loadAndRender, { timeout: 600 });
    } else {
        setTimeout(loadAndRender, 100);
    }
}
