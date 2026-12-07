#!/usr/bin/env python3
"""Turn a Markdown / Obsidian note into a page for deepankerkoul.com.

    python3 scripts/md_to_html.py book NOTE.md [options]   -> pages/book_notes/<slug>.html
    python3 scripts/md_to_html.py post NOTE.md [options]   -> writing/<slug>.html + data/posts.json entry

The page frame (head, menu, footer) comes from docs/templates/book-note.html and
docs/templates/blog-post.html, so the output always matches the rest of the site.

Details for the page header come from the note's front matter (the --- block at
the top), and command-line options override them:

  book:  title, author, link (Amazon/shop URL), link_label, cover (image path),
         description (one line for the Book Notes card), disclaimer (true/false),
         related_title, related_url, related_note
  post:  title, description, date (YYYY-MM-DD), tags (list), newsletter
         (thought-bubble | reluctant-conservative | none)

Obsidian syntax handled: [[wikilinks]] (links into the notes site when the
target has a folder path, plain text otherwise), ![[image embeds]] (copied
into images/), ==highlights==, %%comments%%, > [!callouts], tag-only lines.
Sections headed "Navigation", "Contents" or "Table of Contents" are dropped
(the page builds its own contents sidebar), and a "Disclaimer" section becomes
the disclaimer box.

Needs: pip install -r scripts/requirements-md.txt
"""
import argparse
import html
import json
import math
import os
import re
import shutil
import sys
from datetime import date

try:
    import yaml
    from bs4 import BeautifulSoup
    from markdown_it import MarkdownIt
    from mdit_py_plugins.footnote import footnote_plugin
except ImportError as e:  # pragma: no cover
    sys.exit(f"Missing package ({e.name}). Run: pip install -r scripts/requirements-md.txt")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from update_site import TAGS, TAG_PAGES, nice_date, tag_links  # noqa: E402

NOTES_SITE = "https://notes.deepankerkoul.com/"
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".svg")
DROP_SECTIONS = {"navigation", "contents", "table of contents", "toc"}
DEFAULT_DISCLAIMER = """<h4>DISCLAIMER:</h4>
<i>
<p>These notes are based on my reading of the book and were originally for meant for my personal use only. As such there may inadvertently contain any biases or errors. I'd be grateful if you point out errors (if any) as well as discuss any point that you may not agree with.</p>
<p>Just to be absolutely sure, please note that I have not proof-read these notes, but simply copied them verbatim from my notes app to cut down the time taken. At the time of writing these notes were purely for personal consumption and/or further enquiry. So if you find any sentence/reference/comment to be offensive, please contact me first before "calling me out". I'll remove it if I agree with you or at the very least will try to make my case</p></i>"""
NEWSLETTERS = {
    "thought-bubble": ("Newsletter", 'Deepanker&#x27;s &quot;Thought Bubble&quot;', "https://deepanker.substack.com/",
                       "New posts go out on Substack first."),
    "reluctant-conservative": ("Public Policy Newsletter", "The Reluctant Conservative",
                               "https://reluctantconservative.substack.com/", "Book notes and policy writing, in your inbox."),
}
TAG_ALIASES = {"nonfiction": "non-fiction", "non fiction": "non-fiction", "policy": "society-and-policy",
               "society and policy": "society-and-policy", "society": "society-and-policy", "technology": "tech"}

warnings = []


def warn(msg):
    warnings.append(msg)


def slugify(text, sep="-"):
    text = re.sub(r"[^\w\s-]", "", text.lower().replace("&", "and"))
    return re.sub(r"[\s_-]+", sep, text).strip(sep)


def esc(s):
    return html.escape(str(s or ""), quote=True)


# ---------------------------------------------------------------- Obsidian -> CommonMark
def split_front_matter(text):
    m = re.match(r"\A---\s*\n(.*?)\n---\s*\n", text, re.S)
    if not m:
        return {}, text
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as e:
        warn(f"front matter could not be read ({e}); ignoring it")
        meta = {}
    return (meta if isinstance(meta, dict) else {}), text[m.end():]


def find_file(name, search_dirs):
    for d in search_dirs:
        if not d:
            continue
        direct = os.path.join(d, name)
        if os.path.isfile(direct):
            return direct
        for root, _, files in os.walk(d):
            if os.path.basename(name) in files:
                return os.path.join(root, os.path.basename(name))
    return None


