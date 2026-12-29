#!/usr/bin/env node

import { readFileSync, writeFileSync, existsSync, readdirSync, mkdirSync } from 'node:fs';
import { execFileSync, spawnSync } from 'node:child_process';
import { dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import { parseMarkdown, mdEsc } from '../site/src/markdown.js';
import { mdBlocksOf } from './md-table.mjs';
import { fitHorizons, readHorizons } from './horizon-fit.mjs';
import { convertTex, renderPaperBody } from './tex-to-post.mjs';
import { buildFontSubsets } from './subset-fonts.mjs';

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const DIST = join(ROOT, 'dist');
const BUILD = join(ROOT, '.build');
const SITE = 'https://a9l.im';

// draft/ mirrors content/ (draft/posts/, draft/slop/, draft/projects/, draft/home/) and is
// read only when DRAFTS=1 — ./dev.sh sets it, ./deploy.sh and `npm test`
// clear it. A draft file shadows the content/ file with the same slug, so a
// draft is either a new entry or a preview of a revision. Nothing under draft/
// ever reaches a deploy.
const DRAFTS = process.env.DRAFTS === '1';
if (DRAFTS) console.log('drafts: ENABLED — dist/ mixes draft/ into content/ and must not be deployed');

function writeOut(output, content) {
  mkdirSync(dirname(output), { recursive: true });
  writeFileSync(output, content);
}

// A content-derived artifact in dist/
function emit(rel, content) {
  writeOut(join(DIST, rel), content);
}

function emitBinary(rel, srcPath) {
  emitBytes(rel, readFileSync(srcPath));
}

function emitBytes(rel, content) {
  writeOut(join(DIST, rel), content);
}

// Worker data in .build/
function emitInternal(rel, content) {
  writeOut(join(BUILD, rel), content);
}

// --- helpers ---

function projectSource(slug, rel = '') {
  return ['projects', slug, rel].filter(Boolean).join('/');
}

function today() {
  return new Date().toISOString().slice(0, 10);
}

function readText(rel) {
  return readFileSync(join(ROOT, rel), 'utf8');
}

function rfc2822(isoDate) {
  return new Date(isoDate + 'T00:00:00Z').toUTCString();
}

function isoTimestamp(isoDate) {
  return isoDate + 'T00:00:00Z';
}

function escXml(s) {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// Markdown rendering comes from src/markdown.js — the single parser shared
// by the blog client, the worker's edge SSR, and this build.

// ═══ content/ pipeline ═══
// content/ is the hand-edited source of truth for posts, project cards, and
// homepage copy. This section parses it and emits the derived artifacts
// (posts.json, src/projects.js, .build/content.generated.mjs, discovery files,
// and submodule SEO metadata). Canonical post markdown is served from
// content/{posts,slop}/ directly; no stripped duplicate tree is generated.
// Generated files carry a banner — edit content/, never them.

function fmValue(v) {
  if (v === 'true') return true;
  if (v === 'false') return false;
  if (/^-?\d+$/.test(v)) return Number(v);
  return v;
}

// Minimal YAML subset: `key: value` scalars (string / bool / integer) and
// `key:` followed by indented `- item` lists. Nothing else — parse errors
// are loud so a typo can't silently drop content.
function parseFrontmatter(rel) {
  const raw = readText(rel);
  if (!raw.startsWith('---\n')) throw new Error(rel + ': missing frontmatter');
  const end = raw.indexOf('\n---\n', 4);
  if (end === -1) throw new Error(rel + ': unterminated frontmatter');
  const meta = {};
  let listKey = null;
  for (const line of raw.slice(4, end).split('\n')) {
    if (!line.trim() || line.trim().startsWith('#')) continue;
    const item = line.match(/^\s+-\s+(.+)$/);
    if (item) {
      if (!listKey) throw new Error(rel + ': list item outside a list: ' + line);
      meta[listKey].push(fmValue(item[1]));
      continue;
    }
    const kv = line.match(/^([A-Za-z][\w]*):(?:\s+(.*))?$/);
    if (!kv) throw new Error(rel + ': bad frontmatter line: ' + line);
    if (kv[2] === undefined || kv[2] === '') { listKey = kv[1]; meta[listKey] = []; }
    else { listKey = null; meta[kv[1]] = fmValue(kv[2].trim()); }
  }
  return { meta, body: raw.slice(end + 5) };
}

// Slug → source directory for one content family. content/ is read first and
// draft/ second, so a draft shadows the published file of the same slug.
const contentIndexCache = new Map();
function contentIndex(dir) {
  const cached = contentIndexCache.get(dir);
  if (cached) return cached;
  const dirs = [dir];
  if (DRAFTS) {
    const draftDir = 'draft/' + dir.replace(/^content\//, '');
    if (existsSync(join(ROOT, draftDir))) dirs.push(draftDir);
  }
  const index = new Map();
  for (const d of dirs) {
    for (const f of readdirSync(join(ROOT, d))) {
      if (!f.endsWith('.md')) continue;
      index.set(f.replace(/\.md$/, ''), d);
    }
  }
  contentIndexCache.set(dir, index);
  return index;
}

function contentSlugs(dir) {
  return [...contentIndex(dir).keys()];
}

function loadContent(dir, slug) {
  const base = contentIndex(dir).get(slug);
  if (!base) throw new Error(`${dir}/${slug}.md: not found`);
  const rel = `${base}/${slug}.md`;
  const { meta, body } = parseFrontmatter(rel);
  return { slug, meta, body, draft: base !== dir, rel };
}

// --- tags ---

/** Stable URL key for a tag: `?tag=` carries the slug of its label. */
function tagSlug(t) {
  return String(t).toLowerCase().trim().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
}

function tagSlugs(tags, source) {
  const slugs = tags.map(t => {
    const slug = tagSlug(t);
    if (!slug) throw new Error(`${source}: tag "${t}" slugifies to nothing`);
    return slug;
  });
  const seen = new Map();
  slugs.forEach((slug, i) => {
    if (seen.has(slug)) {
      throw new Error(`${source}: tags "${seen.get(slug)}" and "${tags[i]}" share the slug "${slug}"`);
    }
    seen.set(slug, tags[i]);
  });
  return slugs;
}

function checkTagList(tags, field, source) {
  if (!Array.isArray(tags)) throw new Error(`${source}: ${field} must be a list`);
}

// --- posts: content/{posts,slop}/*.md → posts.json ---
//
// Two sections share one post pipeline: the blog (content/posts/, a9's own
// writing, at /blog/{slug}) and slop (content/slop/, AI-written work such as
// the agent-produced papers, at /slop/{slug}). The section is where the file
// lives, not a frontmatter field, so a post can't be filed under one and
// served from the other. `dir` is the public path of the markdown,
// /content/{dir}/{slug}.md, which the client and the Worker's SSR both fetch.
// Slugs are unique across sections: /blog/{slug} redirects to /slop/{slug}
// (and back) when the post lives in the other one.
const SECTIONS = {
  blog: { name: 'Blog', dir: 'posts' },
  slop: { name: 'Slop', dir: 'slop' },
};

/**
 * Parse a post's `links:` frontmatter list. Each entry is `label | href`.
 * Hrefs must be site-absolute or https so a byline cannot smuggle in a
 * script scheme; anything else is a build error rather than a silent drop.
 */
function postLinks(value, source) {
  return value.map(spec => {
    const [label, href, ...extra] = String(spec).split('|').map(s => s.trim());
    if (!label || !href || extra.length) {
      throw new Error(`${source}: links entry must be "label | href", got "${spec}"`);
    }
    if (!href.startsWith('/') && !href.startsWith('https://')) {
      throw new Error(`${source}: link "${label}" must be site-absolute or https, got "${href}"`);
    }
    return { label, href };
  });
}

const postEntries = [];
for (const [section, { dir }] of Object.entries(SECTIONS)) {
  if (!existsSync(join(ROOT, 'content', dir))) continue;
  for (const slug of contentSlugs(`content/${dir}`)) {
    const other = postEntries.find(p => p.slug === slug);
    if (other) throw new Error(`content/${dir}/${slug}.md: slug already used by ${other.rel} — post slugs are unique across sections`);
    postEntries.push({ ...loadContent(`content/${dir}`, slug), section });
  }
}
postEntries.sort((a, b) => (a.meta.date < b.meta.date ? 1 : -1));
const postEntryBySlug = new Map(postEntries.map(p => [p.slug, p]));
const postPath = p => `/${p.section}/${p.slug}`;

// --- papers: body generated from the LaTeX source in papers/<repo> ---
//
// A post whose frontmatter names `paper: <basename>` (defaulting to `ogdoad`)
// or `paper: <repo>/<basename>` carries no prose of its own. Its body is
// converted from papers/<repo>/writeups/<basename>.tex on every build, and the
// typeset PDF is copied to whatever site path the post's own `pdf` link names.
// The paper is the single source of truth: editing the prose here would be
// overwritten, so the loop refuses a body outright.
//
// Each submodule is pinned, so this stays deterministic — updating a paper is
// `git submodule update --remote papers/<repo>` plus a commit, the same motion
// as the project submodules.
const paperPdfs = [];
for (const p of postEntries) {
  if (p.meta.paper == null) continue;
  if (p.body.trim()) {
    throw new Error(`${p.rel}: declares paper: ${p.meta.paper} but also has a body — the body is generated from the .tex, so only frontmatter belongs here`);
  }
  const spec = String(p.meta.paper);
  const slash = spec.indexOf('/');
  const repo = slash === -1 ? 'ogdoad' : spec.slice(0, slash);
  const name = slash === -1 ? spec : spec.slice(slash + 1);
  const paperDir = join(ROOT, 'papers', repo, 'writeups');
  const tex = join(paperDir, `${name}.tex`);
  if (!existsSync(tex)) {
    throw new Error(`${p.rel}: no papers/${repo}/writeups/${name}.tex — run \`git submodule update --init papers/${repo}\``);
  }
  const converted = convertTex(tex);
  p.body = renderPaperBody(converted);

  // The PDF lands wherever the post's own byline link points, so the public
  // URL stays owned by the frontmatter rather than derived twice.
  const pdfLink = (p.meta.links || []).map(String).find(l => l.split('|')[0].trim() === 'pdf');
  if (pdfLink) {
    const dest = pdfLink.split('|')[1].trim();
    if (!dest.startsWith('/')) throw new Error(`${p.rel}: pdf link must be site-absolute, got "${dest}"`);
    const src = join(paperDir, `${name}.pdf`);
    if (!existsSync(src)) throw new Error(`${p.rel}: no typeset ${name}.pdf beside the .tex`);
    paperPdfs.push([dest.replace(/^\//, ''), src]);
  }

  const s = converted.stats;
  console.log(`${p.slug}: body from ${repo}/${name}.tex — ${s.statements} statements, ${s.xrefs} cross-refs, ${s.refs}/${s.bibSize} refs`
    + (s.uncited.length ? ` (uncited: ${s.uncited.join(', ')})` : ''));
}

const posts = [];
for (const p of postEntries) {
  for (const req of ['title', 'date', 'tag', 'excerpt']) {
    if (p.meta[req] == null) throw new Error(`${p.rel}: missing ${req}`);
  }
  checkTagList(p.meta.tag, 'tag', p.rel);
  posts.push({
    slug: p.slug,
    section: p.section,
    ...(p.draft && { draft: true }),
    title: p.meta.title,
    date: p.meta.date,
    ...(p.meta.updated && { updated: p.meta.updated }),
    tag: p.meta.tag,
    tagSlugs: tagSlugs(p.meta.tag, p.rel),
    excerpt: p.meta.excerpt,
    // Optional byline for papers: who produced the work, and the artifacts it
    // stands on. Rendered opposite the date/tag line, not in the body.
    ...(p.meta.authors && { authors: p.meta.authors }),
    ...(p.meta.links && { links: postLinks(p.meta.links, p.rel) }),
  });
}
emit('posts.json', JSON.stringify(posts, null, 2) + '\n');
const draftPostCount = posts.filter(p => p.draft).length;
const sectionCounts = Object.keys(SECTIONS).map(k => `${posts.filter(p => p.section === k).length} ${k}`).join(', ');
console.log(`posts.json: ${posts.length} posts (${sectionCounts}${draftPostCount ? `; ${draftPostCount} from draft/` : ''})`);

// Paper posts: stage-assets copied the frontmatter-only source verbatim, so
// overwrite it with frontmatter + generated body. The blog client, Worker SSR,
// and feeds all read this same file, so the paper reaches every surface.
for (const p of postEntries) {
  if (p.meta.paper == null) continue;
  const front = readText(p.rel).trimEnd();
  emit(`content/${SECTIONS[p.section].dir}/${p.slug}.md`, `${front}\n\n${p.body}\n`);
}
for (const [dest, src] of paperPdfs) emitBinary(dest, src);
if (paperPdfs.length) {
  console.log(`papers: ${paperPdfs.length} PDF(s) staged from papers/*/writeups/`);
}

// --- projects: content/projects/*.md → src/projects.js + worker SSR data ---

const projectEntries = contentSlugs('content/projects')
  .map(slug => loadContent('content/projects', slug))
  .sort((a, b) => (a.meta.order ?? 1e9) - (b.meta.order ?? 1e9));
const projectRel = new Map(projectEntries.map(p => [p.slug, p.rel]));

// Package distributions are intentionally a flat frontmatter list because
// the content parser only accepts scalar values and scalar lists. Each entry
// is `Registry | package-name | https://registry.example/package | install`.
function parsePackages(value, rel) {
  if (value == null) return [];
  if (!Array.isArray(value)) throw new Error(`${rel}: packages must be a list`);
  return value.map((spec, i) => {
    if (typeof spec !== 'string') throw new Error(`${rel}: packages item ${i + 1} must be a string`);
    const [registry, name, href, install, ...extra] = spec.split('|').map(s => s.trim());
    if (extra.length || !registry || !name || !href || !install) {
      throw new Error(`${rel}: packages item ${i + 1} must be Registry | name | URL | install command`);
    }
    let url;
    try { url = new URL(href); } catch { throw new Error(`${rel}: packages item ${i + 1} has an invalid URL`); }
    if (url.protocol !== 'https:') throw new Error(`${rel}: packages item ${i + 1} must use an HTTPS URL`);
    return { registry, name, href, install };
  });
}

const projectsData = projectEntries.map(p => {
  for (const req of ['title', 'external', 'emoji', 'tags']) {
    if (p.meta[req] == null) throw new Error(`${p.rel}: missing ${req}`);
  }
  if (typeof p.meta.external !== 'boolean') {
    throw new Error(`${p.rel}: external must be true or false`);
  }
  checkTagList(p.meta.tags, 'tags', p.rel);
  // The card vocabulary is deliberately small and the footer is a fixed slot:
  // one tag does not distinguish an entry, five overflow the card on mobile.
  if (p.meta.tags.length < 2 || p.meta.tags.length > 4) {
    throw new Error(`${p.rel}: expected 2-4 tags, got ${p.meta.tags.length}`);
  }
  if (Object.hasOwn(p.meta, 'kind')) {
    throw new Error(`${p.rel}: kind is redundant; external is authoritative`);
  }
  if (typeof p.meta.emoji !== 'string' || !p.meta.emoji.trim()) {
    throw new Error(`${p.rel}: emoji must be a non-empty string`);
  }
  const longDesc = p.body.trim();
  if (!longDesc) throw new Error(`${p.rel}: missing description body`);
  return {
    slug: p.slug,
    ...(p.meta.href && { href: p.meta.href }),
    title: p.meta.title,
    longDesc,
    packages: parsePackages(p.meta.packages, p.rel),
    tags: p.meta.tags,
    tagSlugs: tagSlugs(p.meta.tags, p.rel),
    emoji: p.meta.emoji,
    external: p.meta.external,
    ...(p.meta.major && { major: true }),
    ...(p.meta.planned && { planned: true }),
    seoName: p.meta.seoName || null,
    seoUrl: p.meta.seoUrl || null,
  };
});

// --- submodule SEO: {sim}/about.md frontmatter → index + about-panel date ---

function regexEsc(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function setMetaContent(html, attr, value, rel) {
  const re = new RegExp(`<meta(?=[^>]*\\s${regexEsc(attr)}(?:\\s|/?>))[^>]*>`, 'i');
  const match = html.match(re);
  if (!match) throw new Error(`${rel}: missing ${attr}`);
  if (!/\scontent="[^"]*"/i.test(match[0])) throw new Error(`${rel}: ${attr} has no content attribute`);
  return html.replace(re, match[0].replace(/\scontent="[^"]*"/i, ` content="${mdEsc(value)}"`));
}

const simDocs = projectsData
  .filter(p => !p.external && !p.planned)
  .map(project => {
    const rel = projectSource(project.slug, 'about.md');
    const doc = parseFrontmatter(rel);
    for (const req of ['name', 'title', 'description', 'updated']) {
      if (doc.meta[req] == null) throw new Error(`${rel}: missing ${req}`);
    }
    if (doc.meta.name !== project.title) {
      throw new Error(`${rel}: name must match ${projectRel.get(project.slug)} title`);
    }
    if (!/^\d{4}-\d{2}-\d{2}$/.test(doc.meta.updated)) {
      throw new Error(`${rel}: updated must be YYYY-MM-DD`);
    }
    if (!doc.body.trim()) throw new Error(`${rel}: missing documentation body`);
    return { ...doc, project };
  });

for (const doc of simDocs) {
  const slug = doc.project.slug;
  const indexRel = `${slug}/index.html`;
  let html = readText(projectSource(slug, 'index.html'));
  const titleRe = /<title([^>]*)>[\s\S]*?<\/title>/i;
  if (!titleRe.test(html)) throw new Error(`${indexRel}: missing title`);
  html = html.replace(titleRe, `<title$1>${mdEsc(doc.meta.title)} | a9l.im</title>`);
  for (const attr of ['name="description"', 'property="og:description"', 'name="twitter:description"']) {
    html = setMetaContent(html, attr, doc.meta.description, indexRel);
  }
  for (const attr of ['property="og:title"', 'name="twitter:title"']) {
    html = setMetaContent(html, attr, doc.meta.title, indexRel);
  }
  const i18nMetaKeys = {
    'name="description"': 'meta.description',
    'property="og:title"': 'meta.ogTitle',
    'property="og:description"': 'meta.ogDescription',
    'name="twitter:title"': 'meta.twitterTitle',
    'name="twitter:description"': 'meta.twitterDescription',
  };
  for (const [attr, key] of Object.entries(i18nMetaKeys)) {
    const tagRe = new RegExp(`<meta(?=[^>]*\\s${regexEsc(attr)}(?:\\s|/?>))[^>]*>`, 'i');
    const match = html.match(tagRe);
    if (match && /data-i18n-content="[^"]*"/.test(match[0])) {
      html = html.replace(tagRe, match[0].replace(/data-i18n-content="[^"]*"/, `data-i18n-content="${key}"`));
    }
  }
  if (!/"description"\s*:\s*"[^"]*"/.test(html)) throw new Error(`${indexRel}: missing JSON-LD description`);
  html = html.replace(/("description"\s*:\s*)"[^"]*"/, `$1${JSON.stringify(doc.meta.description)}`);
  if (!/"dateModified"\s*:\s*"[^"]*"/.test(html)) throw new Error(`${indexRel}: missing JSON-LD dateModified`);
  html = html.replace(/("dateModified"\s*:\s*)"[^"]*"/, `$1${JSON.stringify(doc.meta.updated)}`);
  // A sim's social card is the one its page names, with its own revision (a repainted
  // card bumps its ?v=), and the sitemap lists that same URL
  const ogImage = html.match(/<meta property="og:image" content="([^"]+)">/)?.[1] ?? '';
  if (!ogImage.startsWith(`${SITE}/${slug}/og-image.webp?v=`)) {
    throw new Error(`${indexRel}: og:image must be ${SITE}/${slug}/og-image.webp?v=…`);
  }
  doc.ogImage = ogImage.slice(SITE.length + 1);
  emit(indexRel, html);

  const uiCandidates = [`${slug}/main.js`, `${slug}/src/ui.js`]
    .filter(rel => existsSync(join(ROOT, projectSource(slug, rel.slice(slug.length + 1)))))
    .filter(rel => /lastUpdated\s*:/.test(readText(projectSource(slug, rel.slice(slug.length + 1)))));
  if (uiCandidates.length !== 1) {
    throw new Error(`${slug}: expected exactly one UI source with lastUpdated, found ${uiCandidates.length}`);
  }
  const uiRel = uiCandidates[0];
  const ui = readText(projectSource(slug, uiRel.slice(slug.length + 1))).replace(
    /(lastUpdated\s*:\s*['"])[^'"]+(['"])/,
    `$1${doc.meta.updated}$2`,
  );
  emit(uiRel, ui);

  const stringsRel = `${slug}/i18n/strings.js`;
  const stringsSource = projectSource(slug, 'i18n/strings.js');
  if (existsSync(join(ROOT, stringsSource))) {
    let strings = readText(stringsSource);
    const values = {
      'meta.title': `${doc.meta.title} | a9l.im`,
      'meta.description': doc.meta.description,
      'meta.ogTitle': doc.meta.title,
      'meta.ogDescription': doc.meta.description,
      'meta.twitterTitle': doc.meta.title,
      'meta.twitterDescription': doc.meta.description,
    };
    for (const [key, value] of Object.entries(values)) {
      const re = new RegExp(`^(\\s*['"]${regexEsc(key)}['"]\\s*:\\s*).*$`, 'm');
      if (!re.test(strings)) throw new Error(`${stringsRel}: missing English ${key}`);
      strings = strings.replace(re, `$1${JSON.stringify(value)},`);
    }
    emit(stringsRel, strings);
  }
}
console.log(`submodule SEO: ${simDocs.length} about pages synchronized`);

{
  const lines = [];
  for (const p of projectsData) {
    const o = ['    {'];
    if (p.href) o.push(`        href: ${JSON.stringify(p.href)},`);
    o.push(`        title: ${JSON.stringify(p.title)},`);
    o.push(`        longDesc: ${JSON.stringify(p.longDesc)},`);
    if (p.packages.length) o.push(`        packages: ${JSON.stringify(p.packages)},`);
    o.push(`        tags: ${JSON.stringify(p.tags)},`);
    o.push(`        tagSlugs: ${JSON.stringify(p.tagSlugs)},`);
    o.push(`        emoji: ${JSON.stringify(p.emoji)},`);
    o.push(`        external: ${p.external},`);
    if (p.major) o.push('        major: true,');
    if (p.planned) o.push('        planned: true,');
    o.push('    },');
    lines.push(o.join('\n'));
  }
  const projectsJs = `// GENERATED by tools/build.mjs from content/projects/*.md — do not hand-edit.
// Single source of truth for the /sims and /projects grids (split by external,
// then by major/minor), consumed by projects-page.js. The worker's SSR
// mirrors and JSON-LD item lists are generated from the same content files
// into .build/content.generated.mjs, so the two can no longer drift.
export const PROJECTS = [
${lines.join('\n')}
];
`;
  emit('src/projects.js', projectsJs);
  console.log(`src/projects.js: ${projectsData.length} cards (from content/projects/)`);
}

// --- homepage: content/home/*.md → index.html regions + home-data ---
//
// Each card is one file. The build renders it into the matching
// `<!-- content:{name} -->…<!-- /content:{name} -->` region of index.html, so
// the shipped page carries every word without waiting on script.

const homeCards = {};
for (const slug of contentSlugs('content/home')) homeCards[slug] = loadContent('content/home', slug);
const HOME_CARDS = ['site', 'bio', 'contact', 'reading', 'horizons'];
for (const req of HOME_CARDS) {
  if (!homeCards[req]) throw new Error(`content/home/${req}.md missing`);
}
// A card file with no region would be dropped without a word.
for (const slug of Object.keys(homeCards)) {
  if (!HOME_CARDS.includes(slug)) throw new Error(`content/home/${slug}.md: no region renders this card`);
}

// Inline markdown (links, strong, em, code) as HTML. External links open in a
// new tab; hrefs must be site-absolute or https.
function inlineHtml(text, rel) {
  const re = /\[([^\]]+)\]\(([^)]+)\)|\*\*(.+?)\*\*|\*(.+?)\*|`([^`]+)`/g;
  let out = '', last = 0, m;
  while ((m = re.exec(text))) {
    out += mdEsc(text.slice(last, m.index));
    if (m[1] !== undefined) {
      const href = m[2];
      if (!href.startsWith('/') && !href.startsWith('https://')) {
        throw new Error(`${rel}: link "${m[1]}" must be site-absolute or https, got "${href}"`);
      }
      const ext = href.startsWith('https://') ? ' target="_blank" rel="noopener noreferrer"' : '';
      out += `<a href="${mdEsc(href)}"${ext}>${mdEsc(m[1])}</a>`;
    } else if (m[3] !== undefined) out += `<strong>${mdEsc(m[3])}</strong>`;
    else if (m[4] !== undefined) out += `<em>${mdEsc(m[4])}</em>`;
    else out += `<code>${mdEsc(m[5])}</code>`;
    last = re.lastIndex;
  }
  return out + mdEsc(text.slice(last));
}

function requireMeta(card, keys) {
  for (const k of keys) {
    if (typeof card.meta[k] !== 'string' || !card.meta[k].trim()) throw new Error(`${card.rel}: missing ${k}`);
  }
}

const regions = {};
const IND = '                '; // base indent inside home cards (4 levels)

// bio — prose paragraphs
{
  const c = homeCards['bio'];
  regions.bio = mdBlocksOf(c.body).map(p => IND + '    ' + `<p>${inlineHtml(p, c.rel)}</p>`).join('\n');
}

// contact — heading + blurb (socials list stays hand-edited in index.html)
{
  const c = homeCards['contact'];
  requireMeta(c, ['heading']);
  regions.contact = [
    IND + `<h3 id="home-contact-h">${mdEsc(c.meta.heading)}</h3>`,
    ...mdBlocksOf(c.body).map(p => IND + `<p>${inlineHtml(p, c.rel)}</p>`),
  ].join('\n');
}

// reading — a label, the title of what's being read, a note, and a link to it
{
  const c = homeCards['reading'];
  requireMeta(c, ['label', 'title', 'link', 'linkLabel']);
  if (!c.meta.link.startsWith('https://')) throw new Error(`${c.rel}: link must be https`);
  regions.reading = [
    IND + `<h2 class="home-h" id="home-reading-heading">${mdEsc(c.meta.label)}</h2>`,
    IND + `<h3 class="home-reading-title">${mdEsc(c.meta.title)}</h3>`,
    ...mdBlocksOf(c.body).map(p => IND + `<p class="home-reading-body">${inlineHtml(p, c.rel)}</p>`),
    IND + `<a class="home-reading-link" href="${mdEsc(c.meta.link)}" target="_blank" rel="noopener noreferrer">${mdEsc(c.meta.linkLabel)}</a>`,
  ].join('\n');
}

// horizons — the time-horizon figure (site/src/horizon.js). The heading, key
// and source note go into index.html regions; the figure's other copy rides in
// src/horizon-data.js with the fit. The body is the source note and a unified
// table of METR horizons, AECI, and OECI; tools/horizon-fit.mjs fits both
// score maps, the three frontier views (aeci, oeci, combined hours), their
// curves/bands, and each view's rolling asOf refits.
{
  const c = homeCards['horizons'];
  const rel = c.rel;
  const LABELS = ['heading', 'alt', 'keyHyperbolic', 'keyPiecewise', 'keyReported', 'keyConverted', 'keyOtherIndex',
    'axisDate', 'axisLeft', 'axisAeci', 'axisOeci', 'axisHorizon', 'axisToGo', 'today', 'singularity', 'caption', 'captionLeft', 'refitAlt'];
  requireMeta(c, LABELS);
  const copy = Object.fromEntries(LABELS.map(k => [k, c.meta[k]]));

  const { rows, notes } = readHorizons(c.body, rel);

  const glyphs = {
    keyHyperbolic: '<svg width="22" height="12" aria-hidden="true"><rect class="hz-band-hyp" x="0" y="2" width="22" height="8"/><line class="hz-hyp" x1="1" y1="6" x2="21" y2="6"/></svg>',
    keyPiecewise: '<svg width="22" height="12" aria-hidden="true"><rect class="hz-band-pw" x="0" y="2" width="22" height="8"/><line class="hz-pw" x1="0" y1="6" x2="22" y2="6"/></svg>',
    keyReported: '<svg width="12" height="12" aria-hidden="true"><circle class="hz-pt-m" cx="6" cy="6" r="3.6"/></svg>',
    keyConverted: '<svg width="14" height="14" aria-hidden="true"><path class="hz-pt-d" d="M7 2L12 7L7 12L2 7Z"/></svg>',
    keyOtherIndex: '<svg width="14" height="14" aria-hidden="true"><path class="hz-pt-x" d="M7 2L12 7L7 12L2 7Z"/></svg>',
  };
  regions.horizons = IND + `<h2 class="home-h" id="home-horizon-heading">${mdEsc(c.meta.heading)}</h2>`;
  regions['horizons-key'] = Object.entries(glyphs)
    .map(([k, g]) => IND + `        <li>${g}<span>${mdEsc(c.meta[k])}</span></li>`).join('\n');
  regions['horizons-source'] = IND + `<p class="horizon-src">${inlineHtml(notes[0], rel)}</p>`;

  const started = Date.now();
  const fit = fitHorizons(rows);
  const views = Object.entries(fit.views).map(([k, v]) => `    ${k}: {
        indices: ${JSON.stringify(v.indices)},
        points: ${JSON.stringify(v.points)},
        hyperbolic: ${JSON.stringify(v.hyperbolic)},
        piecewise: ${JSON.stringify(v.piecewise)},
        band: {
            t: ${JSON.stringify(v.band.t)},
            hyp: ${JSON.stringify(v.band.hyp)},
            pw: ${JSON.stringify(v.band.pw)},
        },
        asOf: ${JSON.stringify(v.asOf)},
    },`).join('\n');
  emit('src/horizon-data.js', `// GENERATED by tools/build.mjs from content/home/horizons.md — do not hand-edit.
// t is a decimal year; horizons are log2 hours. maps: log2 h = b0 + b1·(score − 150).
// piecewise: y = b[0] + b[1]·(t − 2019) + b[2]·(t − c1)+ + b[3]·(t − c2)+.
// Each view carries indices into points, [value, low, high, converted] in that
// view's units, its fits and bands, and its own asOf rows [point index, ts,
// low, high] (null high has no top). See tools/horizon-fit.mjs.
export const HORIZON = {
    copy: ${JSON.stringify(copy, null, 8).replace(/\n}$/, '\n    }')},
    maps: ${JSON.stringify(fit.maps)},
    points: [
${fit.points.map(p => '        ' + JSON.stringify(p) + ',').join('\n')}
    ],
    views: {
${views}
    },
};
`);
  const fmt = (h) => `singularity ${h.ts} [${h.low}, ${h.high}], exponent ${h.exponent}`;
  console.log(`src/horizon-data.js: ${fit.points.length} frontier points; AECI ${(1 / fit.maps.aeci.b1).toFixed(2)} ppd (n=${fit.maps.aeci.n}), OECI ${(1 / fit.maps.oeci.b1).toFixed(2)} ppd (n=${fit.maps.oeci.n}); aeci ${fmt(fit.views.aeci.hyperbolic)}; oeci ${fmt(fit.views.oeci.hyperbolic)}; hours ${fmt(fit.views.hours.hyperbolic)} (${Date.now() - started} ms)`);
}

// site — <head> metadata + per-route titles/descriptions
const site = homeCards['site'].meta;
for (const req of ['titleShort', 'title', 'description', 'ogImageAlt',
  'discoveryDescription', 'aboutIntro', 'updated', 'simsTitle', 'simsDesc',
  'projectsTitle', 'projectsDesc', 'blogTitle', 'blogDesc', 'slopTitle', 'slopDesc']) {
  if (site[req] == null) throw new Error(homeCards['site'].rel + ': missing ' + req);
}

const ROUTE_META_GEN = {
  '/sims': { title: site.simsTitle, desc: site.simsDesc, ogTitle: site.simsTitle },
  '/projects': { title: site.projectsTitle, desc: site.projectsDesc, ogTitle: site.projectsTitle },
  '/blog': { title: site.blogTitle, desc: site.blogDesc, ogTitle: site.blogTitle },
  '/slop': { title: site.slopTitle, desc: site.slopDesc, ogTitle: site.slopTitle },
};

const HOME_META_GEN = {
  title: site.titleShort,
  desc: site.description,
  ogTitle: site.title,
};

// Inject regions + head metadata into index.html.
{
  let html = readText('site/index.html');
  for (const [name, content] of Object.entries(regions)) {
    const re = new RegExp(`(<!-- content:${name} [^>]*-->)[\\s\\S]*?(<!-- /content:${name} -->)`);
    if (!re.test(html)) throw new Error('index.html: missing region markers for ' + name);
    html = html.replace(re, (_, open, close) => `${open}\n${content}\n${IND}${close}`);
  }
  const headTag = (re, replacement, what) => {
    if (!re.test(html)) throw new Error('index.html <head>: could not find ' + what);
    html = html.replace(re, replacement);
  };
  headTag(/<title>[^<]*<\/title>/, `<title>${mdEsc(site.titleShort)}</title>`, 'title');
  for (const [attr, value] of [
    ['name="description"', site.description],
    ['property="og:title"', site.title],
    ['property="og:description"', site.description],
    ['property="og:image:alt"', site.ogImageAlt],
    ['name="twitter:image:alt"', site.ogImageAlt],
    ['name="twitter:title"', site.title],
    ['name="twitter:description"', site.description],
  ]) {
    html = setMetaContent(html, attr, value, 'site/index.html');
  }

  const rootLdRe = /<script type="application\/ld\+json">\s*(\{[\s\S]*?\})\s*<\/script>/;
  const rootLdMatch = html.match(rootLdRe);
  if (!rootLdMatch) throw new Error('index.html: missing root JSON-LD graph');
  const rootLd = JSON.parse(rootLdMatch[1]);
  const website = rootLd['@graph']?.find(node => node['@type'] === 'WebSite');
  const simList = rootLd['@graph']?.find(node => node['@type'] === 'ItemList' && node.name === 'Simulations');
  if (!website || !simList) throw new Error('index.html: root JSON-LD graph is missing WebSite or Simulations ItemList');
  website.description = site.discoveryDescription;
  website.dateModified = site.updated;
  simList.itemListElement = projectsData
    .filter(p => !p.external && !p.planned && p.seoName)
    .map((p, i) => ({
      '@type': 'ListItem',
      position: i + 1,
      url: p.seoUrl || SITE + p.href,
      name: p.seoName,
    }));
  html = html.replace(rootLdRe, `<script type="application/ld+json">\n${JSON.stringify(rootLd, null, 2)}\n    </script>`);
  emit('index.html', html);
  console.log(`index.html: ${Object.keys(regions).length} content regions + head metadata injected`);
}

// --- worker content module: SSR mirrors + blog/route metadata ---

function ssrCard(p) {
  // .project-tag, matching site/src/projects-page.js — the SSR mirror is what
  // crawlers and no-JS clients get, so it has to carry the styled class too.
  const tagSpans = p.tags.map(t => `<span class="project-tag">${mdEsc(t)}</span>`).join('');
  const emoji = `<span class="project-emoji" aria-hidden="true">${mdEsc(p.emoji)}</span>`;
  const packageCards = p.packages.length
    ? `<div class="project-packages" aria-label="Available package registries">${p.packages.map(pkg => `<a class="project-package" href="${mdEsc(pkg.href)}" target="_blank" rel="noopener noreferrer" aria-label="Open ${mdEsc(pkg.name)} on ${mdEsc(pkg.registry)}"><code class="project-package-install">${mdEsc(pkg.install)}</code></a>`).join('')}</div>`
    : '';
  const footer = `<div class="project-card-footer">${packageCards}<div class="project-tags">${tagSpans}</div></div>`;
  if (p.planned) {
    return `<article class="project-card project-card-planned"><div class="project-card-main"><div class="project-card-top">${emoji}<h3 class="project-title">${mdEsc(p.title)}</h3><span class="project-planned-tag">planned</span></div><p class="project-desc">${mdEsc(p.longDesc)}</p></div>${footer}</article>`;
  }
  const ext = p.external ? ' target="_blank" rel="noopener noreferrer"' : '';
  return `<article class="project-card fade-in visible"><a class="project-card-main" href="${p.href}"${ext}><div class="project-card-top">${emoji}<h3 class="project-title">${mdEsc(p.title)}</h3></div><p class="project-desc">${mdEsc(p.longDesc)}</p></a>${footer}</article>`;
}

function ssrGrid(list) {
  const major = list.filter(p => p.major);
  const minor = list.filter(p => !p.major);
  const parts = (major.length && minor.length)
    ? ['<h2 class="section-label">Major</h2>', ...major.map(ssrCard), '<h2 class="section-label">Minor</h2>', ...minor.map(ssrCard)]
    : list.map(ssrCard);
  return '\n' + parts.join('\n') + '\n';
}

// JSON-LD ItemList entries; planned cards and cards without seoName are skipped.
// Card tags ride along as `keywords` on the referenced node. Simulations already
// carry richer hand-curated keywords in their own index.html JSON-LD, but the
// external projects are repos we do not own a page for, so this listing is their
// only structured-data surface.
function itemList(list) {
  return list.filter(p => !p.planned && p.seoName).map((p, i) => {
    const url = p.seoUrl || (p.external ? p.href : SITE + p.href);
    return {
      position: i + 1,
      name: p.seoName,
      url,
      item: {
        '@type': p.external ? 'SoftwareSourceCode' : 'WebApplication',
        '@id': url,
        name: p.seoName,
        keywords: p.tags.join(', '),
      },
    };
  });
}

const simsData = projectsData.filter(p => !p.external);
const projsData = projectsData.filter(p => p.external);

const postMeta = {};
for (const p of posts) {
  postMeta[p.slug] = {
    section: p.section,
    title: `${p.title} | a9l.im`,
    desc: p.excerpt,
    ogTitle: `${p.title} | a9l.im`,
  };
}

{
  const mod = `// GENERATED by tools/build.mjs from content/ — do not hand-edit.
// Browser-side metadata for SPA navigation. The Worker consumes the same
// ROUTE_META, SECTIONS and POST_META values from .build/content.generated.mjs.

export const HOME_META = ${JSON.stringify(HOME_META_GEN, null, 2)};

export const ROUTE_META = ${JSON.stringify(ROUTE_META_GEN, null, 2)};

export const SECTIONS = ${JSON.stringify(SECTIONS, null, 2)};

export const POST_META = ${JSON.stringify(postMeta, null, 2)};
`;
  emit('src/route-meta.js', mod);
  console.log('src/route-meta.js: generated SPA metadata');
}

{
  const mod = `// GENERATED by tools/build.mjs from content/ — do not hand-edit.
// Imported by worker/index.js and bundled into the deployed Worker. Carries the
// SSR mirrors of the project grids, per-route and per-post SEO metadata,
// and the JSON-LD item lists for /sims and /projects.

export const ROUTE_META = ${JSON.stringify(ROUTE_META_GEN, null, 2)};

export const SECTIONS = ${JSON.stringify(SECTIONS, null, 2)};

export const POST_META = ${JSON.stringify(postMeta, null, 2)};

export const SIMS_SSR = ${JSON.stringify(ssrGrid(simsData))};

export const PROJECTS_SSR = ${JSON.stringify(ssrGrid(projsData))};

export const SIMS_ITEMLIST = ${JSON.stringify(itemList(simsData), null, 2)};

export const PROJECTS_ITEMLIST = ${JSON.stringify(itemList(projsData), null, 2)};
`;
  emitInternal('content.generated.mjs', mod);
  console.log('.build/content.generated.mjs: generated');
}

function projectUrl(p) {
  return p.seoUrl || (p.external ? p.href : SITE + p.href);
}

function projectDescription(p) {
  const doc = simDocs.find(d => d.project.slug === p.slug);
  return doc ? doc.meta.description : p.longDesc;
}

function discoveryList(list) {
  return list.map(p => `- [${p.title}](${projectUrl(p)}): ${projectDescription(p)}`).join('\n');
}

const shippedSims = projectsData.filter(p => !p.external && !p.planned);
const shippedProjects = projectsData.filter(p => p.external && !p.planned);
const rootAboutBody = [
  '# About a9l.im',
  '',
  site.aboutIntro,
  '',
  '## Simulations',
  '',
  discoveryList(shippedSims),
  '',
  '## Open-source projects',
  '',
  discoveryList(shippedProjects),
  '',
  '## Technical approach',
  '',
  'The portfolio uses vanilla JavaScript, HTML, and CSS with a shared root design system. Cloudflare Workers + Assets provides SPA routing, edge-rendered crawler content, security headers, and caching. Hand-edited copy lives in `content/`; `tools/build.mjs` derives the browser, feed, sitemap, and machine-readable surfaces.',
  '',
  '## Contact',
  '',
  'mx@a9l.im | [GitHub](https://github.com/a9lim) | [Twitter](https://twitter.com/_a9lim)',
  '',
  '## License',
  '',
  'The portfolio and its projects are licensed under AGPL-3.0.',
  '',
].join('\n');

const discoveryFrontmatter = (title, url, description) => [
  '---',
  `title: ${title}`,
  `url: ${url}`,
  `description: ${description}`,
  'language: en',
  'license: AGPL-3.0',
  `updated: ${site.updated}`,
  '---',
  '',
  '',
].join('\n');

emit('about.md', discoveryFrontmatter('About a9l.im', `${SITE}/about.md`, site.discoveryDescription) + rootAboutBody);

const llms = [
  discoveryFrontmatter('a9l.im', SITE, site.discoveryDescription).trimEnd(),
  '',
  '# a9l.im',
  '',
  `> ${site.discoveryDescription}`,
  '',
  '## Simulations',
  '',
  discoveryList(shippedSims),
  '',
  '## Projects',
  '',
  discoveryList(shippedProjects),
  '',
  ...Object.entries(SECTIONS).flatMap(([key, { name }]) => [
    `## ${name}`,
    '',
    ...posts.filter(p => p.section === key).map(p => `- [${p.title}](${SITE}${postPath(p)}): ${p.excerpt}`),
    '',
  ]),
  '## Full documentation',
  '',
  `- [llms-full.txt](${SITE}/llms-full.txt): Expanded simulation documentation and complete posts`,
  '',
].join('\n');
emit('llms.txt', llms);
console.log(`about.md + llms.txt: ${shippedSims.length} simulations, ${shippedProjects.length} projects`);

