// Home-page figures: record 50% time horizons with two fits, after Benjamin
// Todd's log-log chart of 9 November 2026, and below them the hyperbola refit
// as of each release. The points live in content/home/horizons.md;
// tools/horizon-fit.mjs fits the AECI and OECI pooled-horizon maps, all three
// frontier views (aeci, oeci, combined hours), their bands, and each view's
// rolling refits at build time, and horizon-data.js carries the result and the
// figure's copy. Drawn as SVG and styled through the palette's CSS variables,
// so a theme change needs no redraw; a resize or a toggle does.
//
// A toggle tweens. Each figure draws a view (a leaf of toggle settings with a
// key), or mid-way a blend of two, {a, b, e}, which is itself a view: every
// mark sits at the eased mix of where the two views put it, and what only one
// view shows fades with e. A toggle mid-way starts from what is on screen.

import { HORIZON } from './horizon-data.js';
import { homeReady } from './home.js';

const NS = 'http://www.w3.org/2000/svg';
const T0 = 2019;
const VIEWS_LIST = ['aeci', 'oeci', 'hours'];
const MAX_TS = Math.max(...VIEWS_LIST.map((k) => HORIZON.views[k].hyperbolic.ts));
// The date axes end past every view's fitted singularity.
const T_END = Math.max(2029, Math.ceil(MAX_TS + 0.25));
const POINTS = HORIZON.points;
const MAPS = HORIZON.maps;

// Each y view maps cleanly onto the same hours span [H_LOW, H_HIGH], so every
// model stays at the same vertical height as you switch between AECI, OECI,
// and TH.
const toHours = (v, key) => MAPS[key].b0 + MAPS[key].b1 * (v - 150);
const toIndex = (h, key) => 150 + (h - MAPS[key].b0) / MAPS[key].b1;
const toHoursOf = (v, view) => (view === 'hours' ? v : toHours(v, view));
const fromHoursTo = (h, view) => (view === 'hours' ? h : toIndex(h, view));
const convertVal = (v, fromView, toView) => (fromView === toView ? v : fromHoursTo(toHoursOf(v, fromView), toView));

const H_LOW = Math.log2(1 / 3600) - 0.5;   // just below 1 sec
const H_HIGH = Math.log2(20000);           // 10 work years (20,000 h)
const HOUR_TICKS = [1 / 3600, 1 / 60, 1, 40, 2000];
const stepTicks = (dom, step) => {
    const out = [];
    for (let v = Math.ceil(dom[0] / step) * step; v <= dom[1] + 1e-9; v += step) out.push([v, String(v)]);
    return out;
};
const AECI_DOM = [toIndex(H_LOW, 'aeci'), toIndex(H_HIGH, 'aeci')];
const OECI_DOM = [toIndex(H_LOW, 'oeci'), toIndex(H_HIGH, 'oeci')];
const Y = {
    aeci: { dom: AECI_DOM, title: 'axisAeci', ticks: () => stepTicks(AECI_DOM, 40) },
    oeci: { dom: OECI_DOM, title: 'axisOeci', ticks: () => stepTicks(OECI_DOM, 20) },
    hours: { dom: [H_LOW, H_HIGH], title: 'axisHorizon', ticks: () => HOUR_TICKS.map((h, i) => [Math.log2(h), U.ticks[i]]) },
};

// Map from global point index -> position in each view's frontier array.
const POS_IN = Object.fromEntries(
    VIEWS_LIST.map((k) => [k, new Map(HORIZON.views[k].indices.map((gi, li) => [gi, li]))])
);
// Native pooled-hour height of any emitted point (measured or via its index map).
const POINT_HOURS = POINTS.map((p) => (p.th ? p.th[0] : p.aeci ? toHours(p.aeci[0], 'aeci') : toHours(p.oeci[0], 'oeci')));
const pointYIn = (gi, view) => {
    const li = POS_IN[view].get(gi);
    if (li != null) return HORIZON.views[view].points[li][0];
    return fromHoursTo(POINT_HOURS[gi], view);
};

// Remove OTHER_LAB ghost logic — every view includes the other lab's converted
// frontier models directly in its fit (kind === 2, drawn in red).

function curves(view) {
    const { hyperbolic: h, piecewise: p } = HORIZON.views[view];
    const [b0, b1, b2, b3] = p.b;
    return {
        hyp: (t) => (t < h.ts ? h.a - h.alpha * Math.log2(h.ts - t) : Infinity),
        pw: (t) => b0 + b1 * (t - T0) + b2 * Math.max(t - p.c1, 0) + b3 * Math.max(t - p.c2, 0),
    };
}

// x: calendar date, or log time left before this view's fitted singularity.
function xAxis(mode, ts) {
    return mode === 'lin'
        ? { dom: [2019, T_END], of: (t) => t, inv: (v) => v }
        : { dom: [1, Math.log10(0.25)], of: (t) => Math.log10(ts - t), inv: (v) => ts - 10 ** v };
}

// Units and dates: formatting, not copy, so they stay here.
const U = {
    months: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
    month: (y, m) => `${U.months[m]} ${y}`,
    yr: (v) => (v >= 1 ? `${v} yr` : `${Math.round(v * 12)} mo`),
    span: (v) => (v >= 1 ? `${v < 10 ? v.toFixed(1) : Math.round(v)} yr` : v * 12 >= 1 ? `${Math.round(v * 12)} mo` : `${Math.round(v * 52)} wk`),
    units: ['sec', 'min', 'hr', 'day', 'wk', 'yr'],
    amount: (n, unit) => `${n} ${unit}`,
    ticks: ['1 sec', '1 min', '1 hr', '1 wk', '1 yr'],
    sep: ' · ',
};

