"""Shared helpers for the snp wiki's SVG generators.

Every generator in this directory imports this module, builds its SVG as a string per theme, and writes it with
`write()`. Regenerate everything with:  python3 -I _source/gen/build_all.py

Rules (see _source/STYLE.txt): no scripts, no external resources, no <foreignObject>; CSS animations only; the
static (un-animated) state of every element is its final state, and `prefers-reduced-motion: reduce` disables all
animation; every SVG has role="img", a <title> and a <desc>.
"""

from __future__ import annotations

import html
import pathlib
import shutil
import subprocess

WIKI = pathlib.Path(__file__).resolve().parents[2]
ASSETS = WIKI / "assets"
RAW_BASE = "https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/"

FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

# Brand palette, taken from the pixel-art logo (docs/assets/src/pixel_logo.py): night-sky indigo, lavender text,
# the gold light of the wizard's staff, the guard-green of the healthy server, red for blocked problems.
PALETTES: dict[str, dict[str, str]] = {
    "dark": {
        "canvas": "#14122a",      # card background (sits on GitHub dark #0d1117)
        "canvas2": "#1c1a3a",     # raised surface: rows, lanes, panels
        "border": "#2f2b5a",
        "grid": "#29254f",
        "text": "#ecebf7",
        "text2": "#aaa3d8",
        "muted": "#8a84c4",
        "accent": "#f2c14e",      # snp / the staff light: the hero series
        "accent_text": "#f2c14e",
        "accent_soft": "#3b3220",
        "compare": "#8a84c4",     # pre-commit (the reference series)
        "compare2": "#5fd7e7",    # prek / a third series
        "success": "#5cf07a",
        "success_bg": "#1f8a3c",  # terminal "Passed" background (ANSI 42)
        "danger": "#ff6b6b",
        "danger_bg": "#c9302c",   # terminal "Failed" background (ANSI 41)
        "warning": "#f2c14e",
        "info": "#5fd7e7",
        "orange": "#ff8a55",
        "shadow": "#000000",
    },
    "light": {
        "canvas": "#fbfaff",      # card background (sits on GitHub light #ffffff)
        "canvas2": "#f1effb",
        "border": "#dcd8f0",
        "grid": "#e6e3f5",
        "text": "#1a1730",
        "text2": "#4c4782",
        "muted": "#625c8f",
        "accent": "#e0a210",      # fills; bars get a 1px `accent_text` stroke for 3:1 contrast
        "accent_text": "#7a5200",
        "accent_soft": "#fdf1d3",
        "compare": "#7d76bd",
        "compare2": "#0a7d91",
        "success": "#1a7f37",
        "success_bg": "#1f8a3c",
        "danger": "#cf222e",
        "danger_bg": "#c9302c",
        "warning": "#9a6700",
        "info": "#0a7d91",
        "orange": "#c4471b",
        "shadow": "#1a1730",
    },
}

# Terminals are always dark (in both GitHub themes), so terminal SVGs exist in one variant.
TERMINAL = {
    "bg": "#14122a",
    "titlebar": "#1c1a3a",
    "border": "#2f2b5a",
    "text": "#ecebf7",
    "dim": "#8a84c4",
    "prompt": "#f2c14e",
    "path": "#5fd7e7",
    "green_bg": "#1f8a3c",   # ANSI 42: "Passed"
    "red_bg": "#c9302c",     # ANSI 41: "Failed"
    "yellow_bg": "#d4a72c",  # ANSI 43;30: "Skipped" (black text)
    "turq_bg": "#2aa6b8",    # ANSI 46;30: "(no files to check)" (black text)
    "dots": ("#ff5f57", "#febc2e", "#28c840"),
}

REDUCED_MOTION_CSS = (
    "@media (prefers-reduced-motion: reduce){*,*::before,*::after{"
    "animation:none!important;transition:none!important}}"
)


def esc(text: str) -> str:
    """Escape text for SVG character data and attribute values."""
    return html.escape(text, quote=True)


def svg_open(width: int, height: int, title: str, desc: str, *, ident: str) -> str:
    """The opening <svg> tag with accessible name and description. `ident` must be unique per asset."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="{ident}-t {ident}-d">'
        f'<title id="{ident}-t">{esc(title)}</title><desc id="{ident}-d">{esc(desc)}</desc>'
    )


def style_block(css: str) -> str:
    """A <style> element; always appends the reduced-motion rule."""
    return f"<style>{css}{REDUCED_MOTION_CSS}</style>"


def write(name: str, svg: str, theme: str | None = None) -> pathlib.Path:
    """Write assets/<name>-<theme>.svg (or assets/<name>.svg when theme is None) and return the path."""
    ASSETS.mkdir(parents=True, exist_ok=True)
    path = ASSETS / (f"{name}-{theme}.svg" if theme else f"{name}.svg")
    path.write_text(svg, encoding="utf-8")
    return path


def picture(name: str, alt: str, width: int) -> str:
    """The Markdown/HTML snippet that embeds a themed asset in a wiki page."""
    return (
        "<picture>\n"
        f'  <source media="(prefers-color-scheme: dark)" srcset="{RAW_BASE}{name}-dark.svg">\n'
        f'  <source media="(prefers-color-scheme: light)" srcset="{RAW_BASE}{name}-light.svg">\n'
        f'  <img alt="{esc(alt)}" src="{RAW_BASE}{name}-light.svg" width="{width}">\n'
        "</picture>"
    )


def render_png(svg_path: pathlib.Path, png_path: pathlib.Path, width: int, height: int, ms: int = 30000,
               reduced_motion: bool = False) -> pathlib.Path:
    """Screenshot an SVG with headless Chrome after `ms` of virtual time (QA only; never commit the PNGs).

    Use several `ms` values to inspect animation frames, and reduced_motion=True to check the static state.
    """
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if chrome is None:
        raise RuntimeError("google-chrome not found")
    png_path.parent.mkdir(parents=True, exist_ok=True)
    args = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--screenshot={png_path}",
            f"--window-size={width},{height}", f"--virtual-time-budget={ms}", "--default-background-color=00000000"]
    if reduced_motion:
        args.append("--force-prefers-reduced-motion")
    subprocess.run([*args, svg_path.as_uri()], check=True, capture_output=True, timeout=120)
    return png_path
