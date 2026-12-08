// ─── Blog Listing & Post Rendering ───
// Fetches posts.json for the listing and canonical .md files from content/posts/.
// Caches both in memory. Shows shimmer skeletons during loads.

import { parseMarkdown, stripFrontmatter } from './markdown.js';
import { triggerFadeIns } from './animations.js';

let postsCache = null;   // posts.json result (fetched once)
const mdCache = {};      // slug -> raw markdown text
let katexLoaded = false;
let _activeTag = null;        // ?tag= slug narrowing the listing, or null

const FETCH_TIMEOUT = 10000;
const KATEX_VERSION = '0.16.11';
const KATEX_BASE = 'https://cdn.jsdelivr.net/npm/katex@' + KATEX_VERSION + '/dist';

function loadKaTeX() {
    if (katexLoaded) return Promise.resolve();
    katexLoaded = true;
    const css = document.createElement('link');
    css.rel = 'stylesheet';
    css.href = KATEX_BASE + '/katex.min.css';
    css.crossOrigin = 'anonymous';
    document.head.appendChild(css);
    return new Promise(function (resolve) {
        const js = document.createElement('script');
        js.src = KATEX_BASE + '/katex.min.js';
        js.crossOrigin = 'anonymous';
        js.onload = function () {
            const ar = document.createElement('script');
            ar.src = KATEX_BASE + '/contrib/auto-render.min.js';
            ar.crossOrigin = 'anonymous';
            ar.onload = resolve;
            document.head.appendChild(ar);
        };
        document.head.appendChild(js);
    });
}

// Macros posts may use without redefining them per formula. Mirrors the
// preamble shorthands of the papers these posts are drawn from.
const KATEX_MACROS = {
    '\\F': '\\mathbb{F}',
    '\\Z': '\\mathbb{Z}',
    '\\Tr': '\\operatorname{Tr}',
    '\\Arf': '\\operatorname{Arf}',
    '\\rad': '\\operatorname{rad}',
    '\\rank': '\\operatorname{rank}',
    '\\wt': '\\operatorname{wt}',
    '\\Span': '\\operatorname{span}',
    '\\supp': '\\operatorname{supp}'
};

function renderMath(el) {
    if (typeof renderMathInElement === 'function') {
        renderMathInElement(el, {
            delimiters: [
                { left: '$$', right: '$$', display: true },
                { left: '$', right: '$', display: false }
            ],
            macros: KATEX_MACROS,
            throwOnError: false
        });
    }
}

function formatDate(iso) {
    // Append time to avoid timezone-shift date drift
    const d = new Date(iso + 'T00:00:00');
    const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    return months[d.getMonth()] + ' ' + d.getDate() + ', ' + d.getFullYear();
}

/**
 * Byline shown opposite the date/tag line: who produced the work, and the
 * artifacts it stands on. Both fields are optional; posts without them render
 * exactly as before. Mirrored by the Worker's SSR header — keep the two in
 * step. Hrefs are validated at build time (see postLinks in tools/build.mjs).
 */
function postByline(meta) {
    const bits = [];
    if (Array.isArray(meta.authors) && meta.authors.length) {
        bits.push('<span class="blog-post-authors">'
            + meta.authors.map(escapeHtml).join(' &middot; ') + '</span>');
    }
    if (Array.isArray(meta.links) && meta.links.length) {
        bits.push('<span class="blog-post-links">' + meta.links.map(function (l) {
            return '<a href="' + escapeHtml(l.href) + '">' + escapeHtml(l.label) + '</a>';
        }).join(' &middot; ') + '</span>');
    }
    return bits.length ? '<span class="blog-post-byline">' + bits.join(' &middot; ') + '</span>' : '';
}

/** Shimmer skeleton placeholders matching blog-entry layout. */
function skeletonEntries(n) {
    let html = '';
    for (let i = 0; i < n; i++) {
        html += '<div class="skeleton-entry">'
            + '<span class="skeleton skeleton-date"></span>'
            + '<span class="skeleton skeleton-title" style="max-width:' + (200 + Math.random() * 200) + 'px"></span>'
            + '<span class="skeleton skeleton-tag"></span>'
            + '</div>';
    }
    return html;
}