const copy = (k) => HORIZON.copy[k];

function month(t) {
    const y = Math.floor(t);
    return U.month(y, Math.min(11, Math.floor((t - y) * 12)));
}

// Work time, as on the axis: a day is 8 hours, a week 40, a year 2,000.
const UNIT_HOURS = [1 / 3600, 1 / 60, 1, 8, 40, 2000];

function hours(h) {
    if (!Number.isFinite(h)) return '∞';
    let i = UNIT_HOURS.length - 1;
    while (i > 0 && h < UNIT_HOURS[i]) i--;
    const v = h / UNIT_HOURS[i];
    return U.amount(v < 10 ? v.toFixed(1) : Math.round(v).toLocaleString('en-US'), U.units[i]);
}

function decimalYear(d) {
    const y = d.getUTCFullYear();
    const a = Date.UTC(y, 0, 1), b = Date.UTC(y + 1, 0, 1);
    return y + (d.getTime() - a) / (b - a);
}

function node(tag, attrs, parent, text) {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (text != null) n.textContent = text;
    if (parent) parent.appendChild(n);
    return n;
}

function pinIntoView(el) {
    if (!el) return;
    const events = ['wheel', 'touchstart', 'keydown', 'pointerdown'];
    const opts = { capture: true, passive: true };
    let done = false, timer = 0;
    const stop = () => {
        done = true;
        clearTimeout(timer);
        ro.disconnect();
        if (document.fonts) document.fonts.removeEventListener('loadingdone', go);
        for (const e of events) window.removeEventListener(e, stop, opts);
    };
    const go = () => {
        if (done) return;
        el.scrollIntoView({ block: 'start', behavior: 'instant' });
        clearTimeout(timer);
        if (document.visibilityState === 'visible') timer = setTimeout(stop, 5000);
    };
    const ro = new ResizeObserver(go);
    for (const e of events) window.addEventListener(e, stop, opts);
    if (document.fonts) document.fonts.addEventListener('loadingdone', go);
    ro.observe(el.closest('.home-wrap') || document.body);
    go();
    Promise.all([homeReady, document.fonts ? document.fonts.ready : null]).then(go);
}

const DIAMOND = (x, y, r) => `M${x} ${y - r}L${x + r} ${y}L${x} ${y + r}L${x - r} ${y}Z`;

// Format a point's readout for the hover caption.
function formatPointCaption(gi, activeView) {
    const p = POINTS[gi];
    const parts = [p.name, month(p.t)];
    const fmtH = (arr, conv) => {
        const pre = conv ? '≈ ' : '';
        return `${pre}${hours(2 ** arr[0])}${arr[1] == null ? '' : ` (95%: ${hours(2 ** arr[1])} – ${hours(2 ** arr[2])})`}`;
    };
    const fmtIdx = (label, arr, conv, pct) => {
        const pre = conv ? '≈ ' : '';
        const d = conv ? 0 : 1;
        return `${pre}${label} ${arr[0].toFixed(d)}${arr[1] == null ? '' : ` (${pct}: ${arr[1].toFixed(d)}–${arr[2].toFixed(d)})`}`;
    };
    // Horizon reading: native if measured, else from the hours view (or mapped directly).
    const hLi = POS_IN.hours.get(gi);
    if (p.th) parts.push(fmtH(p.th, false));
    else if (hLi != null) parts.push(fmtH(HORIZON.views.hours.points[hLi], true));
    else parts.push(`≈ ${hours(2 ** POINT_HOURS[gi])}`);

    // Index readings: always show native AECI or OECI when present; also show active index if converted.
    if (p.aeci) {
        parts.push(fmtIdx('AECI', p.aeci, false, '95%'));
    } else if (activeView === 'aeci') {
        const li = POS_IN.aeci.get(gi);
        if (li != null) parts.push(fmtIdx('AECI', HORIZON.views.aeci.points[li], true, '95%'));
    }
    if (p.oeci) {
        parts.push(fmtIdx('OECI', p.oeci, false, '90%'));
    } else if (activeView === 'oeci') {
        const li = POS_IN.oeci.get(gi);
        if (li != null) parts.push(fmtIdx('OECI', HORIZON.views.oeci.points[li], true, '95%'));
    }
    return parts.join(U.sep);
}

// A fit's 95% band at time t, interpolated on the view's band grid.
function bandAt(view, name, t) {
    const band = HORIZON.views[view].band, grid = band.t;
    if (!(t > grid[0] && t < grid[grid.length - 1])) return null;
    let lo = 0, hi = grid.length - 1;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (grid[mid] <= t) lo = mid; else hi = mid; }
    const f = grid[hi] > grid[lo] ? (t - grid[lo]) / (grid[hi] - grid[lo]) : 0;
    const atv = (k) => {
        const a = band[name][lo][k], b = band[name][hi][k];
        return a == null || b == null ? Infinity : a + (b - a) * f;
    };
    return [atv(0), atv(1)];
}

