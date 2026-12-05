#!/usr/bin/env node
// Check the internal links of the built site.
//
//   npm run build && node scripts/check-links.mjs [dist-dir]
//   node scripts/check-links.mjs --selftest
//
// For every HTML file under dist/ this reads each href and src attribute and
// each srcset candidate, and fails (exit code 1) when:
//   - an internal path has no file in dist/, or
//   - a #anchor has no element with that id (or <a name>) in the target page.
// A URL is internal when it is relative or when its host is the site's host.
// Every other URL (another host, mailto:, tel:, data:, javascript:) is skipped.
// --selftest runs the checker on a small generated site and compares the
// result with the expected one.
// Uses Node built-ins only.

import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  rmSync,
  statSync,
  writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, relative, resolve, sep } from 'node:path';

const SITE_ORIGIN = 'https://www.polykybd.org';
const SITE_HOST = new URL(SITE_ORIGIN).host;
// Paths the build links to that have no file of that name. Starlight writes
// /404/ as the canonical URL of 404.html, which the server returns for any
// unknown path.
const SERVED_BY = new Map([['/404/', '/404.html']]);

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

const WHITESPACE = /\s/;

// The start tags of a page: [{ name, attrs: Map<lower-case name, value> }].
// The scan reads quoted attribute values as one unit, so a `>` or text like
// `href=` inside a value neither ends the tag nor counts as an attribute.
// Comments and the content of <script> and <style> are not read.
function parseTags(html) {
  const tags = [];
  const length = html.length;
  let i = 0;
  while (i < length) {
    const open = html.indexOf('<', i);
    if (open === -1) break;
    if (html.startsWith('<!--', open)) {
      const end = html.indexOf('-->', open + 4);
      i = end === -1 ? length : end + 3;
      continue;
    }
    if (!/[a-zA-Z]/.test(html[open + 1] ?? '')) {
      i = open + 1;
      continue;
    }
    let p = open + 1;
    while (p < length && !WHITESPACE.test(html[p]) && html[p] !== '>' && html[p] !== '/') p++;
    const name = html.slice(open + 1, p).toLowerCase();
    const attrs = new Map();
    while (p < length && html[p] !== '>') {
      if (WHITESPACE.test(html[p]) || html[p] === '/') {
        p++;
        continue;
      }
      const nameStart = p;
      // A `=` as the first character belongs to the name (HTML parsing rule).
      p++;
      while (p < length && !WHITESPACE.test(html[p]) && !'=>/'.includes(html[p])) p++;
      const attrName = html.slice(nameStart, p).toLowerCase();
      while (p < length && WHITESPACE.test(html[p])) p++;
      let value = '';
      if (html[p] === '=') {
        p++;
        while (p < length && WHITESPACE.test(html[p])) p++;
        if (html[p] === '"' || html[p] === "'") {
          const close = html.indexOf(html[p], p + 1);
          const end = close === -1 ? length : close;
          value = html.slice(p + 1, end);
          p = end + 1;
        } else {
          const valueStart = p;
          while (p < length && !WHITESPACE.test(html[p]) && html[p] !== '>') p++;
          value = html.slice(valueStart, p);
        }
      }
      // The first attribute of a name is the one a browser uses.
      if (!attrs.has(attrName)) attrs.set(attrName, decodeEntities(value));
    }
    i = p + 1;
    tags.push({ name, attrs });
    if (name === 'script' || name === 'style') {
      const close = html.slice(i).search(new RegExp(`</${name}[\\s/>]`, 'i'));
      i = close === -1 ? length : i + close;
    }
  }
  return tags;
}

// The URLs of a srcset value. A candidate is a URL without whitespace, then
// optional descriptors up to the next comma, so a comma inside a URL (a data:
// URL) does not split it.
function srcsetUrls(srcset) {
  const urls = [];
  let p = 0;
  while (p < srcset.length) {
    while (p < srcset.length && (WHITESPACE.test(srcset[p]) || srcset[p] === ',')) p++;
    const start = p;
    while (p < srcset.length && !WHITESPACE.test(srcset[p])) p++;
    let url = srcset.slice(start, p);
    if (url.endsWith(',')) {
      // No descriptors: the comma ends the candidate.
      url = url.replace(/,+$/, '');
    } else {
      let depth = 0;
      while (p < srcset.length && (srcset[p] !== ',' || depth > 0)) {
        if (srcset[p] === '(') depth++;
        else if (srcset[p] === ')' && depth > 0) depth--;
        p++;
      }
    }
    if (url) urls.push(url);
  }
  return urls;
}

