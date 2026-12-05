#!/usr/bin/env node
// Check the internal links of the built site.
//
//   npm run build && node scripts/check-links.mjs [dist-dir]
//
// For every HTML file under dist/ this reads each href and src attribute and
// each srcset entry, and fails (exit code 1) when:
//   - an internal path has no file in dist/, or
//   - a #anchor has no element with that id (or <a name>) in the target page.
// External URLs (another host, mailto:, tel:, data:, javascript:) are skipped.
// A URL on SITE_ORIGIN is checked like an internal path.
// Uses Node built-ins only.

import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { dirname, join, relative, resolve, sep } from 'node:path';

const SITE_ORIGIN = 'https://www.polykybd.org';
const distDir = resolve(process.argv[2] ?? 'dist');
// Paths the build links to that have no file of their own. Starlight writes
// /404/ as the canonical URL of 404.html, which the server returns for any
// unknown path.
const NO_FILE_EXPECTED = new Set(['/404/']);

if (!existsSync(distDir) || !statSync(distDir).isDirectory()) {
  console.error(`check-links: ${distDir} is not a directory. Run "npm run build" first.`);
  process.exit(2);
}

function listHtmlFiles(dir) {
  const files = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) files.push(...listHtmlFiles(path));
    else if (entry.name.endsWith('.html')) files.push(path);
  }
  return files;
}

function decodeEntities(text) {
  return text
    .replace(/&#x([0-9a-f]+);/gi, (_, hex) => String.fromCodePoint(parseInt(hex, 16)))
    .replace(/&#(\d+);/g, (_, dec) => String.fromCodePoint(parseInt(dec, 10)))
    .replace(/&quot;/g, '"')
    .replace(/&apos;/g, "'")
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&amp;/g, '&');
}

function safeDecodeURI(text) {
  try {
    return decodeURIComponent(text);
  } catch {
    return text;
  }
}

// Remove the parts of a page where an attribute-like string is not markup.
function stripNonMarkup(html) {
  return html
    .replace(/<!--[\s\S]*?-->/g, '')
    .replace(/<script\b[\s\S]*?<\/script\s*>/gi, (block) => block.slice(0, block.indexOf('>') + 1))
    .replace(/<style\b[\s\S]*?<\/style\s*>/gi, '');
}

const ATTR = (name) =>
  new RegExp(`<[a-zA-Z][^<>]*?\\s${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s"'<>]+))`, 'g');

function attrValues(html, name) {
  const values = [];
  const pattern = ATTR(name);
  // One tag can hold several of the attributes, so scan tag by tag.
  for (const tag of html.match(/<[a-zA-Z][^<>]*>/g) ?? []) {
    pattern.lastIndex = 0;
    const match = pattern.exec(tag);
    if (match) values.push(decodeEntities(match[1] ?? match[2] ?? match[3]));
  }
  return values;
}

const pageCache = new Map();

function loadPage(file) {
  let page = pageCache.get(file);
  if (!page) {
    const html = stripNonMarkup(readFileSync(file, 'utf8'));
    const ids = new Set(attrValues(html, 'id'));
    for (const tag of html.match(/<a\b[^<>]*>/gi) ?? []) {
      for (const name of attrValues(tag, 'name')) ids.add(name);
    }
    page = { html, ids };
    pageCache.set(file, page);
  }
  return page;
}

// The file in dist/ that serves `path`, or null.
function resolveTarget(path) {
  const target = resolve(distDir, '.' + path);
  if (target !== distDir && !target.startsWith(distDir + sep)) return null;
  if (existsSync(target)) {
    if (!statSync(target).isDirectory()) return target;
    const index = join(target, 'index.html');
    return existsSync(index) ? index : null;
  }
  if (!path.endsWith('/') && existsSync(target + '.html')) return target + '.html';
  return null;
}

function linksOf(html) {
  const links = [...attrValues(html, 'href'), ...attrValues(html, 'src')];
  for (const srcset of attrValues(html, 'srcset')) {
    for (const candidate of srcset.split(',')) {
      const url = candidate.trim().split(/\s+/)[0];
      if (url) links.push(url);
    }
  }
  return links;
}

const errors = [];
let checked = 0;
let skipped = 0;
const htmlFiles = listHtmlFiles(distDir).sort();

for (const file of htmlFiles) {
  const page = loadPage(file);
  const pageUrlPath = '/' + relative(distDir, file).split(sep).join('/');
  const pageLabel = relative(distDir, file);

  for (const raw of new Set(linksOf(page.html))) {
    let link = raw.trim();
    if (link.startsWith(SITE_ORIGIN + '/') || link === SITE_ORIGIN) {
      link = link.slice(SITE_ORIGIN.length) || '/';
    }
    if (link === '' || /^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(link) || link.startsWith('//')) {
      skipped++;
      continue;
    }
    checked++;

    const hashAt = link.indexOf('#');
    const anchor = hashAt === -1 ? '' : link.slice(hashAt + 1);
    const pathPart = (hashAt === -1 ? link : link.slice(0, hashAt)).split('?')[0];
    if (NO_FILE_EXPECTED.has(pathPart)) continue;

    let targetFile = file;
    if (pathPart !== '') {
      const absolute = pathPart.startsWith('/')
        ? pathPart
        : new URL(pathPart, 'http://x' + pageUrlPath).pathname;
      targetFile = resolveTarget(safeDecodeURI(absolute));
      if (!targetFile) {
        errors.push(`${pageLabel}: "${raw}" has no file in dist/`);
        continue;
      }
    }

    if (anchor === '' || !targetFile.endsWith('.html')) continue;
    const { ids } = loadPage(targetFile);
    if (!ids.has(anchor) && !ids.has(safeDecodeURI(anchor))) {
      errors.push(
        `${pageLabel}: "${raw}" has no element with id "${safeDecodeURI(anchor)}" in ` +
          relative(distDir, targetFile),
      );
    }
  }
}

if (errors.length > 0) {
  for (const error of errors) console.error(error);
  console.error(
    `check-links: ${errors.length} broken internal link(s) in ${htmlFiles.length} HTML files.`,
  );
  process.exit(1);
}
console.log(
  `check-links: ${checked} internal links in ${htmlFiles.length} HTML files have a target ` +
    `(${skipped} external links skipped).`,
);
