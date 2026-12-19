#!/usr/bin/env python3
"""Turn a briefing script into an MP3 and add it to the podcast feed.

Usage:
  python3 make_episode.py audio  SCRIPT.txt OUT.mp3 VOICE.onnx
  python3 make_episode.py feed   FEED_IN.xml FEED_OUT.xml TITLE MP3_URL MP3_BYTES DURATION_SEC GUID [DESCRIPTION]

FEED_IN.xml may be a path that doesn't exist (a new feed is started).
"""
import sys, os, subprocess, wave, datetime, html, re
from email.utils import format_datetime

MAX_ITEMS = 20
FEED_HEAD = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
<title>Harsh's Market Brief</title>
<link>https://mahabunny10.github.io/market-brief/</link>
<atom:link href="https://mahabunny10.github.io/market-brief/feed.xml" rel="self" type="application/rss+xml"/>
<description>Morning and evening market briefings, read aloud.</description>
<language>en-ca</language>
<image><url>https://drive.usercontent.google.com/download?id=10GrHf0JeIHH3fTNGqnnfrRAbutwekdId&amp;export=download</url><title>Harsh's Market Brief</title><link>https://mahabunny10.github.io/market-brief/</link></image>
<itunes:image href="https://drive.usercontent.google.com/download?id=10GrHf0JeIHH3fTNGqnnfrRAbutwekdId&amp;export=download"/>
<itunes:author>Harsh Shah</itunes:author>
<itunes:owner><itunes:name>Harsh Shah</itunes:name></itunes:owner>
<itunes:type>episodic</itunes:type>
<itunes:explicit>false</itunes:explicit>
<itunes:category text="Business"><itunes:category text="Investing"/></itunes:category>
"""
FEED_TAIL = "</channel>\n</rss>\n"


def audio(script_path, out_mp3, voice):
    from piper import PiperVoice
    text = open(script_path, encoding="utf-8").read()
    # spoken-friendly cleanup: drop markdown symbols and URLs
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[#*_`|>\[\]]", "", text)
    v = PiperVoice.load(voice)
    wav_path = out_mp3 + ".wav"
    with wave.open(wav_path, "wb") as w:
        try:
            v.synthesize_wav(text, w)          # piper-tts >= 1.3
        except AttributeError:
            v.synthesize(text, w)              # older piper-tts
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path,
                    "-ac", "1", "-b:a", "64k", out_mp3], check=True)
    with wave.open(wav_path) as w:
        secs = int(w.getnframes() / w.getframerate())
    os.remove(wav_path)
    print(f"BYTES={os.path.getsize(out_mp3)} DURATION={secs}")


def feed(feed_in, feed_out, title, url, nbytes, secs, guid, desc=""):
    items = []
    if os.path.exists(feed_in):
        items = re.findall(r"<item>.*?</item>", open(feed_in, encoding="utf-8").read(), re.S)
    now = format_datetime(datetime.datetime.now(datetime.timezone.utc))
    e = html.escape
    new = (f"<item>\n<title>{e(title)}</title>\n<description>{e(desc or title)}</description>\n"
           f"<pubDate>{now}</pubDate>\n<guid isPermaLink=\"false\">{e(guid)}</guid>\n"
           f"<enclosure url=\"{e(url)}\" length=\"{int(nbytes)}\" type=\"audio/mpeg\"/>\n"
           f"<itunes:duration>{int(secs)}</itunes:duration>\n</item>")
    items = [new] + [i for i in items if f">{e(guid)}<" not in i]
    with open(feed_out, "w", encoding="utf-8") as f:
        f.write(FEED_HEAD + "\n".join(items[:MAX_ITEMS]) + "\n" + FEED_TAIL)
    print(f"feed written with {min(len(items), MAX_ITEMS)} items")


if __name__ == "__main__":
    if sys.argv[1] == "audio":
        audio(*sys.argv[2:5])
    elif sys.argv[1] == "feed":
        feed(*sys.argv[2:])
    else:
        sys.exit(__doc__)
