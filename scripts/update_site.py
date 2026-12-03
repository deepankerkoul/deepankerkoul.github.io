#!/usr/bin/env python3
"""Keep the site's copy of my writing in sync with Substack and Medium.

Run daily by .github/workflows/update-site.yml (and on demand). It:

1. Ports every Substack post (Thought Bubble, The Reluctant Conservative) to
   writing/<slug>.html, with its images saved under images/writing/<slug>/.
   Each page links to the original and sets it as the canonical URL.
2. Records Medium posts in data/posts.json. Medium's feeds carry only a
   snippet, so Medium-only posts are listed with a link to Medium. Medium
   posts that are cross-posts of a Substack post are matched to it.
3. Writes the post lists between <!-- list:KEY --> markers (writings.html and
   the Fiction / Non Fiction / Public Policy pages), and the homepage's
   "Latest writing" blocks between <!-- feed:KEY --> markers.
4. Builds the homepage Instagram card from photos in images/instagram/.

data/posts.json only grows: a post that drops out of a feed (feeds show the
newest 10-20) stays listed. Edit it by hand to remove a post or change its tags.

Tags: every post has a "tags" list, any of: fiction, non-fiction, tech,
society-and-policy (labels in TAGS below). New posts get default tags from
default_tags(); after that the tags in data/posts.json are kept as you left
them, so edit them there. The Curated Writings page filters by tag, and the
Fiction / Non Fiction / Public Policy pages list the posts with the matching
tag (see TAG_PAGES).

Usage: python3 scripts/update_site.py [--cache DIR]
  --cache DIR   save fetched feeds/images in DIR and reuse them (for testing)
"""
import argparse
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from bs4 import BeautifulSoup, Comment

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "posts.json")
TEMPLATE = os.path.join(ROOT, "scripts", "post_template.html")
SITE_URL = "https://deepankerkoul.com/"
NS = {"content": "http://purl.org/rss/1.0/modules/content/", "dc": "http://purl.org/dc/elements/1.1/"}
UA = "Mozilla/5.0 (compatible; static-site-updater/1.0)"

SUBSTACKS = {
    "thought-bubble": {
        "name": "Thought Bubble", "full": 'Deepanker\'s "Thought Bubble"', "tags": ["non-fiction"],
        "home": "https://deepanker.substack.com/", "feed": "https://deepanker.substack.com/feed",
    },
    "reluctant-conservative": {
        "name": "The Reluctant Conservative", "full": "The Reluctant Conservative",
        "tags": ["non-fiction", "society-and-policy"],
        "home": "https://reluctantconservative.substack.com/", "feed": "https://reluctantconservative.substack.com/feed",
    },
}
MEDIUM_FEEDS = [
    "https://medium.com/feed/@deepankerkaul",
    "https://medium.com/feed/deepanker",
    "https://medium.com/feed/deepanker/tagged/fiction",
    "https://medium.com/feed/deepanker/tagged/short-story",
    "https://medium.com/feed/deepanker/tagged/nonfiction",
    "https://medium.com/feed/deepanker/tagged/book-review",
    "https://medium.com/feed/deepanker/tagged/reflections",
]
INSTA_PROFILE = "https://www.instagram.com/deepankerkaul/"
# Tag id -> label, in the order the filter shows them.
TAGS = {"fiction": "Fiction", "non-fiction": "Non-fiction", "tech": "Tech", "society-and-policy": "Society and Policy"}
# Medium topic tags that imply one of ours (for new Medium posts only).
MEDIUM_TAG_HINTS = {
    "tech": {"technology", "tech", "ai", "artificial-intelligence", "machine-learning", "deep-learning",
             "data-science", "programming", "software", "internet", "startup", "startups"},
    "society-and-policy": {"politics", "policy", "public-policy", "india", "society", "history", "economics",
                           "government", "democracy", "geopolitics", "feminism", "kashmir"},
}
# Category pages: path -> (marker key, tag listed there, label for "back" links on posts)
TAG_PAGES = {
    "pages/writing/writing_fiction.html": ("fiction", "fiction", "Fiction"),
    "pages/writing/writing_nonfiction.html": ("nonfiction", "non-fiction", "Non Fiction"),
    "pages/writing/writing_policy.html": ("policy", "society-and-policy", "Public Policy"),
}

CACHE = None


def get(url):
    """Fetch a URL (bytes), via the cache directory when one is given."""
    if CACHE:
        path = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest())
        if os.path.exists(path):
            return open(path, "rb").read()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as r:
        data = r.read()
    if CACHE:
        open(path, "wb").write(data)
    return data


