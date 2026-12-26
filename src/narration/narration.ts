// What the header needs to know about the recording of a page, or undefined when the page
// has none. scripts/gen_narration.py writes the manifest and the MP3.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { join } from 'node:path';
import manifest from './manifest.json';

export function narration(id: string) {
  const page = id || 'index';
  const entry = (manifest as Record<string, { seconds: number }>)[page];
  if (!entry) return undefined;
  const path = `/audio/${page}.mp3`;
  // The hash gives a new recording a new URL, so no browser plays an old one from its cache.
  const hash = createHash('sha256')
    .update(readFileSync(join(process.cwd(), 'public', path)))
    .digest('hex')
    .slice(0, 8);
  const seconds = String(entry.seconds % 60).padStart(2, '0');
  return { src: `${path}?v=${hash}`, length: `${Math.floor(entry.seconds / 60)}:${seconds}` };
}