def obsidian_to_markdown(text, ctx):
    """Rewrite Obsidian-only syntax outside code fences."""
    parts = re.split(r"(^```.*?^```[ \t]*$)", text, flags=re.M | re.S)
    for i in range(0, len(parts), 2):
        parts[i] = _convert_chunk(parts[i], ctx)
    return "".join(parts)


def _convert_chunk(t, ctx):
    t = re.sub(r"%%.*?%%", "", t, flags=re.S)
    t = re.sub(r"^[ \t]*(#[\w/-]+[ \t]*)+$", "", t, flags=re.M)         # lines that are only #tags


    def md_image(m):
        alt, src = m.group(1), m.group(2)
        if re.match(r"[a-z]+://", src) or src.startswith("data:"):
            return m.group(0)
        new = ctx.copy_image(urllib_unquote(src))
        return f"![{alt}]({new})" if new else ""
    t = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", md_image, t)
    def embed(m):
        target, _, size = m.group(1).partition("|")
        target = target.split("#")[0].strip()
        if not target.lower().endswith(IMAGE_EXTS):
            warn(f"embedded note ![[{target}]] can't be shown on the website; left as plain text")
            return target
        src = ctx.copy_image(target)
        return f"![{os.path.splitext(os.path.basename(target))[0]}]({src})" if src else ""
    t = re.sub(r"!\[\[([^\]]+)\]\]", embed, t)

    def wikilink(m):
        target, _, alias = m.group(1).partition("|")
        page, _, heading = target.partition("#")
        label = alias or (heading if not page else os.path.basename(page))
        if page.strip() in ("_index", "index"):
            return f"[{label}]({NOTES_SITE})"
        if "/" in page:
            url = NOTES_SITE + "/".join(p.replace(" ", "-") for p in page.split("/"))
            return f"[{label}]({url})"
        if page:
            warn(f"[[{m.group(1)}]] has no folder path, so it can't be linked to the notes site; kept as text")
        return label
    t = re.sub(r"\[\[([^\]]+)\]\]", wikilink, t)

    t = re.sub(r"==(?=\S)(.+?)(?<=\S)==", r"<mark>\1</mark>", t)
    t = re.sub(r"^([ \t]*>[ \t]*)\[!(\w+)\][+-]?[ \t]*(.*)$",
               lambda m: f"{m.group(1)}**{(m.group(3) or m.group(2).capitalize()).strip()}**\n{m.group(1).rstrip()}", t, flags=re.M)
    return t


def urllib_unquote(s):
    from urllib.parse import unquote
    return unquote(s)


# ---------------------------------------------------------------- HTML clean-up
def render(markdown_text):
    md = MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"]).use(footnote_plugin)
    return md.render(markdown_text)


def heading_level(tag):
    return int(tag.name[1]) if tag.name and re.fullmatch(r"h[1-6]", tag.name) else None


def remove_section(h):
    """Remove a heading and everything after it up to the next heading of the same or higher level."""
    level = heading_level(h)
    node = h.next_sibling
    h.decompose()
    while node is not None:
        nxt = node.next_sibling
        lv = heading_level(node) if getattr(node, "name", None) else None
        if lv is not None and lv <= level:
            break
        node.extract()
        node = nxt


def take_section(h):
    level = heading_level(h)
    out = []
    node = h.next_sibling
    while node is not None:
        nxt = node.next_sibling
        lv = heading_level(node) if getattr(node, "name", None) else None
        if lv is not None and lv <= level:
            break
        out.append(node.extract())
        node = nxt
    h.decompose()
    return "".join(str(n) for n in out).strip()


