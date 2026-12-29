// What the header needs to know about the recording of a page, or undefined when the page
// has none. scripts/gen_narration.py writes the manifest and the MP3.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import type { StarlightRouteData } from '@astrojs/starlight/route-data';
import manifest from './manifest.json';

type Entry = StarlightRouteData['sidebar'][number];
type Recording = { src: string; length: string };

// Every page has the whole playlist, so each file is read once and not once per page.
const cache = new Map<string, Recording>();

export function narration(id: string) {
  const page = id || 'index';
  const entry = (manifest as Record<string, { seconds: number }>)[page];
  if (!entry) return undefined;
  const known = cache.get(page);
  if (known) return known;
  const path = `/audio/${page}.mp3`;
  // The hash gives a new recording a new URL, so no browser plays an old one from its cache.
  const hash = createHash('sha256')
    .update(readFileSync(join(process.cwd(), 'public', path)))
    .digest('hex')
    .slice(0, 8);
  const seconds = String(entry.seconds % 60).padStart(2, '0');
  const recording = { src: `${path}?v=${hash}`, length: `${Math.floor(entry.seconds / 60)}:${seconds}` };
  cache.set(page, recording);
  return recording;
}

// All recordings in the order of the sidebar, for "Play all". The home page is not in the
// sidebar and comes first.
export function playlist(sidebar: Entry[]) {
  // Two pages are called "Overview" there, so these get the name of their group.
  const links = (entries: Entry[], group = ''): { href: string; title: string }[] =>
    entries.flatMap((e) => {
      if (e.type === 'group') return links(e.entries, e.label);
      return [{ href: e.href, title: e.label === 'Overview' ? `${group}: ${e.label}` : e.label }];
    });
  return [{ href: '/', title: 'Home' }, ...links(sidebar)].flatMap((link) => {
    const recording = narration(link.href.replace(/^\/|\/$/g, ''));
    return recording ? [{ ...link, src: recording.src }] : [];
  });
}
