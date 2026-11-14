"""Check the wiki's internal consistency before a push:  python3 -I _source/check_links.py

* every wiki-page link (Markdown or <a href>) names an existing page, and its #anchor an existing heading
  (GitHub's slugger: lowercase, punctuation dropped, spaces -> '-', duplicates get -1, -2 ...);
* every in-page #anchor exists;
* every raw.githubusercontent.com/wiki/grok-rs/snp/... URL names an existing file;
* no page has an H1 (GitHub prints the title) and every page ends with the navigation bar.
Exit status 1 when anything is wrong.
"""

from __future__ import annotations

import pathlib
import re
import sys

WIKI = pathlib.Path(__file__).resolve().parents[1]
RAW = "https://raw.githubusercontent.com/wiki/grok-rs/snp/"
FENCE_RE = re.compile(r"^(```|~~~).*?^\1", re.S | re.M)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$", re.M)
MD_LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HREF_RE = re.compile(r'href="([^"]+)"')
URL_RE = re.compile(re.escape(RAW) + r'([^"\s)]+)')


def strip_code(text: str) -> str:
    return FENCE_RE.sub("", text)


def slugs(markdown: str) -> set[str]:
    seen: dict[str, int] = {}
    out: set[str] = set()
    for _, raw in HEADING_RE.findall(strip_code(markdown)):
        text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", raw)
        text = re.sub(r"<[^>]+>", "", text).replace("`", "").replace("**", "")
        slug = re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        out.add(slug if n == 0 else f"{slug}-{n}")
    return out


def main() -> int:
    pages = {p.stem: p.read_text(encoding="utf-8") for p in WIKI.glob("*.md")}
    anchors = {name: slugs(text) for name, text in pages.items()}
    problems: list[str] = []
    for name, text in sorted(pages.items()):
        body = strip_code(text)
        targets = MD_LINK_RE.findall(body) + HREF_RE.findall(body)
        for target in targets:
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            page, _, anchor = target.partition("#")
            page = page or name
            if page not in pages:
                problems.append(f"{name}: link to missing page '{page}'")
            elif anchor and anchor not in anchors[page]:
                problems.append(f"{name}: link to missing anchor '{page}#{anchor}'")
        for rel in URL_RE.findall(text):
            if not (WIKI / rel).is_file():
                problems.append(f"{name}: asset URL names a missing file '{rel}'")
        if name.startswith("_"):
            continue
        if re.search(r"^# ", body, re.M):
            problems.append(f"{name}: has an H1 (GitHub prints the page title)")
        if "Home</a>" not in text.rstrip()[-400:] and name != "Home":
            problems.append(f"{name}: no navigation bar at the end")
    for p in problems:
        print(p)
    print(f"{len(pages)} pages checked, {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