def clean_body(body_html, title):
    soup = BeautifulSoup(body_html, "html.parser")
    top = [c for c in soup.children if getattr(c, "name", None)]
    # leading H1 that repeats the title (or any first H1 when no title was given)
    if top and top[0].name == "h1" and (not title or top[0].get_text(strip=True).lower() == title.lower()):
        title = title or top[0].get_text(strip=True)
        top[0].decompose()
    # the page title is the only H1: shift headings down if the note uses # for sections
    if soup.find("h1"):
        for h in sorted(soup.find_all(re.compile(r"^h[1-5]$")), key=lambda t: -heading_level(t)):
            h.name = f"h{heading_level(h) + 1}"
    def top_headings():
        return [h for h in soup.find_all(re.compile(r"^h[1-6]$"), recursive=False)]

    def name_of(h):
        return h.get_text(" ", strip=True).strip(":").strip().lower()
    for h in top_headings():
        if h.parent is not None and name_of(h) in DROP_SECTIONS:
            warn(f'dropped the "{name_of(h)}" section (the page has its own navigation)')
            remove_section(h)
    disclaimer = None
    for h in top_headings():
        if name_of(h) == "disclaimer":
            disclaimer = f"<h4>DISCLAIMER:</h4>\n<i>\n{take_section(h)}</i>"
    # ids on headings
    used = set()
    for h in soup.find_all(re.compile(r"^h[2-6]$")):
        if not h.get_text(strip=True):
            continue
        base = slugify(h.get_text(" ", strip=True)) or "section"
        hid, n = base, 2
        while hid in used:
            hid, n = f"{base}-{n}", n + 1
        used.add(hid)
        h["id"] = hid
    for img in soup.find_all("img"):
        img["loading"] = "lazy"
        if img.get("alt") is None:
            img["alt"] = ""
    return soup, title, disclaimer


def build_toc(soup):
    """Every top-level h2 and h3, except an h2 that only groups the h3s under it
    (e.g. "Chapter-wise Notes" directly followed by "Chapter 1")."""
    items = []
    for h in soup.find_all(["h2", "h3"], recursive=False):
        if not h.get("id"):
            continue
        nxt = h.find_next_sibling(True)
        if h.name == "h2" and nxt is not None and nxt.name == "h3":
            continue
        items.append((h["id"], h.get_text(" ", strip=True).rstrip(":").strip()))
    return items


def read_minutes(soup):
    return max(1, math.ceil(len(soup.get_text(" ").split()) / 230))


# ---------------------------------------------------------------- frame from the templates
def frame(template, replacements, body_marker):
    t = open(os.path.join(ROOT, "docs", "templates", template), encoding="utf-8").read()
    start = t.index("<!-- ====")
    prefix = t[:start]
    for k, v in replacements.items():
        prefix = prefix.replace(k, v)
    return prefix, t, body_marker


class Ctx:
    def __init__(self, note_path, vault, img_dir, img_href):
        self.dirs = [os.path.dirname(os.path.abspath(note_path)), vault]
        self.img_dir, self.img_href = img_dir, img_href
        self.copied = []

    def copy_image(self, name):
        src = find_file(name, self.dirs)
        if not src:
            warn(f"image {name} not found next to the note{' or in the vault' if self.dirs[1] else ''}; "
                 "it was left out (use --vault to point at your Obsidian folder)")
            return None
        base = slugify(os.path.splitext(os.path.basename(src))[0]) + os.path.splitext(src)[1].lower()
        os.makedirs(self.img_dir, exist_ok=True)
        shutil.copyfile(src, os.path.join(self.img_dir, base))
        self.copied.append(os.path.relpath(os.path.join(self.img_dir, base), ROOT))
        return f"{self.img_href}/{base}"


def save_cover(path, slug):
    os.makedirs(os.path.join(ROOT, "images", "books"), exist_ok=True)
    try:
        from PIL import Image
        im = Image.open(path)
        if im.width > 400:
            im = im.resize((400, round(im.height * 400 / im.width)))
        out = os.path.join(ROOT, "images", "books", f"{slug}.webp")
        im.convert("RGB").save(out, "WEBP", quality=82)
    except ImportError:
        out = os.path.join(ROOT, "images", "books", slug + os.path.splitext(path)[1].lower())
        shutil.copyfile(path, out)
        warn("Pillow isn't installed, so the cover was copied as is (install Pillow to resize it to WebP)")
    return os.path.relpath(out, ROOT).replace(os.sep, "/")


def write_page(rel, page, force):
    path = os.path.join(ROOT, rel)
    if os.path.exists(path) and not force:
        sys.exit(f"{rel} already exists. Use --force to replace it.")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(page)


