# ToolsBase

**Simple Tools. Everyday Solutions.**

A collection of free, fast, privacy-friendly online tools — calculators, converters, text utilities, developer tools and more. Everything runs directly in your browser.

- **Website:** https://toolsbase.uk
- **Author:** ToolsBase Team
- **Contact:** hello@toolsbase.uk

## About

ToolsBase provides 25 browser-based utilities across calculators, converters, creative tools, text tools and developer tools. No sign-up, no uploads — your data stays in your browser.

## Tools

**Calculators (7)** — BMI, Tip, Percentage, Loan, Age & Date, CRC, Hash

**Converters (3)** — Unit, Time Zone, Number Base

**Creative (5)** — Color Picker, Password Generator, JSON ↔ CSV ↔ YAML, Random Picker, QR Code Generator

**Text (3)** — Word Counter, UUID Generator, Countdown Timer

**Developer (7)** — Regex Tester, Base64 Encoder / Decoder, Formats Converter, HTML ↔ Markdown, Text Diff, Line Sorter, JSON Viewer & Formatter

## Maintenance

Tool counts across the site are derived from the homepage tool list — never edited by hand.

After adding or removing a tool (add/remove a `.tool-row` in `index.html` and the matching tool directory), run:

```
python sync_tool_counts.py
```

This updates the meta/OG/Twitter/JSON-LD descriptions, search placeholder, FAQ count, per-category badges, the About page, the tool count above, and the tool URLs in `sitemap.xml` — all in one pass. If the homepage tool count and the number of tool directories disagree, or a tool page canonical does not match its homepage link, the script prints a warning.

## License

© 2026 ToolsBase. All rights reserved.

<!-- Deploy verification: 2026-12-02 — triggers a fresh Cloudflare Pages build with the latest main. -->
