"""stash-guard-{light,dark}.svg: how snp protects your unstaged changes while hooks run.

Every label comes from the snp repository: docs/ARCHITECTURE.md §4 (the snp-stash guard: lock, journal, durable and
re-verified patch, path-limited checkout, restore with conflict rollback, crash and signal table, recovery),
divergences D-DATA-13 (lock, journal, next-run recovery notice, never auto-applied) and D-DATA-19 (only the patch's
files are checked out), docs/user/troubleshooting.md ("A run waits for the stash of another run", "Unstaged changes
after a crash or a killed run") and docs/user/reference/environment.md (SNP_STASH_LOCK_TIMEOUT, 60 s).

Layout: six numbered step cards in two rows of three (reading order left to right, a return connector from 3 to 4),
and under them the crash branch: a dashed line from step 4 to a "killed mid-run" card, and a dashed line from that card
back up to step 5 (the restore command the next run prints is step 5's own `git apply`).

Animation (plays once, about 6 s): all cards start dimmed; each step lights up in turn (0.75 s apart) with a gold ring
and a dot travelling along the connector to the next step; the crash branch flashes last. The base style of every
element is its final state, so reduced motion (and any renderer without CSS animation) shows the complete diagram.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import svgkit  # noqa: E402

NAME = "stash-guard"

TITLE = "How snp keeps your unstaged work safe"
SUBTITLE = ("You run {git commit} with some edits unstaged. snp sets them aside while hooks run, "
            "then puts them back.")

# (title, glyph, body lines). Text in {braces} is a literal command, set in the monospace face.
STEPS = [
    ("Lock the worktree", "lock", [
        "Two runs in one worktree never",
        "stash over each other: the second",
        "waits, by default up to 60 s.",
    ]),
    ("Save unstaged edits", "patch", [
        "A patch file, synced to disk and",
        "journaled before any file changes;",
        "a late editor autosave is caught.",
    ]),
    ("Check out those files", "eye", [
        "Only the patch's files go back to",
        "their staged content, so hooks",
        "check exactly what you staged.",
    ]),
    ("Hooks run", "gear", [
        "Formatters and fixers may",
        "rewrite files. A failing hook or",
        "Ctrl+C still goes on to step 5.",
    ]),
    ("Re-apply your edits", "undo", [
        "{git apply} puts the patch back. If",
        "hook fixes clash, they are rolled",
        "back, then it is applied again.",
    ]),
    ("Your edits are back", "check", [
        "The journal is deleted and the",
        "lock released for the next run.",
    ]),
]

CRASH_TITLE = "Killed mid-run? Your edits are still on disk."
# "before it puts your edits back", not "before step 5": a kill during the restore is recovered the same way
# (ARCHITECTURE §4.3: SIGKILL / power loss any time after the patch is durable; troubleshooting: "interrupted before
# it could restore them").
CRASH_LINES = [
    "{kill -9} or a power loss can stop snp before it puts your edits back. The synced patch and its journal survive.",
    "The next snp run in this worktree prints where your edits are saved and the exact {git apply} command;",
    "snp never applies the patch by itself, since you may have kept working. {snp doctor} lists it too.",
]
CRASH_IN_LABEL = "if snp is killed"
CRASH_OUT_LABEL = "you run the printed {git apply}"

FOOTNOTE = ("Source: docs/ARCHITECTURE.md §4 (the snp-stash guard) and divergences D-DATA-13 and D-DATA-19 "
            "in the snp repository.")

DESC = (
    "Six numbered steps. 1 Lock the worktree: a second snp run in the same worktree waits, by default up to 60 s. "
    "2 Save unstaged edits: a patch file, synced to disk and journaled before any file changes; a late editor "
    "autosave is caught. 3 Check out those files: only the patch's files go back to their staged content, so hooks "
    "check exactly what you staged. 4 Hooks run: fixers may rewrite files; a failing hook or Ctrl+C still goes on "
    "to step 5. 5 Re-apply your edits with git apply; if hook fixes clash, they are rolled back and the patch is "
    "applied again. 6 Your edits are back: the journal is deleted and the lock released. Branch from step 4: if snp "
    "is killed (kill -9, power loss) before it puts the edits back, the synced patch and its journal survive on "
    "disk; the next snp run in the worktree prints where the edits are saved and the exact git apply command to "
    "restore them, and never applies the patch by itself; snp doctor lists it too. An arrow from there back to "
    "step 5: you run the printed git apply."
)

# ---- geometry ---------------------------------------------------------------------------------------------------
W = 880
PAD = 24
CW = 256                       # step card width
GAP = 32                       # horizontal gap between step cards (holds the connector)
CH = 124                       # step card height
XS = [PAD + i * (CW + GAP) for i in range(3)]
TITLE_Y = PAD + 20
SUB_Y = TITLE_Y + 27
ROW1_Y = 112
ROW_GAP = 54                   # vertical gap between the two rows (holds the return connector)
ROW2_Y = ROW1_Y + CH + ROW_GAP
CRASH_GAP = 58
CRASH_Y = ROW2_Y + CH + CRASH_GAP
CRASH_H = 120
FOOT_Y = CRASH_Y + CRASH_H + 30
H = FOOT_Y + 22                # same bottom margin under the footnote as perf-chart and buckets-timeline
RX = 10
BADGE_R = 13
GLYPH = 24                     # glyph box size

# ---- animation (seconds) ----------------------------------------------------------------------------------------
T0 = 0.3                       # first step lights up
STEP = 0.75                    # one step every STEP seconds
T_LIT = 0.4                    # dim -> lit
T_RING = 0.9                   # the gold "active" ring of a step
T_MOVE = 0.42                  # dot travel on a short connector
T_MOVE_LONG = 0.6              # dot travel on the return connector (3 -> 4)
T_CRASH = T0 + 6 * STEP + 0.15  # crash branch starts after step 6 has lit
T_FLASH = 0.9


def step_time(i: int) -> float:
    return T0 + i * STEP


# Rough advance widths (em) of a system sans; only used to warn about lines that may not fit their card.
_NARROW = set("il.,:;!|'1 ()-")
_WIDE = set("mwMW")


def text_w(s: str, size: float, bold: bool = False) -> float:
    em = 0.0
    for ch in s:
        if ch in "{}":
            continue
        if ch in _NARROW:
            em += 0.30
        elif ch in _WIDE:
            em += 0.80
        elif ch.isupper():
            em += 0.66
        else:
            em += 0.55
    return em * size * (1.06 if bold else 1.0)


def rich(text: str) -> str:
    """Escape `text`, setting every {command} in the monospace face."""
    out, rest = [], text
    while "{" in rest:
        pre, _, tail = rest.partition("{")
        cmd, _, rest = tail.partition("}")
        out.append(svgkit.esc(pre))
        out.append(f'<tspan class="m">{svgkit.esc(cmd)}</tspan>')
    out.append(svgkit.esc(rest))
    return "".join(out)


def plain(text: str) -> str:
    return text.replace("{", "").replace("}", "")


# ---- glyphs (24 x 24 boxes, stroked) -----------------------------------------------------------------------------
def gear_path(cx: float = 12, cy: float = 12, r_out: float = 9.6, r_in: float = 7.2, teeth: int = 8) -> str:
    import math
    pts = []
    step = 2 * math.pi / teeth
    half_tooth = step * 0.22
    half_root = step * 0.28
    for k in range(teeth):
        a = k * step
        for ang, r in ((a - half_root, r_in), (a - half_tooth, r_out), (a + half_tooth, r_out),
                       (a + half_root, r_in)):
            pts.append(f"{cx + r * math.cos(ang):.2f} {cy + r * math.sin(ang):.2f}")
    return "M" + "L".join(pts) + "Z"


GLYPHS = {
    "lock": '<rect x="5" y="10.5" width="14" height="10.5" rx="2.2"/><path d="M8.2 10.5V7.8a3.8 3.8 0 0 1 7.6 0v2.7"/>'
            '<path d="M12 14.6v2.6"/>',
    "patch": '<path d="M6 2.8h8.2l4 4V21.2H6z"/><path d="M14 2.8v4.2h4.2"/>'
             '<path d="M9 11.6h4.4M11.2 9.4v4.4"/><path d="M9 17.4h6"/>',
    "eye": '<path d="M2.2 12s3.6-6.4 9.8-6.4 9.8 6.4 9.8 6.4-3.6 6.4-9.8 6.4S2.2 12 2.2 12z"/>'
           '<circle cx="12" cy="12" r="2.9"/>',
    "gear": f'<path d="{gear_path()}"/><circle cx="12" cy="12" r="3"/>',
    "undo": '<path d="M8.6 6.4 4.4 10.6l4.2 4.2"/><path d="M4.6 10.6h9.6a5.2 5.2 0 0 1 0 10.4h-3.4"/>',
    "check": '<circle cx="12" cy="12" r="9.4"/><path d="m7.8 12.4 2.9 2.9 5.6-5.8"/>',
    "bolt": '<path d="M13.4 2.4 5.2 13.4h6l-1.2 8.2 8.6-11.4h-6.2z"/>',
}


def glyph(kind: str, x: float, y: float, cls: str) -> str:
    return f'<g class="gl {cls}" transform="translate({x:.1f} {y:.1f})">{GLYPHS[kind]}</g>'


# ---- connectors ----------------------------------------------------------------------------------------------------
def arrow_head(x: float, y: float, direction: str, cls: str) -> str:
    s = 6.0
    if direction == "right":
        d = f"M{x:.1f} {y:.1f}l{-s * 1.25:.1f} {-s * 0.75:.1f}v{s * 1.5:.1f}z"
    elif direction == "down":
        d = f"M{x:.1f} {y:.1f}l{-s * 0.75:.1f} {-s * 1.25:.1f}h{s * 1.5:.1f}z"
    else:  # up
        d = f"M{x:.1f} {y:.1f}l{-s * 0.75:.1f} {s * 1.25:.1f}h{s * 1.5:.1f}z"
    return f'<path class="{cls}" d="{d}"/>'


def build(theme: str) -> str:
    p = svgkit.PALETTES[theme]
    ink = "#1a1730"  # badge numerals on the gold fill (dark ink reads on gold in both themes)
    badge_stroke = f"stroke:{p['accent_text']};stroke-width:1" if theme == "light" else "stroke:none"
    dot_stroke = f"stroke:{p['accent_text']};stroke-width:1" if theme == "light" else "stroke:none"

    css = [
        f"text{{font-family:{svgkit.FONT_SANS};fill:{p['text']}}}",
        ".m{font-family:" + svgkit.FONT_MONO + ";font-size:13px}",
        ".t{font-size:19px;font-weight:600}",
        f".st{{font-size:14px;fill:{p['text2']}}}",
        ".ct{font-size:15px;font-weight:600}",
        f".cb{{font-size:13px;fill:{p['text2']}}}",
        f".ft{{font-size:13px;fill:{p['muted']}}}",
        f".lbl{{font-size:13px;fill:{p['text2']}}}",
        f".lbd{{font-size:13px;font-weight:600;fill:{p['danger']}}}",
        f".card{{fill:{p['canvas2']};stroke:{p['border']};stroke-width:1}}",
        f".crash{{fill:{p['canvas2']};stroke:{p['danger']};stroke-width:1.5}}",
        f".bd{{fill:{p['accent']};{badge_stroke}}}",
        f".bn{{font-size:14px;font-weight:700;fill:{ink};text-anchor:middle}}",
        ".gl{fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}",
        f".ga{{stroke:{p['accent_text']}}}",
        f".gs{{stroke:{p['success']}}}",
        f".gd{{stroke:{p['danger']}}}",
        f".ln{{fill:none;stroke:{p['muted']};stroke-width:1.6;stroke-linecap:butt;stroke-linejoin:round;"
        f"stroke-dasharray:100;stroke-dashoffset:0}}",
        f".ah{{fill:{p['muted']}}}",
        f".dl{{fill:none;stroke:{p['danger']};stroke-width:1.6;stroke-dasharray:5 4}}",
        f".dah{{fill:{p['danger']}}}",
        f".sl{{fill:none;stroke:{p['success']};stroke-width:1.6;stroke-dasharray:5 4}}",
        f".sah{{fill:{p['success']}}}",
        # transient marks (ring, flash, dot) are invisible in the final state and animate stroke-/fill-opacity, not
        # opacity: paint properties are never composited, so every renderer (and headless QA capture) shows them
        f".ring{{fill:none;stroke:{p['accent']};stroke-width:2.5;stroke-opacity:0}}",
        f".fring{{fill:none;stroke:{p['danger']};stroke-width:3;stroke-opacity:0}}",
        # the dot's core gets the palette's 1px accent_text stroke in light (gold alone is ~2:1 on the light canvas,
        # like the badges); its stroke-opacity is animated with fill-opacity so the final state stays invisible
        f".dot{{fill-opacity:0;stroke-opacity:0}}.dot .core{{fill:{p['accent']};{dot_stroke}}}"
        f".dot .halo{{fill:{p['accent']};opacity:.3}}",
        # animations: base state = final state; `both` holds the start frame during the delay
        f".lit{{animation:lit {T_LIT}s ease-out both}}",
        f".ring{{animation:ring {T_RING}s ease-in-out both}}",
        f".ln{{animation:draw {T_MOVE}s linear both}}",
        f".lnl{{animation-duration:{T_MOVE_LONG}s}}",
        ".ap{animation:pop .2s ease-out both}",
        ".fd{animation:fade .35s ease-out both}",
        f".fring{{animation:flash {T_FLASH}s linear both}}",
        "@keyframes lit{from{opacity:.22}to{opacity:1}}",
        "@keyframes ring{0%{stroke-opacity:0}22%{stroke-opacity:1}72%{stroke-opacity:1}100%{stroke-opacity:0}}",
        "@keyframes draw{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}",
        "@keyframes pop{from{opacity:0}to{opacity:1}}",
        "@keyframes fade{from{opacity:0}to{opacity:1}}",
        "@keyframes flash{0%{stroke-opacity:0}18%{stroke-opacity:1}38%{stroke-opacity:.1}58%{stroke-opacity:1}"
        "100%{stroke-opacity:0}}",
    ]

    body: list[str] = []
    delays: list[str] = []
    did = 0

    def delay(seconds: float) -> str:
        nonlocal did
        cls = f"d{did}"
        did += 1
        delays.append(f".{cls}{{animation-delay:{seconds:.2f}s}}")
        return cls

    def card_xy(i: int) -> tuple[float, float]:
        return XS[i % 3], (ROW1_Y if i < 3 else ROW2_Y)

    # ---- connectors (drawn under the cards) ----------------------------------------------------------------------
    dots: list[str] = []
    for i in range(5):
        x, y = card_xy(i)
        t_start = step_time(i) + STEP - (T_MOVE_LONG if i == 2 else T_MOVE)
        if i != 2:
            x1, x2, cy = x + CW + 4, x + CW + GAP - 3, y + CH / 2
            dc = delay(t_start)
            body.append(f'<path class="ln {dc}" pathLength="100" d="M{x1} {cy}H{x2 - 6}"/>')
            body.append(arrow_head(x2, cy, "right", f"ah ap {delay(t_start + T_MOVE - 0.08)}"))
            moves = [(0.0, 0.0), (x2 - 8 - x1, 0.0)]
            dots.append(dot_markup(x1, cy, moves, f"mv{i}", T_MOVE, t_start, delay))
        else:
            # return connector: bottom of card 3 -> gutter -> above card 4 -> top of card 4 (rounded corners)
            sx, sy = x + CW / 2, y + CH + 4
            gy = y + CH + 20
            ex = XS[0] + CW / 2
            ey = ROW2_Y - 3
            r = 9
            d = (f"M{sx} {sy}V{gy - r}a{r} {r} 0 0 1 {-r} {r}H{ex + r}a{r} {r} 0 0 0 {-r} {r}V{ey - 6}")
            dc = delay(t_start)
            body.append(f'<path class="ln lnl {dc}" pathLength="100" d="{d}"/>')
            body.append(arrow_head(ex, ey, "down", f"ah ap {delay(t_start + T_MOVE_LONG - 0.08)}"))
            moves = [(0.0, 0.0), (0.0, gy - sy), (ex - sx, gy - sy), (ex - sx, ey - 8 - sy)]
            dots.append(dot_markup(sx, sy, moves, f"mv{i}", T_MOVE_LONG, t_start, delay))

    # ---- crash branch connectors -----------------------------------------------------------------------------------
    c4x, c4y = card_xy(3)
    c5x, _ = card_xy(4)
    in_x = c4x + CW / 2
    out_x = c5x + CW / 2
    t_in = T_CRASH
    t_out = T_CRASH + T_FLASH + 0.05
    body.append(f'<g class="fd {delay(t_in)}">'
                f'<path class="dl" d="M{in_x} {c4y + CH + 3}V{CRASH_Y - 8}"/>'
                f'{arrow_head(in_x, CRASH_Y - 2, "down", "dah")}'
                f'<text class="lbd" x="{in_x + 12}" y="{c4y + CH + CRASH_GAP / 2 + 5}">{rich(CRASH_IN_LABEL)}</text>'
                f'</g>')
    body.append(f'<g class="fd {delay(t_out)}">'
                f'<path class="sl" d="M{out_x} {CRASH_Y - 3}V{c4y + CH + 9}"/>'
                f'{arrow_head(out_x, c4y + CH + 3, "up", "sah")}'
                f'<text class="lbl" x="{out_x + 12}" y="{c4y + CH + CRASH_GAP / 2 + 5}">{rich(CRASH_OUT_LABEL)}</text>'
                f'</g>')

    # ---- step cards ------------------------------------------------------------------------------------------------
    for i, (title, kind, lines) in enumerate(STEPS):
        x, y = card_xy(i)
        t = step_time(i)
        g = [f'<g class="lit {delay(t)}">']
        g.append(f'<rect class="card" x="{x + .5}" y="{y + .5}" width="{CW - 1}" height="{CH - 1}" rx="{RX}"/>')
        gcls = "gs" if kind == "check" else "ga"
        g.append(glyph(kind, x + CW - 16 - GLYPH, y + 24, gcls))
        g.append(f'<text class="ct" x="{x + 18}" y="{y + 42}">{rich(title)}</text>')
        for k, line in enumerate(lines):
            g.append(f'<text class="cb" x="{x + 18}" y="{y + 68 + k * 19}">{rich(line)}</text>')
        bx, by = x + 30, y
        g.append(f'<circle class="bd" cx="{bx}" cy="{by}" r="{BADGE_R}"/>')
        g.append(f'<text class="bn" x="{bx}" y="{by + 5}">{i + 1}</text>')
        g.append("</g>")
        body.append(f'<rect class="ring {delay(t)}" x="{x - 1.5}" y="{y - 1.5}" width="{CW + 3}" height="{CH + 3}" '
                    f'rx="{RX + 1.5}"/>')
        body.extend(g)
        title_room = CW - 18 - 16 - GLYPH - 8
        if text_w(title, 15, bold=True) > title_room:
            print(f"warning: step {i + 1} title may not fit: {title!r}", file=sys.stderr)
        for line in lines:
            if text_w(plain(line), 13) > CW - 36:
                print(f"warning: step {i + 1} line may not fit: {line!r}", file=sys.stderr)

    # ---- crash card ------------------------------------------------------------------------------------------------
    cx0, cw = PAD, W - 2 * PAD
    g = [f'<g class="lit {delay(t_in + 0.15)}">']
    g.append(f'<rect class="crash" x="{cx0 + .75}" y="{CRASH_Y + .75}" width="{cw - 1.5}" height="{CRASH_H - 1.5}" '
             f'rx="{RX}"/>')
    g.append(glyph("bolt", cx0 + 18, CRASH_Y + 20, "gd"))
    g.append(f'<text class="ct" x="{cx0 + 54}" y="{CRASH_Y + 38}">{rich(CRASH_TITLE)}</text>')
    for k, line in enumerate(CRASH_LINES):
        g.append(f'<text class="cb" x="{cx0 + 54}" y="{CRASH_Y + 64 + k * 19}">{rich(line)}</text>')
        if text_w(plain(line), 13) > cw - 54 - 18:
            print(f"warning: crash line may not fit: {line!r}", file=sys.stderr)
    g.append("</g>")
    body.append(f'<rect class="fring {delay(t_in + 0.15)}" x="{cx0 - 1.5}" y="{CRASH_Y - 1.5}" width="{cw + 3}" '
                f'height="{CRASH_H + 3}" rx="{RX + 1.5}"/>')
    body.extend(g)

    body.extend(dots)

    out = [svgkit.svg_open(W, H, TITLE, DESC, ident=f"stashguard-{theme}"),
           svgkit.style_block("".join(css) + "".join(DOT_KEYFRAMES) + "".join(delays))]
    DOT_KEYFRAMES.clear()
    out.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{p["canvas"]}" '
               f'stroke="{p["border"]}"/>')
    out.append(f'<text class="t" x="{PAD}" y="{TITLE_Y}">{svgkit.esc(TITLE)}</text>')
    out.append(f'<text class="st" x="{PAD}" y="{SUB_Y}">{rich(SUBTITLE)}</text>')
    out.extend(body)
    out.append(f'<text class="ft" x="{PAD}" y="{FOOT_Y}">{svgkit.esc(FOOTNOTE)}</text>')
    out.append("</svg>")
    return "".join(out)


DOT_KEYFRAMES: list[str] = []


def dot_markup(x: float, y: float, moves: list[tuple[float, float]], name: str, duration: float, start: float,
               delay) -> str:
    """A gold dot that travels along the polyline `moves` (offsets from x, y), fading in and out at the ends."""
    seg = [abs(moves[k + 1][0] - moves[k][0]) + abs(moves[k + 1][1] - moves[k][1]) for k in range(len(moves) - 1)]
    total = sum(seg) or 1.0
    frames, acc = [], 0.0
    for k, (dx, dy) in enumerate(moves):
        if k:
            acc += seg[k - 1]
        pct = 100 * acc / total
        frames.append(f"{pct:.1f}%{{transform:translate({dx:.1f}px,{dy:.1f}px)}}")
    frames.append("0%{fill-opacity:0;stroke-opacity:0}10%{fill-opacity:1;stroke-opacity:1}"
                  "90%{fill-opacity:1;stroke-opacity:1}100%{fill-opacity:0;stroke-opacity:0}")
    DOT_KEYFRAMES.append(f"@keyframes {name}{{{''.join(frames)}}}")
    DOT_KEYFRAMES.append(f".{name}{{animation:{name} {duration}s linear both}}")
    return (f'<g class="dot {name} {delay(start)}"><circle class="halo" cx="{x:.1f}" cy="{y:.1f}" r="8"/>'
            f'<circle class="core" cx="{x:.1f}" cy="{y:.1f}" r="4.2"/></g>')


def main() -> None:
    for theme in ("light", "dark"):
        svg = build(theme)
        path = svgkit.write(NAME, svg, theme)
        print(f"wrote {path} ({len(svg.encode('utf-8'))} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
