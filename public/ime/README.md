# Word lists for typing Chinese

PolyKybdHost downloads `chinese-words-1.zip` the first time the keyboard types Chinese
itself (`polyhost/services/ime/packages.py`, `CHINESE`). `scripts/build_chinese_words.py` in
PolyKybdHost makes the file and describes the format of the lists.

| file | keys | from |
|---|---|---|
| `cn.txt.xz` | Pinyin to simplified characters | terra-pinyin, essay, OpenCC |
| `tw.txt.xz` | Zhuyin to traditional characters | terra-pinyin, essay, OpenCC |
| `cangjie.txt.xz` | Cangjie 5 codes to characters | cangjie5, essay |

- Rime data (terra-pinyin 0.0~git20230206, cangjie5 0.0~git20231211, essay 0.0~git20230204 from
  Debian): LGPL-3.0, by GONG Chen and Kunki Chiu, with data of Chewing (LGPL), OpenCC and the
  Android Pinyin IME (both Apache-2.0). https://github.com/rime
- OpenCC tables (opencc-python-reimplemented 0.1.7): Apache-2.0. https://github.com/BYVoid/OpenCC

The lists are changed from these sources: converted, merged, cut to the most frequent words and
compressed. They have the license LGPL-3.0. The license texts are beside this file:
`LICENSE-LGPL-3.txt`, `LICENSE-GPL-3.txt` (LGPL-3.0 refers to it) and `LICENSE-Apache-2.0.txt`.

Do not rename, move or change the zip file: PolyKybdHost checks its SHA-256. A new version of
the lists gets a new file name.