{
  const rows = simDocs.map(doc => {
    const description = doc.meta.description.replace(/\|/g, '\\|');
    return `| [${doc.meta.name}](${projectUrl(doc.project)}) | ${description} |`;
  });
  const table = ['| Project | Description |', '|---------|-------------|', ...rows].join('\n');
  let readme = readText('README.md');
  const re = /(<!-- content:sim-table [^>]*-->)[\s\S]*?(<!-- \/content:sim-table -->)/;
  if (!re.test(readme)) throw new Error('README.md: missing generated sim-table markers');
  readme = readme.replace(re, `$1\n${table}\n$2`);
  emit('README.md', readme);
}

// --- collect URLs ---

const urls = [];

const simPath = doc => new URL(projectUrl(doc.project)).pathname;

// Every route has a social image: each simulation owns a card, at the revision its
// page names, and every other route shares the root card.
const OG_REVISION = '20261111';
const ROOT_OG_IMAGE = `og-image.webp?v=${OG_REVISION}`;
const IMAGE_MAP = { '/': [ROOT_OG_IMAGE] };
const IMAGE_CAPTIONS = { '/': site.discoveryDescription };
for (const doc of simDocs) {
  IMAGE_MAP[simPath(doc)] = [doc.ogImage];
  IMAGE_CAPTIONS[simPath(doc)] = doc.meta.description;
}

