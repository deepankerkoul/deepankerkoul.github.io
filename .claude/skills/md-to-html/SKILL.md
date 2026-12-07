---
name: md-to-html
description: Convert a Markdown or Obsidian note into a page for deepankerkoul.com — a book note (pages/book_notes/, with cover, contents sidebar, disclaimer and Book Notes listing) or a hand-written blog post (writing/, with tags and a data/posts.json entry). Use whenever the user wants to publish, add, convert or port a .md note, Obsidian note, book summary or essay to the website, even if they don't say "HTML".
---

# Markdown / Obsidian note → site page

The converter is `scripts/md_to_html.py`. It takes the page frame from `docs/templates/`, so its output matches every other page. Do not hand-write the page HTML. Run the script, then review what it made.

## 1. Set up (once per machine)

```bash
pip install -r scripts/requirements-md.txt
```

## 2. Decide which kind of page

- **Book note**: notes or a summary of one book → `book`.
- **Blog post**: an essay, story or article written only for this site → `post`. Posts that are already on Substack or Medium are imported automatically by `scripts/update_site.py`. Don't convert those; tell the user.

## 3. Check the note's details

Read the note. Details come from its front matter (the `---` block at the top), and command-line options override them. Collect anything missing **before** running the script. Ask the user only for what you can't find in the note.

**Book note**

| Key | Needed? | Notes |
|---|---|---|
| `title` | yes | or a leading `# Title` line |
| `author` | yes | |
| `link` | yes | Amazon or shop URL; `link_label` overrides the text ("<title> on Amazon.in") |
| `cover` | strongly | image file next to the note or in the vault. If missing and `images/books/<title-slug>.*` exists, that file is used |
| `description` | for `--list` / `--home` | one or two sentences for the Book Notes card |
| `related_title`, `related_url`, `related_note` | optional | the "Related essay" box; `related_url` is relative to the page, e.g. `../../writing/<slug>.html` |
| `disclaimer: false` | optional | hides the standard disclaimer; a `## Disclaimer` section in the note replaces the standard text |

**Blog post**

| Key | Needed? | Notes |
|---|---|---|
| `title` | yes | |
| `description` | yes | one line, shown under the title and in lists |
| `date` | yes | `YYYY-MM-DD` (default: today) |
| `tags` | yes | any of `fiction`, `non-fiction`, `tech`, `society-and-policy`. Aliases like `policy` or `nonfiction` are accepted. Suggest tags from the content if none are given, and confirm with the user |
| `newsletter` | optional | `thought-bubble` (default), `reluctant-conservative` or `none`: the sign-up box at the end |

Pass missing values as options rather than editing the user's note: `--title`, `--author`, `--link`, `--cover`, `--description`, `--date`, `--tags non-fiction,tech`, `--newsletter`, `--slug`.

## 4. Run it

```bash
# book note: also list it on the Book Notes index (--list) and the homepage bookshelf (--home)
python3 scripts/md_to_html.py book "path/to/Note.md" --vault "path/to/ObsidianVault" --list --home

# blog post (also adds the data/posts.json entry)
python3 scripts/md_to_html.py post "path/to/Essay.md" --vault "path/to/ObsidianVault"
```

- `--vault` lets the script find `![[embedded images]]` and the cover anywhere in the vault. Images are copied into `images/book_notes/<slug>/` or `images/writing/<slug>/`, and covers are resized to `images/books/<title-slug>.webp`.
- The script refuses to overwrite an existing page. Use `--force` only when the user wants to replace it, and tell them their manual edits to that page will be lost.
- Only add `--home` if the user wants it on the homepage. The bookshelf shows every cover, so ask if unsure.

## 5. Review the output

1. **Read the "Check:" list** the script prints and deal with each item:
   - a wikilink with no folder path is kept as plain text: offer the full notes-site path if the user wants a link;
   - an image that wasn't found: ask for it or for `--vault`;
   - a missing cover, link or description.
2. **Contents sidebar.** Every `##`/`###` heading is listed, except a `##` that only groups the `###`s directly under it (like "Chapter-wise Notes"). If the note used `#` for sections, all headings were shifted down one level. Check the list reads sensibly. With fewer than two entries the page uses the single-column layout.
3. **Leftovers.** Search the page for `[[`, `==`, `%%`, `![[` or `[!`. Each should be gone. Callouts become a blockquote with a bold title, and `==text==` becomes a soft highlight.
4. **Preview.** From the repo, run `python3 -m http.server 8000`, then open the page and screenshot it (light and dark) to confirm the layout.
5. **Blog posts only:** run `python3 scripts/update_site.py` so the post appears on Curated Writings and the tag pages. Otherwise GitHub runs it when `data/posts.json` is pushed.

## 6. Finish

Tell the user which files were created or changed: the page, the images, and the `writings_BookSummaries.html` / `index.html` / `data/posts.json` edits. Commit or push only if they ask.

## What the script handles (for reference)

| Obsidian | Becomes |
|---|---|
| front matter | page header details (not shown as text) |
| `# Title` matching the title | removed (the header shows it) |
| `[[folder/Note\|Alias]]` | link to `https://notes.deepankerkoul.com/folder/Note` |
| `[[Note]]` (no folder) | plain text (warning) |
| `[[_index\|…]]` | link to the notes homepage |
| `![[image.png]]`, `![](image.png)` | image copied into `images/`, lazy-loaded |
| `![[Other note]]` | plain text (warning) |
| `==highlight==` | `<mark>` |
| `%% comment %%` | removed |
| `> [!quote] Title` | blockquote with bold title |
| lines of only `#tags` | removed |
| `## Navigation` / `## Contents` sections | removed |
| `## Disclaimer` section | the disclaimer box |
| tables, footnotes, ~~strike~~, nested and tab-indented lists, headings inside list items | standard HTML |

Markdown is parsed as CommonMark, the same rules Obsidian follows, so lists don't need a blank line before them.