def warn(msg):
    print("warning:", msg, file=sys.stderr)


def parse_date(raw):
    try:
        return parsedate_to_datetime(raw).astimezone(timezone.utc).strftime("%Y-%m-%d")
    except (TypeError, ValueError):
        return ""


def nice_date(iso):
    return datetime.strptime(iso, "%Y-%m-%d").strftime("%d %b %Y") if iso else ""


def words(text):
    return set(re.findall(r"[a-z0-9]+", re.sub(r"^#\d+:\s*", "", text.lower()))) - {"the", "a", "an", "and", "of", "in", "to", "on", "for"}


def same_title(a, b):
    """Cross-post check: Medium titles are edited copies of Substack ones."""
    wa, wb = words(a), words(b)
    if not wa or not wb:
        return False
    inter = len(wa & wb)
    return inter / len(wa | wb) >= 0.5 and inter / min(len(wa), len(wb)) >= 0.75


# ---------------------------------------------------------------- Substack
def pick_image_url(img, picture):
    """Prefer Substack's ~1272px WebP rendition of an image."""
    best = None
    if picture is not None:
        for src in picture.find_all("source"):
            if "webp" not in (src.get("type") or ""):
                continue
            for cand in (src.get("srcset") or "").split(", "):
                parts = cand.strip().rsplit(" ", 1)
                if len(parts) == 2 and parts[1].endswith("w"):
                    w = int(parts[1][:-1])
                    if w <= 1300 and (best is None or w > best[0]):
                        best = (w, parts[0])
    if best:
        return best[1], "webp"
    src = img.get("src", "")
    ext = os.path.splitext(urllib.parse.urlparse(urllib.parse.unquote(src)).path)[1].lstrip(".").lower() or "jpg"
    return src, ext if ext in ("jpg", "jpeg", "png", "gif", "webp") else "jpg"


def save_image(url, ext, slug, n):
    rel = f"images/writing/{slug}/{n}.{ext}"
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        try:
            data = get(url)
        except Exception as e:
            warn(f"image {url[:80]}: {e}; linking to the original")
            return url
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "wb").write(data)
    return "../" + rel


def clean_substack(content_html, slug):
    soup = BeautifulSoup(content_html, "html.parser")
    for c in soup.find_all(string=lambda t: isinstance(t, Comment)):
        c.extract()
    # Substack widgets: subscribe boxes, share buttons, image toolbars
    for sel in ["div.subscription-widget-wrap-editor", "div.subscription-widget-wrap", "div.subscription-widget",
                "p.button-wrapper", "div.button-wrapper", "div.captioned-button-wrap", "form", "button", "svg",
                "input", "div.image-link-expand", "div.restack-image", ".hide-text"]:
        for t in soup.select(sel):
            t.decompose()
    n = 0
    for box in soup.select("div.captioned-image-container"):
        img = box.find("img")
        if img is None:
            box.decompose(); continue
        n += 1
        url, ext = pick_image_url(img, box.find("picture"))
        cap = box.find("figcaption")
        fig = soup.new_tag("figure")
        new = soup.new_tag("img", src=save_image(url, ext, slug, n), alt=img.get("alt") or "", loading="lazy")
        if img.get("width") and img.get("height"):
            new["width"], new["height"] = img["width"], img["height"]
        fig.append(new)
        if cap and cap.get_text(strip=True):
            fc = soup.new_tag("figcaption")
            fc.extend(list(cap.contents))
            fig.append(fc)
        box.replace_with(fig)
    for img in soup.find_all("img"):
        if img.find_parent("figure") is None and img.get("src", "").startswith("http"):
            n += 1
            url, ext = pick_image_url(img, img.find_parent("picture"))
            img["src"] = save_image(url, ext, slug, n)
            img["loading"] = "lazy"
    # Demote headings so the page title stays the only h1
    if soup.find("h1"):
        for level in (5, 4, 3, 2, 1):
            for h in soup.find_all(f"h{level}"):
                h.name = f"h{level + 1}"
    keep = {"href", "src", "alt", "width", "height", "id", "loading", "title", "allow", "frameborder"}
    for t in soup.find_all(True):
        for attr in list(t.attrs):
            if attr not in keep:
                del t[attr]
        if t.name == "a" and t.get("href", "").startswith("http"):
            t["rel"] = "noopener"
    for t in soup.find_all(["div", "span", "picture", "source"]):
        if t.name == "source":
            t.decompose()
        elif not t.get("id"):
            t.unwrap()
    for p in soup.find_all("p"):
        if not p.get_text(strip=True) and not p.find(["img", "iframe"]):
            p.decompose()
    out = str(soup)
    out = re.sub(r"\n\s*\n+", "\n", out).strip()
    return out