function add(path, lastmod, images, changefreq, priority, imageCaption) {
  urls.push({ loc: SITE + path, lastmod: lastmod || today(), images: images || null, changefreq: changefreq || null, priority: priority != null ? priority : null, imageCaption: imageCaption || null });
}

// 1. Static routes
const staticRoutes = [
  { path: '/',         lastmod: site.updated, changefreq: 'weekly',  priority: 1.0 },
  { path: '/sims',     lastmod: site.updated, changefreq: 'monthly', priority: 0.8 },
  { path: '/projects', lastmod: site.updated, changefreq: 'monthly', priority: 0.8 },
  { path: '/blog',     lastmod: site.updated, changefreq: 'monthly', priority: 0.8 },
  { path: '/slop',     lastmod: site.updated, changefreq: 'monthly', priority: 0.8 },
  ...simDocs.map(doc => ({ path: simPath(doc), lastmod: doc.meta.updated, changefreq: 'monthly', priority: 0.9 })),
];

for (const r of staticRoutes) {
  add(r.path, r.lastmod, IMAGE_MAP[r.path] || null, r.changefreq, r.priority, IMAGE_CAPTIONS[r.path] || null);
}

// 2. Posts, both sections (loaded above)
for (const p of posts) {
  add(postPath(p), p.updated || p.date, null, 'yearly', 0.6);
}

