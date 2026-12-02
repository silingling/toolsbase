#!/usr/bin/env python3
"""
sync_tool_counts.py — derive every tool-count number on the site from one source of truth.

Source of truth: the .tool-row entries on the homepage (index.html).
Run this after adding or removing a tool:

    python sync_tool_counts.py

It rewrites, in one pass:
  index.html   meta/OG/Twitter/JSON-LD descriptions, search placeholder,
               FAQ count, and the per-category "NN TOOLS" badges
  about.html   "N free tools" and "across M categories"
  README.md    "N browser-based utilities"
  sitemap.xml  one <url> entry per homepage tool href (static pages kept)

It also cross-checks the number of tool directories on disk, and warns when a
tool page canonical does not match its homepage href.
"""
import datetime
import os
import re
import sys
from urllib.parse import urljoin

ROOT = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(ROOT, "index.html")
ABOUT = os.path.join(ROOT, "about.html")
README = os.path.join(ROOT, "README.md")
SITEMAP = os.path.join(ROOT, "sitemap.xml")
SITE = "https://toolsbase.uk"
STATIC_LOCS = [
    SITE + "/",
    SITE + "/about.html",
    SITE + "/privacy.html",
    SITE + "/terms.html",
]


def read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


# --- 1. Parse the source of truth -------------------------------------------
html = read(INDEX)
GROUP_RE = re.compile(
    r'(<section class="group" data-group="([^"]+)">)(.*?)(</section>)', re.S
)
groups = list(GROUP_RE.finditer(html))
if not groups:
    sys.exit("ERROR: no .group sections found in index.html")

total = 0
per_group = []
for m in groups:
    count = len(re.findall(r'class="tool-row"', m.group(3)))
    per_group.append((m.group(2), count))
    total += count

# --- 2. Cross-check against tool directories on disk -----------------------
# quiz/ is a standalone page, not a tool; exclude it.
dirs = [
    d for d in os.listdir(ROOT)
    if os.path.isfile(os.path.join(ROOT, d, "index.html")) and d != "quiz"
]
mismatch = ""
if len(dirs) != total:
    mismatch = (
        "WARNING: homepage tool rows (%d) != tool directories (%d). "
        "Make sure a new tool is both added to index.html and present as a directory.\n"
        % (total, len(dirs))
    )

# --- 3. Rewrite index.html ---------------------------------------------------
new = html
new, n_meta = re.subn(r"\b\d+(?= free online tools\b)", str(total), new)
new = re.subn(r"(Search )\d+( tools)", r"\g<1>" + str(total) + r"\g<2>", new)[0]
new = re.subn(
    r'(<span id="faqToolCount">)\d+(</span>)',
    r"\g<1>" + str(total) + r"\g<2>", new,
)[0]


def fix_group(m):
    body = m.group(3)
    count = len(re.findall(r'class="tool-row"', body))
    body = re.subn(
        r'(<span class="count">)\d+( TOOLS</span>)',
        r"\g<1>%02d\g<2>" % count,
        body,
    )[0]
    return m.group(1) + body + m.group(4)


new = GROUP_RE.sub(fix_group, new)

# --- 4. Rewrite about.html ---------------------------------------------------
about = read(ABOUT)
about = re.subn(
    r"(<strong>)\d+( free tools</strong>)",
    r"\g<1>" + str(total) + r"\g<2>", about,
)[0]
about = re.subn(
    r"(across )\d+( categories)",
    r"\g<1>" + str(len(per_group)) + r"\g<2>", about,
)[0]

# --- 5. Rewrite README.md ----------------------------------------------------
readme = read(README)
readme = re.subn(
    r"(ToolsBase provides )\d+\+?( browser-based utilities)",
    r"\g<1>" + str(total) + r"\g<2>", readme,
)[0]

# --- 5b. Rewrite sitemap.xml from the homepage tool hrefs --------------------
sm = read(SITEMAP)
nl = "\r\n" if "\r\n" in sm else "\n"
ENTRY_RE = re.compile(r"  <url>\s*<loc>([^<]+)</loc>.*?</url>", re.S)
entries = {}
for m in ENTRY_RE.finditer(sm):
    entries[m.group(1)] = m.group(0).rstrip()

hrefs = re.findall(r'<a class="name" href="([^"]+)">', html, re.S)
tool_locs = [urljoin(SITE + "/", href) for href in hrefs]

# Warn if a tool page canonical disagrees with its homepage href.
canon_warn = []
for href, loc in zip(hrefs, tool_locs):
    slug = href.strip("/").split("/")[-1]
    page = os.path.join(ROOT, slug, "index.html")
    if not os.path.isfile(page):
        continue
    c = re.findall(r'<link rel="canonical" href="([^"]+)', read(page))
    if c and c[0] != loc:
        canon_warn.append("%s: canonical %s != homepage %s" % (slug, c[0], loc))

today = datetime.date.today().isoformat()


def new_entry(loc):
    return nl.join([
        "  <url>",
        "    <loc>%s</loc>" % loc,
        "    <lastmod>%s</lastmod>" % today,
        "    <changefreq>monthly</changefreq>",
        "    <priority>0.8</priority>",
        "  </url>",
    ])


known = set(STATIC_LOCS) | set(tool_locs)
blocks = [entries[l] for l in STATIC_LOCS if l in entries]
blocks += [entries.get(loc) or new_entry(loc) for loc in tool_locs]
# Keep unknown static pages; drop tool URLs that no longer exist on the homepage.
extra = [
    entries[l] for l in entries
    if l not in known and not (l.endswith("/") and l != SITE + "/")
]
blocks += extra
new_sm = re.sub(
    r"(<urlset[^>]*>).*?(</urlset>)",
    lambda m: m.group(1) + nl + nl.join(blocks) + nl + m.group(2),
    sm, count=1, flags=re.S,
)

# --- 6. Persist only when changed -------------------------------------------
changed = []
if new != html:
    write(INDEX, new)
    changed.append("index.html")
if about != read(ABOUT):
    write(ABOUT, about)
    changed.append("about.html")
if readme != read(README):
    write(README, readme)
    changed.append("README.md")
if new_sm != sm:
    write(SITEMAP, new_sm)
    changed.append("sitemap.xml")

# --- 7. Report ---------------------------------------------------------------
print("Homepage tool rows : %d" % total)
print("Categories         : " + ", ".join("%s=%d" % g for g in per_group))
print("Tool directories   : %d" % len(dirs))
print("Description fields : %d replaced" % n_meta)
print("Sitemap tool URLs  : %d (was %d)" % (len(tool_locs), len(entries) - len(STATIC_LOCS)))
if mismatch:
    sys.stdout.write(mismatch)
for w in canon_warn:
    print("WARNING: " + w)
print("Updated            : " + (", ".join(changed) if changed else "none (already in sync)"))