function fitReading(view, y, band) {
    const label = view === 'aeci' ? 'AECI' : view === 'oeci' ? 'OECI' : null;
    const v = !Number.isFinite(y) ? '∞' : label ? `${label} ${y.toFixed(0)}` : hours(2 ** y);
    if (!band || !Number.isFinite(band[0])) return v;
    const ci = label
        ? `${band[0].toFixed(0)}–${Number.isFinite(band[1]) ? band[1].toFixed(0) : '∞'}`
        : `${hours(2 ** band[0])} – ${hours(2 ** band[1])}`;
    return `${v} (95%: ${ci})`;
}

function singText(h) {
    return copy('caption')
        .replace('{date}', month(h.ts))
        .replace('{low}', month(h.low))
        .replace('{high}', Number.isFinite(h.high) ? month(h.high) : '∞')
        .replace('{exponent}', h.exponent == null ? '' : h.exponent.toFixed(2));
}

function span(v) {
    return !Number.isFinite(v) ? '∞' : v <= 0 ? '0' : U.span(v);
}

// ── Tweening ──

const TWEEN_MS = 650;
const still = () => window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const leaves = (v, out = []) => { if (v.a) { leaves(v.a, out); leaves(v.b, out); } else out.push(v); return out; };
const mix = (p, q, e) => (Number.isFinite(p) ? (Number.isFinite(q) ? p + (q - p) * e : p) : q);
const at = (v, f) => (v.a ? mix(at(v.a, f), at(v.b, f), v.e) : f(v));

function siteEase() {
    const m = getComputedStyle(document.documentElement).getPropertyValue('--ease-out').match(/cubic-bezier\(([^)]+)\)/);
    const [x1, y1, x2, y2] = m ? m[1].split(',').map(Number) : [0.23, 1, 0.32, 1];
    const b = (p1, p2, s) => 3 * p1 * s * (1 - s) ** 2 + 3 * p2 * s * s * (1 - s) + s ** 3;
    return (p) => {
        let lo = 0, hi = 1, s = p;
        for (let i = 0; i < 24; i++) { s = (lo + hi) / 2; if (b(x1, x2, s) < p) lo = s; else hi = s; }
        return b(y1, y2, s);
    };
}

function tweener(draw) {
    let view = null, raf = 0, ease = null;
    return {
        go(next) {
            if (view && !view.a && view.key === next.key) return;
            cancelAnimationFrame(raf);
            if (!view || still()) { view = next; draw(view, true); return; }
            ease = ease || siteEase();
            const from = view, start = performance.now();
            const step = (t) => {
                const p = Math.min(1, (t - start) / TWEEN_MS);
                view = p < 1 ? { a: from, b: next, e: ease(p) } : next;
                draw(view, p === 1);
                if (p < 1) raf = requestAnimationFrame(step);
            };
            raf = requestAnimationFrame(step);
        },
        redraw() { if (view) draw(view, !view.a); },
    };
}

// ── Shared frame ──

const figHeight = (W) => Math.round(Math.max(320, Math.min(W < 560 ? W : W * 0.62, window.innerHeight - 280, 640)));

function frame(svg, W, H, labels) {
    const m = { l: 0, r: 10, t: 40, b: 46 };
    let widest = 0;
    for (const lab of labels) {
        const txt = node('text', { class: 'hz-tick' }, svg, lab);
        widest = Math.max(widest, txt.getComputedTextLength());
        svg.removeChild(txt);
    }
    m.l = Math.ceil(widest) + 14;
    return { W, H, m, pw: W - m.l - m.r, ph: H - m.t - m.b };
}

function scales(L, xv, ydom, wall) {
    const { W, H, m, pw, ph } = L;
    const sx = (v) => m.l + (v - xv.dom[0]) / (xv.dom[1] - xv.dom[0]) * pw;
    const sy = (v) => m.t + ph - (v - ydom[0]) / (ydom[1] - ydom[0]) * ph;
    return {
        xv,
        x: (t) => Math.max(-4 * W, Math.min(5 * W, t >= wall ? Infinity : sx(xv.of(t)))),
        y: (v) => Math.max(-4 * H, Math.min(5 * H, sy(v))),
    };
}

function mixer(view, S) {
    return {
        X: (g) => at(view, (l) => S.get(l).x(typeof g === 'function' ? g(l) : g)),
        Y: (g) => at(view, (l) => S.get(l).y(g(l))),
        O: (p) => at(view, (l) => (p(l) ? 1 : 0)),
    };
}

const fade = (el, o) => { if (o < 0.999) el.setAttribute('opacity', o.toFixed(3)); return el; };
const inPlot = (L, x) => x >= L.m.l - 1 && x <= L.m.l + L.pw + 1;

