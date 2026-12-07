# Editing deepankerkoul.com

These notes explain how the site is put together and how to change it.

| Guide | What it covers |
|---|---|
| [01 · Standalone pages](01-standalone-pages.md) | Homepage, Curated Writings, Detailed CV, Book Notes index, category pages, menu and footer, colours |
| [02 · Book notes](02-book-notes.md) | Adding a new book note and listing it everywhere it appears |
| [03 · Blog posts](03-blog-posts.md) | Substack and Medium (automatic), hand-written posts, tags |
| [04 · Special elements](04-special-elements.md) | CV timeline, CV entries, tag filter, homepage feeds, Instagram, bookshelf, garden graph and other building blocks |
| [05 · Notes site](05-notes-site.md) | Changing the look of notes.deepankerkoul.com (Quartz) |

Templates to copy are in [`docs/templates/`](templates/).

To turn a Markdown/Obsidian note into a book note or blog post, use `scripts/md_to_html.py`, or ask Claude Code, which uses the **md-to-html** skill in `.claude/skills/`.

## How the site works

- **Every page is a plain HTML file.** No build step makes them. To change a page, edit its HTML and push. GitHub Pages publishes it within a minute or two.
- **One stylesheet** at `assets/style.css` styles every page. The colours for light and dark mode are at the top of that file.
- **One script updates content automatically:** `scripts/update_site.py`. GitHub runs it daily, and whenever you push changes to `data/posts.json`, `scripts/` or `images/instagram/`. It does three things:
  - copies new Substack posts into `writing/`;
  - records Medium posts in `data/posts.json`;
  - refreshes the post lists, the homepage "Latest writing" blocks and the Instagram card.

  It only rewrites text between **marker comments** such as `<!-- list:all -->` … `<!-- /list:all -->`. Anything you type between a pair of markers will be overwritten. Everything outside the markers is yours to edit.
- `docs/`, `scripts/` and `data/` are not published as web pages (see `_config.yml`).

## Where things live

```
index.html                     homepage
writings.html                  Curated Writings (all posts, filter by tag)
detailed_cv.html               Detailed CV (single page, with timeline)
pages/writing/
  writing_fiction.html         Fiction list (posts tagged fiction)
  writing_nonfiction.html      Non Fiction list (posts tagged non-fiction)
  writing_policy.html          Public Policy list (posts tagged society-and-policy)
  writings_BookSummaries.html  Book Notes index
pages/book_notes/*.html        one page per book note
pages/detailedCV/              old CV pages, now redirects to detailed_cv.html
  public_policy/…capstone…     capstone slides page
writing/*.html                 blog posts (Substack copies + hand-written)
data/posts.json                list of every post, with tags
images/books/                  book covers
images/writing/<slug>/         pictures used inside posts
images/instagram/              photos for the homepage Instagram card
assets/style.css               all styling
scripts/update_site.py         the automatic updater
scripts/post_template.html     page frame the updater uses for Substack posts
```

## Previewing before you push

From the repository folder:

```bash
python3 -m http.server 8000
```

Then open <http://localhost:8000>. To run the updater yourself (optional; GitHub runs it for you):

```bash
pip install -r scripts/requirements.txt
```

```bash
python3 scripts/update_site.py
```

## Page anatomy

Every page has the same frame, so you only ever edit the middle:

```html
<head> … title, description, link previews … </head>
<header class="masthead"> … logo, menu, Dark/Light button … </header>
  ← YOUR CONTENT (page-head, sections, article …)
<footer class="footer"> … social links … </footer>
<script> … dark mode and mobile menu … </script>
```

Links between pages are relative. A page in `pages/book_notes/` reaches the site root with `../../`, and a page in `writing/` with `../`. When you copy a block from one page to another at a different depth, adjust those prefixes.
