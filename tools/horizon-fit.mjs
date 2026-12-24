// The fit behind the home-page time-horizon figure (content/home/horizons.md),
// and the only implementation of it: tools/build.mjs runs it for the site, and
// the analysis in docs/horizons/ calls it through docs/horizons/bridge.mjs.
// Deterministic: a seeded generator drives every draw, so a rebuild reproduces
// the output exactly.
//
// Units: t is a decimal year; horizons are log2 hours; AECI and OECI are in
// their native index points.
//
// 0. readHorizons reads the content file's table of measured METR horizons
//    (v1.1 before GPT-4o, pooled TH1.1 + TH2 from GPT-4o on), Anthropic's
//    AECI checkpoints, and OpenAI's OECI checkpoints.
// 1. Two score-to-horizon maps, each fitted by least squares on its own lab's
//    models measured on METR's pooled suite:
//    log2 h = b0 + b1·(score − 150) for AECI and for OECI.
// 2. Three frontier views:
//    - "aeci": running frontier of METR + AECI (strictly rising in both AECI
//      and mapped hours), in AECI units.
//    - "oeci": running frontier of METR + OECI (strictly rising in both OECI
//      and mapped hours), in OECI units.
//    - "hours": combined running frontier of METR + AECI + OECI (whichever
//      leads in pooled hours), in log2 hours.
// 3. In each view, a hyperbola y = a − alpha·log2(ts − t) (profiled over ts)
//    and a piecewise exponential, a line in y whose slope changes twice,
//    y = b0 + b1·(t − 2019) + b2·(t − c1)+ + b3·(t − c2)+, its knots searched
//    over every pair on a 0.05-year grid from a quarter year after the first
//    date to 0.15 years before the last, at least half a year apart, with at
//    least two dates after each knot. A double exponential is also exported
//    (fitDexp) for the analysis in docs/horizons/.
// 4. Bands and the singularity interval: B bootstrap replicates. Each draws
//    each relevant map's parameters from its sampling distribution
//    (multivariate t), moves converted points accordingly, resamples the fit's
//    residuals, and refits (the piecewise exponential's knots too, on its own
//    stream of draws).
// 5. Point intervals: native ones are METR's (95%) or OECI's (90%); converted
//    ones come from Monte Carlo over the source interval, the map's
//    parameters, and the map's residual scatter.
// 6. The singularity as of each release (asOf): computed for each of the three
//    views, refitting the hyperbola from the fifth model on with B bootstrap
//    replicates per cut (including map sampling uncertainty).
//
// fitRaw remains exported with its original single-index signature for the
// historical analysis scripts in docs/horizons/.

import { mdBlocksOf, parseTableBlock } from './md-table.mjs';

const T0 = 2019;

function rng(seed) {
    let s = seed >>> 0;
    const u = () => {
        s = (s + 0x6D2B79F5) >>> 0;
        let r = Math.imul(s ^ (s >>> 15), 1 | s);
        r = (r + Math.imul(r ^ (r >>> 7), 61 | r)) ^ r;
        return ((r ^ (r >>> 14)) >>> 0) / 4294967296;
    };
    let spare = null;
    const normal = () => {
        if (spare !== null) { const v = spare; spare = null; return v; }
        let a, b, q;
        do { a = 2 * u() - 1; b = 2 * u() - 1; q = a * a + b * b; } while (q >= 1 || q === 0);
        const f = Math.sqrt(-2 * Math.log(q) / q);
        spare = b * f;
        return a * f;
    };
    const chi2 = (df) => { let x = 0; for (let i = 0; i < df; i++) { const z = normal(); x += z * z; } return x; };
    return { u, normal, chi2, int: (n) => Math.floor(u() * n) };
}