function drawAxes(svg, L, P, spec) {
    const { W, m, pw, ph } = L;
    const inY = (y) => y >= m.t - 1 && y <= m.t + ph + 1;
    for (const { g, lab, show } of spec.yTicks) {
        const o = P.O(show), y = P.Y(g);
        if (o < 0.005 || !inY(y)) continue;
        fade(node('line', { class: 'hz-grid', x1: m.l, x2: m.l + pw, y1: y, y2: y }, svg), o);
        fade(node('text', { class: 'hz-tick', 'text-anchor': 'end', x: m.l - 10, y: y + 4.5 }, svg, lab), o);
    }
    for (const { g, lab, show } of spec.xTicks) {
        const o = P.O(show), x = P.X(g);
        if (o < 0.005 || !inPlot(L, x)) continue;
        fade(node('line', { class: 'hz-grid', x1: x, x2: x, y1: m.t, y2: m.t + ph }, svg), o);
        fade(node('line', { class: 'hz-axis', x1: x, x2: x, y1: m.t + ph, y2: m.t + ph + 5 }, svg), o);
        const txt = fade(node('text', { class: 'hz-tick', x, y: m.t + ph + 22, 'text-anchor': 'middle' }, svg, lab), o);
        const half = txt.getComputedTextLength() / 2;
        if (x + half > W) txt.setAttribute('x', W - half);
    }
    for (const [list, pos] of [[spec.yTitles, { x: 0, y: m.t - 14 }], [spec.xTitles, { x: m.l + pw, y: L.H - 4, 'text-anchor': 'end' }]]) {
        for (const title of new Set(list.map((t) => t.title))) {
            const o = P.O((l) => list.some((t) => t.title === title && t.show(l)));
            if (o >= 0.005) fade(node('text', { class: 'hz-title', ...pos }, svg, copy(title)), o);
        }
    }
    node('line', { class: 'hz-axis', x1: m.l, x2: m.l + pw, y1: m.t + ph, y2: m.t + ph }, svg);
    let prev = -Infinity, row = 0;
    for (const mk of spec.marks) {
        const x = P.X(mk.g);
        if (mk.o < 0.005 || !inPlot(L, x)) continue;
        fade(node('line', { class: mk.cls, x1: x, x2: x, y1: m.t, y2: m.t + ph }, svg), mk.o);
        const txt = fade(node('text', { class: 'hz-mark', 'text-anchor': 'middle' }, svg, mk.lab), mk.o);
        const tw = txt.getComputedTextLength();
        const cx = Math.min(W - m.r - tw / 2, x);
        row = cx - tw / 2 < prev + 8 ? row + 1 : 0;
        txt.setAttribute('x', cx);
        txt.setAttribute('y', m.t - 8 - row * 15);
        prev = cx + tw / 2;
    }
}

function plotGroup(svg, L, id, pad = 0) {
    const { m, pw, ph } = L;
    node('rect', { x: m.l - pad, y: m.t - pad, width: pw + 2 * pad, height: ph + 2 * pad }, node('clipPath', { id }, node('defs', {}, svg)));
    return node('g', { 'clip-path': `url(#${id})` }, svg);
}

function singStrip(g, L, P, lowOf, highOf, o) {
    if (o < 0.005) return;
    const xa = P.X(lowOf), xb = P.X(highOf);
    const x0 = Math.max(L.m.l, Math.min(xa, xb)), x1 = Math.min(L.m.l + L.pw, Math.max(xa, xb));
    fade(node('rect', { class: 'hz-sing-band', x: x0, y: L.m.t, width: Math.max(0, x1 - x0), height: L.ph }, g), o);
}

const pathOf = (pts) => (pts.length > 1 ? 'M' + pts.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join('L') : '');
const finite = ([x, y]) => Number.isFinite(x) && Number.isFinite(y);

// Dense date grid covering linear dates and log-approach toward every view's singularity.
const FIT_DATES = (() => {
    const out = [];
    for (let i = 0; i <= 480; i++) out.push(2017.5 + (T_END - 2017.5) * i / 480);
    for (const k of VIEWS_LIST) {
        const ts = HORIZON.views[k].hyperbolic.ts;
        for (let i = 0; i <= 160; i++) out.push(ts - 10 ** (1 - 1.7 * i / 160));
    }
    return out.sort((a, b) => a - b);
})();
const CURVES = Object.fromEntries(VIEWS_LIST.map((k) => [k, curves(k)]));

