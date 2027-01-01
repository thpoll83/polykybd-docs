#!/usr/bin/env python3
"""Generate the Supported Languages page and its keycap images.

Writes src/content/docs/using/languages/language-list.mdx and one PNG per language in
public/img/lang-keys/. Every value comes from the firmware sources, so re-run this after
a language is added or changed:

    python3 scripts/gen_language_list.py --qmk ../qmk_firmware --host ../PolyKybdHost \
        --firmware 1.24.1

Inputs:
  * keys_com/lang_layer.c     the picker's regions and their language order
  * lang/lang_lut.xlsx or    each language's key cells (an empty cell = the en-US key);
    lang/lut/key_lut/*.yaml   the host's Lang reads whichever the checkout has
  * lang/lang_sets.json       each language's tag (shown when it differs from the code)
  * fonts/                    the flag glyphs and the label font, drawn by the host's
                              tools/lang_layer_demo.py exactly as the firmware draws them
Language and country names are the English names from Qt's QLocale (CLDR data).

Needs the host's venv (PyQt5, Pillow, openpyxl, fontTools).
"""
import argparse
import json
import os
import re
import sys
import unicodedata

# Names Qt does not have, or has under another form, for codes the firmware uses.
LANG_NAME_FIX = {"hw": "Hawaiian", "nh": "Nahuatl", "ck": "Cherokee", "nn": "Norwegian",
                 "nb": "Norwegian", "ay": "Aymara", "cr": "Cree", "fj": "Fijian",
                 "ty": "Tahitian", "sm": "Samoan", "ky": "Kyrgyz", "nv": "Navajo",
                 "mi": "Māori", "gn": "Guarani",
                 "zg": "Standard Moroccan Tamazight", "nq": "N'Ko", "gd": "Scottish Gaelic",
                 "ug": "Uyghur", "or": "Odia",
                 # 2-letter stand-ins for ISO 639-3 codes (the tag has the real one)
                 "kb": "Kabyle", "tp": "Tok Pisin", "rr": "Cook Islands Māori",
                 "cg": "Montenegrin", "ds": "Lower Sorbian", "cb": "Kashubian",
                 "sz": "Silesian", "at": "Asturian", "fu": "Friulian", "sx": "Sicilian",
                 "ct": "Crimean Tatar", "pz": "Polish",
                 # second layouts of a language that has one already
                 "rl": "Serbian (Latin)", "tf": "Turkish F", "il": "Inuktitut (Latin)",
                 "bp": "Bulgarian (phonetic)", "gp": "Greek (polytonic)",
                 "jw": "Javanese",
                 # ISO 639-1 codes Qt5 has no name for, or names otherwise
                 "ch": "Chamorro", "mh": "Marshallese", "bi": "Bislama", "os": "Ossetian",
                 # ancient scripts, as the host names them (language_names.json)
                 "fk": "Runes (Futhark)", "gt": "Gothic", "og": "Old Irish (Ogham)",
                 "op": "Old Persian", "ut": "Ugaritic",
                 # firmware 1.31: another script of a language that has one already
                 "ff": "Fulah", "uc": "Uzbek (Cyrillic)", "ac": "Azerbaijani (Cyrillic)",
                 "mj": "Malay (Jawi)", "bc": "Bosnian (Cyrillic)",
                 "jh": "Santali (Devanagari)", "jk": "Kashmiri (Devanagari)",
                 "sd-IN": "Sindhi (Devanagari)", "mb": "Manipuri (Bengali)",
                 "fa-AF": "Dari", "uz-AF": "Uzbek (Arabic)", "az-IR": "Azerbaijani (Arabic)",
                 # firmware 1.31: new languages
                 "sy": "Syriac", "ol": "Santali", "yk": "Sakha", "oz": "Osage",
                 "mm": "Manipuri", "ns": "Sesotho sa Leboa", "lj": "Lule Sami",
                 "aj": "Southern Sami", "nj": "Inari Sami", "tj": "Skolt Sami",
                 "pj": "Pite Sami", "uj": "Ume Sami", "dj": "Kildin Sami",
                 "kq": "Konkani", "bx": "Bodo", "dg": "Dogri", "mq": "Maithili",
                 "kv": "Komi", "ma": "Mari", "xl": "Kalmyk", "um": "Udmurt",
                 "ih": "Ingush", "ab": "Abkhaz", "ht": "Haitian Creole",
                 "cw": "Choctaw", "ci": "Chickasaw", "mu": "Mvskoke",
                 "ap": "Western Apache", "np": "Nez Perce", "ls": "Lushootseed",
                 "mc": "Mi'kmaw", "pq": "Wolastoqey", "gz": "Gagauz",
                 "ry": "Pannonian Rusyn", "zm": "Samogitian", "mw": "Mon", "rh": "Rohingya",
                 # firmware 1.32: new languages
                 "hn": "Shan", "lz": "Lisu", "td": "Tai Nüa", "tu": "Tai Lü", "sb": "Sora",
                 "hm": "Hmong", "wn": "Wancho", "bu": "Buginese", "rj": "Rejang",
                 "md": "Mandaic", "mz": "Manchu", "xb": "Xibe", "oi": "Oirat",
                 "kt": "Kutenai", "sp": "Secwepemctsín (Shuswap)", "cd": "Coeur d'Alene",
                 "ax": "Atsina (Gros Ventre)", "oh": "Chochenyo", "wx": "Wixárika (Huichol)",
                 "ld": "Ladin", "ov": "Elfdalian", "fx": "Indigenous languages of Taiwan",
                 "xs": "Saisiyat", "ct-RO": "Crimean Tatar (Dobruja)",
                 # firmware 1.32.8: languages of Africa
                 "tz": "Central Atlas Tamazight", "gh": "Ga", "vn": "Avatime",
                 "rf": "Tarifit", "mx": "Mmuock", "ag": "All languages of Cameroon",
                 # firmware 1.32: another script or layout of a language that has one already
                 "fb": "Filipino (Baybayin)", "oy": "Somali (Osmanya)",
                 "me": "Montenegrin (Cyrillic)", "nt": "Inuktitut (Nattilik)",
                 "nk": "Inuktitut (Nunavik)", "cx": "Chuvash (Latin)", "bl": "Belarusian (Latin)",
                 "pe": "Indonesian (Arabic)", "gc": "Irish (Gaelic type)",
                 # firmware 1.32: historical scripts
                 "cu": "Church Slavonic", "cl": "Church Slavonic (Glagolitic)", "cp": "Coptic",
                 "ot": "Ottoman Turkish", "ae": "Avestan", "ok": "Old Turkic",
                 "rv": "Hungarian (Old Hungarian)", "ec": "Old Italic (Etruscan)",
                 "gk": "Georgian (old letters)", "pg": "Phags-pa", "mv": "Marathi (Modi)",
                 "vq": "Albanian (Vithkuqi)"}

