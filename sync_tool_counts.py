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

It also cross-checks the number of tool directories on disk and warns on mismatch.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
INDEX = os.path.join(ROOT, "index.html")
ABOUT = os.path.join(ROOT, "about.html")
README = os.path.join(ROOT, "README.md")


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

# --- 7. Report ---------------------------------------------------------------
print("Homepage tool rows : %d" % total)
print("Categories         : " + ", ".join("%s=%d" % g for g in per_group))
print("Tool directories   : %d" % len(dirs))
print("Description fields : %d replaced" % n_meta)
if mismatch:
    sys.stdout.write(mismatch)
print("Updated            : " + (", ".join(changed) if changed else "none (already in sync)"))