export function initHorizon() {
    const fig = document.getElementById('horizon-fig');
    const cap = document.getElementById('horizon-cap');
    if (!fig || !cap) return;

    const VV = HORIZON.views;
    const state = { x: 'lin', y: 'hours', focus: -1 };
    const now = decimalYear(new Date());
    let L = null;
    let geo = null;
    let layer = null;

    const refits = initRefits(now, state.y);
    const tw = tweener(draw);
    const leaf = () => ({ x: state.x, y: state.y, key: `${state.x}/${state.y}` });
    bindToggles('horizon-fig', state, () => {
        tw.go(leaf());
        if (refits) refits.setMode(state.y);
    });

    function draw(view, settled) {
        const f = U;
        const W = Math.max(280, fig.clientWidth), H = figHeight(W), narrow = W < 560;
        while (fig.firstChild) fig.removeChild(fig.firstChild);
        const svg = node('svg', { class: 'horizon-svg', width: W, height: H, role: 'img', 'aria-label': copy('alt'), tabindex: '0' }, fig);
        const yViews = {};
        for (const k in Y) yViews[k] = { dom: Y[k].dom, title: Y[k].title, ticks: Y[k].ticks() };
        if (!L || L.W !== W || L.H !== H) L = frame(svg, W, H, Object.values(yViews).flatMap((yv) => yv.ticks.map(([, lab]) => lab)));
        const { m, ph } = L;

        const S = new Map();
        for (const l of leaves(view)) {
            if (S.has(l)) continue;
            const ts = VV[l.y].hyperbolic.ts, xv = xAxis(l.x, ts);
            S.set(l, { ...scales(L, xv, Y[l.y].dom, l.x === 'log' ? ts : Infinity), ts, fn: CURVES[l.y] });
        }
        const P = mixer(view, S);
        const sing = (l) => VV[l.y].hyperbolic;

        const isLin = (l) => l.x === 'lin', isLog = (l) => l.x === 'log';
        const xTicks = [];
        for (let yr = 2019; yr <= T_END; yr += narrow ? 2 : 1) xTicks.push({ g: yr, lab: narrow ? `’${String(yr).slice(2)}` : String(yr), show: isLin });
        for (const v of [8, 4, 2, 1, 0.5, 0.25]) xTicks.push({ g: (l) => S.get(l).ts - v, lab: f.yr(v), show: isLog });
        const yTicks = [];
        for (const k in yViews) {
            for (const [v, lab] of yViews[k].ticks) {
                yTicks.push({ g: (l) => convertVal(v, k, l.y), lab, show: (l) => l.y === k });
            }
        }
        drawAxes(svg, L, P, {
            yTicks,
            yTitles: Object.keys(Y).map((k) => ({ title: Y[k].title, show: (l) => l.y === k })),
            xTicks,
            xTitles: [{ title: 'axisDate', show: isLin }, { title: 'axisLeft', show: isLog }],
            marks: [
                { g: now, cls: 'hz-today', lab: copy('today'), o: 1 },
                { g: (l) => sing(l).ts, cls: 'hz-sing', lab: copy('singularity'), o: P.O((l) => l.x === 'lin') },
            ],
        });

        const g = plotGroup(svg, L, 'hz-clip');
        singStrip(g, L, P, (l) => sing(l).low, (l) => sing(l).high, P.O((l) => l.x === 'lin'));

        // Active view's 95% bootstrap bands
        for (const name of ['pw', 'hyp']) {
            const lower = [], upper = [];
            for (const t of FIT_DATES) {
                const x = P.X(t);
                const lo = P.Y((l) => (bandAt(l.y, name, t) || [NaN])[0]);
                const hi = P.Y((l) => (bandAt(l.y, name, t) || [NaN, NaN])[1]);
                if (!(Number.isFinite(x) && Number.isFinite(lo) && Number.isFinite(hi))) continue;
                lower.push([x, lo]);
                upper.push([x, hi]);
            }
            if (lower.length > 1) node('path', { class: `hz-band-${name}`, d: pathOf([...lower, ...upper.reverse()]) + 'Z' }, g);
        }

        // Active curves
        for (const [name, cls] of [['pw', 'hz-pw'], ['hyp', 'hz-hyp']]) {
            const pts = FIT_DATES.map((t) => [P.X(t), P.Y((l) => S.get(l).fn[name](t))]).filter(finite);
            node('path', { class: cls, d: pathOf(pts) }, g);
        }

        // Error bars (active frontier points only)
        const xy = POINTS.map((p, gi) => [P.X(p.t), P.Y((l) => pointYIn(gi, l.y))]);
        const activeO = POINTS.map((_, gi) => P.O((l) => POS_IN[l.y].has(gi)));
        const repO = POINTS.map((_, gi) => P.O((l) => {
            const li = POS_IN[l.y].get(gi);
            return li != null && VV[l.y].points[li][3] === 0;
        }));
        const convO = POINTS.map((_, gi) => P.O((l) => {
            const li = POS_IN[l.y].get(gi);
            return li != null && VV[l.y].points[li][3] === 1;
        }));
        const crossO = POINTS.map((_, gi) => P.O((l) => {
            const li = POS_IN[l.y].get(gi);
            return li != null && VV[l.y].points[li][3] === 2;
        }));

        POINTS.forEach((p, gi) => {
            const ob = P.O((l) => {
                const li = POS_IN[l.y].get(gi);
                return li != null && VV[l.y].points[li][1] != null;
            });
            if (ob < 0.005) return;
            const x = xy[gi][0];
            const y0 = P.Y((l) => { const li = POS_IN[l.y].get(gi); return li != null ? (VV[l.y].points[li][1] ?? NaN) : NaN; });
            const y1 = P.Y((l) => { const li = POS_IN[l.y].get(gi); return li != null ? (VV[l.y].points[li][2] ?? NaN) : NaN; });
            if (!Number.isFinite(y0) || !Number.isFinite(y1)) return;
            const anyConv = convO[gi] + crossO[gi];
            if (repO[gi] > 0.005) fade(node('line', { class: 'hz-bar', x1: x, x2: x, y1: y0, y2: y1 }, g), ob * (repO[gi] / Math.max(activeO[gi], 1e-6)));
            if (anyConv > 0.005) fade(node('line', { class: 'hz-bar hz-bar-conv', x1: x, x2: x, y1: y0, y2: y1 }, g), ob * (anyConv / Math.max(activeO[gi], 1e-6)));
            for (const y of [y0, y1]) fade(node('line', { class: 'hz-bar', x1: x - 3, x2: x + 3, y1: y, y2: y }, g), ob);
        });

        // Frontier points: reported (circle), 1-hop converted (black diamond), cross-index converted (red diamond)
        const pts = node('g', {}, svg);
        POINTS.forEach((_, gi) => {
            const [x, y] = xy[gi];
            if (convO[gi] > 0.005) fade(node('path', { class: 'hz-pt-d', d: DIAMOND(x, y, 5) }, pts), convO[gi]);
            if (crossO[gi] > 0.005) fade(node('path', { class: 'hz-pt-x', d: DIAMOND(x, y, 5) }, pts), crossO[gi]);
            if (repO[gi] > 0.005) fade(node('circle', { class: 'hz-pt-m', cx: x, cy: y, r: 3.6 }, pts), repO[gi]);
        });

        if (!settled) return;
        const s = S.get(view);
        layer = node('g', {}, svg);
        const hoverList = [];
        POINTS.forEach((_, gi) => {
            if (POS_IN[view.y].has(gi)) hoverList.push({ gi, xy: xy[gi], prio: 0 });
        });
        geo = { m, pw: L.pw, ph, xv: s.xv, xOf: s.x, yOf: s.y, xy: hoverList.map((h) => h.xy), hoverList, fn: s.fn };
        wire(svg);
        hover(state.focus >= 0 ? { point: state.focus } : null);
    }

    function idle() {
        cap.textContent = singText(VV[state.y].hyperbolic);
    }

    function hover(h) {
        if (!geo) return;
        while (layer.firstChild) layer.removeChild(layer.firstChild);
        if (!h) { idle(); return; }
        if (h.point != null) {
            const item = geo.hoverList[h.point];
            if (!item) { idle(); return; }
            const [x, y] = item.xy;
            node('circle', { class: 'hz-ring', cx: x, cy: y, r: 9 }, layer);
            cap.textContent = formatPointCaption(item.gi, state.y);
            return;
        }
        const t = h.t;
        const x = geo.xOf(t);
        node('line', { class: 'hz-cross', x1: x, x2: x, y1: geo.m.t, y2: geo.m.t + geo.ph }, layer);
        const parts = [month(t)];
        for (const [name, cls, key] of [['hyp', 'hz-dot-hyp', 'keyHyperbolic'], ['pw', 'hz-dot-pw', 'keyPiecewise']]) {
            const y = geo.fn[name](t);
            if (Number.isFinite(y)) {
                const py = geo.yOf(y);
                if (py >= geo.m.t && py <= geo.m.t + geo.ph) node('circle', { class: cls, cx: x, cy: py, r: 3.2 }, layer);
            }
            parts.push(`${copy(key)} ${fitReading(state.y, y, bandAt(state.y, name, t))}`);
        }
        cap.textContent = parts.join(U.sep);
    }

    function wire(svg) {
        wirePointer(svg, geo, () => geo.hoverList.length, state, hover, (i) => ({ point: i }));
    }

    watch(fig, () => { L = null; tw.redraw(); }, () => tw.redraw());
    tw.go(leaf());
    if (location.hash === '#fits') pinIntoView(document.getElementById('fits'));
}