// --- generate sitemap ---

function renderUrlset(urlList) {
  return [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
    ...urlList.map(u => {
      const parts = [`  <url>\n    <loc>${u.loc}</loc>\n    <lastmod>${u.lastmod}</lastmod>${u.changefreq ? `\n    <changefreq>${u.changefreq}</changefreq>` : ''}${u.priority != null ? `\n    <priority>${u.priority}</priority>` : ''}`];
      if (u.images) {
        for (const img of u.images) {
          const imgTitle = u.loc.replace(SITE, '').replace(/\/$/, '').slice(1) || 'a9l.im';
          const captionTag = u.imageCaption ? `\n      <image:caption>${escXml(u.imageCaption)}</image:caption>` : '';
          parts.push(`    <image:image>\n      <image:loc>${SITE}/${img}</image:loc>\n      <image:title>${escXml(imgTitle)}</image:title>${captionTag}\n    </image:image>`);
        }
      }
      parts.push('  </url>');
      return parts.join('\n');
    }),
    '</urlset>',
    ''
  ].join('\n');
}

emit('sitemap.xml', renderUrlset(urls));
console.log(`sitemap.xml: ${urls.length} URLs`);

// --- generate feed.xml (RSS 2.0) ---
//
// One feed for both sections. A slop item carries the section as its first
// category, so a reader can filter it out, and the Atom entry names the
// post's own authors where it lists them.

