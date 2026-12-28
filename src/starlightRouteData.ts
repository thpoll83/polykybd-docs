import { defineRouteMiddleware, type StarlightRouteData } from '@astrojs/starlight/route-data';
import manifest from './narration/manifest.json';

type Entry = StarlightRouteData['sidebar'][number];

// Marks the sidebar links of narrated pages. custom.css shows headphones on them while the
// listening mode is on (src/scripts/listen.ts).
function markNarrated(entry: Entry): Entry {
  if (entry.type === 'group') return { ...entry, entries: entry.entries.map(markNarrated) };
  if (!(entry.href.replace(/^\/|\/$/g, '') in manifest)) return entry;
  return { ...entry, attrs: { ...entry.attrs, 'data-pk-narrated': true } };
}

// Drop the "On this page" table of contents on every route.
//
// These docs deliberately give the full page width to the content — especially
// the wide flowchart / sequence diagrams — rather than reserving a right-hand
// column for a ToC. Clearing `toc` at the route-data level (rather than only
// swapping the ToC component for an empty one) also removes Starlight's
// `data-has-toc` marker, so the layout no longer reserves — and then leaves
// blank — the old ToC column on the right. The freed width is handed to the
// content in src/styles/custom.css.
export const onRequest = defineRouteMiddleware((context) => {
  const route = context.locals.starlightRoute;
  route.toc = undefined;
  route.sidebar = route.sidebar.map(markNarrated);
});