function fetchWithTimeout(url, ms) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), ms);
    return fetch(url, { signal: controller.signal })
        .finally(() => clearTimeout(timer));
}

function clearNode(node) {
    while (node && node.firstChild) node.removeChild(node.firstChild);
}

function renderListingError($, msg) {
    clearNode($.blogListCt);
    const wrap = document.createElement('div');
    wrap.className = 'blog-error';
    const p = document.createElement('p');
    p.textContent = msg;
    wrap.appendChild(p);
    $.blogListCt.appendChild(wrap);
    triggerFadeIns(document.getElementById('page-blog'));
}

function renderListingEmpty($, msg) {
    clearNode($.blogListCt);
    const wrap = document.createElement('div');
    wrap.className = 'blog-empty';
    const p = document.createElement('p');
    p.textContent = msg;
    wrap.appendChild(p);
    $.blogListCt.appendChild(wrap);
    triggerFadeIns(document.getElementById('page-blog'));
}

/** Listing URL for a filter chip, built from the live URL — as in projects-page.js. */
function filterHref(slug) {
    const url = new URL(window.location.href);
    url.pathname = '/blog';
    if (slug) url.searchParams.set('tag', slug);
    else url.searchParams.delete('tag');
    return url.pathname + url.search;
}

/**
 * Chip row above the listing. Slugs come from posts.json (generated from each
 * label at build time); the chip text is the `tag` label at the same index.
 */
function renderTagFilter($, posts, active) {
    if (!$.blogTagFilter) return;
    clearNode($.blogTagFilter);
    const index = new Map();
    for (const p of posts) {
        const slugs = p.tagSlugs || [];
        const labels = p.tag || [];
        slugs.forEach((slug, i) => {
            const seen = index.get(slug);
            if (seen) { seen.count++; return; }
            index.set(slug, { label: labels[i] == null ? slug : labels[i], count: 1 });
        });
    }
    const sorted = [...index.entries()]
        .sort((a, b) => b[1].count - a[1].count || a[1].label.localeCompare(b[1].label));

    const chip = (slug, label, count) => {
        const a = document.createElement('a');
        a.className = 'tag-chip';
        a.href = filterHref(slug);
        a.setAttribute('data-page', 'blog');
        const isActive = (slug || null) === active;
        if (isActive) {
            a.classList.add('active');
            a.setAttribute('aria-current', 'true');
        }
        a.appendChild(document.createTextNode(label));
        if (count != null) {
            const c = document.createElement('span');
            c.className = 'tag-chip-count';
            c.textContent = String(count);
            a.appendChild(c);
        }
        $.blogTagFilter.appendChild(a);
    };

    chip(null, 'all', null);
    for (const [slug, e] of sorted) chip(slug, e.label, e.count);
}

function renderListingPosts($, posts) {
    clearNode($.blogListCt);
    for (const p of posts) {
        const { title, tag: tags } = p;
        const a = document.createElement('a');
        a.href = '/blog/' + p.slug;
        a.className = 'blog-entry';
        a.setAttribute('data-page', 'blog');
        const dateEl = document.createElement('span');
        dateEl.className = 'blog-date';
        dateEl.textContent = formatDate(p.date);
        a.appendChild(dateEl);
        const titleEl = document.createElement('span');
        titleEl.className = 'blog-title';
        titleEl.textContent = title;
        a.appendChild(titleEl);
        // Only dev builds (draft/, DRAFTS=1) ever carry a draft entry.
        if (p.draft) {
            const draftEl = document.createElement('span');
            draftEl.className = 'blog-tag blog-tag-draft';
            draftEl.textContent = 'draft';
            a.appendChild(draftEl);
        }
        if (tags) {
            const tagArr = Array.isArray(tags) ? tags : [tags];
            for (const t of tagArr) {
                const tEl = document.createElement('span');
                tEl.className = 'blog-tag';
                tEl.textContent = t;
                a.appendChild(tEl);
            }
        }
        $.blogListCt.appendChild(a);
    }
    triggerFadeIns(document.getElementById('page-blog'));
}