function bindToggles(figId, state, changed) {
    const opts = document.querySelectorAll(`.horizon-bar[data-for="${figId}"] .horizon-opt`);
    for (const b of opts) {
        b.addEventListener('click', () => {
            if (state[b.dataset.axis] === b.dataset.view) return;
            state[b.dataset.axis] = b.dataset.view;
            state.focus = -1;
            for (const o of opts) if (o.dataset.axis === b.dataset.axis) o.setAttribute('aria-pressed', String(o === b));
            changed();
        });
    }
}

function wirePointer(svg, geo, count, state, hover, mark) {
    const pick = (ev) => {
        const r = svg.getBoundingClientRect();
        const px = ev.clientX - r.left, py = ev.clientY - r.top;
        let best = -1, bestPrio = Infinity, bd = 14 * 14;
        geo.xy.forEach(([x, y], i) => {
            const prio = geo.hoverList ? geo.hoverList[i].prio : 0;
            const d = (x - px) ** 2 + (y - py) ** 2;
            if (d < 14 * 14 && (prio < bestPrio || (prio === bestPrio && d < bd))) {
                bestPrio = prio;
                bd = d;
                best = i;
            }
        });
        if (best >= 0) return mark(best);
        if (px < geo.m.l || px > geo.m.l + geo.pw || py < geo.m.t - 6 || py > geo.m.t + geo.ph) return null;
        const v = geo.xv.dom[0] + (px - geo.m.l) / geo.pw * (geo.xv.dom[1] - geo.xv.dom[0]);
        return { t: geo.xv.inv(v) };
    };
    svg.addEventListener('pointermove', (ev) => { state.focus = -1; hover(pick(ev)); });
    svg.addEventListener('pointerdown', (ev) => { state.focus = -1; hover(pick(ev)); });
    svg.addEventListener('pointerleave', (ev) => { if (ev.pointerType === 'mouse') hover(null); });
    svg.addEventListener('keydown', (ev) => {
        if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft') {
            ev.preventDefault();
            const n = count();
            state.focus = state.focus < 0
                ? (ev.key === 'ArrowRight' ? 0 : n - 1)
                : (state.focus + (ev.key === 'ArrowRight' ? 1 : n - 1)) % n;
            hover(mark(state.focus));
        } else if (ev.key === 'Escape') {
            state.focus = -1;
            hover(null);
        }
    });
    svg.addEventListener('blur', () => { state.focus = -1; hover(null); });
}

function watch(fig, relabel, resize) {
    let size = '';
    const resized = () => {
        const s = fig.clientWidth + 'x' + window.innerHeight;
        if (s !== size) { size = s; resize(); }
    };
    new ResizeObserver(resized).observe(fig);
    window.addEventListener('resize', resized);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(relabel);
}

