// The headphones in the header: the first click plays and opens the player, the next one
// pauses and closes it. Another click goes on from the same place.
const panel = document.querySelector<HTMLElement>('[data-pk-listen-panel]');
const audio = panel?.querySelector('audio');
const buttons = document.querySelectorAll<HTMLButtonElement>('[data-pk-listen]');

if (panel && audio) {
  const close = () => {
    audio.pause();
    panel.hidden = true;
  };
  const show = () => buttons.forEach((b) => b.setAttribute('aria-pressed', String(!audio.paused)));

  buttons.forEach((button) =>
    button.addEventListener('click', () => {
      if (!audio.paused) return close();
      panel.hidden = false;
      audio.play().catch(show); // the player stays open and shows the error
    }),
  );
  panel.querySelector('.pk-listen-close')?.addEventListener('click', close);
  audio.addEventListener('play', show);
  audio.addEventListener('pause', show);
  audio.addEventListener('ended', () => {
    audio.currentTime = 0;
    close();
  });
}