export async function showBlogListing($, tag) {
    $.blogListing.style.display = '';
    $.blogPost.style.display = 'none';
    _activeTag = tag || null;

    if (!postsCache) {
        $.blogListCt.innerHTML = skeletonEntries(5);
        try {
            const res = await fetchWithTimeout('/posts.json', FETCH_TIMEOUT);
            postsCache = await res.json();
        } catch (e) {
            renderListingError($, e.name === 'AbortError'
                ? 'Request timed out. Please try again.'
                : 'Could not load posts.');
            return;
        }
    }

    if (!postsCache.length) {
        renderListingEmpty($, 'No posts yet.');
        return;
    }

    renderListingView($);

    triggerFadeIns(document.getElementById('page-blog'));
}

/** Chip row + the posts surviving the active filter. */
function renderListingView($) {
    renderTagFilter($, postsCache, _activeTag);
    // An unknown slug (stale link, hand-typed) filters to nothing rather than
    // silently showing everything — the chip row above is the way back.
    const shown = _activeTag
        ? postsCache.filter(p => (p.tagSlugs || []).includes(_activeTag))
        : postsCache;
    if (!shown.length) {
        renderListingEmpty($, 'Nothing here with that tag.');
        return;
    }
    renderListingPosts($, shown);
}

export async function showBlogPost(slug, $) {
    $.blogListing.style.display = 'none';
    $.blogPost.style.display = '';
    $.blogContent.innerHTML = '<div class="skeleton" style="height:24px;width:120px;margin-bottom:12px"></div>'
        + '<div class="skeleton" style="height:36px;width:80%;margin-bottom:40px"></div>'
        + '<div class="skeleton" style="height:14px;width:100%;margin-bottom:10px"></div>'
        + '<div class="skeleton" style="height:14px;width:90%;margin-bottom:10px"></div>'
        + '<div class="skeleton" style="height:14px;width:95%;margin-bottom:10px"></div>'
        + '<div class="skeleton" style="height:14px;width:70%"></div>';
    triggerFadeIns(document.getElementById('page-blog'));

    // Metadata is optional for rendering — post body works without it.
    if (!postsCache) {
        try {
            const res = await fetchWithTimeout('/posts.json', FETCH_TIMEOUT);
            postsCache = await res.json();
        } catch (e) { /* continue without metadata */ }
    }

    const meta = postsCache ? postsCache.find(p => p.slug === slug) : null;

    if (!mdCache[slug]) {
        try {
            const res = await fetchWithTimeout('/content/posts/' + encodeURIComponent(slug) + '.md', FETCH_TIMEOUT);
            if (!res.ok) throw new Error(res.status);
            mdCache[slug] = await res.text();
        } catch (e) {
            const msg = e.name === 'AbortError' ? 'Request timed out. Please try again.' : 'Post not found.';
            $.blogContent.innerHTML = '<p class="blog-error">' + escapeHtml(msg) + '</p>';
            triggerFadeIns(document.getElementById('page-blog'));
            return;
        }
    }

    let header = '<div class="blog-post-header">';
    if (meta) {
        header += '<div class="blog-post-meta">'
            + '<span class="blog-post-date">' + formatDate(meta.date)
            + (meta.tag ? ' &middot; ' + (Array.isArray(meta.tag) ? meta.tag : [meta.tag]).map(escapeHtml).join(', ') : '') + '</span>'
            + postByline(meta)
            + '</div>';
        header += '<h1 class="blog-post-title">' + escapeHtml(meta.title) + '</h1>';
    }
    header += '</div>';

    const rendered = parseMarkdown(stripFrontmatter(mdCache[slug]));
    // Content is from trusted local markdown files (content/posts/*.md), not user input
    $.blogContent.innerHTML = header + '<div class="blog-content">' + rendered + '</div>';

    if (/\$/.test(mdCache[slug])) {
        loadKaTeX().then(function () { renderMath($.blogContent); });
    }

    // Wire up any switcher figures emitted by the markdown parser. Each
    // figure has a `.mode-toggles` + `.mode-btn[data-panel]` group; the
    // shared `_forms.bindModeGroup` handles the sliding indicator and
    // active-state swap. Panel visibility is driven by `.active`.
    $.blogContent.querySelectorAll('.switcher-figure').forEach(function (fig) {
        var toggles = fig.querySelector('.mode-toggles');
        var panels = fig.querySelectorAll('.switcher-panel');
        if (!toggles || !panels.length || typeof _forms === 'undefined') return;
        _forms.bindModeGroup(toggles, 'panel', function (idx) {
            var i = parseInt(idx, 10);
            panels.forEach(function (p, n) { p.classList.toggle('active', n === i); });
        });
    });

    bindImageLightbox($.blogContent);
    manageIframeLifecycle($.blogContent);

    triggerFadeIns(document.getElementById('page-blog'));
}