// y = b0 + b1·x by least squares
function line(x, y) {
    const n = x.length;
    let sx = 0, sy = 0;
    for (let i = 0; i < n; i++) { sx += x[i]; sy += y[i]; }
    const mx = sx / n, my = sy / n;
    let sxx = 0, sxy = 0;
    for (let i = 0; i < n; i++) { const dx = x[i] - mx; sxx += dx * dx; sxy += dx * (y[i] - my); }
    const b1 = sxy / sxx, b0 = my - b1 * mx;
    let sse = 0;
    for (let i = 0; i < n; i++) { const r = y[i] - b0 - b1 * x[i]; sse += r * r; }
    return { b0, b1, sse, mx, sxx };
}

// Minimize f over a log-spaced grid, then golden-section between the grid
// neighbours of the best point.
function profile(f, lo, hi, n) {
    const g = [];
    for (let i = 0; i < n; i++) g.push(lo * (hi / lo) ** (i / (n - 1)));
    let bi = 0, bv = Infinity;
    for (let i = 0; i < n; i++) { const v = f(g[i]); if (v < bv) { bv = v; bi = i; } }
    let a = Math.log(g[Math.max(0, bi - 1)]), b = Math.log(g[Math.min(n - 1, bi + 1)]);
    const r = (Math.sqrt(5) - 1) / 2;
    let c = b - r * (b - a), d = a + r * (b - a);
    let fc = f(Math.exp(c)), fd = f(Math.exp(d));
    for (let k = 0; k < 40; k++) {
        if (fc < fd) { b = d; d = c; fd = fc; c = b - r * (b - a); fc = f(Math.exp(c)); }
        else { a = c; c = d; fc = fd; d = a + r * (b - a); fd = f(Math.exp(d)); }
    }
    const x = Math.exp((a + b) / 2);
    return f(x) <= bv ? x : g[bi];
}

export function fitHyp(t, y, maxGap = 60) {
    const tmax = Math.max(...t);
    const x = new Float64Array(t.length);
    const at = (gap) => { for (let i = 0; i < t.length; i++) x[i] = -Math.log2(tmax + gap - t[i]); return line(x, y); };
    const gap = profile((g) => at(g).sse, 0.003, maxGap, 160);
    const { b0, b1, sse } = at(gap);
    const ts = tmax + gap;
    return { a: b0, alpha: b1, ts, sse, f: (s) => (s < ts ? b0 - b1 * Math.log2(ts - s) : Infinity) };
}

export function fitDexp(t, y) {
    const x = new Float64Array(t.length);
    const at = (c) => { for (let i = 0; i < t.length; i++) x[i] = Math.exp(c * (t[i] - T0)); return line(x, y); };
    const c = profile((k) => at(k).sse, 0.02, 2, 120);
    const { b0, b1, sse } = at(c);
    return { d0: b0, d1: b1, c, sse, f: (s) => b0 + b1 * Math.exp(c * (s - T0)) };
}

// The piecewise exponential's knot pairs on dates t, each with an orthonormal
// basis of its four columns (two passes of modified Gram–Schmidt) and the
// triangular factor that recovers the coefficients, so a fit is a projection
// per pair. Every row fitted on the same dates shares them.
const KNOTS = { step: 0.05, gap: 10, minPts: 2 }; // gap in grid steps: half a year
export function knotPairs(t) {
    const n = t.length, tmin = Math.min(...t), tmax = Math.max(...t);
    const grid = [];
    for (let i = 0; tmin + 0.25 + KNOTS.step * i <= tmax - 0.15 + 1e-9; i++) grid.push(tmin + 0.25 + KNOTS.step * i);
    const count = (a, b) => t.reduce((k, s) => k + (s > a && s <= b ? 1 : 0), 0);
    const pairs = [];
    for (let i = 0; i < grid.length; i++) {
        for (let j = i + KNOTS.gap; j < grid.length; j++) {
            if (count(grid[i], grid[j]) >= KNOTS.minPts && count(grid[j], Infinity) >= KNOTS.minPts) pairs.push([grid[i], grid[j]]);
        }
    }
    const P = pairs.length, Q = new Float64Array(P * 4 * n), Rt = new Float64Array(P * 16);
    const a = new Float64Array(n);
    for (let p = 0; p < P; p++) {
        const [c1, c2] = pairs[p], q = p * 4 * n, r = p * 16;
        for (let k = 0; k < 4; k++) {
            for (let i = 0; i < n; i++) {
                const s = t[i];
                a[i] = k === 0 ? 1 : k === 1 ? s - T0 : Math.max(s - (k === 2 ? c1 : c2), 0);
            }
            for (let pass = 0; pass < 2; pass++) {
                for (let j = 0; j < k; j++) {
                    let d = 0;
                    for (let i = 0; i < n; i++) d += Q[q + j * n + i] * a[i];
                    for (let i = 0; i < n; i++) a[i] -= d * Q[q + j * n + i];
                    Rt[r + j * 4 + k] += d;
                }
            }
            let norm = 0;
            for (let i = 0; i < n; i++) norm += a[i] * a[i];
            norm = Math.sqrt(norm);
            Rt[r + k * 4 + k] = norm;
            for (let i = 0; i < n; i++) Q[q + k * n + i] = a[i] / norm;
        }
    }
    return { n, pairs, Q, R: Rt };
}

