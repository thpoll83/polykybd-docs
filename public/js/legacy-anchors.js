/*
 * legacy-anchors.js: forwards an old #fragment to the sub-page it moved to.
 *
 * reference/hid-protocol, using/overlays, using/languages and using/ai-agents
 * were each one page and are now a section with sub-pages. An old bookmark
 * such as /reference/hid-protocol/#message-formats opens the section index,
 * which no longer has that heading. This script finds the new page in a map
 * and goes there. It acts only when the fragment's target is missing, so a
 * fragment that still exists on the page is left alone.
 *
 * Loaded as a global <head> script (astro.config.mjs). Add an entry when you
 * move a heading to another page; the map lists the old URL and the new one.
 */
(function () {
  if (window.__polyLegacyAnchors) return;
  window.__polyLegacyAnchors = true;

  var MAP = {
  "/using/languages/user-languages/#what-a-slot-holds": "/using/languages/custom-language-details/#what-a-slot-holds",
  "/using/languages/user-languages/#a-new-language-or-an-override": "/using/languages/custom-language-details/#a-new-language-or-an-override",
  "/using/languages/user-languages/#the-user-language-keys": "/using/languages/custom-language-details/#the-user-language-keys",
  "/using/languages/user-languages/#the-code-of-a-new-language": "/using/languages/custom-language-details/#the-code-of-a-new-language",
  "/using/languages/user-languages/#from-an-ai-assistant": "/using/languages/custom-language-details/#from-an-ai-assistant",
  "/using/languages/user-languages/#from-the-command-line": "/using/languages/custom-language-details/#from-the-command-line",
  "/using/languages/user-languages/#both-halves": "/using/languages/custom-language-details/#both-halves",
  "/using/languages/user-languages/#updating-from-three-slots": "/using/languages/custom-language-details/#updating-from-three-slots",
  "/hardware/modification/#exporting-gerbers-for-manufacture": "/hardware/modification/#exporting-for-manufacture",
  "/hardware/modification/#exporting-bom-and-pick-and-place": "/hardware/modification/#exporting-for-manufacture",
  "/assembly/case/#felt-case-alternative": "/assembly/case/",
  "/assembly/displays/#the-easy-way-kit-displays": "/assembly/displays/",
  "/development/contributing/#from-pull-request-to-merge": "/development/contributing/#contributing-to-the-firmware",
  "/development/contributing/#support-the-project": "/development/contributing/",
  "/development/firmware/#adding-a-new-keymap": "/development/firmware/#repository-structure",
  "/reference/browser-extension-privacy/#where-the-data-goes": "/reference/browser-extension-privacy/#where-the-data-goes-and-what-is-stored",
  "/reference/browser-extension-privacy/#what-it-stores": "/reference/browser-extension-privacy/#where-the-data-goes-and-what-is-stored",
  "/reference/website-analytics/#where-the-data-goes": "/reference/website-analytics/#what-it-collects",
  "/software/overview/#daemon-and-client-model": "/software/overview/#what-it-does",
  "/setup/installation/#autostart": "/setup/installation/#startup-options",
  "/using/keymap-editor/#opening-the-editor": "/using/keymap-editor/",
  "/using/macros/#interrupting-one": "/using/macros/",
  "/using/overlays/#how-it-works": "/using/overlays/",
  "/using/tutorials/#from-the-command-line": "/using/tutorials/#start-a-tutorial",
  "/introduction/architecture/#overview": "/introduction/architecture/",
  "/introduction/architecture/#how-the-parts-work-together": "/introduction/architecture/",
  "/using/first-run/#skipping-it": "/using/first-run/#skipping-it-and-seeing-it-again",
  "/using/first-run/#seeing-it-again": "/using/first-run/#skipping-it-and-seeing-it-again",
  "/using/first-run/#more-tutorials-in-the-host-app": "/using/first-run/#skipping-it-and-seeing-it-again",
  "/using/tutorials/#write-your-own": "/howto/write-tutorial/",
  "/using/ai-agents/#check-the-hooks": "/using/ai-agents/hooks-and-settings/#check-the-hooks",
  "/using/ai-agents/#when-an-agent-leaves-its-key": "/using/ai-agents/hooks-and-settings/#when-an-agent-leaves-its-key",
  "/using/ai-agents/#settings": "/using/ai-agents/hooks-and-settings/#settings",
  "/using/ai-agents/#from-the-command-line": "/using/ai-agents/hooks-and-settings/#from-the-command-line",
  "/using/ai-agents/#turn-it-on": "/using/ai-agents/#set-it-up",
  "/using/multi-machine/#before-you-start": "/using/multi-machine/manual-setup/#use-another-remote-desktop-client",
  "/using/multi-machine/#setup": "/using/multi-machine/#set-it-up",
  "/using/multi-machine/#1-turn-on-the-window-report-listener-keyboard-machine": "/using/multi-machine/manual-setup/#turn-on-the-window-report-listener-keyboard-machine",
  "/using/multi-machine/#2-copy-the-authentication-key-to-the-remote-machine": "/using/multi-machine/manual-setup/#copy-the-authentication-key-to-the-remote-machine",
  "/using/multi-machine/#3-run-the-forwarder-remote-machine": "/using/multi-machine/manual-setup/#run-the-forwarder-remote-machine",
  "/using/multi-machine/#let-the-forwarder-find-the-keyboard-machines-address-nomachine-and-remote-desktop": "/using/multi-machine/manual-setup/#let-the-forwarder-find-the-keyboard-machines-address-nomachine-and-remote-desktop",
  "/using/multi-machine/#older-way-a-timer-and-a-file-linux": "/using/multi-machine/manual-setup/#older-way-a-timer-and-a-file-linux",
  "/using/multi-machine/#switch-an-installed-polykybdhost-to-a-forwarder": "/using/multi-machine/manual-setup/#switch-an-installed-polykybdhost-to-a-forwarder",
  "/using/multi-machine/#legacy-plaintext-relay-port-50162": "/using/multi-machine/manual-setup/#legacy-plaintext-relay-port-50162",
  "/using/multi-machine/#if-it-does-not-work": "/using/multi-machine/#troubleshooting",
  "/using/multi-machine/#switch-an-installed-polykybdhost-to-a-forwarder-polykybdhost-12844": "/using/multi-machine/manual-setup/#switch-an-installed-polykybdhost-to-a-forwarder",
  "/using/multi-machine/#switch-an-installed-polykybdhost-to-a-forwarder-polykybdhost-12856": "/using/multi-machine/manual-setup/#switch-an-installed-polykybdhost-to-a-forwarder",
  "/using/multi-machine/#let-the-forwarder-find-the-keyboard-machines-address-nomachine-and-remote-desktop-polykybdhost-12831": "/using/multi-machine/manual-setup/#let-the-forwarder-find-the-keyboard-machines-address-nomachine-and-remote-desktop",
  "/using/multi-machine/#older-way-a-timer-and-a-file-polykybdhost-12829-linux": "/using/multi-machine/manual-setup/#older-way-a-timer-and-a-file-linux",
  "/reference/hid-protocol/#dimmed-icons": "/reference/hid-protocol/overlay-mapping/#dimmed-icons",
  "/reference/hid-protocol/#firmware-update-and-font-packs": "/reference/hid-protocol/message-formats/#firmware-update-and-font-packs",
  "/reference/hid-protocol/#icon-library-fills": "/reference/hid-protocol/overlay-mapping/#icon-library-fills",
  "/reference/hid-protocol/#identity-and-language": "/reference/hid-protocol/message-formats/#identity-and-language",
  "/reference/hid-protocol/#keys-without-a-legend": "/reference/hid-protocol/overlay-mapping/#keys-without-a-legend",
  "/reference/hid-protocol/#macros-and-crash-record": "/reference/hid-protocol/message-formats/#macros-and-crash-record",
  "/reference/hid-protocol/#mapping-flags": "/reference/hid-protocol/overlay-mapping/#mapping-flags",
  "/reference/hid-protocol/#message-formats": "/reference/hid-protocol/message-formats/#message-formats",
  "/reference/hid-protocol/#one-row-pixel-by-pixel": "/reference/hid-protocol/image-encodings/#one-row-pixel-by-pixel",
  "/reference/hid-protocol/#overlay-addressing": "/reference/hid-protocol/overlay-mapping/#overlay-addressing",
  "/reference/hid-protocol/#overlay-uploads": "/reference/hid-protocol/message-formats/#overlay-uploads",
  "/reference/hid-protocol/#prc-predictive-range-coding": "/reference/hid-protocol/image-encodings/#prc-predictive-range-coding",
  "/reference/hid-protocol/#protocol-versions": "/reference/hid-protocol/protocol-versions/#protocol-versions",
  "/reference/hid-protocol/#qmk-keymap-commands": "/reference/hid-protocol/message-formats/#qmk-keymap-commands",
  "/reference/hid-protocol/#rle-overlay-encoding": "/reference/hid-protocol/image-encodings/#rle-overlay-encoding",
  "/reference/hid-protocol/#settings": "/reference/hid-protocol/message-formats/#settings",
  "/reference/hid-protocol/#worked-example-a-10--10-square": "/reference/hid-protocol/image-encodings/#worked-example-a-10--10-square",
  "/reference/hid-protocol/#worked-example-a-real-icon": "/reference/hid-protocol/image-encodings/#worked-example-a-real-icon",
  "/using/ai-agents/#agents-on-another-computer": "/using/ai-agents/remote-agents/#agents-on-another-computer",
  "/using/ai-agents/#claude-code-cloud-sessions": "/using/ai-agents/remote-agents/#claude-code-cloud-sessions",
  "/using/ai-agents/#cloud-sessions-on-more-than-one-computer": "/using/ai-agents/remote-agents/#cloud-sessions-on-more-than-one-computer",
  "/using/ai-agents/#disconnect-or-delete": "/using/ai-agents/remote-agents/#disconnect-or-delete",
  "/using/ai-agents/#the-browser-extension": "/using/ai-agents/remote-agents/#the-browser-extension",
  "/using/languages/#ancient-scripts": "/using/languages/writing-systems/#historical-scripts",
  "/using/languages/#characters-without-a-shape": "/using/languages/writing-systems/#characters-without-a-shape",
  "/using/languages/#languages-with-their-own-script": "/using/languages/writing-systems/#scripts-in-use-today",
  "/using/languages/#choosing-which-accent-a-letter-types": "/using/languages/intl-layer/#choosing-which-accent-a-letter-types",
  "/using/languages/#emoji-layer": "/using/languages/emoji-layer/#emoji-layer",
  "/using/languages/#giving-one-letter-several-keys": "/using/languages/intl-layer/#giving-one-letter-several-keys",
  "/using/languages/#japanese-ja-jp-and-ja-us": "/using/languages/cjk-input/#japanese-ja-jp-and-ja-us",
  "/using/languages/#romanian-and-the-comma-below-letters": "/using/languages/intl-layer/#romanian-and-the-comma-below-letters",
  "/using/languages/#symbols": "/using/languages/emoji-layer/#symbols",
  "/using/languages/#the-ime-key-korean-japanese-and-us-english": "/using/languages/cjk-input/#the-ime-key-korean-japanese-and-us-english",
  "/using/languages/#the-intl-layer-accented-letters-on-demand": "/using/languages/intl-layer/#the-intl-layer-accented-letters-on-demand",
  "/using/languages/#what-the-full-set-adds": "/using/languages/intl-layer/#what-the-full-set-adds",
  "/using/languages/#when-a-letter-needs-more-than-one-row": "/using/languages/intl-layer/#when-a-letter-needs-more-than-one-row",
  "/using/overlays/#blender-overlays-that-follow-the-mode": "/using/overlays/mode-aware-apps/#blender-overlays-that-follow-the-mode",
  "/using/overlays/#terminal-programs": "/using/overlays/mode-aware-apps/#terminal-programs",
  "/using/overlays/#vim-emacs-and-nano-overlays-that-follow-the-mode": "/using/overlays/mode-aware-apps/#vim-emacs-and-nano-overlays-that-follow-the-mode",
  "/using/overlays/#which-apps-are-covered": "/using/overlays/supported-apps/#which-apps-are-covered"
};

  function go() {
    var hash = location.hash;
    if (!hash || hash.length < 2) return;
    var id;
    try { id = decodeURIComponent(hash.slice(1)); } catch (e) { return; }
    if (document.getElementById(id)) return;
    var path = location.pathname;
    if (path.charAt(path.length - 1) !== '/') path += '/';
    var target = MAP[path + '#' + id];
    if (target) location.replace(target);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', go);
  } else {
    go();
  }
})();