def render_post_page(post, pub, body_html, template):
    mins = max(1, round(len(BeautifulSoup(body_html, "html.parser").get_text(" ").split()) / 230))
    medium = (f'<a class="label" href="{html.escape(post["medium"])}">Also on Medium ↗</a>' if post.get("medium") else "")
    tags = post.get("tags") or []
    cat_page, cat_label = next(((os.path.basename(path)[:-5], label) for path, (_, tag, label) in TAG_PAGES.items()
                                if tag in tags), ("writing_nonfiction", "Non Fiction"))
    main = f"""
<header class="page-head post-head">
  <div class="crumbs">
    <a class="label" href="../pages/writing/{cat_page}.html">← {cat_label}</a>
    <span class="label"><b>●</b> {html.escape(pub["full"])} · Substack</span>
  </div>
  <h1>{html.escape(post["title"])}</h1>
  {f'<p class="dek">{html.escape(post["excerpt"])}</p>' if post.get("excerpt") else ''}
  <div class="facts">
    <span class="label">{nice_date(post["date"])}</span>
    {tag_links(tags, "../writings.html")}
    <span class="label">~{mins} min read</span>
    <a class="label" href="{html.escape(post["original"])}">Originally published on Substack ↗</a>
    {medium}
  </div>
</header>
<article class="prose" style="padding-bottom:2rem">
{body_html}
<div class="end-cta">
  <span class="label"><b>●</b> Enjoyed this?</span>
  <h3>Subscribe to {html.escape(pub["full"])}</h3>
  <p>New posts go out on Substack first. You can also <a href="{html.escape(post["original"])}">comment on this post there</a>.</p>
  <form class="signup" action="{pub["home"]}api/v1/free?nojs=true" method="post" target="_blank">
    <input type="email" name="email" placeholder="you@example.com" aria-label="Email address" required>
    <button class="btn" type="submit">Subscribe</button>
  </form>
</div>
</article>
"""
    page = template
    for k, v in {"{{TITLE}}": html.escape(post["title"]), "{{DESC}}": html.escape(post.get("excerpt") or post["title"]),
                 "{{CANONICAL}}": html.escape(post["original"]), "{{SLUG}}": post["slug"],
                 "{{IMAGE}}": html.escape(post.get("image") or SITE_URL + "images/portrait.jpg")}.items():
        page = page.replace(k, v)
    return page.replace("{{MAIN}}", main), mins


def read_substack(posts):
    """Record Substack posts in `posts`; return (post, pub, cleaned body) to render."""
    out = []
    for key, pub in SUBSTACKS.items():
        try:
            root = ET.fromstring(get(pub["feed"]))
        except Exception as e:
            warn(f"{key}: {e}")
            continue
        for item in root.iter("item"):
            link = (item.findtext("link") or "").split("?")[0]
            content = item.find("content:encoded", NS)
            if "/p/" not in link or content is None or not content.text:
                continue
            slug = link.rstrip("/").split("/p/")[-1]
            enclosure = item.find("enclosure")
            post = posts.get(f"substack:{slug}", {})
            post.update({
                "id": f"substack:{slug}", "slug": slug, "title": (item.findtext("title") or "").strip(),
                "date": parse_date(item.findtext("pubDate")), "source": pub["name"], "pub": key,
                "tags": post.get("tags") or list(pub["tags"]), "url": f"writing/{slug}.html", "original": link,
                "excerpt": html.unescape(BeautifulSoup(item.findtext("description") or "", "html.parser").get_text()).strip(),
                "image": enclosure.get("url") if enclosure is not None else "", "external": False,
            })
            posts[post["id"]] = post
            out.append((post, pub, clean_substack(content.text, slug)))
    return out


OWN_SITE = re.compile(r'href="https?://(?:www\.)?deepankerkoul\.(?:in|com)/([^"]*)"')
SUBSTACK_POST = re.compile(r'href="https://(?:deepanker|reluctantconservative)\.substack\.com/p/([^"/?#]+)[^"]*"')


