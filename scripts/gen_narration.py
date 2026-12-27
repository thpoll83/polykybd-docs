#!/usr/bin/env python3
"""Make the recordings behind the headphones in the header from the spoken texts.

A page is narrated when src/narration/<page>.txt exists (index, introduction/architecture,
...). The text is a rewrite of the page for listening: no tables, paths or code. The page
itself needs no change.

  scripts/gen_narration.py introduction/architecture   record this page
  scripts/gen_narration.py --check                     list pages that changed since then
  scripts/gen_narration.py --accept <page>             the page changed, its audio still fits

Recording needs ffmpeg and a Gemini API key in GEMINI_API_KEY. In a cloud session with the
key saved as a network secret the variable stays unset. The visitor's browser loads only
the MP3 from this site.
"""
import argparse
import base64
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEXTS = ROOT / "src/narration"
AUDIO = ROOT / "public/audio"
PAGES = ROOT / "src/content/docs"
MANIFEST = TEXTS / "manifest.json"

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL = "gemini-3.8-flash-tts"
VOICE = "Sulafat"
STYLE = ("A friendly, curious product guide talking to one listener. Warm and lively, with "
         "natural changes of pace and pitch, a smile in the voice, and short pauses between "
         "ideas. Clear pronunciation, relaxed tempo, never like an advertisement.")
# Written name -> what the voice gets to read. The longer name comes first.
SAY = {
    "PolyKybdHost": "Poly Keyboard Host",
    "PolyKybd": "Poly Keyboard",
    "WinCompose": "Win Compose",
    "Ko-fi": "Koh-fee",
    "Codex": "Koh-decks",
    "Intl": "International",
    "AltGr": "Alt Graph",
    "Fn": "Function",
}
BYTES_PER_SECOND = 24000 * 2      # the answer is a WAV file: 24 kHz, mono, 16 bit
WAV_HEADER = 44


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def page_file(page):
    for name in (f"{page}.mdx", f"{page}.md", f"{page}/index.mdx", f"{page}/index.md"):
        if (PAGES / name).is_file():
            return PAGES / name
    sys.exit(f"{page}: no such page in {PAGES}")


def load():
    return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}


def save(manifest):
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def speak(text):
    """The WAV file of `text`."""
    for written, spoken in SAY.items():
        text = text.replace(written, spoken)
    body = {
        "model": MODEL,
        "input": [{"type": "user_input", "content": [{
            "type": "text", "text": text,
            "annotations": [{"type": "speech_metadata", "style": STYLE}]}]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": VOICE}]},
    }
    request = urllib.request.Request(URL, json.dumps(body).encode(), {
        "Content-Type": "application/json",
        "x-goog-api-key": os.environ.get("GEMINI_API_KEY", "set-by-proxy")})
    try:
        with urllib.request.urlopen(request, timeout=600) as response:
            answer = json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code}: {error.read().decode(errors='replace')[:700]}")
    clips = [part["data"] for step in answer["steps"] if step["type"] == "model_output"
             for part in step["content"] if part["type"] == "audio"]
    if not clips:
        sys.exit("The answer has no audio.")
    return base64.b64decode(clips[-1])


def record(page):
    text = TEXTS / f"{page}.txt"
    if not text.is_file():
        sys.exit(f"{page}: write the spoken text to {text.relative_to(ROOT)} first")
    # Before the request, so that --check finds an edit made while it runs.
    checksums = {"page": sha(page_file(page)), "text": sha(text)}
    wav = speak(text.read_text(encoding="utf-8"))
    mp3 = AUDIO / f"{page}.mp3"
    mp3.parent.mkdir(parents=True, exist_ok=True)
    # A new file first: an interrupted run leaves the old recording as it is.
    part = mp3.with_suffix(".part")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "-", "-b:a", "64k",
                    "-map_metadata", "-1", "-f", "mp3", str(part)], input=wav, check=True)
    part.replace(mp3)
    manifest = load()
    manifest[page] = {"seconds": round((len(wav) - WAV_HEADER) / BYTES_PER_SECOND),
                      **checksums, "voice": VOICE}
    save(manifest)
    print(f"{page}: {manifest[page]['seconds']} s, {mp3.stat().st_size // 1024} KB")


def check():
    manifest, stale = load(), []
    for text in sorted(TEXTS.rglob("*.txt")):
        page = text.relative_to(TEXTS).with_suffix("").as_posix()
        entry = manifest.get(page)
        if entry is None or not (AUDIO / f"{page}.mp3").is_file():
            stale.append(f"{page}: not recorded")
        elif entry["text"] != sha(text):
            stale.append(f"{page}: the spoken text changed, record it again")
        elif entry["page"] != sha(page_file(page)):
            stale.append(f"{page}: the page changed, compare it with the spoken text")
    print("\n".join(stale) or "All narrated pages are current.")
    return bool(stale)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pages", nargs="*")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--accept", action="store_true")
    args = parser.parse_args()
    if args.check:
        sys.exit(check())
    if not args.pages:
        parser.error("name a page")
    for page in args.pages:
        if args.accept:
            manifest = load()
            if page not in manifest:
                sys.exit(f"{page}: not recorded")
            manifest[page]["page"] = sha(page_file(page))
            save(manifest)
        else:
            record(page)


if __name__ == "__main__":
    main()
