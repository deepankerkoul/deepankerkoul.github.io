# 02 · Adding a book note

A book note appears in up to three places: its own page, the Book Notes index, and (optionally) the homepage bookshelf. The converter below can fill in all three, or you can edit them by hand.

## Quickest way: convert your Markdown note

If the note is in Markdown or Obsidian, one command makes the page, saves the cover and lists the book:

```bash
pip install -r scripts/requirements-md.txt
```

```bash
python3 scripts/md_to_html.py book "path/to/Note.md" --vault "path/to/ObsidianVault" --list --home
```

Put the book's details in the note's front matter:

```yaml
---
title: Fault Lines
author: Raghuram G. Rajan
link: https://www.amazon.in/dp/...
cover: fault-lines.jpg
description: One or two sentences for the Book Notes card.
---
```

`--list` adds the card to the Book Notes index and `--home` adds the cover to the homepage bookshelf. Run `python3 scripts/md_to_html.py --help` for every option. In Claude Code, the **md-to-html** skill (`.claude/skills/md-to-html/`) does all of this for you: ask Claude to "turn this note into a book note".

The steps below are the manual way, and explain what the converter produces.

## 1. Add the cover

Save the cover as `images/books/<book-title>.webp` (or `.jpg`): a portrait image, about 400 px wide. Lower-case names with hyphens work best, for example `images/books/the-great-indian-novel.webp`.

## 2. Create the page

1. Copy `docs/templates/book-note.html` to `pages/book_notes/<book_title_author>.html`. Existing notes use names like `fault_lines_raghuram_rajan.html`.
2. Replace everything in CAPITALS:
   - In `<head>`: replace `BOOK TITLE`, `AUTHOR` and the file name in the `canonical` / `og:url` links.
   - In the header: replace the cover path, the title, the author, the Amazon link, and the section count and read time. For read time, allow about 230 words a minute.
3. Write the note inside `<article class="prose">` with ordinary HTML:

   | You want | Write |
   |---|---|
   | Section heading | `<h2 id="review">Review:</h2>` |
   | Sub-heading | `<h3 id="chapter-1">Chapter 1: …</h3>` |
   | Paragraph | `<p>…</p>` |
   | Bullet list | `<ul><li>…</li></ul>` (lists can nest) |
   | Quote | `<blockquote><p>…</p></blockquote>` |
   | Emphasis | `<em>…</em>`, `<strong>…</strong>` |

   Give every heading you want in the sidebar an `id`: lower-case, hyphens, no spaces.
4. **Contents sidebar** (`<aside class="toc">`): add one `<li><a href="#id">Heading text</a></li>` per heading, in page order. The highlight that follows your scrolling works automatically. For a short note with no sidebar, delete the `<aside class="toc">…</aside>` and change `<div class="note-body">` to `<div class="note-body single">`.
5. Optional boxes at the end of the article:
   - `<aside class="disclaimer">` is the standard disclaimer. Keep it or delete it.
   - `<aside class="related">` links to an essay that came from this book. Delete it if there isn't one.
   - `<div class="end-cta">` is the newsletter sign-up box.

If you write notes in Obsidian/Markdown, any Markdown-to-HTML converter (for example `pandoc note.md -o note.html`) gives you the HTML to paste into the article. Then add the `id`s to the headings.

## 3. List it on the Book Notes index

In `pages/writing/writings_BookSummaries.html`, inside `<div class="bookgrid">`, add a card where you want it to appear:

```html
<a class="bookcard" href="../book_notes/book_title_author.html">
  <img src="../../images/books/book-title.webp" alt="BOOK TITLE cover" loading="lazy">
  <div><h3>BOOK TITLE</h3><span class="label">AUTHOR</span><p>One or two sentences on the book.</p></div>
</a>
```

## 4. (Optional) Put it on the homepage

In `index.html`, find `<h2>Book Notes`. That section has two parts:

- **Bookshelf** (`<div class="shelf">`): one cover per book. Add:

  ```html
  <a class="book" href="pages/book_notes/book_title_author.html" title="BOOK TITLE"><img src="images/books/book-title.webp" alt="BOOK TITLE cover" loading="lazy"></a>
  ```

- **Short list** (`<div class="booklist">`): currently the first four books. Add or swap:

  ```html
  <a href="pages/book_notes/book_title_author.html"><span class="t">BOOK TITLE</span><span class="by">AUTHOR</span><span class="d">One sentence.</span></a>
  ```

Note the paths: the homepage is at the root, so there is no `../`.

## Editing an existing note

Open `pages/book_notes/<name>.html` and edit inside `<article class="prose">`. If you add or rename a heading, update the Contents sidebar to match.
