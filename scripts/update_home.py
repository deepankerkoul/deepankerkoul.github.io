#!/usr/bin/env python3
"""Fill the homepage's "Latest writing" and Instagram blocks.

Run by .github/workflows/update-home.yml (daily, on demand, and when photos
are added to images/instagram/). Standard library only.

- Latest writing: reads the Substack and Medium RSS feeds and writes the three
  newest posts of each between the <!-- feed:KEY --> markers in index.html.
  If a feed cannot be fetched, that block is left as it was.
- Instagram: shows up to 6 photos from images/instagram/ (newest file name
  first). To link a photo to its post, add a line to images/instagram/links.txt:
      2024-06-dal-lake.jpg https://www.instagram.com/p/XXXXXXXX/
  With no photos, the block keeps its "Follow on Instagram" fallback.

Usage: python3 scripts/update_home.py [--feeds-from DIR]
  --feeds-from DIR  read KEY.xml files from DIR instead of the network (testing)
"""
import argparse
import html
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")
INSTA_DIR = os.path.join(ROOT, "images", "instagram")
INSTA_PROFILE = "https://www.instagram.com/deepankerkaul/"
POSTS_PER_FEED = 3
MAX_PHOTOS = 6
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".avif")

FEEDS = {
    "thought-bubble": ("https://deepanker.substack.com/feed", "Substack"),
    "reluctant-conservative": ("https://reluctantconservative.substack.com/feed", "Substack"),
    "medium": ("https://medium.com/feed/deepanker", "Medium"),
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; static-site-feed-updater/1.0)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def parse_feed(xml_bytes):
    root = ET.fromstring(xml_bytes)
    posts = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link:
            continue
        link = link.split("?")[0]  # Medium appends ?source=rss...
        date = ""
        raw = item.findtext("pubDate")
        if raw:
            try:
                date = parsedate_to_datetime(raw).strftime("%d %b %Y")
            except (TypeError, ValueError):
                pass
        posts.append((title, link, date))
    return posts[:POSTS_PER_FEED]


def render_posts(posts, source):
    lines = []
    for title, link, date in posts:
        meta = " · ".join(x for x in (date, source) if x)
        lines.append(f'  <a class="post" href="{html.escape(link)}"><span class="t">{html.escape(title)}</span>'
                     f'<span class="meta">{meta}</span></a>')
    return "\n".join(lines)


def render_instagram():
    if not os.path.isdir(INSTA_DIR):
        return None
    photos = sorted((f for f in os.listdir(INSTA_DIR) if f.lower().endswith(IMAGE_EXT)), reverse=True)[:MAX_PHOTOS]
    if not photos:
        return None
    links = {}
    links_file = os.path.join(INSTA_DIR, "links.txt")
    if os.path.exists(links_file):
        for line in open(links_file, encoding="utf-8"):
            parts = line.split()
            if len(parts) >= 2 and not line.lstrip().startswith("#"):
                links[parts[0]] = parts[1]
    tiles = "".join(
        f'<a class="tile" href="{html.escape(links.get(p, INSTA_PROFILE))}">'
        f'<img src="images/instagram/{html.escape(p)}" alt="Instagram photo" loading="lazy"></a>'
        for p in photos)
    return (f'      <div class="insta">{tiles}</div>\n'
            f'      <a class="btn ghost" style="margin-top:1rem" href="{INSTA_PROFILE}">Follow on Instagram ↗</a>')


def replace_block(page, key, inner):
    pattern = re.compile(rf"(<!-- {re.escape(key)} -->\n)(.*?)(\n\s*<!-- /{re.escape(key)} -->)", re.S)
    if not pattern.search(page):
        print(f"warning: markers for {key} not found", file=sys.stderr)
        return page
    return pattern.sub(lambda m: m.group(1) + inner + m.group(3), page, count=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feeds-from", help="directory with KEY.xml files to use instead of fetching")
    args = ap.parse_args()

    page = open(INDEX, encoding="utf-8").read()
    original = page

    for key, (url, source) in FEEDS.items():
        try:
            data = open(os.path.join(args.feeds_from, key + ".xml"), "rb").read() if args.feeds_from else fetch(url)
            posts = parse_feed(data)
        except Exception as e:  # keep the existing block on any failure
            print(f"warning: {key}: {e}", file=sys.stderr)
            continue
        if posts:
            page = replace_block(page, f"feed:{key}", render_posts(posts, source))
            print(f"{key}: {len(posts)} posts")

    insta = render_instagram()
    if insta:
        page = replace_block(page, "instagram", insta)
        print("instagram: updated")

    if page != original:
        open(INDEX, "w", encoding="utf-8").write(page)
        print("index.html updated")
    else:
        print("no changes")


if __name__ == "__main__":
    main()