def localise_links(body, slugs):
    """Point links at this site (old .in domain included) and at ported posts to local pages."""
    body = OWN_SITE.sub(lambda m: f'href="../{m.group(1) or "index.html"}"', body)
    return SUBSTACK_POST.sub(lambda m: f'href="{m.group(1)}.html"' if m.group(1) in slugs else m.group(0), body)


def write_substack_pages(ported, template):
    slugs = {post["slug"] for post, _, _ in ported}
    for post, pub, body in ported:
        body = localise_links(body, slugs)
        page, mins = render_post_page(post, pub, body, template)
        post["minutes"] = mins
        path = os.path.join(ROOT, post["url"])
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not os.path.exists(path) or open(path, encoding="utf-8").read() != page:
            open(path, "w", encoding="utf-8").write(page)
            print("wrote", post["url"])


def collect_medium(posts):
    latest = []
    seen = set()
    for feed in MEDIUM_FEEDS:
        try:
            root = ET.fromstring(get(feed))
        except Exception as e:
            warn(f"{feed}: {e}")
            continue
        for item in root.iter("item"):
            guid = (item.findtext("guid") or "").rsplit("/", 1)[-1]
            if not guid or guid in seen:
                continue
            seen.add(guid)
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").split("?")[0]
            date = parse_date(item.findtext("pubDate"))
            cats = [c.text for c in item.findall("category")]
            desc = BeautifulSoup(item.findtext("description") or "", "html.parser")
            snip = desc.find(class_="medium-feed-snippet")
            latest.append((date, title, link))
            twin = next((p for p in posts.values() if p["id"].startswith("substack:") and same_title(p["title"], title)), None)
            if twin:
                twin["medium"] = link
                continue
            pid = f"medium:{guid}"
            old = posts.get(pid, {})
            posts[pid] = {
                "id": pid, "title": title, "date": date, "source": "Medium", "url": link, "external": True,
                "tags": old.get("tags") or default_tags(cats),
                "kind": "Book review" if "book-review" in cats else old.get("kind", ""),
                "excerpt": snip.get_text(" ", strip=True) if snip else old.get("excerpt", ""),
            }
    latest.sort(reverse=True)
    return latest


def default_tags(cats):
    """Tags for a new Medium post, from its Medium topic tags."""
    cats = {c.lower() for c in cats if c}
    fiction = bool(cats & {"fiction", "short-story", "short-fiction", "flash-fiction"}) and "nonfiction" not in cats
    tags = ["fiction" if fiction else "non-fiction"]
    tags += [t for t, hints in MEDIUM_TAG_HINTS.items() if cats & hints]
    return tags


def tag_links(tags, writings_href, filter_here=False):
    """Tag chips. On the Curated Writings page they filter in place; elsewhere they link to it."""
    chips = []
    for t in TAGS:
        if t in tags:
            attr = f' data-tag="{t}"' if filter_here else ""
            chips.append(f'<a class="tag"{attr} href="{writings_href}#tag={t}">{TAGS[t]}</a>')
    return f'<span class="tags">{"".join(chips)}</span>' if chips else ""


# ---------------------------------------------------------------- rendering
def render_filter(items):
    counts = {t: sum(t in (p.get("tags") or []) for p in items) for t in TAGS}
    chips = [f'<button type="button" data-tag="" aria-pressed="true">All <span>{len(items)}</span></button>']
    chips += [f'<button type="button" data-tag="{t}" aria-pressed="false">{label} <span>{counts[t]}</span></button>'
              for t, label in TAGS.items() if counts[t]]
    return f'<div class="tagfilter" role="group" aria-label="Filter by tag"><span class="label">Filter</span>{"".join(chips)}</div>'


def render_list(items, prefix, writings_href, filter_here=False):
    """Posts grouped by year: year on the left, that year's posts on the right."""
    out, year = [], None
    for p in items:
        if p["date"][:4] != year:
            if year is not None:
                out.append("</ul></div>")
            year = p["date"][:4]
            out.append(f'<div class="yr"><h3 class="year">{year}</h3>\n<ul class="postlist">')
        href = p["url"] if p.get("external") else prefix + p["url"]
        tags = p.get("tags") or []
        ext = tag_links(tags, writings_href, filter_here)
        meta = [nice_date(p["date"]), f'<b>{html.escape(p["source"])}{" ↗" if p.get("external") else ""}</b>']
        if p.get("kind"):
            meta.append(html.escape(p["kind"]))
        if p.get("minutes"):
            meta.append(f'{p["minutes"]} min read')
        excerpt = f'<p>{html.escape(p["excerpt"])}</p>' if p.get("excerpt") else ""
        out.append(f'<li data-tags="{" ".join(tags)}"><a class="t" href="{html.escape(href)}">{html.escape(p["title"])}</a>'
                   f'<span class="meta">{" · ".join(meta)}</span>{excerpt}{ext}</li>')
    if year is not None:
        out.append("</ul></div>")
    return '<div class="years">\n' + "\n".join(out) + "\n</div>"