# Ancient scripts: the key shows the script on a black flag.
ANCIENT = {"fk", "gt", "og", "op", "ut", "cu", "cl", "cp", "ot", "ae", "ok", "rv", "ec", "gk",
           "pg", "mv", "vq"}

# unicodedata name prefix -> script name shown in the notes
SCRIPTS = [
    ("CYRILLIC", "Cyrillic"), ("GREEK", "Greek"), ("ARABIC", "Arabic"), ("HEBREW", "Hebrew"),
    ("DEVANAGARI", "Devanagari"), ("BENGALI", "Bengali"), ("TELUGU", "Telugu"),
    ("TAMIL", "Tamil"), ("KANNADA", "Kannada"), ("MALAYALAM", "Malayalam"),
    ("GUJARATI", "Gujarati"), ("GURMUKHI", "Gurmukhi"), ("ORIYA", "Odia"),
    ("SINHALA", "Sinhala"), ("THAI", "Thai"), ("LAO", "Lao"), ("KHMER", "Khmer"),
    ("MYANMAR", "Myanmar"), ("TIBETAN", "Tibetan"), ("BOPOMOFO", "Bopomofo (Zhuyin)"),
    ("GEORGIAN", "Georgian"), ("ARMENIAN", "Armenian"), ("KANGXI", "Cangjie radicals"),
    ("CJK", "Cangjie radicals"), ("HANGUL", "Hangul"), ("HIRAGANA", "Kana"),
    ("KATAKANA", "Kana"), ("ETHIOPIC", "Ethiopic"), ("CHEROKEE", "Cherokee"),
    ("CANADIAN SYLLABICS", "Canadian syllabics"), ("TIFINAGH", "Tifinagh"),
    ("THAANA", "Thaana"), ("SYRIAC", "Syriac"), ("NKO", "N'Ko"), ("OL CHIKI", "Ol Chiki"),
    ("MONGOLIAN", "Mongolian"), ("JAVANESE", "Javanese"), ("BALINESE", "Balinese"),
    ("RUNIC", "Runic"), ("GOTHIC", "Gothic"), ("OGHAM", "Ogham"), ("UGARITIC", "Ugaritic"),
    ("OLD PERSIAN", "Old Persian"), ("ADLAM", "Adlam"), ("OSAGE", "Osage"),
    ("MEETEI MAYEK", "Meetei Mayek"), ("HANIFI ROHINGYA", "Hanifi Rohingya"),
    ("LISU", "Lisu"), ("TAI LE", "Tai Le"), ("NEW TAI LUE", "New Tai Lue"),
    ("SORA SOMPENG", "Sora Sompeng"), ("PAHAWH HMONG", "Pahawh Hmong"), ("WANCHO", "Wancho"),
    ("BUGINESE", "Lontara"), ("REJANG", "Rejang"), ("TAGALOG", "Baybayin"),
    ("MANDAIC", "Mandaic"), ("OSMANYA", "Osmanya"), ("COPTIC", "Coptic"),
    ("GLAGOLITIC", "Glagolitic"), ("AVESTAN", "Avestan"), ("OLD TURKIC", "Old Turkic"),
    ("OLD HUNGARIAN", "Old Hungarian"), ("OLD ITALIC", "Old Italic"), ("PHAGS-PA", "Phags-pa"),
    ("MODI LETTER", "Modi"), ("VITHKUQI", "Vithkuqi"),
]