def insert_before_close(rel, open_marker, snippet, href):
    """Append `snippet` as the last child of the <div> that starts with `open_marker`."""
    path = os.path.join(ROOT, rel)
    page = open(path, encoding="utf-8").read()
    i = page.find(open_marker)
    if i < 0:
        warn(f"couldn't find {open_marker} in {rel}; add the entry by hand")
        return None
    depth, end = 0, None
    for m in re.finditer(r"<div\b|</div>", page[i:]):
        depth += 1 if m.group(0).startswith("<div") else -1
        if depth == 0:
            end = i + m.start()
            break
    if end is None:
        warn(f"couldn't find the end of {open_marker} in {rel}; add the entry by hand")
        return None
    if f'href="{href}"' in page[i:end]:
        return f"{rel}: already listed"
    open(path, "w", encoding="utf-8").write(page[:end] + snippet + page[end:])
    return f"{rel}: added"


# ---------------------------------------------------------------- book notes
def build_book(args, meta, body_md):
    title = args.title or meta.get("title") or ""
    soup, title, disclaimer = clean_body(render(body_md), title)
    if not title:
        sys.exit("No title: add `title:` to the front matter, a leading # heading, or --title.")
    author = args.author or meta.get("author") or ""
    if not author:
        warn("no author given (front matter `author:` or --author)")
    slug = args.slug or meta.get("slug") or slugify(f"{title} {author}", "_")
    rel = f"pages/book_notes/{slug}.html"
    link = args.link or meta.get("link") or meta.get("amazon") or meta.get("book_link")
    link_label = meta.get("link_label") or f"{title} on Amazon.in"

    cover_src = args.cover or meta.get("cover")
    cover_rel = None
    if cover_src:
        found = cover_src if os.path.isfile(cover_src) else find_file(cover_src, [os.path.dirname(os.path.abspath(args.note)), args.vault])
        if found:
            cover_rel = save_cover(found, slugify(title))
        else:
            warn(f"cover {cover_src} not found")
    else:
        existing = [f for f in os.listdir(os.path.join(ROOT, "images", "books")) if os.path.splitext(f)[0] == slugify(title)]
        if existing:
            cover_rel = f"images/books/{existing[0]}"
        else:
            warn("no cover image (front matter `cover:` or --cover); the header shows without one")

    toc = [] if args.no_toc else build_toc(soup)
    if len(toc) < 2:
        toc = []
    mins = read_minutes(soup)
    facts = []
    if toc:
        facts.append(f'<span class="label">{len(toc)} sections</span>')
    facts.append(f'<span class="label">~{mins} min read</span>')
    if link:
        facts.append(f'<a class="label" href="{esc(link)}">Book Link: {esc(link_label)} ↗</a>')
    else:
        warn("no book link (front matter `link:` or --link)")

    show_disclaimer = meta.get("disclaimer", True) is not False and not args.no_disclaimer
    disc = f'<aside class="disclaimer">{disclaimer if disclaimer else DEFAULT_DISCLAIMER}</aside>' if show_disclaimer else ""
    related = ""
    if meta.get("related_url"):
        related = (f'<aside class="related"><span class="label">Related essay</span>'
                   f'<a href="{esc(meta["related_url"])}">{esc(meta.get("related_title") or meta["related_url"])}</a>'
                   + (f'<p>{esc(meta["related_note"])}</p>' if meta.get("related_note") else "") + "</aside>")
    name, pub_title, pub_url, blurb = NEWSLETTERS["reluctant-conservative"]

    prefix, tpl, _ = frame("book-note.html", {
        "BOOK TITLE": esc(title), "AUTHOR": esc(author), "book_title_author": slug}, None)
    toc_js = tpl[tpl.index("<script>\n(function(){var links"):tpl.index('<footer class="footer">')] if toc else ""
    suffix = tpl[tpl.index('<footer class="footer">'):]
    cover_html = f'<img src="../../{cover_rel}" alt="{esc(title)} cover">' if cover_rel else "<div></div>"
    toc_html = ('<aside class="toc"><span class="label">Contents</span><ol>'
                + "".join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in toc) + "</ol></aside>") if toc else ""
    page = prefix + f"""<header class="note-head">
  {cover_html}
  <div>
    <a class="label" href="../writing/writings_BookSummaries.html" style="text-decoration:none">← Book Notes</a>
    <h1>{esc(title)}</h1>
    <p class="by">Author: {esc(author)}</p>
    <div class="facts">{''.join(facts)}</div>
  </div>
</header>
<div class="note-body{'' if toc else ' single'}">
  {toc_html}
  <article class="prose">
{str(soup).strip()}
    {related}
    {disc}
    <div class="end-cta">
      <span class="label"><b>●</b> {name}</span>
      <h3>{pub_title}</h3>
      <p>{blurb}</p>
      <form class="signup" action="{pub_url}api/v1/free?nojs=true" method="post" target="_blank">
       <input type="email" name="email" placeholder="you@example.com" aria-label="Email address" required>
       <button class="btn" type="submit">Subscribe</button>
     </form>
    </div>
  </article>
</div>
""" + toc_js + suffix
    write_page(rel, page, args.force)
    done = [f"wrote {rel}  ({len(toc)} contents entries, ~{mins} min read)"]
    if cover_rel:
        done.append(f"cover: {cover_rel}")

    desc = args.description or meta.get("description")
    if (args.list or args.home) and not desc:
        warn("no one-line `description:`, so the Book Notes card / homepage entry use a placeholder; edit it in")
        desc = f"Book notes on {title}."
    if args.list:
        card = (f'<a class="bookcard" href="../book_notes/{slug}.html">'
                + (f'<img src="../../{cover_rel}" alt="{esc(title)} cover" loading="lazy">' if cover_rel else "")
                + f'<div><h3>{esc(title)}</h3><span class="label">{esc(author)}</span><p>{esc(desc)}</p></div></a>')
        r = insert_before_close("pages/writing/writings_BookSummaries.html", '<div class="bookgrid">', card, f"../book_notes/{slug}.html")
        if r: done.append(r)
    if args.home:
        if cover_rel:
            book = (f'<a class="book" href="pages/book_notes/{slug}.html" title="{esc(title)}">'
                    f'<img src="{cover_rel}" alt="{esc(title)} cover" loading="lazy"></a>')
            r = insert_before_close("index.html", '<div class="shelf">', book, f"pages/book_notes/{slug}.html")
            if r: done.append(r + " (bookshelf)")
        else:
            warn("--home needs a cover image for the bookshelf; skipped")
    return done