export function fitPiecewise(t, y, K = knotPairs(t)) {
    const { n, pairs, Q, R: Rt } = K;
    let yy = 0;
    for (let i = 0; i < n; i++) yy += y[i] * y[i];
    let best = -1, bestSse = Infinity;
    for (let p = 0; p < pairs.length; p++) {
        let s = yy;
        for (let k = 0, q = p * 4 * n; k < 4; k++, q += n) {
            let d = 0;
            for (let i = 0; i < n; i++) d += Q[q + i] * y[i];
            s -= d * d;
        }
        if (s < bestSse) { bestSse = s; best = p; }
    }
    if (best < 0) throw new Error('piecewise fit: no knot pair leaves two dates after each knot');
    const z = [0, 0, 0, 0], b = [0, 0, 0, 0], q = best * 4 * n, r = best * 16;
    for (let k = 0; k < 4; k++) for (let i = 0; i < n; i++) z[k] += Q[q + k * n + i] * y[i];
    for (let k = 3; k >= 0; k--) {
        let v = z[k];
        for (let j = k + 1; j < 4; j++) v -= Rt[r + k * 4 + j] * b[j];
        b[k] = v / Rt[r + k * 4 + k];
    }
    const [c1, c2] = pairs[best];
    const f = (s) => b[0] + b[1] * (s - T0) + b[2] * Math.max(s - c1, 0) + b[3] * Math.max(s - c2, 0);
    let sse = 0;
    for (let i = 0; i < n; i++) { const e = y[i] - f(t[i]); sse += e * e; }
    return { c1, c2, b, sse, f };
}

function quantile(sorted, q) {
    const i = (sorted.length - 1) * q, lo = Math.floor(i), hi = Math.ceil(i);
    if (sorted[hi] === Infinity) return Infinity; // past a replicate's singularity
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (i - lo);
}

// Draw one value from a confidence interval (z = 1.96 for 95%, 1.6449 for 90%)
// read as a split normal around v.
function drawFrom(R, v, lo, hi, zCrit = 1.96) {
    const z = R.normal();
    return v + z * (z < 0 ? v - lo : hi - v) / zCrit;
}

// A score–horizon map through pairs: log2 h = b0 + b1·(score − 150), with a
// multivariate-t parameter sampler.
function fitMapKey(pairs, key, R) {
    const px = pairs.map((m) => m[key].v - 150), py = pairs.map((m) => m.th.v);
    const L = line(px, py);
    const n = pairs.length, df = n - 2;
    const s2 = L.sse / df;
    const v11 = s2 / L.sxx, v01 = -L.mx * v11, v00 = s2 / n + L.mx * L.mx * v11;
    const c00 = Math.sqrt(v00), c10 = v01 / c00, c11 = Math.sqrt(v11 - c10 * c10);
    const map = { b0: L.b0, b1: L.b1, s: Math.sqrt(s2), n, df, slopeSd: Math.sqrt(v11) };
    const drawMap = () => {
        const z0 = R.normal(), z1 = R.normal(), k = Math.sqrt(R.chi2(df) / df);
        return { b0: L.b0 + (c00 * z0) / k, b1: L.b1 + (c10 * z0 + c11 * z1) / k };
    };
    return { map, drawMap };
}
const toIndex = (y, m) => 150 + (y - m.b0) / m.b1;
const toHours = (s, m) => m.b0 + m.b1 * (s - 150);