// ── Bottom figure: rolling singularity refits for whichever mode is selected ──

const REFIT_Y = {
    date: { title: 'singularity', of: (v) => v },
    left: { title: 'axisToGo', of: (v, t) => v - t },
};

function linTicks(lo, hi, ph, fmt) {
    const step = [1, 2, 5, 10, 20].find((k) => ph * k / (hi - lo) >= 38) || 50;
    const out = [];
    for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push([v, fmt(v)]);
    return out;
}

const NEAR_LEFT = 4;

function prepModeRefits(mode) {
    const asOf = (HORIZON.views[mode].asOf || []).map(([i, ts, low, high]) => ({
        i, t: POINTS[i].t, ts, low, high: high ?? Infinity,
    }));
    const left = asOf.map((r) => r.ts - r.t);
    let jn = asOf.length - 1;
    while (jn > 0 && left[jn - 1] < NEAR_LEFT) jn--;
    const zoom = (j0, x0) => {
        const spanY = Math.ceil(Math.max(...left.slice(j0))) + 1, y0 = Math.ceil(x0);
        return { x: [x0, T_END], date: [y0, y0 + spanY], left: [0, spanY] };
    };
    const Z = {
        far: zoom(0, Math.floor((asOf[0].t - 0.2) * 2) / 2),
        near: zoom(jn, Math.floor((asOf[jn].t - 0.1) * 4) / 4),
    };
    const steps = asOf.map((r, j) => {
        const b = j + 1 < asOf.length ? asOf[j + 1].t : T_END;
        const out = [];
        for (let i = 0; i <= 64; i++) out.push(r.t + (b - r.t) * i / 64);
        for (let i = 0; i <= 60; i++) { const t = r.ts - 10 ** (-3 * i / 60); if (t > r.t && t < b) out.push(t); }
        return out.sort((p, q) => p - q);
    });
    const diag = Array.from({ length: 121 }, (_, i) => Z.far.x[0] - 0.5 + 8 * i / 120);
    return { asOf, Z, steps, diag, fit: HORIZON.views[mode].hyperbolic };
}

const MODE_REFITS = Object.fromEntries(VIEWS_LIST.map((m) => [m, prepModeRefits(m)]));