// Returns { errors, checked, skipped, files } for the site in distDir.
function checkSite(distDir) {
  const pageCache = new Map();

  function loadPage(file) {
    let page = pageCache.get(file);
    if (!page) {
      const ids = new Set();
      const links = new Set();
      for (const { name, attrs } of parseTags(readFileSync(file, 'utf8'))) {
        if (attrs.has('id')) ids.add(attrs.get('id'));
        if (name === 'a' && attrs.has('name')) ids.add(attrs.get('name'));
        if (attrs.has('href')) links.add(attrs.get('href'));
        if (attrs.has('src')) links.add(attrs.get('src'));
        if (attrs.has('srcset')) for (const url of srcsetUrls(attrs.get('srcset'))) links.add(url);
      }
      page = { ids, links };
      pageCache.set(file, page);
    }
    return page;
  }

  // The file in dist/ that serves the URL path `path`, or null.
  function resolveTarget(path) {
    const target = resolve(distDir, '.' + (SERVED_BY.get(path) ?? path));
    if (target !== distDir && !target.startsWith(distDir + sep)) return null;
    if (existsSync(target)) {
      if (!statSync(target).isDirectory()) return target;
      const index = join(target, 'index.html');
      return existsSync(index) ? index : null;
    }
    if (!path.endsWith('/') && existsSync(target + '.html')) return target + '.html';
    return null;
  }

  const errors = [];
  let checked = 0;
  let skipped = 0;
  const htmlFiles = listHtmlFiles(distDir).sort();

  for (const file of htmlFiles) {
    const pageLabel = relative(distDir, file).split(sep).join('/');
    const pageUrl = SITE_ORIGIN + '/' + pageLabel;

    for (const raw of loadPage(file).links) {
      let url;
      try {
        url = new URL(raw.trim(), pageUrl);
      } catch {
        errors.push(`${pageLabel}: "${raw}" is not a valid URL`);
        continue;
      }
      // new URL() resolves a relative URL, a protocol-relative URL (//host/x)
      // and an absolute URL in the same way, so one host comparison decides.
      if ((url.protocol !== 'https:' && url.protocol !== 'http:') || url.host !== SITE_HOST) {
        skipped++;
        continue;
      }
      checked++;

      const targetFile = resolveTarget(safeDecodeURI(url.pathname));
      if (!targetFile) {
        errors.push(`${pageLabel}: "${raw}" has no file in dist/`);
        continue;
      }

      const anchor = url.hash.slice(1);
      if (anchor === '' || !targetFile.endsWith('.html')) continue;
      const { ids } = loadPage(targetFile);
      if (!ids.has(anchor) && !ids.has(safeDecodeURI(anchor))) {
        errors.push(
          `${pageLabel}: "${raw}" has no element with id "${safeDecodeURI(anchor)}" in ` +
            relative(distDir, targetFile).split(sep).join('/'),
        );
      }
    }
  }
  return { errors, checked, skipped, files: htmlFiles.length };
}

// A generated site with one case per line. `broken` lists the links the
// checker must report; it must report nothing else.
function selfTest() {
  const pages = {
    'ok/index.html': '<html><body><h1 id="here">ok</h1></body></html>',
    '404.html': '<html><body><h1 id="top404">404</h1></body></html>',
    'img.png': 'x',
    'index.html': `<html><body><h1 id="top">t</h1>
<!-- <a href="/missing-in-comment/">not markup</a> -->
<script>const s = '<a href="/missing-in-script/">not markup</a>';</script>
<a href="/ok/#here">plain link</a>
<a href="ok/">relative link</a>
<a href="/ok/#nope-0">missing anchor</a>
<a href="mailto:someone@example.com">other scheme</a>
<A HREF="/missing-1/">attribute and tag names in upper case</A>
<a title="see href=/missing-2/" href="/ok/">attribute text in a quoted value</a>
<a href="${SITE_ORIGIN}?x=1#nope-3">same site, query after the host</a>
<a href="${SITE_ORIGIN}#top">same site, fragment after the host</a>
<a href="//${SITE_HOST}/missing-4/">protocol-relative, same host</a>
<a href="//example.com/x">protocol-relative, other host</a>
<img srcset="data:image/svg+xml,%3Csvg%3E 1x, /img.png 2x">
<img srcset="/img.png 1x, /missing-5.png 2x">
<a href="/404/#nope-6">fragment on /404/</a>
<a href="/404/#top404">fragment on /404/ that exists</a>
<a title="a > b" href="/missing-7/">greater-than sign in a quoted value</a>
</body></html>`,
  };
  const broken = [
    '/ok/#nope-0',
    '/missing-1/',
    `${SITE_ORIGIN}?x=1#nope-3`,
    `//${SITE_HOST}/missing-4/`,
    '/missing-5.png',
    '/404/#nope-6',
    '/missing-7/',
  ];

  const dir = mkdtempSync(join(tmpdir(), 'check-links-selftest-'));
  let result;
  try {
    for (const [path, content] of Object.entries(pages)) {
      mkdirSync(dirname(join(dir, path)), { recursive: true });
      writeFileSync(join(dir, path), content);
    }
    result = checkSite(dir);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }

  const reported = result.errors.map((error) => error.match(/^[^:]+: "([^"]*)"/)?.[1] ?? error);
  const notReported = broken.filter((link) => !reported.includes(link));
  const unexpected = reported.filter((link) => !broken.includes(link));
  for (const link of notReported) console.error(`selftest: broken link not reported: ${link}`);
  for (const link of unexpected) console.error(`selftest: reported without a reason: ${link}`);
  if (result.skipped !== 3) {
    console.error(`selftest: ${result.skipped} links skipped as external, expected 3`);
  }
  if (notReported.length > 0 || unexpected.length > 0 || result.skipped !== 3) {
    console.error('check-links: selftest FAILED');
    process.exit(1);
  }
  console.log(`check-links: selftest passed (${broken.length} broken links reported, no other).`);
}

if (process.argv[2] === '--selftest') {
  selfTest();
} else {
  const distDir = resolve(process.argv[2] ?? 'dist');
  if (!existsSync(distDir) || !statSync(distDir).isDirectory()) {
    console.error(`check-links: ${distDir} is not a directory. Run "npm run build" first.`);
    process.exit(2);
  }
  const { errors, checked, skipped, files } = checkSite(distDir);
  if (errors.length > 0) {
    for (const error of errors) console.error(error);
    console.error(`check-links: ${errors.length} broken internal link(s) in ${files} HTML files.`);
    process.exit(1);
  }
  console.log(
    `check-links: ${checked} internal links in ${files} HTML files have a target ` +
      `(${skipped} external links skipped).`,
  );
}