// Plotly figures inside `iframe` directives each open their own WebGL
// context plus Canvas2D for label rendering. Holding several open at once
// trips Chrome's per-tab WebGL context cap ("Too many active WebGL
// contexts") and its Canvas2D readback hint. To stay under the cap, we
// strip src on every iframe at render time and only restore it when the
// frame is near the viewport. When it scrolls far away we swap src back
// to about:blank, which fully tears the inner document (and its WebGL
// context) down. The single shared observer is recreated per post so we
// don't leak across navigations.
let _iframeObserver = null;
const IFRAME_ROOT_MARGIN = '800px 0px';

function manageIframeLifecycle(root) {
    if (_iframeObserver) {
        _iframeObserver.disconnect();
        _iframeObserver = null;
    }
    if (!root || !('IntersectionObserver' in window)) return;
    const iframes = root.querySelectorAll('iframe[loading="lazy"]');
    if (!iframes.length) return;

    iframes.forEach(function (f) {
        const original = f.getAttribute('src');
        if (original && original !== 'about:blank') {
            f.dataset.src = original;
            // Defer the actual load to the observer so we don't fetch
            // every plotly bundle on first paint.
            f.setAttribute('src', 'about:blank');
        }
    });

    _iframeObserver = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
            const f = entry.target;
            const cur = f.getAttribute('src');
            const hasSrc = cur && cur !== 'about:blank';
            if (entry.isIntersecting) {
                if (!hasSrc && f.dataset.src) f.setAttribute('src', f.dataset.src);
            } else if (hasSrc) {
                f.setAttribute('src', 'about:blank');
            }
        });
    }, { rootMargin: IFRAME_ROOT_MARGIN });

    iframes.forEach(function (f) { _iframeObserver.observe(f); });
}

let _lightboxLastFocus = null;
let _lightboxEscHandler = null;

function openLightbox(src, alt) {
    closeLightbox();
    _lightboxLastFocus = document.activeElement;
    const overlay = document.createElement('div');
    overlay.className = 'blog-lightbox';
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-label', alt || 'image');
    overlay.tabIndex = -1;
    const inner = document.createElement('div');
    inner.className = 'blog-lightbox-inner';
    const img = document.createElement('img');
    img.src = src;
    if (alt) img.alt = alt;
    inner.appendChild(img);
    overlay.appendChild(inner);
    overlay.addEventListener('click', closeLightbox);
    document.body.appendChild(overlay);
    document.body.classList.add('blog-lightbox-open');
    overlay.focus();
    _lightboxEscHandler = function (e) {
        if (e.key === 'Escape') { e.preventDefault(); closeLightbox(); }
    };
    document.addEventListener('keydown', _lightboxEscHandler);
}

function closeLightbox() {
    const overlay = document.querySelector('.blog-lightbox');
    if (!overlay) return;
    overlay.remove();
    document.body.classList.remove('blog-lightbox-open');
    if (_lightboxEscHandler) {
        document.removeEventListener('keydown', _lightboxEscHandler);
        _lightboxEscHandler = null;
    }
    if (_lightboxLastFocus && typeof _lightboxLastFocus.focus === 'function') {
        _lightboxLastFocus.focus();
    }
    _lightboxLastFocus = null;
}

function bindImageLightbox(root) {
    root.querySelectorAll('img').forEach(function (img) {
        img.classList.add('zoomable');
        img.addEventListener('click', function (e) {
            e.preventDefault();
            openLightbox(img.currentSrc || img.src, img.alt || '');
        });
        img.addEventListener('keydown', function (e) {
            if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                openLightbox(img.currentSrc || img.src, img.alt || '');
            }
        });
        img.tabIndex = 0;
        img.setAttribute('role', 'button');
        img.setAttribute('aria-label', 'open ' + (img.alt || 'image') + ' full size');
    });
}
