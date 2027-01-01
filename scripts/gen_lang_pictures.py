#!/usr/bin/env python3
"""Draw the keycap pictures of the languages page that show a script, a sign or an unused key.

    <host>/.venv/bin/python scripts/gen_lang_pictures.py --qmk ../qmk_firmware \
        --host ../PolyKybdHost [name ...]

Writes src/assets/using/<name>.png, all of PICTURES or only the names given. The keycaps come from
the host's tools/oled_preview.py, which draws them as the firmware does, from the fonts and legends
of the --qmk checkout: use the released firmware tag. After a change, look at the pictures and
correct the alt texts in using/languages/index.mdx and using/languages/writing-systems.mdx.

Needs the host's venv (Pillow, numpy).
"""
import argparse
import os
import sys

SCALE, GAP, BACKGROUND = 4, 24, (25, 25, 25)
KEY_W, KEY_H = 72, 40

# name: rows of (language, system, keys). A key is a name without KC_; the system is the one
# whose legends are drawn. Choose keys that have no clipped sign.
PICTURES = {
    "lang-new-scripts": [
        [("mn-CN", "windows", "A K"), ("jw-ID", "windows", "K 1"), ("ff-GN", "windows", "K 1"),
         ("sy-SY", "windows", "F L")],
        [("oz-US", "windows", "A K"), ("ol-IN", "windows", "K 1"), ("mm-IN", "linux", "K 1"),
         ("rh-MM", "macos", "A 1")]],
    "lang-more-scripts": [
        [("lz-CN", "windows", "A K"), ("td-CN", "windows", "A K"), ("tu-CN", "windows", "A K"),
         ("sb-IN", "windows", "A K")],
        [("hm-US", "macos", "A K"), ("wn-IN", "macos", "A K"), ("bu-ID", "windows", "K T"),
         ("rj-ID", "macos", "A K")],
        [("fb-PH", "linux", "K T"), ("md-IQ", "macos", "A K"), ("oy-SO", "windows", "A K"),
         ("mz-CN", "linux", "A K")]],
    "lang-historical-scripts": [
        [("cl-BG", "linux", "A K"), ("cp-EG", "linux", "A K"), ("ae-IR", "linux", "A K"),
         ("ok-MN", "linux", "A K")],
        [("rv-HU", "linux", "A K"), ("ec-IT", "windows", "A K"), ("gk-GE", "windows", "A K"),
         ("pg-CN", "windows", "A K")]],
    "lang-invisible-characters": [
        [("mn-CN", "windows", "QUOTE MINUS 8"), ("jw-ID", "windows", "MINUS EQUAL")]],
    "legend-unused-key": [[("ol-IN", "windows", "Q W E R T")]],
}

# Keys of the language picker, copied from public/img/lang-keys (run gen_language_list.py first).
LANGUAGE_KEYS = {
    "lang-ancient": ["og-IE fk-SE gt-UA op-IR ut-SY cu-RU", "cl-BG cp-EG ot-TR ae-IR ok-MN rv-HU",
                     "ec-IT gk-GE pg-CN mv-IN vq-AL"],
}


def main():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--qmk", default="../qmk_firmware")
    ap.add_argument("--host", default="../PolyKybdHost")
    ap.add_argument("--out", default=os.path.join(here, "src", "assets", "using"))
    ap.add_argument("name", nargs="*", help=", ".join([*PICTURES, *LANGUAGE_KEYS]))
    args = ap.parse_args()
    unknown = set(args.name) - set(PICTURES) - set(LANGUAGE_KEYS)
    if unknown:
        ap.error(f"no picture {', '.join(sorted(unknown))}")

    sys.path.insert(0, os.path.join(os.path.abspath(args.host), "tools"))
    import oled_preview as op
    from PIL import Image

    op.OVERSHOOT = 0
    pk = os.path.join(os.path.abspath(args.qmk), "keyboards", "polykybd")
    lang = op.Lang(os.path.join(pk, "lang"),
                   op.load_named_glyphs(os.path.join(pk, "lang", "named_glyphs.h")))
    renderer = op.load_renderer(op.font_dir(pk))
    for name in args.name or LANGUAGE_KEYS:
        if name not in LANGUAGE_KEYS:
            continue
        rows = [row.split() for row in LANGUAGE_KEYS[name]]
        step_x, step_y = KEY_W * SCALE + GAP, KEY_H * SCALE + GAP
        picture = Image.new("RGB", (max(map(len, rows)) * step_x + GAP, len(rows) * step_y + GAP),
                            BACKGROUND)
        for y, row in enumerate(rows):
            for x, code in enumerate(row):
                with Image.open(os.path.join(here, "public", "img", "lang-keys", code + ".png")) as key:
                    picture.paste(key.convert("RGB").resize((KEY_W * SCALE, KEY_H * SCALE), Image.NEAREST),
                                  (GAP + x * step_x, GAP + y * step_y))
        path = os.path.join(args.out, name + ".png")
        picture.save(path, optimize=True)
        print(f"wrote {path} {picture.width}x{picture.height}")
    for name in args.name or PICTURES:
        if name not in PICTURES:
            continue
        rows = [[(code, system, "KC_" + key) for code, system, keys in row for key in keys.split()]
                for row in PICTURES[name]]
        step_x, step_y = KEY_W * SCALE + GAP, KEY_H * SCALE + GAP
        picture = Image.new("RGB", (max(map(len, rows)) * step_x + GAP, len(rows) * step_y + GAP),
                            BACKGROUND)
        for y, row in enumerate(rows):
            for x, (code, system, key) in enumerate(row):
                lang.set_os(None if system == "windows" else system)
                keycap = op.render_key(lang, renderer, code, key, False, False, False)
                picture.paste(op.oled_to_rgb(keycap, SCALE), (GAP + x * step_x, GAP + y * step_y))
        path = os.path.join(args.out, name + ".png")
        picture.save(path, optimize=True)
        print(f"wrote {path} {picture.width}x{picture.height}")


if __name__ == "__main__":
    main()