// ---------------------------------------------------------------- 0. the table
function decimalYear(iso, where) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(iso) || Number.isNaN(Date.parse(iso + 'T00:00:00Z'))) {
        throw new Error(`${where}: bad date "${iso}"`);
    }
    const y = Number(iso.slice(0, 4));
    const a = Date.UTC(y, 0, 1), b = Date.UTC(y + 1, 0, 1);
    return y + (Date.parse(iso + 'T00:00:00Z') - a) / (b - a);
}
const NUM = /^\d+(?:\.\d+)?$/;
function reading(v, ci, where, what, toUnits) {
    if (v === '') {
        if (ci !== '') throw new Error(`${where}: ${what} interval without a value`);
        return null;
    }
    if (!NUM.test(v)) throw new Error(`${where}: bad ${what} "${v}"`);
    const out = { v: toUnits(Number(v)), lo: null, hi: null };
    if (ci !== '') {
        const m = ci.match(/^(\d+(?:\.\d+)?)\s*[–-]\s*(\d+(?:\.\d+)?)$/);
        if (!m || !(Number(m[1]) <= Number(v) && Number(v) <= Number(m[2]))) throw new Error(`${where}: bad ${what} interval "${ci}"`);
        out.lo = toUnits(Number(m[1]));
        out.hi = toUnits(Number(m[2]));
    }
    return out;
}
const log2h = (min) => Math.log2(min / 60);

/**
 * The body of content/home/horizons.md (frontmatter removed): its source note
 * and unified model table (Model | Date | Horizon (min) | Horizon 95% | AECI | OECI | OECI 90%).
 * @returns {{rows, notes: string[]}}
 */
export function readHorizons(body, rel) {
    const blocks = mdBlocksOf(body);
    const isTable = (b) => b.trimStart().startsWith('|');
    const tables = blocks.filter(isTable);
    const notes = blocks.filter((b) => !isTable(b));
    if (tables.length !== 1) throw new Error(`${rel}: expected one model table, got ${tables.length} tables`);
    if (notes.length !== 1) throw new Error(`${rel}: expected one source note, got ${notes.length}`);
    const t = parseTableBlock(tables[0], rel);
    const want = ['Model', 'Date', 'Horizon (min)', 'Horizon 95%', 'AECI', 'OECI', 'OECI 90%'];
    if (t.header.join('|') !== want.join('|')) throw new Error(`${rel}: table header must be ${want.join(' | ')}`);
    const rows = t.rows.map(([name, date, th, thCi, aeci, oeci, oeciCi], i) => {
        const where = `${rel}: row ${i + 1}`;
        if (!name) throw new Error(`${where}: missing model`);
        const m = {
            name,
            date,
            t: decimalYear(date, where),
            th: reading(th, thCi, where, 'horizon', log2h),
            aeci: reading(aeci, '', where, 'AECI', (x) => x),
            oeci: reading(oeci, oeciCi, where, 'OECI', (x) => x),
        };
        if (!m.th && !m.aeci && !m.oeci) throw new Error(`${where}: needs a horizon, AECI, or OECI`);
        return m;
    });
    for (let i = 1; i < rows.length; i++) {
        if (rows[i].t < rows[i - 1].t) throw new Error(`${rel}: rows must be in date order (${rows[i].name})`);
    }
    return { rows, notes };
}

// ---------------------------------------------------------------- 1–6. 3-way site fit
function selectViewFrontier(rows, valueFn) {
    const out = [];
    let best = -Infinity;
    for (const m of [...rows].sort((a, b) => a.t - b.t || valueFn(b) - valueFn(a))) {
        const v = valueFn(m);
        if (v > best && !(out.length && out[out.length - 1].t === m.t)) out.push(m);
        best = Math.max(best, v);
    }
    return out;
}