function feedCategories(p) {
  const tags = (Array.isArray(p.tag) ? p.tag : [p.tag]).filter(Boolean);
  return p.section === 'blog' ? tags : [p.section, ...tags.filter(t => t !== p.section)];
}

const postItems = posts.map(p => {
  const mdSrc = postEntryBySlug.get(p.slug).body;
  const htmlContent = parseMarkdown(mdSrc);
  const firstPara = p.excerpt || mdSrc.split(/\n\n/)[0].replace(/[*_`\[\]()#>!]/g, '').trim();
  return `    <item>
      <title>${escXml(p.title)}</title>
      <link>${SITE}${postPath(p)}</link>
      <guid isPermaLink="true">${SITE}${postPath(p)}</guid>
      <pubDate>${rfc2822(p.date)}</pubDate>
      ${feedCategories(p).map(t => `<category>${escXml(t)}</category>`).join('\n      ')}
      <description>${escXml(firstPara)}</description>
      <content:encoded><![CDATA[${htmlContent}]]></content:encoded>
    </item>`;
});

const latestDate = rfc2822(posts.reduce((max, p) => {
  const d = p.updated || p.date;
  return d > max ? d : max;
}, posts[0]?.date || today()));

const rss = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>a9l.im</title>
    <link>${SITE}</link>
    <description>${escXml(site.discoveryDescription)}</description>
    <language>en-us</language>
    <lastBuildDate>${latestDate}</lastBuildDate>
    <atom:link href="${SITE}/feed.xml" rel="self" type="application/rss+xml"/>
    <image>
      <url>${SITE}/icon-192.png</url>
      <title>a9l.im</title>
      <link>${SITE}</link>
    </image>
    <managingEditor>mx@a9l.im (a9lim)</managingEditor>
    <ttl>60</ttl>
${postItems.join('\n')}
  </channel>
</rss>
`;

emit('feed.xml', rss);
console.log(`feed.xml: ${posts.length} items`);

// --- generate feed.atom ---

const atomEntries = posts.map(p => {
  const mdSrc = postEntryBySlug.get(p.slug).body;
  const htmlContent = parseMarkdown(mdSrc);
  const firstPara = p.excerpt || mdSrc.split(/\n\n/)[0].replace(/[*_`\[\]()#>!]/g, '').trim();
  const categories = feedCategories(p).map(t => `    <category term="${escXml(t)}"/>`).join('\n');
  const authors = (p.authors || ['a9lim']).map(name => name === 'a9lim'
    ? `    <author>\n      <name>a9lim</name>\n      <uri>${SITE}/</uri>\n    </author>`
    : `    <author>\n      <name>${escXml(String(name))}</name>\n    </author>`).join('\n');
  return `  <entry>
    <title>${escXml(p.title)}</title>
    <link href="${SITE}${postPath(p)}" rel="alternate"/>
    <id>${SITE}${postPath(p)}</id>
    <published>${isoTimestamp(p.date)}</published>
    <updated>${isoTimestamp(p.updated || p.date)}</updated>
${authors}
    <summary>${escXml(firstPara)}</summary>${categories ? '\n' + categories : ''}
    <content type="html"><![CDATA[${htmlContent}]]></content>
  </entry>`;
});

const latestIso = isoTimestamp(posts.reduce((max, p) => {
  const d = p.updated || p.date;
  return d > max ? d : max;
}, posts[0]?.date || today()));

const atom = `<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>a9l.im</title>
  <subtitle>${escXml(site.discoveryDescription)}</subtitle>
  <link href="${SITE}/feed.atom" rel="self" type="application/atom+xml"/>
  <link href="${SITE}" rel="alternate" type="text/html"/>
  <id>${SITE}/</id>
  <updated>${latestIso}</updated>
  <author>
    <name>a9lim</name>
    <uri>${SITE}/</uri>
  </author>
${atomEntries.join('\n')}
</feed>
`;

emit('feed.atom', atom);
console.log(`feed.atom: ${posts.length} entries`);

// --- generate llms-full.txt ---

const llmsParts = [
  discoveryFrontmatter('a9l.im Full Documentation', `${SITE}/llms-full.txt`, site.discoveryDescription).trimEnd(),
  '',
  '# a9l.im — Full Documentation',
  '',
  `> ${site.discoveryDescription}`,
  '',
  'See also: [llms.txt](https://a9l.im/llms.txt)',
  '',
  rootAboutBody,
  '',
];

// Project about pages
for (const doc of simDocs) {
  llmsParts.push('---', '', doc.body.trim(), '');
}

// Posts, one part per section
for (const [key, { name }] of Object.entries(SECTIONS)) {
  llmsParts.push('---', '', `# ${name}`, '');
  for (const p of posts.filter(q => q.section === key)) {
    llmsParts.push(`## ${p.title}`, '', `*${p.date}*${p.authors ? ` · ${p.authors.join(', ')}` : ''}`, '');
    llmsParts.push(postEntryBySlug.get(p.slug).body.trim(), '');
  }
}

emit('llms-full.txt', llmsParts.join('\n'));
console.log('llms-full.txt: generated');

// --- fallback-font subsets (the sims' Japanese, Greek, math, arrows) ---

for (const { rel, bytes } of await buildFontSubsets({ root: ROOT, drafts: DRAFTS })) emitBytes(rel, bytes);

// --- generate home-data.json (the deploy marker) ---

function gitLastDeploy() {
  try {
    const raw = execFileSync(
      'git',
      ['log', '-1', '--format=%h\x1f%aI\x1f%s'],
      { cwd: ROOT, encoding: 'utf8' }
    ).trim();
    if (!raw) return null;
    const [hash, iso, subject] = raw.split('\x1f');
    return { hash, iso, subject };
  } catch { return null; }
}

const lastDeploy = gitLastDeploy();
// generatedAt is the deploy marker tools/verify-deploy.mjs checks; lastDeploy
// is the commit the footer names.
const homeData = { generatedAt: new Date().toISOString(), lastDeploy };

writeFileSync(join(DIST, 'home-data.json'), JSON.stringify(homeData, null, 2) + '\n');
console.log('home-data.json: deploy marker');

// --- build resume.pdf via Tectonic ---

const resumeOutput = join(DIST, 'resume.pdf');
const resumeBuild = spawnSync('bash', [join(ROOT, 'content/resume/build.sh'), resumeOutput], { stdio: 'inherit' });
if (resumeBuild.error) throw resumeBuild.error;
if (resumeBuild.status !== 0) throw new Error('resume.pdf: build failed (exit ' + resumeBuild.status + ')');
if (!existsSync(resumeOutput)) throw new Error('resume.pdf: build reported success without producing an artifact');