def replace_block(page, key, inner):
    pat = re.compile(rf"(<!-- {re.escape(key)} -->\n)(.*?)(\n\s*<!-- /{re.escape(key)} -->)", re.S)
    if not pat.search(page):
        warn(f"markers for {key} not found")
        return page
    return pat.sub(lambda m: m.group(1) + inner + m.group(3), page, count=1)


def home_post(href, title, meta):
    return (f'  <a class="post" href="{html.escape(href)}"><span class="t">{html.escape(title)}</span>'
            f'<span class="meta">{meta}</span></a>')


def render_instagram():
    folder = os.path.join(ROOT, "images", "instagram")
    exts = (".jpg", ".jpeg", ".png", ".webp", ".avif")
    photos = sorted((f for f in os.listdir(folder) if f.lower().endswith(exts)), reverse=True)[:6] if os.path.isdir(folder) else []
    if not photos:
        return None
    links = {}
    lf = os.path.join(folder, "links.txt")
    if os.path.exists(lf):
        for line in open(lf, encoding="utf-8"):
            parts = line.split()
            if len(parts) >= 2 and not line.lstrip().startswith("#"):
                links[parts[0]] = parts[1]
    tiles = "".join(f'<a class="tile" href="{html.escape(links.get(p, INSTA_PROFILE))}"><img src="images/instagram/{html.escape(p)}" '
                    f'alt="Instagram photo" loading="lazy"></a>' for p in photos)
    return (f'      <div class="insta">{tiles}</div>\n'
            f'      <a class="btn ghost" style="margin-top:1rem" href="{INSTA_PROFILE}">Follow on Instagram ↗</a>')


def write_if_changed(rel, text):
    path = os.path.join(ROOT, rel)
    if open(path, encoding="utf-8").read() != text:
        open(path, "w", encoding="utf-8").write(text)
        print("updated", rel)


def main():
    global CACHE
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache")
    args = ap.parse_args()
    if args.cache:
        CACHE = args.cache
        os.makedirs(CACHE, exist_ok=True)

    posts = {p["id"]: p for p in json.load(open(DATA, encoding="utf-8"))} if os.path.exists(DATA) else {}
    template = open(TEMPLATE, encoding="utf-8").read()
    ported = read_substack(posts)
    medium_latest = collect_medium(posts)   # also marks Substack posts cross-posted to Medium
    write_substack_pages(ported, template)

    ordered = sorted(posts.values(), key=lambda p: (p["date"], p["title"]), reverse=True)
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    data = json.dumps(ordered, indent=2, ensure_ascii=False) + "\n"
    if not os.path.exists(DATA) or open(DATA, encoding="utf-8").read() != data:
        open(DATA, "w", encoding="utf-8").write(data)
        print("updated data/posts.json")

    page = open(os.path.join(ROOT, "writings.html"), encoding="utf-8").read()
    if ordered:
        page = replace_block(page, "list:all", render_filter(ordered) + "\n" + render_list(ordered, "", "", filter_here=True))
    write_if_changed("writings.html", page)
    for rel, (key, tag, _) in TAG_PAGES.items():
        page = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        items = [p for p in ordered if tag in (p.get("tags") or [])]
        if items:
            page = replace_block(page, f"list:{key}", render_list(items, "../../", "../../writings.html"))
        write_if_changed(rel, page)

    home = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    for key in SUBSTACKS:
        items = [p for p in ordered if p.get("pub") == key][:3]
        if items:
            home = replace_block(home, f"feed:{key}", "\n".join(
                home_post(p["url"], p["title"], f'{nice_date(p["date"])} · {p.get("minutes", 1)} min read') for p in items))
    if medium_latest:
        home = replace_block(home, "feed:medium", "\n".join(
            home_post(link, title, f"{nice_date(date)} · Medium ↗") for date, title, link in medium_latest[:3]))
    insta = render_instagram()
    if insta:
        home = replace_block(home, "instagram", insta)
    write_if_changed("index.html", home)


if __name__ == "__main__":
    main()
