---
title: What is PolyKybdHost?
description: Overview of the PolyKybdHost application that drives the per-key displays.
---

**PolyKybdHost** is the Python application that runs on your computer and controls the PolyKybd's per-key displays.

Without PolyKybdHost, the keyboard works as a standard QMK keyboard, and the displays show only the static labels from the firmware. With PolyKybdHost running, the displays change with the active app.

## What it does

- Tracks the active window and switches key overlays when you change apps
- Pushes keymap and display updates to the keyboard over USB HID
- Manages language/unicode mode and display brightness
- Provides a keymap editor for remapping keys without recompiling firmware
- Flashes new firmware to the keyboard over HID
- Follows the active window on a remote computer that you open with a remote-desktop client

A background daemon owns the keyboard connection. The tray app and the [`polyctl`](/software/cli/) command are clients of it, so you can quit the tray app without losing the connection. See [Daemon & Client Model](/software/architecture/).

## Operating modes

**Normal mode (default):** PolyKybdHost runs on the computer the keyboard is plugged into. It owns the HID device, tracks the active window, and sends overlay, icon and keymap updates to the keyboard.

**Forwarder mode:** PolyKybdHost runs on a remote computer with no keyboard attached and sends that computer's active window over TCP to the instance on the keyboard's computer. See [Remote Machines](/using/multi-machine/).

## System requirements

| OS | Status |
|---|---|
| Windows 10/11 | Supported |
| macOS | Supported |
| Linux (GNOME, X11) | Supported |
| Linux (GNOME, Wayland) | Supported with the Window Reporter extension, installed from [Integrations → GNOME](/software/usage/#gnome-on-wayland) |
| Linux (KDE Plasma) | Supported (D-Bus integration) |
| Linux (Xfce, Cinnamon, COSMIC, MATE) | Supported. With host 1.36.2 and firmware 1.21.2, the keycaps show the desktop's own shortcut hints and <kbd>GUI</kbd> logo |

## Repositories

- Host software: [github.com/thpoll83/PolyKybdHost](https://github.com/thpoll83/PolyKybdHost)
- Firmware: [github.com/thpoll83/qmk_firmware](https://github.com/thpoll83/qmk_firmware), `PolyKybd` branch