# Qt5 still uses older country names for these.
COUNTRY_NAME_FIX = {"BA": "Bosnia and Herzegovina", "CD": "DR Congo", "CZ": "Czechia",
                    "MK": "North Macedonia", "PS": "Palestine", "CI": "Côte d'Ivoire",
                    "IM": "Isle of Man", "XW": "World"}

KEY_ROWS = range(2, 56)      # KC_A .. KC_NONUS_BACKSLASH in the key_lut sheet
LETTER_ROWS = range(2, 28)   # KC_A .. KC_Z


def script_of(cps, at_least=1):
    """Most common non-Latin script among the code points, or 'Latin' when none of them
    has `at_least` characters."""
    count = {}
    for cp in cps:
        try:
            name = unicodedata.name(chr(cp))
        except ValueError:
            continue
        for prefix, script in SCRIPTS:
            if name.startswith(prefix):
                count[script] = count.get(script, 0) + 1
                break
    best = max(count, key=count.get, default=None)
    return best if best and count[best] >= at_least else "Latin"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--qmk", default="../qmk_firmware")
    ap.add_argument("--host", default="../PolyKybdHost")
    ap.add_argument("--firmware", required=True,
                    help="the firmware version the list describes, e.g. 1.23.2")
    ap.add_argument("--docs", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    args = ap.parse_args()

    sys.path.insert(0, os.path.join(os.path.abspath(args.host), "tools"))
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PIL import Image
    from PyQt5.QtCore import QLocale
    import oled_preview as op
    from oled_preview import Lang, load_named_glyphs
    from gfx_font import load_all_fonts, font_dir, fw_file
    import lang_layer_demo as ll

    op.OVERSHOOT = 0
    pk = os.path.join(os.path.abspath(args.qmk), "keyboards", "polykybd")
    off, langs, labels, _spp, nreg = ll.parse_lang_layer(
        fw_file(pk, "keys_com/lang_layer.c"), fw_file(pk, "keys_com/lang_layer.h"))
    named = load_named_glyphs(os.path.join(pk, "lang", "named_glyphs.h"))
    L = Lang(os.path.join(pk, "lang"), named)
    # A dead key draws a generated private-use glyph (DK_ACUTE ...); the notes list the
    # accent it shows (lang/shift_preview.py DK_SPACING, firmware 1.24.3 and later).
    sys.path.insert(0, os.path.join(pk, "lang"))
    try:
        from lang_sets import KEY_LABELS as key_labels
    except ImportError:          # firmware before the second layouts
        key_labels = {}
    try:
        from shift_preview import _fold_dead_keys
    except ImportError:          # firmware before the DK_* glyphs
        def _fold_dead_keys(cps, _names):
            return cps
    g_all = load_all_fonts(font_dir(pk))
    nano = ll.load_one_font(os.path.join(font_dir(pk), "nano_font.h"),
                            "NotoSans_Regular_Nano_10px7b")
    flag_glyph = ll.load_flag_glyphs(font_dir(pk), len(L.langs))
    # The script badges of the flags bundle 9 (firmware 1.24), with no regional flag set.
    if not hasattr(ll, "load_badges"):
        sys.exit("--host needs tools/lang_layer_demo.py with load_badges() "
                 "(PolyKybdHost main after #1264); PolyKybdHost 1.40.2 does not have it")
    badges = ll.load_badges(font_dir(pk))
    # A language whose key shows another country's flag (fr-NC shows France).
    with open(os.path.join(font_dir(pk), "generated", "lang_flags.json"), encoding="utf-8") as fh:
        defaults = json.load(fh).get("regional", {}).get("defaults", {})
    with open(os.path.join(pk, "lang", "lang_sets.json"), encoding="utf-8") as fh:
        sets = json.load(fh)["sets"]
    tag_of = {}
    for st in sets:
        for c, t in zip(st["add"], st["tags"]):
            tag_of[c[:2] + "-" + c[2:]] = t

    def col(i, var, rows=KEY_ROWS):
        return tuple(L.cell(i, r, var) for r in rows)

    def cps(i, vars_, rows):
        out = []
        for v in vars_:
            for r in rows:
                out += L.resolve(L.cell(i, r, v)) or []
        return out

    us = L.langs.index("en-US")

    def val(i, r, v):
        """What the key shows: an empty cell falls back to the en-US cell."""
        c = L.cell(i, r, v)
        return L.cell(us, r, v) if c is None else c

    def layout(i):
        return tuple(val(i, r, v) for v in (0, 1) for r in KEY_ROWS)

    def altgr(i):
        return tuple(val(i, r, v) for v in (2, 3) for r in KEY_ROWS)

    # A language that shares its layout with others is described against the one that
    # comes first in the firmware's language list (de-DE for de-AT, ar-SA for ar-AE).
    groups = {}
    for i in range(len(L.langs)):
        groups.setdefault(layout(i), []).append(i)

    def reference(i):
        """Same language first (fr-CD for fr-SN), else the first in the group."""
        group = groups[layout(i)]
        prefix = L.langs[i].split("-")[0]
        same = [j for j in group if L.langs[j].split("-")[0] == prefix]
        if len(same) > 1:
            return same[0]
        prefixes = [L.langs[j].split("-")[0] for j in group]
        shared = [j for j, p in zip(group, prefixes) if prefixes.count(p) > 1]
        return shared[0] if shared else group[0]

    def added_chars(i):
        seen = []
        for r in KEY_ROWS:
            for v in range(4):
                if val(i, r, v) != L.cell(us, r, v):
                    for cp in _fold_dead_keys(L.resolve(val(i, r, v)) or [], named) or []:
                        ch = chr(cp)
                        if cp > 0x7F and ch not in seen and unicodedata.category(ch)[0] in "LSNP":
                            seen.append(ch)
        # one letter per case pair
        return [c for c in seen if not (c.isupper() and c.lower() in seen)]

    def own_layout(i):
        """The layout itself, or None when it is the US layout with a few keys changed."""
        letters = [cp for r in LETTER_ROWS for v in (0, 1) for cp in (L.resolve(val(i, r, v)) or [])]
        base_script = script_of(letters)
        if base_script != "Latin":
            return base_script if base_script.endswith("radicals") else f"{base_script} script"
        # Mmuock has only φ π ω on AltGr: that is no second script.
        other = script_of([cp for r in LETTER_ROWS for v in (2, 3)
                           for cp in (L.resolve(val(i, r, v)) or [])], at_least=6)
        if other != "Latin":
            return f"Latin letters with {other}"
        if val(i, 18, 0) == "a" or val(i, 2, 0) == "q":       # KC_Q shows a: AZERTY
            return "AZERTY layout"
        if val(i, 26, 0) == "z" or val(i, 27, 0) == "y":      # KC_Y shows z: QWERTZ
            return "QWERTZ layout"
        changed = sum(1 for r in KEY_ROWS
                      if any(val(i, r, v) != L.cell(us, r, v) for v in (0, 1)))
        if changed <= 12:
            return None
        # Q W E R T Y: the row of a key is its keycode minus 2
        qwerty = [val(i, r, 0) for r in (18, 24, 6, 19, 21, 26)] == list("qwerty")
        return "QWERTY layout" if qwerty else "Own layout"

    def note(i):
        if i == us:
            return "US layout"
        own = own_layout(i)
        ref = reference(i)
        if own is not None and ref != i and ref != us:
            if altgr(ref) == altgr(i):
                return f"Same layout as {L.langs[ref]}"
            return f"Same layout as {L.langs[ref]}, with its own <kbd>AltGr</kbd> characters"
        if own is not None and ref != us:
            return own
        moved = any(val(i, r, v) != L.cell(us, r, v) for r in KEY_ROWS for v in (0, 1))
        base = "QWERTY" if moved else "US layout"
        chars = added_chars(i)
        if own is not None:                      # US letters, another script on AltGr
            return f"US layout, with {own.split(' with ')[-1]} on <kbd>AltGr</kbd>"
        if not chars:
            return base
        if len(chars) <= 16:
            return f"{base}, adds " + " ".join(chars)
        return f"{base}, with its own <kbd>AltGr</kbd> characters"

    countries = {}
    for loc in QLocale.matchingLocales(QLocale.AnyLanguage, QLocale.AnyScript, QLocale.AnyCountry):
        cc = loc.name().split("_")[-1]
        if len(cc) == 2 and cc.isupper():
            countries.setdefault(cc, QLocale.countryToString(loc.country()))

    def names(code):
        lang, country = code.split("-")
        lname = LANG_NAME_FIX.get(code) or LANG_NAME_FIX.get(lang)
        if lname is None:
            loc = QLocale(lang)
            lname = QLocale.languageToString(loc.language()) if loc.language() != QLocale.C else lang
        return lname, COUNTRY_NAME_FIX.get(country, countries.get(country, country))

    def flag(code):
        if code.split("-")[0] in ANCIENT:
            return "\U0001F3F4"
        if code == "eo-XW":          # Esperanto has no country
            return "\U0001F310"
        country = defaults.get(code, code.split("-")[1])
        return "".join(chr(0x1F1E6 + ord(c) - ord("A")) for c in country)

    img_dir = os.path.join(args.docs, "public", "img", "lang-keys")
    os.makedirs(img_dir, exist_ok=True)

    # A second layout of a language is no new language: pz-PL has the tag pol-PL,
    # and fb-PH (fil) is Filipino, as tl-PH.
    n_langs = len({{"pol": "pl", "fil": "tl"}.get(t, t) for t in
                   (tag_of.get(c, c).split("-")[0] for c in L.langs)})
    out = []
    out.append("---\ntitle: Supported Languages\n"
               "description: Every keyboard language PolyKybd ships, with the key that selects it "
               "in the language picker.\n---\n\n"
               "Part of [Languages & Unicode Input](/using/languages/).\n\n"
               f"Firmware {args.firmware} has **{off[nreg]} entries for {n_langs} languages**, listed by "
               "their tab in the language picker. A language has one entry for each country and for each "
               "of its layouts. The first column shows the key that selects the language, as "
               "the keycap draws it. The notes say what the keycaps show:\n\n"
               "- **US layout**: the keys are the US layout. The language changes what the "
               "operating system types.\n"
               "- **US layout, with its own <kbd>AltGr</kbd> characters**: the letters stay on the US "
               "layout, and the keycaps add the extra characters of the language on <kbd>AltGr</kbd>.\n"
               "- **Same layout as …**: the keycaps are the same as for the named language.\n"
               "- **QWERTY**, **QWERTZ**, **AZERTY**, **Own layout** or **… script**: the language has its "
               "own layout.\n\n"
               "A language whose ISO 639 code has three letters uses a two-letter code on the "
               "keyboard, for example `cg-ME` for Montenegrin. Its row also shows the language "
               "tag with the real code (`cnr-ME`). A [custom language](/using/languages/user-languages/) "
               "that overrides a built-in language uses that tag.\n\n"
               "If your language is not in the list, [make it as a custom language]"
               "(/using/languages/user-languages/), or [ask an AI assistant to make it]"
               "(/using/languages/user-languages/#ask-an-ai-assistant).\n")
    for r in range(nreg):
        out.append(f"\n## {labels[r]}\n\n| Key | Flag | Code | Language | Country | Notes |\n"
                   "| --- | :---: | --- | --- | --- | --- |\n")
        for k in range(off[r], off[r + 1]):
            i = langs[k]
            code = L.langs[i]
            tag = tag_of.get(code, code)
            # The key's label is the tag without its script (firmware 1.23.3), or an own one
            # for the second layout of a language (firmware 1.27.1).
            label = key_labels.get(code[:2] + code[3:]) or "-".join(
                p for p in tag.split("-") if len(p) != 4)
            img = ll.render_flag_key(g_all, nano, flag_glyph[i], label, False, badges.get(i))
            img.resize((img.width * 2, img.height * 2), Image.NEAREST).save(
                os.path.join(img_dir, f"{code}.png"), optimize=True)
            lname, cname = names(code)
            code_cell = f"`{code}`" if tag == code else f"`{code}`, tag `{tag}`"
            out.append(f'| <img src="/img/lang-keys/{code}.png" width="72" height="40" '
                       f'alt="{code} key in the language picker" class="pk-lang-key" /> '
                       f"| {flag(code)} | {code_cell} | {lname} | {cname} "
                       f"| {note(i)} |\n")
    path = os.path.join(args.docs, "src", "content", "docs", "using", "languages",
                        "language-list.mdx")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("".join(out))
    print(f"wrote {path} and {off[nreg]} images in {img_dir}")

    # The same numbers in the sentence that two other pages have. Latin is in no note.
    notes = [note(i) for i in langs]
    n_scripts = 1 + len({s for _, s in SCRIPTS if any(s in n for n in notes)})
    line = (f"Firmware {args.firmware} has {n_langs} languages in {off[nreg]} country versions, "
            f"with {n_scripts} writing systems.")
    for page in ("using/languages/index.mdx", "beyond-qmk/overview.mdx"):
        path = os.path.join(args.docs, "src", "content", "docs", page)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        text, n = re.subn(r"Firmware [\d.]+ has \d+ languages in \d+ country versions, "
                          r"with \d+ writing systems\.", line, text)
        if n != 1:
            sys.exit(f"{path}: expected the sentence '{line}' once, found it {n} times")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(line)


if __name__ == "__main__":
    main()
