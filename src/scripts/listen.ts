// The headphones in the header: the first click plays and opens the player, the next one
// pauses and closes it. Another click goes on from the same place.
//
// The first click also turns the listening mode on: the sidebar shows headphones on every
// page with a recording, and the next narrated page opens its player, without playing.
// Closing the player turns the mode off. It lasts as long as the browser tab
// (sessionStorage; astro.config.mjs restores it before the first paint).
//
// "Play all" goes on with the next recording in the order of the sidebar. The page stays
// where it is and the same <audio> plays the next file: a new page may not start sound
// without a click in most browsers, and a phone with a locked screen would stop there.
type Recording = { href: string; title: string; src: string };

const MODE = 'pk-listening'; // '1', or 'all' with "Play all"
const PLACE = 'pk-listen-place'; // what played when the reader left the page

const panel = document.querySelector<HTMLElement>('[data-pk-listen-panel]');
const audio = panel?.querySelector('audio');
const title = panel?.querySelector<HTMLAnchorElement>('.pk-listen-title');
const nextButton = panel?.querySelector<HTMLButtonElement>('.pk-listen-next');
const allButton = panel?.querySelector<HTMLButtonElement>('.pk-listen-all');
const buttons = document.querySelectorAll<HTMLButtonElement>('[data-pk-listen]');
const root = document.documentElement;

// Without storage the mode ends with this page.
const read = (key: string) => {
  try {
    return sessionStorage.getItem(key);
  } catch {
    return null;
  }
};
const write = (key: string, value: string | null) => {
  try {
    if (value === null) sessionStorage.removeItem(key);
    else sessionStorage.setItem(key, value);
  } catch {
    // see read()
  }
};

if (panel && audio && title && nextButton && allButton) {
  const list: Recording[] = JSON.parse(panel.dataset.list ?? '[]');
  const here = list.findIndex((r) => r.src === panel.dataset.src);
  let current = here;
  let all = read(MODE) === 'all';

  const saveMode = (on: boolean) => {
    root.toggleAttribute('data-pk-listening', on);
    write(MODE, on ? (all ? 'all' : '1') : null);
  };

  const show = () => {
    const recording = list[current];
    const next = list[current + 1];
    buttons.forEach((b) => b.setAttribute('aria-pressed', String(!audio.paused)));
    allButton.setAttribute('aria-pressed', String(all));
    nextButton.hidden = !next;
    if (next) nextButton.title = `Next: ${next.title}`;
    if (!recording) return;
    title.textContent = recording.title;
    title.href = current === here ? '#_top' : recording.href;
    title.title = current === here ? 'This page' : 'Open this page';
    document.querySelectorAll('a[data-pk-narrated]').forEach((a) => {
      a.toggleAttribute('data-pk-playing', !audio.paused && a.getAttribute('href') === recording.href);
    });
    if ('mediaSession' in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({ title: recording.title, artist: 'PolyKybd documentation' });
      navigator.mediaSession.setActionHandler('nexttrack', next ? () => play(current + 1) : null);
      navigator.mediaSession.setActionHandler('previoustrack', current > 0 ? () => play(current - 1) : null);
    }
  };

  const load = (index: number) => {
    current = index;
    audio.src = list[index].src;
    show();
  };
  const start = () => {
    if (audio.error) audio.load(); // tries again after a failed download
    // After a failed download the player stays open. The browser still counts it as
    // playing until pause().
    audio.play().catch((e: DOMException) => {
      if (e.name === 'AbortError') return; // another recording was chosen meanwhile
      audio.pause();
      show();
    });
  };
  const play = (index: number) => {
    load(index);
    start();
    // Bring the entry into view in the sidebar. The page itself does not move.
    const entry = document.querySelector(`a[data-pk-narrated][href="${list[index].href}"]`);
    for (let g = entry?.closest('details'); g; g = g.parentElement?.closest('details')) g.open = true;
    entry?.scrollIntoView({ block: 'nearest' });
  };

  const hide = () => {
    audio.pause();
    // Hiding the panel would drop the focus of a keyboard user who is in it.
    if (panel.contains(document.activeElement)) buttons.forEach((b) => b.offsetParent && b.focus());
    panel.hidden = true;
    if (current !== here) load(here); // the headphones in the header stand for this page
  };
  const close = () => {
    hide();
    saveMode(false);
  };

  buttons.forEach((button) =>
    button.addEventListener('click', () => {
      if (!audio.paused) return close();
      panel.hidden = false;
      saveMode(true);
      start();
    }),
  );
  panel.querySelector('.pk-listen-close')?.addEventListener('click', close);
  nextButton.addEventListener('click', () => play(current + 1));
  allButton.addEventListener('click', () => {
    all = !all;
    saveMode(true);
    show();
  });
  audio.addEventListener('play', show);
  audio.addEventListener('pause', show);
  audio.addEventListener('ended', () => {
    if (all && current + 1 < list.length) return play(current + 1);
    audio.currentTime = 0;
    hide(); // the mode stays on, so the reader sees what to hear next
  });

  // Opening the page that is being read goes on at the same place, where the browser lets
  // it. Otherwise the player waits there for a click.
  window.addEventListener('pagehide', () => {
    if (!audio.paused) write(PLACE, JSON.stringify({ src: list[current]?.src, time: audio.currentTime }));
  });
  if (root.hasAttribute('data-pk-listening')) panel.hidden = false;
  show();
  const place = JSON.parse(read(PLACE) ?? 'null');
  write(PLACE, null);
  if (place && !panel.hidden && place.src === panel.dataset.src) {
    audio.currentTime = place.time; // before the download this sets the start position
    start();
  }
}