const r4 = (v) => (Number.isFinite(v) ? Math.round(v * 1e4) / 1e4 : null);
const r3 = (v) => (Number.isFinite(v) ? Math.round(v * 1e3) / 1e3 : null);

/**
 * Fit all three site views (aeci, oeci, hours) and their rolling asOf refits.
 * Each view selects its own running frontier across all models (including
 * converted models from METR and from the other lab's index). Non-frontier
 * calibration models are used only for the maps and omitted from emitted points.
 *
 * Each view's point tuples are [value, low, high, kind]:
 *   kind = 0: reported natively in this view
 *   kind = 1: 1-hop converted (TH <-> index)
 *   kind = 2: 2-hop cross-index converted (OECI -> TH -> AECI, or AECI -> TH -> OECI)
 */
export function fitHorizons(rows, { B = 2000, seed = 20261111 } = {}) {
    const R = rng(seed);
    const pairsA = rows.filter((m) => m.th && m.aeci);
    const pairsO = rows.filter((m) => m.th && m.oeci);
    if (pairsA.length < 3 || pairsO.length < 3) {
        throw new Error(`horizon fit: need >=3 calibration pairs per index (got AECI ${pairsA.length}, OECI ${pairsO.length})`);
    }
    const MA = fitMapKey(pairsA, 'aeci', R);
    const MO = fitMapKey(pairsO, 'oeci', R);
    const maps = { aeci: MA.map, oeci: MO.map };

    const valueIn = (view, m, mpA, mpO) => {
        if (view === 'hours') return m.th ? m.th.v : m.aeci ? toHours(m.aeci.v, mpA) : toHours(m.oeci.v, mpO);
        if (view === 'aeci') return m.aeci ? m.aeci.v : toIndex(m.th ? m.th.v : toHours(m.oeci.v, mpO), mpA);
        return m.oeci ? m.oeci.v : toIndex(m.th ? m.th.v : toHours(m.aeci.v, mpA), mpO);
    };

    const frA = selectViewFrontier(rows, (m) => valueIn('aeci', m, MA.map, MO.map));
    const frO = selectViewFrontier(rows, (m) => valueIn('oeci', m, MA.map, MO.map));
    const frH = selectViewFrontier(rows, (m) => valueIn('hours', m, MA.map, MO.map));

    const usedSet = new Set([...frA, ...frO, ...frH]);
    const emitted = rows.filter((m) => usedSet.has(m));
    const idxOf = new Map(emitted.map((m, i) => [m, i]));

    const reported = (r) => (r ? [r4(r.v), r4(r.lo), r4(r.hi)] : null);
    const emittedPoints = emitted.map((m) => ({
        name: m.name,
        t: r4(m.t),
        th: reported(m.th),
        aeci: reported(m.aeci),
        oeci: reported(m.oeci),
    }));

    function fitOneView(view, series, vIdx) {
        const t = series.map((m) => m.t);
        const valueAt = (m, mpA, mpO) => valueIn(view, m, mpA, mpO);
        const kindOf = (m) => {
            if (view === 'hours') return m.th ? 0 : 1;
            if (view === 'aeci') return m.aeci ? 0 : m.th ? 1 : 2;
            return m.oeci ? 0 : m.th ? 1 : 2;
        };
        const y = series.map((m) => valueAt(m, MA.map, MO.map));
        const kinds = series.map(kindOf);

        // Point intervals (native, 1-hop Monte Carlo, or 2-hop cross-index Monte Carlo)
        const points = series.map((m, i) => {
            const knd = kinds[i];
            const own = view === 'hours' ? m.th : m[view];
            if (knd === 0) return [r4(own.v), r4(own.lo), r4(own.hi), 0];
            const N = 4000, d = new Float64Array(N);
            if (knd === 1) {
                const useOeci = view === 'oeci' || (view === 'hours' && !m.aeci);
                const M = useOeci ? MO : MA;
                const src = view === 'hours' ? (m.aeci ? m.aeci : m.oeci) : m.th;
                const zCrit = (view === 'hours' && !m.aeci) ? 1.6449 : 1.96;
                for (let k = 0; k < N; k++) {
                    const mp = M.drawMap();
                    const e = (M.map.s * R.normal()) / Math.sqrt(R.chi2(M.map.df) / M.map.df);
                    const v = src.lo != null ? drawFrom(R, src.v, src.lo, src.hi, zCrit) : src.v;
                    d[k] = view === 'hours' ? toHours(v, mp) + e : toIndex(v - e, mp);
                }
            } else {
                const fromOeci = view === 'aeci';
                const MS = fromOeci ? MO : MA;
                const MT = fromOeci ? MA : MO;
                const src = fromOeci ? m.oeci : m.aeci;
                const zCrit = fromOeci ? 1.6449 : 1.96;
                for (let k = 0; k < N; k++) {
                    const mpS = MS.drawMap(), mpT = MT.drawMap();
                    const eS = (MS.map.s * R.normal()) / Math.sqrt(R.chi2(MS.map.df) / MS.map.df);
                    const eT = (MT.map.s * R.normal()) / Math.sqrt(R.chi2(MT.map.df) / MT.map.df);
                    const v = src.lo != null ? drawFrom(R, src.v, src.lo, src.hi, zCrit) : src.v;
                    const h = toHours(v, mpS) + eS;
                    d[k] = toIndex(h - eT, mpT);
                }
            }
            d.sort();
            return [r4(y[i]), r4(quantile(d, 0.025)), r4(quantile(d, 0.975)), knd];
        });

        // Central fits
        const K = knotPairs(t);
        const hyp = fitHyp(t, y), pw = fitPiecewise(t, y, K);

        // Band grid
        const tMaxGrid = Math.max(2029, Math.ceil(hyp.ts + 0.5));
        const grid = [];
        for (let i = 0; i < 160; i++) grid.push(T0 + ((tMaxGrid - T0) * i) / 159);
        for (let i = 0; i < 160; i++) grid.push(hyp.ts - 10 ** (1 - (1.61 * i) / 159));
        grid.sort((a, b) => a - b);
        const G = grid.length;

        // Bootstrap bands & singularity interval (both maps sampled)
        const hypFit = t.map((s) => hyp.f(s)), pwFit = t.map((s) => pw.f(s));
        const hypRes = y.map((v, i) => v - hypFit[i]), pwRes = y.map((v, i) => v - pwFit[i]);
        const curves = { hyp: new Float64Array(B * G), pw: new Float64Array(B * G) };
        const tsArr = new Float64Array(B);
        const yb = new Float64Array(y.length);
        const RP = rng(seed + 10 + vIdx);
        for (let b = 0; b < B; b++) {
            const mpA = MA.drawMap(), mpO = MO.drawMap();
            const shift = series.map((m, i) => (kinds[i] > 0 ? valueAt(m, mpA, mpO) - y[i] : 0));
            for (const [name, fit, fitted, res, Rs] of [
                ['hyp', fitHyp, hypFit, hypRes, R],
                ['pw', (tt, yy) => fitPiecewise(tt, yy, K), pwFit, pwRes, RP],
            ]) {
                for (let i = 0; i < y.length; i++) yb[i] = fitted[i] + shift[i] + res[Rs.int(y.length)];
                const f = fit(t, yb);
                if (name === 'hyp') tsArr[b] = f.ts;
                const row = curves[name];
                for (let g = 0; g < G; g++) row[b * G + g] = f.f(grid[g]);
            }
        }
        tsArr.sort();
        const band = {
            t: grid.map(r4),
            hyp: grid.map((_, g) => {
                const col = new Float64Array(B);
                for (let b = 0; b < B; b++) col[b] = curves.hyp[b * G + g];
                col.sort();
                return [r3(quantile(col, 0.025)), r3(quantile(col, 0.975))];
            }),
            pw: grid.map((_, g) => {
                const col = new Float64Array(B);
                for (let b = 0; b < B; b++) col[b] = curves.pw[b * G + g];
                col.sort();
                return [r3(quantile(col, 0.025)), r3(quantile(col, 0.975))];
            }),
        };

        const tsLo = quantile(tsArr, 0.025), tsHi = quantile(tsArr, 0.975);
        const expScale = view === 'hours' ? 1 : maps[view].b1;
        const hyperbolic = {
            a: r4(hyp.a), alpha: r4(hyp.alpha), ts: r4(hyp.ts),
            low: r4(tsLo), high: tsHi > t[t.length - 1] + 55 ? null : r4(tsHi),
            exponent: r4(hyp.alpha * expScale),
        };

        // Rolling asOf hyperbola refits for this view (from 5th model on)
        const RA = rng(seed + 100 + vIdx);
        const asOf = [];
        const drawA_asOf = fitMapKey(pairsA, 'aeci', RA).drawMap;
        const drawO_asOf = fitMapKey(pairsO, 'oeci', RA).drawMap;
        for (let k = 5; k <= series.length; k++) {
            const S = series.slice(0, k), asof = S[k - 1].t;
            if (k < series.length && series[k].t === asof) continue;
            const globalIdx = idxOf.get(S[k - 1]);
            if (k === series.length) {
                asOf.push([globalIdx, hyperbolic.ts, hyperbolic.low, hyperbolic.high]);
                continue;
            }
            const tk = t.slice(0, k), yk = y.slice(0, k), kk = kinds.slice(0, k);
            const hk = fitHyp(tk, yk, 1000);
            const fitted = tk.map((s) => hk.f(s)), res = yk.map((v, i) => v - fitted[i]);
            const tsK = new Float64Array(B), ybk = new Float64Array(k);
            const anyConv = kk.some((v) => v > 0);
            for (let b = 0; b < B; b++) {
                const mpA = anyConv ? drawA_asOf() : MA.map;
                const mpO = anyConv ? drawO_asOf() : MO.map;
                for (let i = 0; i < k; i++) {
                    const sh = kk[i] > 0 ? valueAt(S[i], mpA, mpO) - yk[i] : 0;
                    ybk[i] = fitted[i] + sh + res[RA.int(k)];
                }
                tsK[b] = fitHyp(tk, ybk, 1000).ts;
            }
            tsK.sort();
            const hi = quantile(tsK, 0.975);
            asOf.push([globalIdx, r4(hk.ts), r4(quantile(tsK, 0.025)), hi > asof + 999 ? null : r4(hi)]);
        }

        return {
            indices: series.map((m) => idxOf.get(m)),
            points,
            hyperbolic,
            piecewise: { c1: r4(pw.c1), c2: r4(pw.c2), b: pw.b.map(r4) },
            band,
            asOf,
        };
    }

    const fmtMap = (m) => ({ b0: r4(m.b0), b1: r4(m.b1), s: r4(m.s), n: m.n });
    return {
        maps: { aeci: fmtMap(MA.map), oeci: fmtMap(MO.map) },
        points: emittedPoints,
        views: {
            aeci: fitOneView('aeci', frA, 0),
            oeci: fitOneView('oeci', frO, 1),
            hours: fitOneView('hours', frH, 2),
        },
    };
}

