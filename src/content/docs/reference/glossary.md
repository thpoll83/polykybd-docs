---
title: Glossary
description: Definitions of PolyKybd project terms used throughout the documentation.
---

Terms used in the PolyKybd documentation, firmware and host software. Words for using the keyboard,
such as legend, layer and dead key, are in [Basic Terms](/using/basic-terms/).

**PolyKybd**
: The split ergonomic mechanical keyboard with an OLED display in every keycap.

**Split72**
: The 72-key PolyKybd variant, with RGB matrix, Cirque trackpad and a 128×64 status OLED.

**Split42**
: The 42-key PolyKybd variant on a CRKBD footprint, without RGB or trackpad, with a 128×32 status OLED. Formerly named "corne42".

**PolyKybdHost**
: The PyQt5 system-tray host application that connects the keyboard to the host OS. It tracks the active window and sends overlay, keymap and language updates over HID.

**polyctl**
: The command-line client for PolyKybdHost (Python standard library only). It uses the host's control socket to query status, set language and brightness, manage overlays, flash firmware and more.

**Daemon mode**
: PolyKybdHost runs its core as a separate headless process, and the tray GUI connects as a client. The default startup mode. The GUI can restart without interrupting the device connection.

**Forwarder mode**
: PolyKybdHost on a remote computer without the keyboard. It reports that computer's active window over the network to the computer with the keyboard, so the keycaps follow the app you use there.

**Overlay**
: The image shown on a key's OLED: 360 bytes per keycap, sent from the host over HID (RLE- or PRC-compressed).

**PRC**
: Predictive Range Coding, the compressed keycap-image encoding added in protocol v19. A typical icon codes to about 28 bytes plus a 6-byte header. See [PRC in the HID protocol reference](/reference/hid-protocol/image-encodings/#prc-predictive-range-coding).

**MRU**
: Most-recently-used overlay cache. Re-applies previously sent overlays when you switch back to a recent application.

**QMK**
: The open-source keyboard firmware framework. PolyKybd firmware is a customised fork of QMK.

**RP2040**
: The Raspberry Pi dual-core ARM Cortex-M0+ microcontroller that runs the firmware. PolyKybd pairs it with 8 MB of external QSPI flash.

**FPC**
: Flexible Printed Circuit. The flat cable and connector that link the per-key OLED display array to the PCB.

**Status OLED**
: The keyboard's main info display (128×64 on Split72, 128×32 on Split42), separate from the per-keycap displays.

**HIL rig (polykybd-ctnd)**
: The Raspberry Pi 4 hardware-in-the-loop test and deploy station. It flashes both halves, runs Raw HID tests and is a GitHub Actions self-hosted CI runner. See [Test Rig & CI](/development/test-rig/).

**Adafruit GFX fork**
: The customised Adafruit GFX library that renders the per-keycap displays, and the `fontconvert` tool that generates font headers.

**fontconvert**
: The standalone tool (in the Adafruit-GFX repo) that converts TTF/OTF fonts into Adafruit GFX `.h` bitmap headers for the firmware.

**Handedness stamp**
: The record that tells each half which side it is. It is in its own flash sector, so clearing the EEPROM keeps it. It sets the side only, not which half is connected to the computer. PolyKybd does not use QMK's `EE_HANDS`, because a cleared EEPROM byte reads as `right` and a half can start as the wrong side without warning.

**Split sync**
: The CRC32-validated UART transactions that synchronise state and overlay data between the two keyboard halves.

**Font pack**
: The large glyph set (symbols, CJK, emoji, flags, fantasy scripts) stored in the keyboard's external flash instead of in the firmware. It is split into separately versioned **bundles** that PolyKybdHost flashes on connect. See [Font Packs & Resources](/firmware/font-packs/).

**Glyph script**
: An override that draws the keycap letter and digit legends in another script (Tengwar, runes, Aurebesh, C64, Braille, …) without changing what the keys type. See [Glyph Scripts](/using/glyph-scripts/).

**Idle style**
: The anti-burn-in animation the keycaps run while idle — **Eden** (a comet-field screensaver, the default and our recommendation), **pulse** (per-key breathing), **jitter** (legends move to new positions) or **IDDQD** (a screensaver that plays a demo). See [Idle & Burn-in Protection](/using/idle/).

**Protocol version**
: The `PROTOCOL_VERSION` the firmware reports in its GET_ID string. The versions need not match. The host connects to any keyboard from v2 on and enables each feature separately, so a mismatch disables only the newer features. Firmware and host are still released together. See the [HID Protocol Reference](/reference/hid-protocol/).

**LTR-559**
: The optional ambient-light and proximity sensor (Pimoroni) on the Split72 expansion port. It controls automatic brightness and wakes the displays when you come near. See [Display Brightness](/using/brightness/).