# ---------------------------------------------------------------- blog posts
def build_post(args, meta, body_md):
    title = args.title or meta.get("title") or ""
    soup, title, _ = clean_body(render(body_md), title)
    if not title:
        sys.exit("No title: add `title:` to the front matter, a leading # heading, or --title.")
    slug = args.slug or meta.get("slug") or slugify(title)
    rel = f"writing/{slug}.html"
    desc = args.description or meta.get("description") or meta.get("excerpt") or ""
    if not desc:
        warn("no one-line `description:`; the post has no summary under its title")
    when = str(args.date or meta.get("date") or date.today().isoformat())[:10]
    raw = args.tags or meta.get("tags") or ["non-fiction"]
    if isinstance(raw, str):
        raw = [t.strip() for t in raw.split(",")]
    tags = []
    for t in raw:
        t = TAG_ALIASES.get(str(t).strip().lower().lstrip("#"), str(t).strip().lower().lstrip("#"))
        if t in TAGS and t not in tags:
            tags.append(t)
        elif t not in TAGS:
            warn(f'tag "{t}" is not one of the site tags ({", ".join(TAGS)}); left out')
    tags = tags or ["non-fiction"]
    back, back_label = next(((os.path.basename(p)[:-5], label) for p, (_, tag, label) in TAG_PAGES.items() if tag in tags),
                            ("writing_nonfiction", "Non Fiction"))
    mins = read_minutes(soup)
    nl = args.newsletter or meta.get("newsletter") or "thought-bubble"
    cta = ""
    if nl in NEWSLETTERS:
        _, pub_title, pub_url, _ = NEWSLETTERS[nl]
        cta = f"""<div class="end-cta">
  <span class="label"><b>●</b> Enjoyed this?</span>
  <h3>Subscribe to {pub_title}</h3>
  <p>New posts go out on Substack first.</p>
  <form class="signup" action="{pub_url}api/v1/free?nojs=true" method="post" target="_blank">
    <input type="email" name="email" placeholder="you@example.com" aria-label="Email address" required>
    <button class="btn" type="submit">Subscribe</button>
  </form>
</div>"""
    prefix, tpl, _ = frame("blog-post.html", {
        "POST TITLE": esc(title), "ONE-LINE SUMMARY": esc(desc or title), "YOUR-SLUG": slug}, None)
    suffix = tpl[tpl.index('<footer class="footer">'):]
    page = prefix + f"""<header class="page-head post-head">
  <div class="crumbs">
    <a class="label" href="../pages/writing/{back}.html">← {back_label}</a>
    <span class="label"><b>●</b> deepankerkoul.com</span>
  </div>
  <h1>{esc(title)}</h1>
  {f'<p class="dek">{esc(desc)}</p>' if desc else ''}
  <div class="facts">
    <span class="label">{nice_date(when)}</span>
    {tag_links(tags, "../writings.html")}
    <span class="label">~{mins} min read</span>
  </div>
</header>
<article class="prose" style="padding-bottom:2rem">
{str(soup).strip()}
{cta}
</article>

""" + suffix
    write_page(rel, page, args.force)
    done = [f"wrote {rel}  (~{mins} min read, tags: {', '.join(tags)})"]

    data_path = os.path.join(ROOT, "data", "posts.json")
    posts = json.load(open(data_path, encoding="utf-8"))
    entry = {"id": f"local:{slug}", "slug": slug, "title": title, "date": when, "source": "deepankerkoul.com",
             "tags": tags, "url": rel, "external": False, "excerpt": desc, "minutes": mins}
    posts = [p for p in posts if p["id"] != entry["id"]] + [entry]
    posts.sort(key=lambda p: (p["date"], p["title"]), reverse=True)
    open(data_path, "w", encoding="utf-8").write(json.dumps(posts, indent=2, ensure_ascii=False) + "\n")
    done.append("data/posts.json: entry local:" + slug)
    return done


