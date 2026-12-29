#!/usr/bin/env node

import {
  copyFileSync,
  existsSync,
  lstatSync,
  mkdirSync,
  readlinkSync,
  readdirSync,
  rmSync,
  symlinkSync,
} from 'node:fs';
import { execFileSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const DIST = join(ROOT, 'dist');
const PROJECTS = ['lumen', 'miasma', 'shoals', 'world', 'worldline'];

const ROOT_FILES = ['LICENSE', 'README.md'];
const SITE_FILES = ['404.html', 'main.js', 'styles.css'];

// draft/{posts,slop}/*.md is staged over content/{posts,slop}/*.md — same
// public path, so a draft renders exactly like a published post. DRAFTS=1 (./dev.sh) only; a
// deploy build never sees it. See tools/build.mjs for the rest of the draft/ tree.
const DRAFTS = process.env.DRAFTS === '1';

function trackedFiles(cwd, pathspec = '.') {
  return execFileSync('git', ['ls-files', '-z', '--', pathspec], { cwd, encoding: 'utf8' })
    .split('\0')
    .filter(Boolean);
}

function copyPath(source, destination) {
  mkdirSync(dirname(destination), { recursive: true });
  const stat = lstatSync(source);
  if (stat.isSymbolicLink()) {
    symlinkSync(readlinkSync(source), destination);
  } else {
    copyFileSync(source, destination);
  }
}

function copyTrackedTree(cwd, pathspec, destinationRoot, filter = () => true) {
  let count = 0;
  for (const rel of trackedFiles(cwd, pathspec)) {
    // A tracked file deleted in the working tree doesn't ship: deploys build the working tree
    if (!filter(rel) || !existsSync(join(cwd, rel))) continue;
    const outputRel = pathspec === '.' ? rel : rel.slice(pathspec.length + 1);
    copyPath(join(cwd, rel), join(destinationRoot, outputRel));
    count += 1;
  }
  return count;
}

// Drafts are copied by directory scan, not `git ls-files`, so the tree works
// whether or not draft/ is tracked.
function copyDraftTree(sourceRel, destinationRoot) {
  const source = join(ROOT, sourceRel);
  if (!existsSync(source)) return 0;
  let count = 0;
  for (const name of readdirSync(source)) {
    if (!name.endsWith('.md')) continue;
    copyPath(join(source, name), join(destinationRoot, name));
    count += 1;
  }
  return count;
}

function isDeployableProjectFile(rel) {
  const parts = rel.split('/');
  if (parts.some(part => part.startsWith('.'))) return false;
  if (parts.includes('node_modules')) return false;
  if (['docs', 'tests', 'tools', 'extract'].some(dir => parts.includes(dir))) return false;
  if (rel === 'AGENTS.md' || rel === 'CLAUDE.md') return false;
  if (rel === 'AUDIT.md' || rel === 'HANDOFF.md') return false;
  if (/(?:^|\/)test_[^/]*\.mjs$|\.test\.mjs$/.test(rel)) return false;
  if (rel === 'raw' || rel.startsWith('raw/')) return false;
  return true;
}

if (dirname(DIST) !== ROOT || DIST === ROOT || !DIST.endsWith('/dist')) {
  throw new Error(`refusing to replace unsafe output path: ${DIST}`);
}
rmSync(DIST, { recursive: true, force: true });
mkdirSync(DIST, { recursive: true });

let copied = 0;
for (const rel of ROOT_FILES) {
  const source = join(ROOT, rel);
  if (!existsSync(source)) throw new Error(`missing required deploy asset: ${rel}`);
  copyPath(source, join(DIST, rel));
  copied += 1;
}

for (const rel of SITE_FILES) {
  copyPath(join(ROOT, 'site', rel), join(DIST, rel));
  copied += 1;
}

copied += copyTrackedTree(ROOT, 'site/src', join(DIST, 'src'), rel => rel !== 'site/src/projects.js');
copied += copyTrackedTree(ROOT, 'static', DIST);
copied += copyTrackedTree(ROOT, 'shared', join(DIST, 'shared'));
// The two post sections (blog, slop); tools/build.mjs SECTIONS names the same dirs.
const POST_DIRS = ['posts', 'slop'];
for (const dir of POST_DIRS) {
  copied += copyTrackedTree(ROOT, `content/${dir}`, join(DIST, `content/${dir}`));
}

if (DRAFTS) {
  let drafts = 0;
  for (const dir of POST_DIRS) drafts += copyDraftTree(`draft/${dir}`, join(DIST, `content/${dir}`));
  copied += drafts;
  console.log(`drafts: staged ${drafts} draft post file(s) — this tree must not be deployed`);
}

for (const project of PROJECTS) {
  const source = join(ROOT, 'projects', project);
  copied += copyTrackedTree(source, '.', join(DIST, project), isDeployableProjectFile);
}

console.log(`dist: staged ${copied} tracked deploy assets`);
