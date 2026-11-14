"""Local preview of the wiki, rendered by GitHub's own Markdown API.

    python3 -I _source/preview.py [OUT_DIR]      (default: .preview/, git-ignored)

renders every page (and _Sidebar/_Footer) with `gh api markdown` (GFM, context grok-rs/snp), wraps each in a
wiki-like layout (title, content, sidebar, footer) styled with github-markdown-css, turns GitHub's Mermaid
placeholders into client-side Mermaid, and points the raw.githubusercontent.com asset URLs at the local assets/
folder. Serve the wiki folder (python3 -m http.server -d . 8765) and open http://localhost:8765/.preview/Home.html.
Needs the GitHub CLI (`gh`) logged in; only page text is sent to GitHub's render endpoint.
"""

from __future__ import annotations

import html
import json
import os
import pathlib
import re
import subprocess
import sys

WIKI = pathlib.Path(__file__).resolve().parents[1]
RAW = "https://raw.githubusercontent.com/wiki/grok-rs/snp/"
CSS = "https://cdnjs.cloudflare.com/ajax/libs/github-markdown-css/5.8.1/github-markdown.min.css"
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js"

MERMAID_RE = re.compile(
    r'<section class="js-render-needs-enrichment.*?<pre lang="mermaid"[^>]*>(.*?)</pre>.*?</section>', re.S
)
HREF_RE = re.compile(r'href="([^"#:]+?)(#[^"]*)?"')


def render(markdown: str, assets_prefix: str) -> str:
    payload = json.dumps({"text": markdown, "mode": "gfm", "context": "grok-rs/snp"})
    out = subprocess.run(["gh", "api", "markdown", "--input", "-"], input=payload, capture_output=True,
                         text=True, check=True)
    body = out.stdout
    body = MERMAID_RE.sub(lambda m: f'<pre class="mermaid">{m.group(1)}</pre>', body)
    body = body.replace(RAW, assets_prefix)

    def fix_href(m: re.Match[str]) -> str:
        target, anchor = m.group(1), m.group(2) or ""
        if target.startswith(("/", "..")) or "." in target.rsplit("/", 1)[-1]:
            return m.group(0)
        return f'href="{target}.html{anchor}"'

    return HREF_RE.sub(fix_href, body)


def heading_ids(body: str) -> str:
    """Give h1-h6 GitHub-style ids so in-page anchors work in the preview."""
    seen: dict[str, int] = {}

    def slug(text: str) -> str:
        text = re.sub(r"<[^>]+>", "", html.unescape(text)).strip().lower()
        text = re.sub(r"[^\w\- ]", "", text).replace(" ", "-")
        n = seen.get(text, 0)
        seen[text] = n + 1
        return text if n == 0 else f"{text}-{n}"

    return re.sub(r"<h([1-6]) dir=\"auto\">(.*?)</h\1>",
                  lambda m: f'<h{m.group(1)} id="{slug(m.group(2))}" dir="auto">{m.group(2)}</h{m.group(1)}>',
                  body, flags=re.S)


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · grok-rs/snp Wiki</title>
<link rel="stylesheet" href="{css}">
<style>
:root{{color-scheme:light dark}}
body{{margin:0;background:#fff;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}}
@media (prefers-color-scheme: dark){{body{{background:#0d1117;color:#e6edf3}} .box{{border-color:#30363d!important}} .ptitle{{border-color:#30363d!important}}}}
.wrap{{max-width:1280px;margin:0 auto;padding:24px 32px;box-sizing:border-box}}
.ptitle{{font-size:32px;font-weight:400;margin:0 0 16px;padding-bottom:8px;border-bottom:1px solid #d1d9e0}}
.cols{{display:flex;gap:24px;align-items:flex-start}} .main{{flex:1 1 75%;min-width:0}} .side{{flex:0 0 25%;min-width:0}}
.box{{border:1px solid #d1d9e0;border-radius:6px;padding:16px}}
.foot{{margin-top:16px}}
.markdown-body{{background:transparent}}
@media (max-width: 900px){{.cols{{flex-direction:column}} .side{{flex-basis:auto;width:100%}}}}
</style></head>
<body><div class="wrap"><h1 class="ptitle">{title}</h1>
<div class="cols"><div class="main"><article class="markdown-body">{body}</article>
<div class="box foot markdown-body">{footer}</div></div>
<aside class="side"><div class="box markdown-body">{sidebar}</div></aside></div></div>
<script src="{mermaid}"></script>
<script>mermaid.initialize({{startOnLoad:true, theme: matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'default'}});</script>
</body></html>
"""


def main() -> None:
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else WIKI / ".preview").resolve()
    out.mkdir(parents=True, exist_ok=True)
    prefix = os.path.relpath(WIKI, out).replace(os.sep, "/") + "/"
    sidebar = render((WIKI / "_Sidebar.md").read_text(), prefix) if (WIKI / "_Sidebar.md").exists() else ""
    footer = render((WIKI / "_Footer.md").read_text(), prefix) if (WIKI / "_Footer.md").exists() else ""
    for page in sorted(WIKI.glob("*.md")):
        if page.name.startswith("_"):
            continue
        title = page.stem.replace("-", " ")
        body = heading_ids(render(page.read_text(), prefix))
        (out / f"{page.stem}.html").write_text(
            PAGE.format(title=title, css=CSS, body=body, footer=footer, sidebar=sidebar, mermaid=MERMAID))
        print(f"rendered {page.name}")


if __name__ == "__main__":
    main()
