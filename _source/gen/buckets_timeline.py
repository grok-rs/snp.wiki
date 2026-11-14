"""buckets-timeline-{light,dark}.svg: the same five hooks run one after another vs in snp's priority buckets.

Reads the real priority-bucket capture in _source/captures.txt: the hooks, their `priority` values and the root
`priorities` aliases come from the `buckets.yaml` section; each hook's duration, the printed status lines and the
measured total come from the `snp run -c buckets.yaml --all-files` section (the `output: summary` block).

Two stacked Gantt panels share one time axis:
  A) no priorities: every hook waits for the one before (the sequential sum, which is how pre-commit runs them);
  B) snp with priority buckets: hooks of equal priority start together; the next bucket starts at the barrier,
     when the slowest hook of the previous bucket ends. A note card shows that the output stays in config order:
     a line prints once its hook and every hook above it are done (head-of-line order, docs/ARCHITECTURE.md §3.9).

Animation: a playhead per panel sweeps the axis (1 s of measured time = 1.2 s of animation); bars grow with it,
both panels at once, so B finishes while A is still running; each panel's total pops in when it finishes, and the
playhead stays as that panel's finish line. Plays once; reduced motion shows the complete final chart.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import svgkit  # noqa: E402

import re  # noqa: E402
from dataclasses import dataclass  # noqa: E402

NAME = "buckets-timeline"
CAPTURES = svgkit.WIKI / "_source" / "captures.txt"
CFG_HEADER = "=== priority buckets demo: buckets.yaml ==="
RUN_HEADER = "=== $ snp run -c buckets.yaml"
CAPTURE_DATE = "2026-11-14"   # the date line at the top of captures.txt

# ---- geometry ---------------------------------------------------------------------------------------------------
W = 880
PAD = 24
NAME_X = 120                  # hook names end here (right-aligned)
X0 = 132                      # t = 0
X1 = 840                      # t = axis end (the sequential sum)
ROW_H = 28
BAR_H = 18
RADIUS = 4

TITLE_Y = 48
SUB_Y = 71
A_HEAD_Y = 110                # panel A header baseline
A_BG_TOP = 120                # panel A plot background top
A_TOP = 128                   # first row of panel A
B_HEAD_Y = 316
B_BG_TOP = 326
B_BAND_Y = 346                # baseline of the first bucket's label
B_TOP = 358                   # first row of panel B
PILL_H = 26

# ---- animation --------------------------------------------------------------------------------------------------
LEAD_MS = 500                 # the playheads start moving after this
MS_PER_S = 1200               # 1 s of measured time plays in 1.2 s
LABEL_FADE_MS = 250
INK_ON_ACCENT = "#1a1730"     # near-black text on gold fills, both themes
# "Passed" chips are theme-independent like the terminal's green background, but white on `success_bg` (#1f8a3c) is
# only 4.4:1 (below AA for 13 px text). The light palette's `success` green with its near-white `canvas` reads the
# same and measures 4.9:1, so both themes use that pair.
CHIP_BG = svgkit.PALETTES["light"]["success"]
CHIP_INK = svgkit.PALETTES["light"]["canvas"]
MONO_EM = 0.6                 # advance of SF Mono / Menlo / DejaVu / Liberation Mono; textLength pins it

# Approximate advance widths (em) of a Helvetica-like sans, to keep labels inside their boxes.
_EM = {
    " ": .278, "a": .556, "b": .556, "c": .5, "d": .556, "e": .556, "f": .278, "g": .556, "h": .556, "i": .222,
    "j": .222, "k": .5, "l": .222, "m": .833, "n": .556, "o": .556, "p": .556, "q": .556, "r": .333, "s": .5,
    "t": .278, "u": .556, "v": .5, "w": .722, "x": .5, "y": .5, "z": .5, ".": .278, ",": .278, ":": .278, ";": .278,
    "(": .333, ")": .333, "/": .278, "-": .333, "·": .278, "+": .584, "=": .584, "—": 1.0, "×": .584,
}


def text_width(s: str, size: float, bold: bool = False) -> float:
    """Generous width estimate (6 % margin for Segoe UI / Noto Sans, 7 % more for bold)."""
    em = sum(_EM.get(c, .556 if c.isdigit() else (.667 if c.isupper() else .556)) for c in s)
    return em * size * 1.06 * (1.07 if bold else 1.0)


def mono_width(s: str, size: float) -> float:
    return len(s) * size * 0.62


def fmt_s(seconds: float) -> str:
    """0.6 -> "0.6 s", 1.0 -> "1.0 s", 1.82 -> "1.82 s" (the precision snp's summary prints)."""
    return f"{seconds:.1f} s" if round(seconds, 1) == round(seconds, 2) else f"{seconds:.2f} s"


def fmt_tick(seconds: float) -> str:
    return "0 s" if seconds == 0 else f"{seconds:.1f} s"


def ordinal(n: int) -> str:
    return {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth"}.get(n, f"#{n}")


# ---- data -------------------------------------------------------------------------------------------------------
@dataclass
class Hook:
    hid: str
    name: str
    level: int            # numeric priority
    written: str          # the priority as written in the config ("fast", "5")
    seconds: float        # from the Summary block of the real run
    status: str           # from the status line of the real run


@dataclass
class Bucket:
    level: int
    written: str
    members: list         # row indexes, config order
    start: float
    end: float

    @property
    def label(self) -> str:
        if self.written != str(self.level):
            return f"bucket · priority {self.written} ({self.level})"
        return f"bucket · priority {self.level}"


def _section(text: str, header: str) -> str:
    start = text.index(header)
    body = text[text.index("\n", start) + 1:]
    return body.split("\n=== ", 1)[0]


def load() -> tuple:
    text = CAPTURES.read_text(encoding="utf-8")
    cfg = _section(text, CFG_HEADER)
    run = _section(text, RUN_HEADER)

    aliases = {}
    m = re.search(r"^priorities:\n((?:[ \t]+[\w-]+: *\d+\n)+)", cfg, re.M)
    if m:
        aliases = {k: int(v) for k, v in re.findall(r"^[ \t]+([\w-]+): *(\d+)$", m.group(1), re.M)}

    durations = {n: float(s) for n, s in re.findall(r"^- (.+): ([\d.]+)s$", run, re.M)}
    printed = re.findall(r"^(\S.*?)\.{3,}(Passed|Failed|Skipped)$", run, re.M)
    status = dict(printed)
    total = float(re.search(r"^Summary: .* in ([\d.]+)s$", run, re.M).group(1))

    hooks = []
    for body in re.findall(r"^\s*- \{(.+)\}\s*$", cfg, re.M):
        fields = {k: v.strip().strip('"') for k, v in re.findall(r'(\w+): *("[^"]*"|[^,]+)', body)}
        written = fields["priority"]
        level = int(written) if written.isdigit() else aliases[written]
        name = fields["name"]
        hooks.append(Hook(fields["id"], name, level, written, durations[name], status[name]))

    assert [n for n, _ in printed] == [h.name for h in hooks], "output must be in config order"
    return hooks, total


def schedule(hooks: list) -> tuple:
    """Start/end per hook sequentially and in buckets, the buckets, and when each status line is printed."""
    seq, t = [], 0.0
    for h in hooks:
        seq.append((t, round(t + h.seconds, 3)))
        t = round(t + h.seconds, 3)
    seq_total = t

    par = [None] * len(hooks)
    buckets, t = [], 0.0
    for level in sorted({h.level for h in hooks}):
        members = [i for i, h in enumerate(hooks) if h.level == level]
        assert members == list(range(members[0], members[-1] + 1)), "bucket rows must be contiguous"
        end = round(t + max(hooks[i].seconds for i in members), 3)
        for i in members:
            par[i] = (t, round(t + hooks[i].seconds, 3))
        buckets.append(Bucket(level, hooks[members[0]].written, members, t, end))
        t = end

    # Head-of-line ordering: a hook's block prints when it and all earlier hooks are done.
    printed_at, done = [], 0.0
    for start, end in par:
        done = max(done, end)
        printed_at.append(done)
    return seq, seq_total, par, buckets, printed_at


# ---- drawing helpers --------------------------------------------------------------------------------------------
def ms(t_seconds: float) -> int:
    return round(LEAD_MS + t_seconds * MS_PER_S)


def text(x: float, y: float, s: str, cls: str, anchor: str = "start", extra: str = "") -> str:
    a = "" if anchor == "start" else f' text-anchor="{anchor}"'
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}"{a}{extra}>{svgkit.esc(s)}</text>'


def delay(ms_value: int, duration: int | None = None) -> str:
    d = f";animation-duration:{duration}ms" if duration is not None else ""
    return f' style="animation-delay:{ms_value}ms{d}"'


def css(p: dict, theme: str, sweeps: dict) -> str:
    sans, mono = svgkit.FONT_SANS, svgkit.FONT_MONO
    bar_b_stroke = p["accent_text"] if theme == "light" else p["accent"]
    region_stroke_op = ".85" if theme == "light" else ".55"
    rules = [
        f"text{{font-family:{sans}}}",
        f".card{{fill:{p['canvas']};stroke:{p['border']}}}",
        f".bg{{fill:{p['canvas2']}}}",
        f".grid{{stroke:{p['grid']};stroke-width:1}}",
        f".ttl{{font-size:18px;font-weight:600;fill:{p['text']}}}",
        f".sub{{font-size:14px;fill:{p['text2']}}}",
        f".hd{{font-size:15px;font-weight:600;fill:{p['text']}}}",
        f".hd2{{font-weight:400;fill:{p['text2']}}}",
        f".nm{{font-size:13px;fill:{p['text']}}}",
        f".tk{{font-size:13px;fill:{p['muted']};font-variant-numeric:tabular-nums}}",
        f".ft{{font-size:13px;fill:{p['muted']}}}",
        f".an{{font-size:13px;fill:{p['text2']};paint-order:stroke;stroke:{p['canvas2']};stroke-width:4px;"
        "stroke-linejoin:round}",
        ".anb{font-weight:600}",
        ".din{font-size:13px;font-weight:600;font-variant-numeric:tabular-nums}",
        f".dA{{fill:{p['text']}}}",
        f".dB{{fill:{INK_ON_ACCENT}}}",
        f".barA{{fill:{p['compare']};fill-opacity:.3;stroke:{p['compare']};stroke-width:1.25}}",
        f".barB{{fill:{p['accent']};stroke:{bar_b_stroke};stroke-width:1}}",
        f".region{{fill:{p['accent_soft']};stroke:{p['accent']};stroke-opacity:{region_stroke_op};stroke-width:1}}",
        f".barrier{{stroke:{p['text2']};stroke-width:1.5;stroke-dasharray:5 4}}",
        f".ph{{stroke:{p['text2']};stroke-width:2;stroke-linecap:round}}",
        f".pillA{{fill:{p['canvas2']};stroke:{p['compare']};stroke-width:1.5}}",
        f".pillB{{fill:{p['accent']};stroke:{bar_b_stroke};stroke-width:1}}",
        f".pt{{font-size:14px;font-weight:700;font-variant-numeric:tabular-nums}}",
        f".ptA{{fill:{p['text']}}}",
        f".ptB{{fill:{INK_ON_ACCENT}}}",
        f".note{{fill:{p['canvas']};stroke:{p['border']}}}",
        f".nh{{font-size:13px;font-weight:600;fill:{p['text']}}}",
        f".ns{{font-size:13px;fill:{p['text2']}}}",
        f".mono{{font-family:{mono};font-size:13px;fill:{p['text']}}}",
        f".dots{{stroke:{p['muted']};stroke-width:1.5;stroke-linecap:round;stroke-dasharray:0 4}}",
        f".chip{{fill:{CHIP_BG}}}",
        f".chipt{{font-family:{mono};font-size:13px;font-weight:700;fill:{CHIP_INK}}}",
        # animation: base styles are the final state; keyframes reveal it
        ".grow{transform-box:fill-box;transform-origin:0 50%;animation-name:grow;"
        "animation-timing-function:linear;animation-fill-mode:both}",
        f".fade{{animation:fade {LABEL_FADE_MS}ms ease-out both}}",
        ".pop{transform-box:fill-box;transform-origin:50% 50%;animation:pop 420ms cubic-bezier(.3,1.5,.5,1) both}",
        ".slide{animation:slide 320ms ease-out both}",
        ".wake{animation:wake 350ms ease-out both}",
        "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}",
        "@keyframes fade{from{opacity:0}to{opacity:1}}",
        "@keyframes pop{from{opacity:0;transform:scale(.6)}to{opacity:1;transform:scale(1)}}",
        "@keyframes slide{from{opacity:0;transform:translateX(-10px)}to{opacity:1;transform:translateX(0)}}",
        "@keyframes wake{from{opacity:.4}to{opacity:1}}",
    ]
    for name, (dist, dur, start) in sweeps.items():
        rules.append(f"@keyframes {name}{{from{{transform:translateX({-dist:.1f}px)}}to{{transform:translateX(0)}}}}")
        rules.append(f".{name}{{animation:{name} {dur}ms linear {start}ms both}}")
    return "".join(rules)


# ---- the chart --------------------------------------------------------------------------------------------------
def build(theme: str, hooks: list, measured: float) -> str:
    p = svgkit.PALETTES[theme]
    seq, seq_total, par, buckets, printed_at = schedule(hooks)
    n = len(hooks)
    scale = (X1 - X0) / seq_total

    def x(t: float) -> float:
        return X0 + t * scale

    a_bottom = A_TOP + n * ROW_H
    a_bg_bottom = a_bottom + 8
    b_bottom = B_TOP + n * ROW_H
    b_bg_bottom = b_bottom + 8
    axis_y = b_bg_bottom + 20
    foot1_y = axis_y + 32
    foot2_y = foot1_y + 20
    height = foot2_y + 22

    sweeps = {
        "sweepA": (x(seq_total) - X0, round(seq_total * MS_PER_S), LEAD_MS),
        "sweepB": (x(measured) - X0, round(measured * MS_PER_S), LEAD_MS),
    }
    title = f"Priority buckets: the same {n} hooks in {fmt_s(measured)} instead of {fmt_s(seq_total)}"
    order_seq = ", ".join(h.name for h in hooks)
    bucket_text = "; ".join(
        f"{b.label.replace('bucket · ', '')}: {', '.join(hooks[i].name for i in b.members)} start together at "
        f"{fmt_tick(b.start)}" for b in buckets)
    desc = (
        f"Two Gantt timelines on one time axis from 0 to {fmt_s(seq_total)}. Top, without priorities (how "
        f"pre-commit runs hooks): {order_seq} run one after another ("
        + ", ".join(f"{h.name} {fmt_s(h.seconds)}" for h in hooks)
        + f"), {fmt_s(seq_total)} in total. Bottom, snp with priority buckets: {bucket_text}; the run measured "
        f"{fmt_s(measured)}. The output is still printed in config order, every hook Passed."
    )

    out = [svgkit.svg_open(W, height, title, desc, ident=f"{NAME}-{theme}"), svgkit.style_block(css(p, theme, sweeps))]
    out.append(f'<rect class="card" x="0.5" y="0.5" width="{W - 1}" height="{height - 1}" rx="12"/>')
    out.append(text(PAD, TITLE_Y, title, "ttl"))
    out.append(text(PAD, SUB_Y, "Hooks with equal priority form a bucket and run together; each bucket waits "
                                "for the previous one to finish.", "sub"))

    def plot_bg(top: float, bottom: float) -> None:
        out.append(f'<rect class="bg" x="{X0 - 10}" y="{top}" width="{X1 - X0 + 20}" height="{bottom - top}" rx="8"/>')
        t = 0.0
        while t <= seq_total + 1e-9:
            out.append(f'<line class="grid" x1="{x(t):.1f}" y1="{top}" x2="{x(t):.1f}" y2="{bottom}"/>')
            t = round(t + 0.5, 3)

    def header(y: float, swatch: str, bold: str, rest: str) -> None:
        out.append(f'<rect class="{swatch}" x="{PAD + 0.5}" y="{y - 11.5}" width="12" height="12" rx="3"/>')
        out.append(f'<text x="{PAD + 20}" y="{y}" class="hd">{svgkit.esc(bold)}'
                   f'<tspan class="hd2">{svgkit.esc(rest)}</tspan></text>')

    def names(top: float) -> None:
        for i, h in enumerate(hooks):
            out.append(text(NAME_X, top + i * ROW_H + ROW_H / 2 + 4.5, h.name, "nm", "end"))

    def bars(top: float, spans: list, bar_cls: str, label_cls: str) -> None:
        for i, (start, end) in enumerate(spans):
            y = top + i * ROW_H + (ROW_H - BAR_H) / 2
            w = x(end) - x(start)
            out.append(f'<rect class="{bar_cls} grow" x="{x(start):.1f}" y="{y}" width="{w:.1f}" height="{BAR_H}" '
                       f'rx="{RADIUS}"{delay(ms(start), round((end - start) * MS_PER_S))}/>')
            label = fmt_s(end - start)
            assert text_width(label, 13, True) + 12 <= w, f"label {label!r} does not fit its bar"
            out.append(text(x(start) + w / 2, y + BAR_H / 2 + 4.5, label, f"din {label_cls} fade", "middle",
                            delay(ms(end))))

    def finish(bg_top: float, bg_bottom: float, t_end: float, sweep: str, pill_cls: str, txt_cls: str) -> None:
        xf = x(t_end)
        out.append(f'<g class="{sweep}"><line class="ph" x1="{xf:.1f}" y1="{bg_top + 1}" x2="{xf:.1f}" '
                   f'y2="{bg_bottom - 1}"/></g>')
        label = fmt_s(t_end)
        pw = text_width(label, 14, True) + 24
        # centred on its finish line, but never past the plot background's right edge (X1 + 10)
        px = min(max(xf - pw / 2, PAD), X1 + 10 - pw)
        py = bg_top - 4 - PILL_H
        out.append(f'<g class="pop"{delay(ms(t_end))}>'
                   f'<rect class="{pill_cls}" x="{px:.1f}" y="{py}" width="{pw:.1f}" height="{PILL_H}" '
                   f'rx="{PILL_H / 2}"/>'
                   + text(px + pw / 2, py + PILL_H / 2 + 5, label, f"pt {txt_cls}", "middle") + "</g>")

    # ---- panel A: one hook after another -------------------------------------------------------------------------
    header(A_HEAD_Y, "barA", "pre-commit / no priorities", ": one hook after another")
    plot_bg(A_BG_TOP, a_bg_bottom)
    names(A_TOP)
    bars(A_TOP, seq, "barA", "dA")
    finish(A_BG_TOP, a_bg_bottom, seq_total, "sweepA", "pillA", "ptA")

    # ---- panel B: priority buckets ------------------------------------------------------------------------------
    header(B_HEAD_Y, "barB", "snp with priority buckets", ": equal priority runs together")
    plot_bg(B_BG_TOP, b_bg_bottom)
    for k, b in enumerate(buckets):
        first, last = b.members[0], b.members[-1]
        ry = B_TOP + first * ROW_H + (1 if first else -5)
        rb = B_TOP + (last + 1) * ROW_H + (-1 if last < n - 1 else 5)
        rx0, rx1 = x(b.start) - 6, x(b.end) + 6
        if k == len(buckets) - 1 and abs(x(measured) - rx1) <= 8:
            # the measured finish line would run a pixel or two beside the region's edge: let it be the edge
            rx1 = x(measured)
        wake = f' class="wake"{delay(ms(b.start))}' if b.start > 0 else ""
        out.append(f"<g{wake}>")
        out.append(f'<rect class="region" x="{rx0:.1f}" y="{ry}" width="{rx1 - rx0:.1f}" height="{rb - ry}" rx="7"/>')
        if k == 0:
            out.append(text(X0, B_BAND_Y, b.label, "an anb"))
        else:
            # the lane of the row above the bucket's first row is free to the right of the barrier
            assert par[first - 1][1] <= b.start, "label lane must be free"
            out.append(text(x(b.start) + 12, ry - 7, b.label, "an anb"))
        out.append("</g>")
    for prev, b in zip(buckets, buckets[1:]):
        xb = x(b.start)
        out.append(f'<line class="barrier" x1="{xb:.1f}" y1="{B_BG_TOP + 2}" x2="{xb:.1f}" y2="{b_bg_bottom - 2}"/>')
        slowest = max(prev.members, key=lambda i: hooks[i].seconds)
        line2 = f"bucket {b.written} waits for {hooks[slowest].name}"
        assert text_width(line2, 13) + 20 <= xb - X0, "barrier label must fit left of the barrier"
        mid = B_TOP + (b.members[0] + b.members[-1] + 1) / 2 * ROW_H
        out.append(text(xb - 10, mid - 3, "bucket barrier", "an anb", "end"))
        out.append(text(xb - 10, mid + 15, line2, "an", "end"))
    names(B_TOP)
    bars(B_TOP, par, "barB", "dB")

    # note card: the output order
    nx0, nx1 = x(measured) + 30, X1 + 10
    ny0, ny1 = B_BG_TOP + 8, b_bg_bottom - 8
    out.append(f'<rect class="note" x="{nx0:.1f}" y="{ny0}" width="{nx1 - nx0:.1f}" height="{ny1 - ny0}" rx="8"/>')
    inner_l, inner_r = nx0 + 14, nx1 - 14
    head = "output still printed in config order"
    assert text_width(head, 13, True) <= inner_r - inner_l, "note header must fit"
    out.append(text(inner_l, ny0 + 22, head, "nh"))
    chip_w = mono_width("Passed", 13) + 10
    seen, slide_at = {}, []
    for t_print in printed_at:
        slide_at.append(ms(t_print) + 70 * seen.get(t_print, 0))
        seen[t_print] = seen.get(t_print, 0) + 1
    first_done = min(range(n), key=lambda i: par[i][1])
    if first_done != 0:
        # revealed with that hook's line, so the card never claims something the playhead has not reached
        sub = f"{hooks[first_done].name} finished first, printed {ordinal(first_done + 1)}"
        assert text_width(sub, 13) <= inner_r - inner_l, "note subline must fit"
        out.append(text(inner_l, ny0 + 41, sub, "ns fade", extra=delay(slide_at[first_done])))
    for i, h in enumerate(hooks):
        base = ny0 + 66 + i * 20
        name_w = len(h.name) * 13 * MONO_EM
        name_end = inner_l + name_w
        chip_x = inner_r - chip_w
        assert name_end + 30 <= chip_x, "note line: the dot leader needs room"
        out.append(f'<g class="slide"{delay(slide_at[i])}>')
        out.append(text(inner_l, base, h.name, "mono", extra=f' textLength="{name_w:.1f}"'))
        # drawn from the chip leftwards so the dash pattern, and so every leader, ends flush at the chip
        out.append(f'<line class="dots" x1="{chip_x - 6:.1f}" y1="{base - 1}" x2="{name_end + 6:.1f}" y2="{base - 1}"/>')
        out.append(f'<rect class="chip" x="{chip_x:.1f}" y="{base - 13}" width="{chip_w:.1f}" height="17" rx="3"/>')
        out.append(text(chip_x + chip_w / 2, base, h.status, "chipt", "middle"))
        out.append("</g>")

    # playhead B and both totals (drawn last so they sit on top)
    finish(B_BG_TOP, b_bg_bottom, measured, "sweepB", "pillB", "ptB")

    # shared time axis
    t = 0.0
    while t <= seq_total + 1e-9:
        out.append(text(x(t), axis_y, fmt_tick(t), "tk", "middle"))
        t = round(t + 0.5, 3)

    terms = " + ".join(fmt_s(h.seconds)[:-2] for h in hooks)
    out.append(f'<text x="{PAD}" y="{foot1_y}" class="ft">Real run, Linux, {CAPTURE_DATE}: '
               f'<tspan font-family="{svgkit.esc(svgkit.FONT_MONO)}">snp run -c buckets.yaml --all-files</tspan> '
               f'({n} sleep hooks) reported {fmt_s(measured)} in its summary.</text>')
    out.append(text(PAD, foot2_y, f"Top: the same hooks one after another, as pre-commit runs them: "
                                  f"{terms} = {fmt_s(seq_total)}.", "ft"))
    out.append("</svg>")
    return "".join(out)


def main() -> None:
    hooks, measured = load()
    for theme in ("light", "dark"):
        path = svgkit.write(NAME, build(theme, hooks, measured), theme)
        print(f"  {path.relative_to(svgkit.WIKI)}  {path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