function initRefits(now, initialMode) {
    const fig = document.getElementById('refit-fig');
    const cap = document.getElementById('refit-cap');
    if (!fig || !cap) return null;

    const state = { mode: initialMode, zoom: 'far', y: 'left', focus: -1 };
    const date = { of: (t) => t, inv: (v) => v };
    let L = null, geo = null, layer = null;

    const tw = tweener(draw);
    const leaf = () => ({ mode: state.mode, zoom: state.zoom, y: state.y, key: `${state.mode}/${state.zoom}/${state.y}` });
    bindToggles('refit-fig', state, () => tw.go(leaf()));

    function draw(view, settled) {
        const W = Math.max(280, fig.clientWidth), H = figHeight(W), narrow = W < 560;
        while (fig.firstChild) fig.removeChild(fig.firstChild);
        const svg = node('svg', { class: 'horizon-svg', width: W, height: H, role: 'img', 'aria-label': copy('refitAlt'), tabindex: '0' }, fig);
        const ph0 = H - 86;
        const fmt = { date: String, left: (v) => (v ? U.yr(v) : '0') };

        const allTicks = {};
        for (const m of VIEWS_LIST) {
            for (const z of ['far', 'near']) {
                for (const y in fmt) allTicks[`${m}/${z}/${y}`] = linTicks(...MODE_REFITS[m].Z[z][y], ph0, fmt[y]);
            }
        }
        if (!L || L.W !== W || L.H !== H) L = frame(svg, W, H, Object.values(allTicks).flat().map(([, lab]) => lab));
        const { m, ph } = L;

        const S = new Map();
        for (const l of leaves(view)) {
            if (S.has(l)) continue;
            const Z = MODE_REFITS[l.mode].Z;
            S.set(l, { ...scales(L, { dom: Z[l.zoom].x, ...date }, Z[l.zoom][l.y], Infinity), of: REFIT_Y[l.y].of });
        }
        const P = mixer(view, S);
        const val = (v, t) => P.Y((l) => S.get(l).of(v, t));

        const yTicks = [];
        for (const y in fmt) {
            const seen = new Set();
            for (const md of VIEWS_LIST) {
                for (const z of ['far', 'near']) {
                    for (const [v, lab] of allTicks[`${md}/${z}/${y}`]) {
                        if (seen.has(v)) continue;
                        seen.add(v);
                        yTicks.push({
                            g: (l) => (l.y === y ? v : y === 'date' ? v - MODE_REFITS[l.mode].Z[l.zoom].date[0] : v + MODE_REFITS[l.mode].Z[l.zoom].date[0]),
                            lab,
                            show: (l) => l.y === y && allTicks[`${l.mode}/${l.zoom}/${y}`].some(([w]) => w === v),
                        });
                    }
                }
            }
        }
        const minX = Math.min(...VIEWS_LIST.map((md) => MODE_REFITS[md].Z.far.x[0]));
        const xTicks = [];
        for (let yr = Math.ceil(minX); yr <= T_END; yr++) {
            xTicks.push({
                g: yr,
                lab: narrow ? `’${String(yr).slice(2)}` : String(yr),
                show: (l) => !narrow || (yr - Math.ceil(MODE_REFITS[l.mode].Z[l.zoom].x[0])) % 2 === 0,
            });
        }
        drawAxes(svg, L, P, {
            yTicks,
            yTitles: Object.keys(REFIT_Y).map((y) => ({ title: REFIT_Y[y].title, show: (l) => l.y === y })),
            xTicks,
            xTitles: [{ title: 'axisDate', show: () => true }],
            marks: [
                { g: now, cls: 'hz-today', lab: copy('today'), o: 1 },
                { g: (l) => MODE_REFITS[l.mode].fit.ts, cls: 'hz-sing', lab: copy('singularity'), o: 1 },
            ],
        });

        const g = plotGroup(svg, L, 'refit-clip');
        singStrip(g, L, P, (l) => MODE_REFITS[l.mode].fit.low, (l) => MODE_REFITS[l.mode].fit.high, 1);

        const od = P.O((l) => l.y === 'date');
        if (od >= 0.005) {
            const diag = MODE_REFITS[state.mode].diag.map((t) => [P.X(t), val(t, t)]).filter(finite);
            if (diag.length > 1) {
                const bottom = m.t + ph;
                fade(node('path', { class: 'hz-past', d: `${pathOf(diag)}L${diag[diag.length - 1][0].toFixed(1)} ${bottom}L${diag[0][0].toFixed(1)} ${bottom}Z` }, g), od);
                fade(node('path', { class: 'hz-diag', d: pathOf(diag) }, g), od);
            }
        }

        const dots = plotGroup(svg, L, 'refit-dots', 4);
        // Crossfade per-mode step series during mode transitions
        for (const md of VIEWS_LIST) {
            const om = P.O((l) => l.mode === md);
            if (om < 0.005) continue;
            const { asOf, steps } = MODE_REFITS[md];
            asOf.forEach((r, j) => {
                const upper = steps[j].map((t) => [P.X(t), val(r.high, t)]);
                const lower = steps[j].map((t) => [P.X(t), val(r.low, t)]).reverse();
                const pts = [...upper, ...lower].filter(finite);
                if (pts.length > 2) fade(node('path', { class: 'hz-band-hyp', d: pathOf(pts) + 'Z' }, g), om);
            });
            const line = asOf.flatMap((r, j) => steps[j].map((t) => [P.X(t), val(r.ts, t)])).filter(finite);
            fade(node('path', { class: 'hz-hyp', d: pathOf(line) }, g), om);
            for (const r of asOf) fade(node('circle', { class: 'hz-dot-hyp', cx: P.X(r.t), cy: val(r.ts, r.t), r: 3.2 }, dots), om);
        }

        if (!settled) return;
        const s = S.get(view);
        const { asOf } = MODE_REFITS[view.mode];
        layer = node('g', {}, svg);
        const xy = asOf.map((r) => [P.X(r.t), val(r.ts, r.t)]);
        const shown = xy.map(([x, y]) => (inPlot(L, x) && y >= m.t - 4 && y <= m.t + ph + 4 ? [x, y] : [NaN, NaN]));
        geo = { m, pw: L.pw, ph, xv: s.xv, xOf: s.x, yOf: s.y, of: s.of, xy: shown, asOf };
        wirePointer(svg, geo, () => asOf.length, state, hover, (j) => ({ refit: j }));
        hover(state.focus >= 0 ? { refit: state.focus } : null);
    }

    const readout = (r, t) => (state.y === 'date' ? singText(r) : copy('captionLeft')
        .replace('{left}', span(r.ts - t))
        .replace('{low}', span(r.low - t))
        .replace('{high}', span(r.high - t)));

    function hover(h) {
        if (!geo) return;
        const asOf = geo.asOf;
        while (layer.firstChild) layer.removeChild(layer.firstChild);
        if (!h || h.refit != null) {
            const j = h ? h.refit : asOf.length - 1, r = asOf[j];
            if (h && Number.isFinite(geo.xy[j][0])) node('circle', { class: 'hz-ring', cx: geo.xy[j][0], cy: geo.xy[j][1], r: 9 }, layer);
            cap.textContent = [POINTS[r.i].name, month(r.t), readout(r, r.t)].join(U.sep);
            return;
        }
        const t = h.t, x = geo.xOf(t);
        node('line', { class: 'hz-cross', x1: x, x2: x, y1: geo.m.t, y2: geo.m.t + geo.ph }, layer);
        let j = -1;
        asOf.forEach((r, k) => { if (r.t <= t) j = k; });
        if (j < 0) { cap.textContent = month(t); return; }
        const r = asOf[j], py = geo.yOf(geo.of(r.ts, t));
        if (py >= geo.m.t && py <= geo.m.t + geo.ph) node('circle', { class: 'hz-dot-hyp', cx: x, cy: py, r: 3.2 }, layer);
        cap.textContent = [month(t), POINTS[r.i].name, readout(r, t)].join(U.sep);
    }

    watch(fig, () => { L = null; tw.redraw(); }, () => tw.redraw());
    tw.go(leaf());
    return {
        setMode(mode) {
            if (state.mode === mode) return;
            state.mode = mode;
            state.focus = -1;
            tw.go(leaf());
        },
    };
}
