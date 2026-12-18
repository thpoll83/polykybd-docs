#!/usr/bin/env python3
"""Render the modifier keycap glyphs for the Overlays page.

Writes one PNG per modifier glyph to public/img/modifiers/<name>.png, white on black,
centred in a 48x48 cell at twice the keycap's pixels. The glyphs are drawn with the
firmware's own font model (.claude/skills/keycap-layout-preview/keycap_preview.py in
qmk_firmware), so re-run this after a firmware release changes a modifier legend:

    python3 scripts/gen_modifier_icons.py --qmk ../qmk_firmware

keycap_preview.py reads the font headers with PolyKybdHost's tools/gfx_font.py, from a
PolyKybdHost checkout next to qmk_firmware (../PolyKybdHost). The code points are the ones
keycode_helper.c returns for the modifier keys. Needs Pillow.
"""
import argparse
import importlib.util
import os
import sys

GLYPHS = {
    "ctrl": 0x2388,      # TECHNICAL_CONTROL, Ctrl on Windows and Linux
    "mac-control": 0x10001C,  # ICON_MAC_CONTROL, Control on macOS
    "shift": 0x100015,   # ICON_SHIFT
    "alt": 0x2387,       # TECHNICAL_ALTERNATIVE, Alt on Windows and Linux
    "option": 0x2325,    # TECHNICAL_OPTION, Option on macOS
    "command": 0x2318,   # TECHNICAL_COMMAND, Command on macOS
    "gui-windows": 0x100019,  # ICON_OS_WINDOWS
    "gui-linux": 0x10001A,    # ICON_OS_LINUX
    "gui-gnome": 0x10001D,    # ICON_OS_GNOME
    "gui-kde": 0x10001E,      # ICON_OS_KDE
}
CELL = 48


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--qmk", default="../qmk_firmware")
    ap.add_argument("--docs", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--scale", type=int, default=2)
    args = ap.parse_args()

    from PIL import Image

    qmk = os.path.abspath(args.qmk)
    docs = os.path.abspath(args.docs)
    skill = os.path.join(qmk, ".claude", "skills", "keycap-layout-preview")
    host_tools = os.path.join(os.path.dirname(qmk), "PolyKybdHost", "tools", "gfx_font.py")
    if not os.path.isfile(host_tools):
        sys.exit(f"keycap_preview.py needs {host_tools}: check out PolyKybdHost next to qmk_firmware")
    sys.path.insert(0, skill)
    spec = importlib.util.spec_from_file_location("keycap_preview", os.path.join(skill, "keycap_preview.py"))
    K = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(K)

    out_dir = os.path.join(docs, "public", "img", "modifiers")
    os.makedirs(out_dir, exist_ok=True)
    for name, cp in GLYPHS.items():
        ink = K.full_ink(cp, 40, 30)
        x0, x1, y0, y1 = K.extent(ink)
        w, h = x1 - x0 + 1, y1 - y0 + 1
        if w > CELL or h > CELL:
            sys.exit(f"{name}: glyph is {w}x{h}, larger than the {CELL}x{CELL} cell")
        im = Image.new("L", (CELL, CELL), 0)
        ox, oy = (CELL - w) // 2, (CELL - h) // 2
        for x, y in ink:
            im.putpixel((x - x0 + ox, y - y0 + oy), 255)
        im = im.resize((CELL * args.scale, CELL * args.scale), Image.NEAREST)
        im.save(os.path.join(out_dir, f"{name}.png"), optimize=True)
    print(f"wrote {len(GLYPHS)} icons to {out_dir}")


if __name__ == "__main__":
    main()
