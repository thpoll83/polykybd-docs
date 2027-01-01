# Word lists and a font for typing Chinese

PolyKybdHost downloads one of these files the first time the keyboard types Chinese itself
(`polyhost/services/ime/packages.py`): `chinese-tw-2.zip` for zh-TW, `chinese-words-2.zip` for
zh-CN and zh-HK. `scripts/build_chinese_words.py` in PolyKybdHost makes both and describes the
format of the lists.

| zip | file | what | from |
|---|---|---|---|
| `chinese-words-2.zip` | `cn.txt.xz` | Pinyin to simplified characters | terra-pinyin, essay, OpenCC |
| | `cangjie.txt.xz` | Cangjie 5 codes to characters | cangjie5, essay |
| `chinese-tw-2.zip` | `tw.txt.xz` | Zhuyin to traditional characters | terra-pinyin, essay, OpenCC |
| | `NotoSansTC-Words.ttf` | the characters of `tw.txt.xz` in the shapes that Taiwan uses | Noto Sans TC |

- Rime data (terra-pinyin 0.0~git20230206, cangjie5 0.0~git20231211, essay 0.0~git20230204 from
  Debian): LGPL-3.0, by GONG Chen and Kunki Chiu, with data of Chewing (LGPL), OpenCC and the
  Android Pinyin IME (both Apache-2.0). https://github.com/rime
- OpenCC tables (opencc-python-reimplemented 0.1.7): Apache-2.0. https://github.com/BYVoid/OpenCC

- Noto Sans TC Regular 2.004 (npm package @expo-google-fonts/noto-sans-tc 0.4.4), Copyright 2014-2021
  Adobe: SIL Open Font License 1.1, in the zip as `OFL.txt`. Changed: only the characters of
  the list are left, without the tables for text layout. https://github.com/notofonts/noto-cjk

The lists are changed from these sources: converted, merged, cut to the most frequent words and
compressed. They have the license LGPL-3.0. The license texts are beside this file:
`LICENSE-LGPL-3.txt`, `LICENSE-GPL-3.txt` (LGPL-3.0 refers to it) and `LICENSE-Apache-2.0.txt`.

Do not rename, move or change the zip files: PolyKybdHost checks their SHA-256. A new version
gets a new number.
