// The headphones in the header: the first click plays and opens the player, the next one
// pauses and closes it. Another click goes on from the same place.
//
// The first click also turns the listening mode on: the sidebar shows headphones on every
// page with a recording, and the next narrated page opens its player, without playing.
// Closing the player turns the mode off. It lasts as long as the browser tab
// (sessionStorage; astro.config.mjs restores it before the first paint).
const panel = document.querySelector<HTMLElement>('[data-pk-listen-panel]');
const audio = panel?.querySelector('audio');
const buttons = document.querySelectorAll<HTMLButtonElement>('[data-pk-listen]');

const root = document.documentElement;
const setListening = (on: boolean) => {
  root.toggleAttribute('data-pk-listening', on);
  try {
    if (on) sessionStorage.setItem('pk-listening', '1');
    else sessionStorage.removeItem('pk-listening');
  } catch {
    // No storage: the mode ends with this page.
  }
};

if (panel && audio) {
  if (root.hasAttribute('data-pk-listening')) panel.hidden = false;

  const hide = () => {
    audio.pause();
    // Hiding the panel would drop the focus of a keyboard user who is in it.
    if (panel.contains(document.activeElement)) buttons.forEach((b) => b.offsetParent && b.focus());
    panel.hidden = true;
  };
  const close = () => {
    hide();
    setListening(false);
  };
  const show = () => buttons.forEach((b) => b.setAttribute('aria-pressed', String(!audio.paused)));

  buttons.forEach((button) =>
    button.addEventListener('click', () => {
      if (!audio.paused) return close();
      panel.hidden = false;
      setListening(true);
      if (audio.error) audio.load(); // tries again after a failed download
      // After a failed download the player stays open. The browser still counts it as
      // playing until pause().
      audio.play().catch(() => {
        audio.pause();
        show();
      });
    }),
  );
  panel.querySelector('.pk-listen-close')?.addEventListener('click', close);
  audio.addEventListener('play', show);
  audio.addEventListener('pause', show);
  audio.addEventListener('ended', () => {
    audio.currentTime = 0;
    hide(); // the mode stays on, so the reader sees what to hear next
  });
}
