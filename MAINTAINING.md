# Maintaining the docs site: notes for Claude sessions

_Moved verbatim from `CLAUDE.md` on 2026-10-10. CLAUDE.md keeps the rules and points here._

## Analytics & cookie consent

GA4 (`G-8JB88YY4E5`), added 2026-08-17 (#48). The shape is deliberate:

- **Google Consent Mode v2, denied by default.** `gtag('consent','default',…)` is
  queued into `dataLayer` **before** the `gtag.js` loader — Consent Mode requires
  that ordering. Until the visitor accepts, GA sets no cookies and sends only
  cookieless pings.
- `ad_storage` / `ad_user_data` / `ad_personalization` are **denied permanently**
  and never granted; accepting flips `analytics_storage` and nothing else.
- The 🍪 chip sits **bottom-right** (the left would cover the nav sidebar; the
  right is free because the route middleware drops the TOC). Its label links to
  `/reference/website-analytics/`.
- The choice lives in `localStorage` under **`pk-analytics-consent`**, replayed by
  the inline snippet on later visits, so the chip appears once.
- **Consent is withdrawable** — `/reference/website-analytics/` carries a live
  control (`[data-pk-consent-control]`, hydrated by `consent.js`) that toggles both
  ways and **deletes the `_ga*` cookies** on revoke. Consent that cannot be
  withdrawn as easily as it was given is the defect this closed; don't remove it.
- The tag is **build-only** (see the gate above), so previews never report.


## Verifying rendered output (and behaviour) headlessly

Chromium is available in the dev/remote container — **look at the page rather than
reasoning about the markup**, the same rule the other repos apply to glyphs and
icons.

```bash
(cd dist && python3 -m http.server 4500 &)          # serve the real build
# screenshot (add --blink-settings=preferredColorScheme=0 for dark)
/opt/pw-browsers/chromium --headless --no-sandbox --disable-gpu --hide-scrollbars \
  --window-size=1100,800 --screenshot=/tmp/p.png http://localhost:4500/
# DOM *after* scripts have run — this is how you check JS actually did something
/opt/pw-browsers/chromium --headless --no-sandbox --disable-gpu \
  --virtual-time-budget=4000 --dump-dom http://localhost:4500/ > /tmp/dom.html
```

To exercise an interaction, drop a throwaway harness page into `dist/` (it is
gitignored) that stubs any global the script calls (`window.gtag`), clicks the
element, and writes the outcome into a node — then `--dump-dom` and grep the
result. That is how the consent accept/revoke round-trip and the `_ga` cookie
deletion were confirmed.

⚠️ **Grep the attribute, not the tag + class order.** Chromium serialises
`<div data-pk-consent-control="true" class="pk-consent-control">`, so a grep for
`<div class="pk-consent-control"` finds nothing and reads as "the script didn't
run" — it cost a false diagnosis before the DOM was actually inspected. Match on
the distinctive attribute or class alone.

Zoom trick: a small `--window-size` plus `--force-device-scale-factor=3` gives a
crisp close-up of a fixed-position corner element without any cropping tool.

⚠️ **Stop the server with `pkill -f "[h]ttp.server 4500"`, never the plain pattern.**
`pkill -f "http.server 4500"` matches its OWN shell's command line, so it kills the
shell that ran it (exit 144) and everything chained after it in that command, a
`git commit` included (2026-10-01). The bracket keeps the pattern from matching itself.
⚠️ **The bracket protects only the pkill argument.** Any other text in the SAME shell
command that contains the literal still matches: `pkill -f "[r]im_e"` beside
`ls $S/rim_e*.png` killed its own shell (exit 144, 2026-10-09), so the steps chained
after it never ran and a render it was meant to stop kept going. Run the pkill as its
own command, or `pgrep -af` first and `kill` the PID.

**A screenshot of ONE section:** the CLI `--screenshot` of a `#anchor` URL does not
give you that section. A 1100×3000 capture of `/development/system-model/#…` came back
entirely white (2026-10-01), even with `--virtual-time-budget`. Use Playwright and clip
between two headings. Playwright is installed globally, so an ES module must import it by absolute
path; a bare `import 'playwright'` does not resolve:

```js
import { chromium } from '/opt/node22/lib/node_modules/playwright/index.mjs';
const b = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium' });
const p = await b.newPage({ viewport: { width: 1100, height: 900 }, colorScheme: 'light' });
await p.goto('http://localhost:4500/development/system-model/', { waitUntil: 'networkidle' });
await p.waitForTimeout(2500);                       // let Mermaid render
const y = id => p.locator(id).evaluate(e => e.getBoundingClientRect().top + window.scrollY);
const top = await y('#multicore-what-runs-on-core1'), end = await y('#where-to-go-next');
await p.screenshot({ path: '/tmp/s.png', fullPage: true, clip: { x: 0, y: top - 20, width: 1100, height: end - top } });
await b.close();
```

Three more traps from measuring image rendering, where Playwright
(`executablePath: '/opt/pw-browsers/chromium'`) is the easier tool:

- ⚠️ **Serve the built site WITHOUT `-s`.** `npx serve -s dist` enables SPA mode and
  silently returns `index.html` for *every* route — screenshots of three different
  pages came back as three copies of the landing page. Use `npx serve dist -l <port>`
  (or the `http.server` line above).
- **Measure rendered images in the browser rather than reading the CSS.** Walk
  `.sl-markdown-content img` and compare each `getBoundingClientRect().width` against
  the container's: expect 55% everywhere except the landing page's `.pk-strip` tiles.
- ⚠️ `naturalWidth === 0` in such a measurement means the image is **lazy-loaded below
  the fold**, not broken — confirm by checking `dist/_astro/` for the emitted asset
  before reporting a problem.
- **Check both themes.** A dark photo against the light theme reads very differently;
  Playwright's `colorScheme` option covers it.


## Vetting a photo before it ships

The subject of most of these photos is a keyboard whose keys are displays, so **check what
the displays are showing, not just the composition.** One shot that looked perfect turned
out to be a debug render — every keycap showed its keycode number beside the legend
(`7 302`, `y 290`). It reached a merge-ready PR before anyone noticed.

When one photo from a shooting session turns out to be unusable, **check its siblings** —
they are usually the same state. Conversely, when a photo *is* good, prefer one where the
displays carry meaningful content (a real layout, AltGr symbols, a named layout on the
status OLED); that is what makes a PolyKybd photo worth more than a product shot.


## Getting photos out of Google Drive

Photos usually arrive as a Drive folder link. The path that works:

1. **Google Photos album URLs are a dead end** — `photos.google.com/album/...` redirects to
   `accounts.google.com/ServiceLogin`. Ask for the files in Drive instead.
2. **The Drive connector can list but not deliver.** `search_files` is fine for
   enumerating, but `download_file_content` returns base64 *into the conversation* (a 5 MB
   photo is millions of characters — unusable for more than a file or two), and
   `read_file_content` returns an empty string for `image/jpeg`.
3. **Ask the owner to set the folder to "Anyone with the link → Viewer"**, then fetch from
   the shell:

   ```bash
   curl -sSL -o "$name" "https://drive.google.com/uc?export=download&id=$id"
   file "$name"          # ALWAYS verify
   ```

   ⚠️ Without sharing, curl returns Google's **sign-in page as HTML** under your `.jpg`
   filename — `file` is what catches it. (Files over ~25 MB add a virus-scan interstitial
   that needs a confirm token; ordinary photos do not.)

⚠️ **`search_files` pagination repeats the first page.** Feeding the returned
`nextPageToken` back returned the *identical* 50 files with a fresh token. Page with a
timestamp cursor instead:

```
parentId = '<folder id>' and createdTime < '<oldest createdTime seen so far>'
```

This is not cosmetic: a folder that reported 47 files actually held 87, and the missing
half contained the photos the user actually wanted. **Confirm you have the whole folder
before proposing anything based on its contents.**

### Cataloguing a large drop

Reading dozens of full-size photos individually is slow and burns context. Build labelled
contact sheets instead (Pillow; `pip install pillow`) — a 4×3 grid of ~460px thumbnails per
sheet, each cell captioned with an index and the filename's timestamp — then read the
sheets. That is enough to identify subjects and pick candidates; only open the shortlist at
full size. Remember `ImageOps.exif_transpose()`, or phone photos come out rotated.

## The removed Claude reviewer workflow

- ⚠️ **An on-demand Claude reviewer was tried here and REMOVED (2026-08-20) —
  don't rebuild it.** `.github/workflows/claude-review.yml` + `claude-mention.yml`
  were ported from the host repo to close exactly the gap above. Across three
  summonses it never published a single review: every run went green, and the
  result JSON showed `permission_denials_count` 2, then 1 after widening the
  `Bash(git:*)` grant, with nothing posted either time. ~$1.30 of subscription
  spend for zero findings, and the remaining denial was not identifiable — the
  action logs `full output hidden for security` and uploads no artifact. The
  workflows, the `CLAUDE_CODE_OAUTH_TOKEN` secret and the tracking notes are all
  gone. **The review posture here is: ask CodeRabbit by hand** (`@coderabbitai
  review`). `.github/workflows/pr-build.yml` builds every pull request and
  runs `node scripts/check-links.mjs` on `dist/`.

## Narrated pages ("Listen to this page")

A page with a recording shows headphones in the header. A click plays the MP3 and opens a
small player. The page itself needs no change: the header looks the page up in
`src/narration/manifest.json`. The visitor's browser loads only the MP3 from this site.

That click also turns the listening mode on: the sidebar shows headphones on every page with a
recording, and the next narrated page opens its player without playing. Closing the player turns
the mode off. The sidebar marks come from the same manifest, so a new recording needs no edit.

**Play all** in the player goes on with the next recording in the order of the sidebar. The page
stays where it is, the sidebar highlights the entry that is being read, and the player links to it.
The list is `playlist()` in `src/narration/narration.ts`.

1. Write `src/narration/<page>.txt` (`index.txt`, `introduction/architecture.txt`, …). Rewrite
   the page for listening: leave out tables, paths, code and link texts. `<short pause>` adds
   a pause.
2. Run `scripts/gen_narration.py <page>`. It writes `public/audio/<page>.mp3` and
   `src/narration/manifest.json`. It needs `ffmpeg` and a Gemini API key.
   The free tier makes 10 recordings a day, 3 a minute. The daily count is not exact: on
   29 December 2026 it refused after 7, 1 h 36 min later it made 7 more, then it refused for
   more than two hours, and 6 h after those 7 it made 3 more. So after a daily-limit refusal,
   stop, and try once more a few hours later or the next day.
3. Listen to the file. Names the voice reads wrongly go in `SAY` in the script.

### When a narrated page changes

The recording keeps the old words until somebody updates it. Three places show that:

- **The pull request**: `pr-build.yml` warns when a page no longer matches its recording. It does
  not fail the build.
- **The issue "Recordings to update"** (label `recordings`): after a merge,
  `.github/workflows/narration-list.yml` writes there which recordings need work, with a link to
  the changes of the page, and a table of all recordings with their date. It closes the issue when
  nothing is left and opens it again with the next change. Do not edit the issue by hand.
- **On your computer**: `scripts/gen_narration.py --check` (short) or `--list` (the text of the
  issue).

What to do with a page on the list:

| The change | Do this |
|---|---|
| does not affect the spoken text (a link, a table, a picture) | `scripts/gen_narration.py --accept <page>` |
| makes the spoken text wrong or incomplete | change `src/narration/<page>.txt`, then `scripts/gen_narration.py <page>` |
| moves the page | move the `.txt` and the MP3 to the new path, and rename the entry in `manifest.json` |
| deletes the page | delete the `.txt`, the MP3 and the entry in `manifest.json` |

`manifest.json` has the state of each recording: `text` is the checksum of the spoken
text at the time of the recording, and `recorded` is the date. `page` is the checksum of the page
at the recording or at the last `--accept`, and `compared` is the date of that `--accept`.