def main():
    ap = argparse.ArgumentParser(description="Convert a Markdown/Obsidian note into a site page.")
    ap.add_argument("kind", choices=["book", "post"])
    ap.add_argument("note", help="the .md file")
    ap.add_argument("--title"); ap.add_argument("--slug", help="file name without .html")
    ap.add_argument("--description", help="one line for cards and lists")
    ap.add_argument("--vault", help="Obsidian vault folder, to find embedded images")
    ap.add_argument("--force", action="store_true", help="replace an existing page")
    b = ap.add_argument_group("book notes")
    b.add_argument("--author"); b.add_argument("--link", help="Amazon or shop URL"); b.add_argument("--cover", help="cover image file")
    b.add_argument("--list", action="store_true", help="add a card to the Book Notes index")
    b.add_argument("--home", action="store_true", help="add the cover to the homepage bookshelf")
    b.add_argument("--no-toc", action="store_true"); b.add_argument("--no-disclaimer", action="store_true")
    p = ap.add_argument_group("blog posts")
    p.add_argument("--date", help="YYYY-MM-DD"); p.add_argument("--tags", help="comma-separated, e.g. non-fiction,tech")
    p.add_argument("--newsletter", choices=["thought-bubble", "reluctant-conservative", "none"])
    args = ap.parse_args()

    meta, body = split_front_matter(open(args.note, encoding="utf-8").read())
    slug_guess = args.slug or meta.get("slug") or slugify(args.title or meta.get("title") or os.path.splitext(os.path.basename(args.note))[0])
    if args.kind == "book":
        ctx = Ctx(args.note, args.vault, os.path.join(ROOT, "images", "book_notes", slug_guess), f"../../images/book_notes/{slug_guess}")
    else:
        ctx = Ctx(args.note, args.vault, os.path.join(ROOT, "images", "writing", slug_guess), f"../images/writing/{slug_guess}")
    body = obsidian_to_markdown(body, ctx)
    done = (build_book if args.kind == "book" else build_post)(args, meta, body)
    for img in ctx.copied:
        done.append(f"image: {img}")
    print("\n".join(done))
    if warnings:
        print("\nCheck:")
        for w in dict.fromkeys(warnings):
            print("  -", w)


if __name__ == "__main__":
    main()
