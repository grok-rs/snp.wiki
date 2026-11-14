"""perf-chart-{light,dark}.svg: snp vs pre-commit median wall time on all CI benchmark scenarios (log scale).

Reads _source/bench-ci.json (GitHub Actions bench.yml run). Horizontal grouped bars, one row per scenario in id
order, pre-commit (`compare`) above snp (`accent`), value labels at the bar ends, the speed-up in a right-hand
column (the one scenario where snp is slower is shown in `danger` with the word "slower"). Bars grow from a common
0.5 ms baseline, staggered per row; labels fade in after their bar. Plays once; reduced motion shows the final chart.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import svgkit  # noqa: E402

import json  # noqa: E402
import math  # noqa: E402
import re  # noqa: E402

NAME = "perf-chart"
DATA = svgkit.WIKI / "_source" / "bench-ci.json"

# Short human names for the scenario ids (definitions: bench/README.md in the snp repository).
SHORT = {
    "B1": "--version",
    "B2": "1 hook, nothing staged",
    "B3": "10 hooks, nothing staged",
    "B4": "50k files, 1 hook",
    "B5": "50k files + type filters",
    "B6": "13 pre-commit-hooks, warm",
    "B7": "same, cold store",
    "B8": "10 MiB unstaged stash",
    "B9": "git commit via hook",
    "B10": "validate 1 000 hooks",
    "B11": "gc 500 repos",
    "B12u": "20k Unicode paths",
}

# ---- geometry ---------------------------------------------------------------------------------------------------
W = 880
PAD = 24
X_ID = PAD                 # scenario id column
X_NAME = 65                # scenario name column
X0 = 276                   # bar baseline (BASE_MS)
BASE_MS = 0.5
DECADE = 118.0             # px per decade of the log axis
TICKS = (1, 10, 100, 1000)
X_RIGHT = W - PAD          # right edge of the speed-up column
X_RATIO = X_RIGHT - 54     # speed-up numbers end here (aligned); "faster"/"slower" follows
ROW_TOP = 128              # top of the first row band
ROW_H = 40
BAR_H = 12
BAR_GAP = 3
RADIUS = 4

# ---- animation (seconds) ----------------------------------------------------------------------------------------
T_START = 0.4              # first row starts growing
T_STAGGER = 0.06           # per row
T_GROW = 1.2               # each bar
T_VALUE = 0.75             # value labels start this long after their row starts (bar ~98% grown)
T_RATIO = 0.95             # speed-up label start after its row starts
T_FADE = 0.45


def x_of(ms: float) -> float:
    return X0 + DECADE * (math.log10(ms) - math.log10(BASE_MS))


def fmt_ms(ms: float) -> str:
    if ms >= 1000:
        return f"{ms / 1000:.1f} s"
    if ms >= 10:
        return f"{ms:.0f} ms"
    if ms >= 1:
        return f"{ms:.1f} ms"
    return f"{ms:.2f} ms"


def fmt_ratio(r: float) -> str:
    if r >= 10:
        return f"{r:.0f}×"
    if r >= 1:
        return f"{r:.1f}×"
    return f"{1 / r:.2f}×"  # slower: show how many times slower (the word "slower" follows)


def fmt_tick(ms: int) -> str:
    return f"{ms // 1000} s" if ms >= 1000 else f"{ms} ms"


# Rough advance widths (em) of a system sans; used only to place the legend and to keep labels apart.
_NARROW = set("il.,:;!|'1 ")
_WIDE = set("mwMW×%")


def text_w(s: str, size: float, bold: bool = False) -> float:
    em = 0.0
    for ch in s:
        if ch in _NARROW:
            em += 0.30
        elif ch in _WIDE:
            em += 0.80
        elif ch.isupper():
            em += 0.66
        else:
            em += 0.56
    return em * size * (1.05 if bold else 1.0)


def bar_path(x: float, y: float, w: float, h: float) -> str:
    """A bar square at the baseline with a rounded data end."""
    r = min(RADIUS, w / 2, h / 2)
    return (f"M{x:.1f} {y:.1f}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}"
            f"a{r} {r} 0 0 1 {-r} {r}h{-(w - r):.1f}z")


def load() -> dict:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    rows = []
    for s in data["scenarios"]:
        pc = s["pre-commit"]["median_ms"]
        snp = s["snp"]["median_ms"]
        rows.append({"id": s["id"], "name": SHORT[s["id"]], "pc": pc, "snp": snp, "ratio": pc / snp})
    m = re.search(r"pre-commit (\S+)", data["tools"]["pre-commit"])
    return {
        "rows": rows,
        "pc_version": m.group(1) if m else "",
        "commit": data["commit"][:10],
        "date": data["date"],
    }


def build(theme: str, d: dict) -> str:
    p = svgkit.PALETTES[theme]
    rows = d["rows"]
    n = len(rows)
    plot_bottom = ROW_TOP + n * ROW_H
    foot_y = plot_bottom + 32
    H = foot_y + 22

    faster = [r for r in rows if r["ratio"] >= 1]
    slower = [r for r in rows if r["ratio"] < 1]
    lo = min(r["ratio"] for r in faster)
    hi = max(r["ratio"] for r in faster)
    subtitle = (f"snp is faster in {len(faster)} of {n} scenarios ({fmt_ratio(lo)} to {fmt_ratio(hi)})"
                + (" and slower in " + ", ".join(f"{r['id']} ({fmt_ratio(r['ratio'])})" for r in slower)
                   if slower else "")
                + f". Bars start at {BASE_MS:g} ms.")
    title = f"snp vs pre-commit {d['pc_version']} — median wall time (log scale, lower is better)"

    desc_rows = "; ".join(
        f"{r['id']} {r['name']}: pre-commit {fmt_ms(r['pc'])}, snp {fmt_ms(r['snp'])}, "
        + (f"{fmt_ratio(r['ratio'])} faster" if r["ratio"] >= 1 else f"{fmt_ratio(r['ratio'])} slower")
        for r in rows)
    desc = (f"Horizontal bar chart. {subtitle} Per scenario: {desc_rows}. "
            f"GitHub Actions ubuntu runner, hyperfine, commit {d['commit']}, {d['date']}.")

    accent_stroke = (f"stroke:{p['accent_text']};stroke-width:1px;vector-effect:non-scaling-stroke"
                     if theme == "light" else "")
    css = (
        f"text{{font-family:{svgkit.FONT_SANS};fill:{p['text']}}}"
        f".t{{font-size:17px;font-weight:600}}"
        f".st{{font-size:14px;fill:{p['text2']}}}"
        f".ax{{font-size:13px;fill:{p['muted']};font-variant-numeric:tabular-nums}}"
        f".lg{{font-size:13px;fill:{p['text2']}}}"
        f".id{{font-size:13px;fill:{p['muted']}}}"
        f".nm{{font-size:14px}}"
        # Value labels sit across gridlines: a halo in the row's background keeps the lines out of the glyphs.
        f".v{{font-size:13px;font-variant-numeric:tabular-nums;paint-order:stroke;stroke:{p['canvas']};"
        f"stroke-width:4px;stroke-linejoin:round}}"
        f".v.z{{stroke:{p['canvas2']}}}"
        f".sn{{font-size:13px;fill:{p['text2']};font-weight:600}}"
        f".rt{{font-size:14px;font-variant-numeric:tabular-nums}}"
        f".rn{{font-weight:700;fill:{p['accent_text']}}}"
        f".rw{{fill:{p['text2']}}}"
        f".bad,.bad .rn,.bad .rw{{fill:{p['danger']}}}"
        f".ft{{font-size:13px;fill:{p['muted']}}}"
        f".g{{stroke:{p['border']};stroke-width:1}}"
        f".base{{stroke:{p['muted']};stroke-width:1;stroke-opacity:.55}}"
        f".zb{{fill:{p['canvas2']}}}"
        f".pc{{fill:{p['compare']}}}"
        f".sp{{fill:{p['accent']};{accent_stroke}}}"
        f".bar{{transform-box:fill-box;transform-origin:0 50%;"
        f"animation:grow {T_GROW}s cubic-bezier(.16,1,.3,1) both}}"
        f".fd{{animation:fade {T_FADE}s ease-out both}}"
        f"@keyframes grow{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}"
        f"@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}"
    )

    out = [svgkit.svg_open(W, H, title, desc, ident=f"perfchart-{theme}"), svgkit.style_block(css)]
    out.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{p["canvas"]}" '
               f'stroke="{p["border"]}"/>')
    out.append(f'<text class="t" x="{PAD}" y="{PAD + 18}">{svgkit.esc(title)}</text>')
    out.append(f'<text class="st" x="{PAD}" y="{PAD + 44}">{svgkit.esc(subtitle)}</text>')

    # Header row: legend over the label column, tick labels over the plot, the speed-up column header.
    hy = ROW_TOP - 14
    sw, sh = 18, 10
    lx = X_ID
    for cls, label in (("pc", f"pre-commit {d['pc_version']}"), ("sp", "snp")):
        out.append(f'<path class="{cls}" d="{bar_path(lx, hy - 9.5, sw, sh)}"/>')
        out.append(f'<text class="lg" x="{lx + sw + 6}" y="{hy}">{svgkit.esc(label)}</text>')
        lx += sw + 6 + text_w(label, 13) + 18
    for t in TICKS:
        out.append(f'<text class="ax" x="{x_of(t):.1f}" y="{hy}" text-anchor="middle">{fmt_tick(t)}</text>')
    # The speed-up column is right-aligned numbers plus a word; centre its header over that whole block.
    col_l = X_RATIO - max(text_w(fmt_ratio(r["ratio"]), 14, bold=True) for r in rows)
    col_r = X_RATIO + 5 + max(text_w("slower" if r["ratio"] < 1 else "faster", 14) for r in rows)
    out.append(f'<text class="ax" x="{(col_l + col_r) / 2:.1f}" y="{hy}" text-anchor="middle">snp speed-up</text>')

    # Zebra bands, then gridlines and the baseline under the bars.
    for i in range(1, n, 2):
        out.append(f'<rect class="zb" x="12" y="{ROW_TOP + i * ROW_H}" width="{W - 24}" height="{ROW_H}" rx="6"/>')
    gy0, gy1 = ROW_TOP - 4, plot_bottom
    for t in TICKS:
        out.append(f'<line class="g" x1="{x_of(t):.1f}" y1="{gy0}" x2="{x_of(t):.1f}" y2="{gy1}"/>')
    out.append(f'<line class="base" x1="{X0}" y1="{gy0}" x2="{X0}" y2="{gy1}"/>')

    # Rows.
    for i, r in enumerate(rows):
        top = ROW_TOP + i * ROW_H
        mid = top + ROW_H / 2
        y_pc = mid - BAR_GAP / 2 - BAR_H
        y_sp = mid + BAR_GAP / 2
        t0 = T_START + i * T_STAGGER
        out.append(f'<text class="id" x="{X_ID}" y="{mid + 4.5:.1f}">{svgkit.esc(r["id"])}</text>')
        out.append(f'<text class="nm" x="{X_NAME}" y="{mid + 5:.1f}">{svgkit.esc(r["name"])}</text>')
        for cls, ms, y, series in (("pc", r["pc"], y_pc, "pre-commit"), ("sp", r["snp"], y_sp, "snp")):
            xe = x_of(ms)
            out.append(f'<path class="bar {cls}" d="{bar_path(X0, y, xe - X0, BAR_H)}" '
                       f'style="animation-delay:{t0:.2f}s"/>')
            label = svgkit.esc(fmt_ms(ms))
            if i == 0:  # direct series labels on the first row instead of a legend-only key
                label += f'<tspan class="sn" dx="8">{svgkit.esc(series)}</tspan>'
            out.append(f'<text class="v fd{" z" if i % 2 else ""}" x="{xe + 6:.1f}" y="{y + BAR_H / 2 + 4.5:.1f}" '
                       f'style="animation-delay:{t0 + T_VALUE:.2f}s">{label}</text>')
        bad = r["ratio"] < 1
        word = "slower" if bad else "faster"  # never color alone: the word carries the direction
        out.append(f'<g class="rt fd{" bad" if bad else ""}" style="animation-delay:{t0 + T_RATIO:.2f}s">'
                   f'<text class="rn" x="{X_RATIO}" y="{mid + 5:.1f}" text-anchor="end">{fmt_ratio(r["ratio"])}</text>'
                   f'<text class="rw" x="{X_RATIO + 5}" y="{mid + 5:.1f}">{word}</text></g>')

    foot = (f"GitHub Actions ubuntu runner · hyperfine · commit {d['commit']} · {d['date']} · "
            f"prek results in the table on this page")
    out.append(f'<text class="ft" x="{PAD}" y="{foot_y}">{svgkit.esc(foot)}</text>')
    out.append("</svg>")
    return "".join(out)


def main() -> None:
    d = load()
    for theme in ("light", "dark"):
        path = svgkit.write(NAME, build(theme, d), theme)
        print(f"wrote {path} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
