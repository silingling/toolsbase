#!/usr/bin/env python3
"""Submit toolsbase.uk URLs to the IndexNow API.

Usage:
    python submit_indexnow.py                 # every URL in sitemap.xml
    python submit_indexnow.py --dry-run       # print payload, no POST
    python submit_indexnow.py <url> [<url>]   # submit only given URLs

The API key is auto-detected: a root-level .txt file whose name (without
.txt) equals its content, 8-128 chars of [A-Za-z0-9-].
Stdlib only, so it runs in GitHub Actions without extra dependencies.
"""

import argparse
import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = os.path.dirname(os.path.abspath(__file__))
SITEMAP = os.path.join(ROOT, "sitemap.xml")
ENDPOINT = "https://api.indexnow.org/indexnow"
ALLOWED = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-")


def read_sitemap_urls():
    with open(SITEMAP, encoding="utf-8") as f:
        xml = f.read()
    seen, out = set(), []
    for url in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", xml):
        url = url.strip()
        if url and url not in seen:
            seen.add(url)
            out.append(url)
    return out


def detect_key():
    for name in sorted(os.listdir(ROOT)):
        if not name.endswith(".txt"):
            continue
        key = name[:-4]
        if not (8 <= len(key) <= 128) or not set(key) <= ALLOWED:
            continue
        try:
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                if f.read().strip() != key:
                    continue
        except (OSError, UnicodeDecodeError):
            continue
        return key
    raise RuntimeError("No valid IndexNow key file found in repo root")


def main():
    ap = argparse.ArgumentParser(description="Submit URLs to IndexNow")
    ap.add_argument("urls", nargs="*", help="explicit URLs (default: all sitemap URLs)")
    ap.add_argument("--dry-run", action="store_true", help="print payload without POST")
    ap.add_argument("--endpoint", default=ENDPOINT, help="override API endpoint")
    args = ap.parse_args()

    urls = args.urls or read_sitemap_urls()
    if not urls or len(urls) > 10000:
        print(f"ERROR: URL count out of range ({len(urls)})", file=sys.stderr)
        return 1

    key = detect_key()
    host = urlparse(urls[0]).netloc
    payload = {
        "host": host,
        "key": key,
        "keyLocation": f"https://{host}/{key}.txt",
        "urlList": urls,
    }
    print(f"IndexNow: {len(urls)} URL(s), host={host}, key={key}", flush=True)

    if args.dry_run:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    req = Request(
        args.endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "toolsbase-indexnow/1.0",
        },
        method="POST",
    )
    try:
        with urlopen(req, timeout=45) as resp:
            status, body = resp.status, resp.read().decode("utf-8", "replace")
    except HTTPError as e:
        status, body = e.code, e.read().decode("utf-8", "replace")
    except URLError as e:
        print(f"ERROR: network failure: {e}", file=sys.stderr)
        return 1

    if status in (200, 202):
        print(f"OK: IndexNow accepted {len(urls)} URL(s) (HTTP {status})", flush=True)
        return 0
    if status == 429:
        print("WARN: IndexNow rate limited (HTTP 429); skipping", file=sys.stderr)
        return 0
    print(f"FAIL: HTTP {status}: {body[:500]}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
