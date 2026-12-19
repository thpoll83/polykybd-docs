#!/usr/bin/env python3
"""Render the shortcut-hint icons for the Shortcut Hints page.

Writes one PNG per shipped hint icon to public/img/hints/<name>.png, white on black,
at twice the keycap's 34x34 pixels. The icons are drawn by the firmware's own
dev/tools/hint_icons_stage.py: its ICONS, and its HOST_ICONS that PolyKybdHost draws for
the tiling window managers. Re-run this after a release changes them:

    python3 scripts/gen_hint_icons.py --qmk ../qmk_firmware

Retired icons (RETIRED in dev/tools/hint_icons.py) are skipped. Needs Pillow.
"""
import argparse
import importlib.util
import os
import sys


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--qmk", default="../qmk_firmware")
    ap.add_argument("--docs", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--scale", type=int, default=2)
    args = ap.parse_args()

    from PIL import Image

    tools = os.path.join(os.path.abspath(args.qmk), "keyboards", "polykybd", "dev", "tools")
    sys.path.insert(0, tools)
    stage = load(os.path.join(tools, "hint_icons_stage.py"), "hint_icons_stage")
    retired = set(getattr(load(os.path.join(tools, "hint_icons.py"), "hint_icons"), "RETIRED", ()))

    out_dir = os.path.join(args.docs, "public", "img", "hints")
    os.makedirs(out_dir, exist_ok=True)
    n = 0
    for name in list(stage.ICONS) + list(getattr(stage, "HOST_ICONS", {})):
        if name in retired:
            continue
        icon = stage.render(name).convert("1")
        img = Image.new("L", icon.size, 0)
        img.paste(255, mask=icon)
        img = img.resize((icon.width * args.scale, icon.height * args.scale), Image.NEAREST)
        img.save(os.path.join(out_dir, f"{name}.png"), optimize=True)
        n += 1
    print(f"wrote {n} icons to {out_dir}")


if __name__ == "__main__":
    main()
