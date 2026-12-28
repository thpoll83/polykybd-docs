#!/usr/bin/env python3
"""Make the recordings behind the headphones in the header from the spoken texts.

A page is narrated when src/narration/<page>.txt exists (index, introduction/architecture,
...). The text is a rewrite of the page for listening: no tables, paths or code. The page
itself needs no change.

  scripts/gen_narration.py introduction/architecture   record this page
  scripts/gen_narration.py --check                     list pages that changed since then
  scripts/gen_narration.py --list                      the same as Markdown, with all recordings
  scripts/gen_narration.py --accept <page>             the page changed, its audio still fits

Recording needs ffmpeg and a Gemini API key in GEMINI_API_KEY. In a cloud session with the
key saved as a network secret the variable stays unset. The visitor's browser loads only
the MP3 from this site.
"""
import argparse
import base64
import datetime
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
REPO = "https://github.com/thpoll83/polykybd-docs"
SITE = "https://www.polykybd.org"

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


def today():
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def find_page(page):
    for name in (f"{page}.mdx", f"{page}.md", f"{page}/index.mdx", f"{page}/index.md"):
        if (PAGES / name).is_file():
            return PAGES / name
    return None


def page_file(page):
    return find_page(page) or sys.exit(f"{page}: no such page in {PAGES}")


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
                      **checksums, "voice": VOICE, "recorded": today()}
    save(manifest)
    print(f"{page}: {manifest[page]['seconds']} s, {mp3.stat().st_size // 1024} KB")


def stale(manifest):
    """(page, what to do) for every page whose recording is missing or may be out of date."""
    found = []
    pages = {text.relative_to(TEXTS).with_suffix("").as_posix() for text in TEXTS.rglob("*.txt")}
    for page in sorted(pages | manifest.keys()):
        entry, text = manifest.get(page), TEXTS / f"{page}.txt"
        if find_page(page) is None:
            found.append((page, "the page was moved or deleted, move or delete its recording"))
        elif not text.is_file():
            found.append((page, "the spoken text is missing"))
        elif entry is None or not (AUDIO / f"{page}.mp3").is_file():
            found.append((page, "not recorded"))
        elif entry["text"] != sha(text):
            found.append((page, "the spoken text changed, record it again"))
        elif entry["page"] != sha(find_page(page)):
            found.append((page, "the page changed, compare it with the spoken text"))
    return found


def check():
    found = stale(load())
    print("\n".join(f"{page}: {todo}" for page, todo in found)
          or "All narrated pages are current.")
    return bool(found)


def markdown():
    """The body of the issue "Recordings to update" (.github/workflows/narration-list.yml)."""
    manifest = load()
    found = stale(manifest)
    lines = ["Pages whose recording is missing or may no longer fit the page. "
             "`narration-list.yml` rewrites this list after every merge that changes a page "
             "or a recording, so do not edit it by hand.", ""]
    for page, todo in found:
        line, entry, source = f"- **{page}**: {todo}", manifest.get(page), find_page(page)
        if entry and source:
            since = entry.get("compared", entry["recorded"])
            path = source.relative_to(ROOT).as_posix()
            line += f" ([changes since {since}]({REPO}/commits/main/{path}?since={since}))"
        lines.append(line)
    if not found:
        lines.append("Every recording fits its page.")
    lines += ["", "Compare the page with `src/narration/<page>.txt`. When the text still fits, run "
              "`scripts/gen_narration.py --accept <page>`. Otherwise change the text and run "
              "`scripts/gen_narration.py <page>`.",
              "", f"## All {len(manifest)} recordings", "",
              "| Page | Length | Recorded | State |", "|---|---|---|---|"]
    todo = dict(found)
    for page, entry in sorted(manifest.items()):
        url = f"{SITE}/" if page == "index" else f"{SITE}/{page}/"
        lines.append(f"| [{page}]({url}) | {entry['seconds'] // 60}:{entry['seconds'] % 60:02} "
                     f"| {entry['recorded']} | {'to update' if page in todo else 'current'} |")
    print("\n".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pages", nargs="*")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--accept", action="store_true")
    args = parser.parse_args()
    if args.check:
        sys.exit(check())
    if args.list:
        return markdown()
    if not args.pages:
        parser.error("name a page")
    for page in args.pages:
        if args.accept:
            manifest = load()
            if page not in manifest:
                sys.exit(f"{page}: not recorded")
            manifest[page].update(page=sha(page_file(page)), compared=today())
            save(manifest)
        else:
            record(page)


if __name__ == "__main__":
    main()