// ---------------------------------------------------------------- Legacy fitRaw for docs/horizons/bridge.mjs
const LEGACY_VIEWS = {
    hours: (m, mp) => (m.th ? m.th.v : toHours(m.aeci.v, mp)),
    aeci: (m, mp) => (m.aeci ? m.aeci.v : toIndex(m.th.v, mp)),
};

export function fitRaw(series, calibration, { B = 2000, seed = 20261111, views = ['hours', 'aeci'], asOf = true } = {}) {
    const R = rng(seed);
    const pairs = [...series, ...calibration].filter((m) => m.th && m.aeci);
    const needsMap = views.some((view) => series.some((m) => !(view === 'hours' ? m.th : m.aeci)));
    if (needsMap && pairs.length < 3) throw new Error('horizon fit: converted models need a map with three pairs');
    const M = pairs.length > 2 ? fitMapKey(pairs, 'aeci', R) : null;
    const map = M && M.map, drawMap = M ? M.drawMap : () => null;
    const df = map && map.df;

    const t = series.map((m) => m.t);
    const out = { map, views: {}, asOf: null };
    for (const view of views) {
        const value = LEGACY_VIEWS[view];
        const y = series.map((m) => value(m, map));
        const converted = series.map((m) => (view === 'hours' ? !m.th : !m.aeci));
        const points = series.map((m, i) => {
            const own = view === 'hours' ? m.th : m.aeci;
            if (own) return [own.v, own.lo, own.hi, 0];
            const src = view === 'hours' ? m.aeci : m.th;
            const N = 4000, d = new Float64Array(N);
            for (let k = 0; k < N; k++) {
                const mp = drawMap();
                const e = (map.s * R.normal()) / Math.sqrt(R.chi2(df) / df);
                const v = src.lo != null ? drawFrom(R, src.v, src.lo, src.hi) : src.v;
                d[k] = view === 'hours' ? toHours(v, mp) + e : toIndex(v - e, mp);
            }
            d.sort();
            return [y[i], quantile(d, 0.025), quantile(d, 0.975), 1];
        });
        const K = knotPairs(t);
        const hyp = fitHyp(t, y), dex = fitDexp(t, y), pw = fitPiecewise(t, y, K);
        const grid = [];
        for (let i = 0; i < 160; i++) grid.push(T0 + (9 * i) / 159);
        for (let i = 0; i < 160; i++) grid.push(hyp.ts - 10 ** (1 - (1.61 * i) / 159));
        grid.sort((a, b) => a - b);
        const G = grid.length;
        const hypFit = t.map((s) => hyp.f(s)), dexFit = t.map((s) => dex.f(s)), pwFit = t.map((s) => pw.f(s));
        const hypRes = y.map((v, i) => v - hypFit[i]), dexRes = y.map((v, i) => v - dexFit[i]), pwRes = y.map((v, i) => v - pwFit[i]);
        const curves = { hyp: new Float64Array(B * G), dexp: new Float64Array(B * G), pw: new Float64Array(B * G) };
        const ts = new Float64Array(B);
        const yb = new Float64Array(y.length);
        const RP = rng(seed + 2 + views.indexOf(view));
        for (let b = 0; b < B; b++) {
            const mp = drawMap();
            const shift = series.map((m, i) => (converted[i] ? value(m, mp) - y[i] : 0));
            for (const [name, fit, fitted, res, Rs] of [['hyp', fitHyp, hypFit, hypRes, R], ['dexp', fitDexp, dexFit, dexRes, R],
                                                        ['pw', (tt, yy) => fitPiecewise(tt, yy, K), pwFit, pwRes, RP]]) {
                for (let i = 0; i < y.length; i++) yb[i] = fitted[i] + shift[i] + res[Rs.int(y.length)];
                const f = fit(t, yb);
                if (name === 'hyp') ts[b] = f.ts;
                const row = curves[name];
                for (let g = 0; g < G; g++) row[b * G + g] = f.f(grid[g]);
            }
        }
        ts.sort();
        const band = { t: grid };
        for (const name of ['hyp', 'dexp', 'pw']) {
            const col = new Float64Array(B);
            band[name] = grid.map((_, g) => {
                for (let b = 0; b < B; b++) col[b] = curves[name][b * G + g];
                col.sort();
                return [quantile(col, 0.025), quantile(col, 0.975)];
            });
        }
        out.views[view] = {
            y, converted, points, band,
            hyperbolic: { a: hyp.a, alpha: hyp.alpha, ts: hyp.ts, sse: hyp.sse, low: quantile(ts, 0.025), high: quantile(ts, 0.975),
                          exponent: view === 'hours' ? hyp.alpha : hyp.alpha * map.b1 },
            doubleExponential: { d0: dex.d0, d1: dex.d1, c: dex.c, sse: dex.sse },
            piecewise: { c1: pw.c1, c2: pw.c2, b: pw.b, sse: pw.sse },
        };
    }
    return out;
}
