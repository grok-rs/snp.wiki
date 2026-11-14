"""Animated terminal demos for the wiki: assets/terminal-quickstart.svg and assets/terminal-commit.svg.

Both are single dark files (terminals are dark in both GitHub themes) that share one look. Every line of program
output comes verbatim from _source/captures.txt; the only invented text is the two-line git summary printed after
the successful commit (an illustrative hash). Colours follow snp's own colour output (crates/snp-run/src/render.rs):
only the status word is coloured (ANSI 42 green / 41 red background), the `- hook id:` style detail lines are
SUBTLE (ANSI 2, dim), `snp doctor` prints no colour. Hooks run sequentially, so each `name.....` start segment is
shown before its status word, the way snp flushes it before the hook runs.

The animation is pure CSS: every element's base style is its state on the final frame, and per-element @keyframes
(step-end, one shared cycle) hide it until its moment, so `prefers-reduced-motion` shows the complete final screen.
Everything the static frame needs (fonts, the hidden typing masks) is also set as presentation attributes, so a
renderer that ignores <style> still draws the complete final screen.

The status-word blocks use svgkit.TERMINAL green_bg / red_bg, darkened toward black only as far as needed for the
terminal text on them to reach WCAG AA (4.5:1 for 14 px text); see `legible_bg`.

Run:  python3 -I _source/gen/terminal_demos.py
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import svgkit  # noqa: E402

C = svgkit.TERMINAL
CAPTURES = svgkit.WIKI / "_source" / "captures.txt"

WIDTH = 880
FONT_PX = 14
CW = FONT_PX * 0.6          # pinned advance of one terminal column (0.6 em)
LH = 20                     # line height
PAD_X = 24
TITLE_H = 36
PAD_TOP = 18
PAD_BOTTOM = 20
STATUS_COLS = 79            # "<name>" + dots + "Passed"/"Failed" (see captures.txt)
WORD_COLS = 6
CWD = "~/acme-app"
PROMPT_COLS = len(CWD) + 3  # "<cwd> ❯ "
FADE_MS = 350               # fade-out at the end of each cycle, before the screen starts again
BLINK_MS = 530

# The one invented piece of output: git's summary after the commit succeeds (illustrative hash).
GIT_SUMMARY = ["[main 1a2b3c4] docs: add notes", " 1 file changed, 1 insertion(+)"]


def capture(prefix: str) -> list[str]:
    """The lines of the captures.txt block whose `=== ...` header starts with `prefix` (trailing blanks dropped)."""
    lines = CAPTURES.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if line.startswith(prefix):
            block = []
            for item in lines[i + 1:]:
                if item.startswith("=== ") or item.startswith("("):
                    break
                block.append(item)
            while block and not block[-1].strip():
                block.pop()
            return block
    raise SystemExit(f"terminal_demos: no capture block starting with {prefix!r}")


def is_status(line: str) -> bool:
    return len(line) == STATUS_COLS and line.endswith(("Passed", "Failed")) and line[-WORD_COLS - 1] == "."


def _luminance(color: str) -> float:
    """WCAG relative luminance of a #rrggbb colour."""
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def legible_bg(bg: str, fg: str, ratio: float = 4.5) -> str:
    """`bg` darkened toward black in 1 % steps until `fg` text on it reaches `ratio`:1 (unchanged if it already does).

    TERMINAL green_bg under the light terminal text is 3.7:1, below WCAG AA for 14 px text; red_bg already passes.
    """
    for pct_dark in range(0, 101):
        k = 1 - pct_dark / 100
        color = "#" + "".join(f"{round(int(bg[i:i + 2], 16) * k):02x}" for i in (1, 3, 5))
        if contrast(color, fg) >= ratio:
            return color
    raise ValueError(f"no shade of {bg} reaches {ratio}:1 against {fg}")


PASSED_BG = legible_bg(C["green_bg"], C["text"])   # ANSI 42
FAILED_BG = legible_bg(C["red_bg"], C["text"])     # ANSI 41


def fmt(value: float) -> str:
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text if text not in {"", "-0"} else "0"


class Rng:
    """A tiny deterministic LCG, so regenerating gives byte-identical files."""

    def __init__(self, seed: int):
        self.state = seed

    def next(self) -> float:
        self.state = (self.state * 1103515245 + 12345) & 0x7FFFFFFF
        return self.state / 0x80000000


class Term:
    """Builds the screen row by row on a virtual clock (milliseconds) and records when each piece appears."""

    def __init__(self, seed: int):
        self.rng = Rng(seed)
        self.t = 0.0
        self.row = 0
        self.rows: list[dict] = []
        self.cur: list[tuple[float, int, int, bool]] = []   # (ms, col, row, visible)
        self.col_now = 0
        self.row_now = 0
        self.cycle = 0.0
        self.fade_at = 0.0

    # -- cursor ---------------------------------------------------------------------------------------------------
    def move(self, col: int, row: int, visible: bool = True) -> None:
        self.col_now, self.row_now = col, row
        self.cur.append((self.t, col, row, visible))

    def blink(self, ms: float) -> None:
        """Keep the cursor where it is for `ms`, blinking (it ends visible)."""
        start, end = self.t, self.t + ms
        k = 1
        while start + k * BLINK_MS < end - 120:
            self.cur.append((start + k * BLINK_MS, self.col_now, self.row_now, k % 2 == 0))
            k += 1
        self.t = end
        self.move(self.col_now, self.row_now, True)

    # -- screen events --------------------------------------------------------------------------------------------
    def command(self, cmd: str, think: float, per_char: float, pause: float = 320) -> None:
        """A prompt appears, the user thinks, types `cmd` at a human (jittered) pace, and presses Enter."""
        spec = {"kind": "prompt", "row": self.row, "t": self.t, "cmd": cmd, "steps": []}
        self.rows.append(spec)
        self.move(PROMPT_COLS, self.row)
        self.blink(think)
        for i, ch in enumerate(cmd):
            delay = per_char * (0.55 + 0.9 * self.rng.next())
            if i and cmd[i - 1] == " ":
                delay += per_char * 0.6        # a beat between words
            self.t += delay
            spec["steps"].append(self.t)
            self.move(PROMPT_COLS + i + 1, self.row)
        self.blink(pause)
        self.row += 1
        self.move(0, self.row)               # Enter: the cursor drops to the next line

    def out(self, lines: list[str], gap: float = 0, fill: str | None = None) -> None:
        """Plain output lines, `gap` ms apart (0: all at once)."""
        for line in lines:
            if line.strip():
                dim = line.startswith("- ")      # snp's SUBTLE detail lines (ANSI 2)
                self.rows.append({"kind": "text", "row": self.row, "t": self.t, "text": line,
                                  "fill": fill or (C["dim"] if dim else C["text"])})
            self.row += 1
            self.move(0, self.row)
            self.t += gap

    def status(self, line: str, run_ms: float) -> None:
        """A hook: its `name.....` segment, then (after the hook ran) the coloured status word."""
        assert is_status(line), line
        spec = {"kind": "status", "row": self.row, "t": self.t, "t2": self.t + run_ms,
                "lead": line[:-WORD_COLS], "word": line[-WORD_COLS:]}
        self.rows.append(spec)
        self.move(STATUS_COLS - WORD_COLS, self.row)
        self.t += run_ms
        self.row += 1
        self.move(0, self.row)

    def hooks(self, lines: list[str], step: float = 150, run_ms: float = 105, detail_gap: float = 0) -> None:
        """A whole hook run: status lines `step` ms apart; a failing hook's detail block prints with its word."""
        i = 0
        while i < len(lines):
            start = self.t
            self.status(lines[i], run_ms + (75 if lines[i].endswith("Failed") else 0))
            i += 1
            details = []
            while i < len(lines) and not is_status(lines[i]):
                details.append(lines[i])
                i += 1
            if details:
                self.out(details, gap=detail_gap)
            self.t = max(self.t, start + step)

    def finish(self, hold: float) -> None:
        """The final prompt with a blinking cursor, held for `hold` ms, then the fade before the loop restarts."""
        self.rows.append({"kind": "prompt", "row": self.row, "t": self.t, "cmd": "", "steps": []})
        self.move(PROMPT_COLS, self.row)
        self.blink(hold)
        self.fade_at = self.t
        self.cycle = self.t + FADE_MS

    @property
    def height(self) -> int:
        return TITLE_H + PAD_TOP + (self.row + 1) * LH + PAD_BOTTOM


def baseline(row: int) -> float:
    return TITLE_H + PAD_TOP + row * LH + 15


def text_run(col: float, y: float, s: str, fill: str, extra: str = "") -> str:
    """One run of terminal text, its width pinned to len(s) columns so every font lines up with the grid."""
    lead = len(s) - len(s.lstrip(" "))
    s = s.strip(" ")
    if not s:
        return ""
    x = PAD_X + (col + lead) * CW
    return (f'<text x="{fmt(x)}" y="{fmt(y)}" textLength="{fmt(len(s) * CW)}" lengthAdjust="spacingAndGlyphs" '
            f'fill="{fill}"{extra}>{svgkit.esc(s)}</text>')


def pct(ms: float, cycle: float) -> str:
    text = f"{100 * ms / cycle:.3f}".rstrip("0").rstrip(".")
    return f"{text}%"


def render(term: Term, ident: str, title: str, desc: str, window_title: str) -> str:
    width, height = WIDTH, term.height
    cycle = term.cycle
    css = [
        f".k{{animation-duration:{cycle / 1000:.3f}s;animation-timing-function:step-end;"
        "animation-iteration-count:infinite;animation-fill-mode:both}",
        ".tx text{white-space:pre;font-variant-ligatures:none}",
        f".scr{{animation:{ident}f {cycle / 1000:.3f}s linear infinite both}}",
        f"@keyframes {ident}f{{0%,{pct(term.fade_at, cycle)}{{opacity:1}}100%{{opacity:0}}}}",
    ]
    body: list[str] = []
    n = 0

    def reveal(at: float) -> str:
        """A class that keeps an element hidden until `at` ms into every cycle."""
        nonlocal n
        n += 1
        name = f"{ident}{n}"
        css.append(f".{name}{{animation-name:{name}}}@keyframes {name}{{0%{{opacity:0}}{pct(at, cycle)}{{opacity:1}}}}")
        return f"k {name}"

    for spec in term.rows:
        y = baseline(spec["row"])
        parts = []
        if spec["kind"] == "prompt":
            parts.append(text_run(0, y, CWD, C["path"], ' font-weight="700"'))
            cx = PAD_X + (len(CWD) + 1.5) * CW
            parts.append(f'<path d="M{fmt(cx - 2.6)} {fmt(y - 10)}L{fmt(cx + 2.8)} {fmt(y - 5)}L{fmt(cx - 2.6)} {fmt(y)}" '
                         f'fill="none" stroke="{C["prompt"]}" stroke-width="2.2" stroke-linecap="round" '
                         'stroke-linejoin="round"/>')
            cmd = spec["cmd"]
            if cmd:
                parts.append(text_run(PROMPT_COLS, y, cmd, C["text"]))
                # The typing mask: a background-coloured block over the command that steps right one column per
                # keystroke, then vanishes; its base state (the opacity="0" attribute, so even a renderer without
                # CSS hides it) is the final, fully typed state.
                n += 1
                name = f"{ident}{n}"
                stops = [f"0%{{opacity:1;transform:translateX(0)}}"]
                for k, at in enumerate(spec["steps"], start=1):
                    last = k == len(spec["steps"])
                    stops.append(f"{pct(at, cycle)}{{{'opacity:0;' if last else ''}"
                                 f"transform:translateX({fmt(k * CW)}px)}}")
                css.append(f".{name}{{animation-name:{name}}}@keyframes {name}{{{''.join(stops)}}}")
                parts.append(f'<rect class="k {name}" x="{fmt(PAD_X + PROMPT_COLS * CW)}" y="{fmt(y - 15)}" '
                             f'width="{fmt(len(cmd) * CW + 1)}" height="{LH}" fill="{C["bg"]}" opacity="0"/>')
        elif spec["kind"] == "text":
            parts.append(text_run(0, y, spec["text"], spec["fill"]))
        else:  # status
            parts.append(text_run(0, y, spec["lead"], C["text"]))
            bg = PASSED_BG if spec["word"] == "Passed" else FAILED_BG
            wx = PAD_X + (STATUS_COLS - WORD_COLS) * CW
            word = (f'<rect x="{fmt(wx)}" y="{fmt(y - 14)}" width="{fmt(WORD_COLS * CW)}" height="18" rx="2" '
                    f'fill="{bg}"/>' + text_run(STATUS_COLS - WORD_COLS, y, spec["word"], C["text"]))
            parts.append(f'<g class="{reveal(spec["t2"])}">{word}</g>')
        body.append(f'<g class="{reveal(spec["t"])}">{"".join(parts)}</g>')

    # One block cursor that travels the whole cycle; its base position is the final prompt (the static frame).
    final_col, final_row = term.cur[-1][1], term.cur[-1][2]
    stops: dict[str, str] = {"0%": "opacity:0;transform:translate(0,0)"}
    for at, col, row, visible in term.cur:
        dx, dy = (col - final_col) * CW, (row - final_row) * LH
        stops[pct(at, cycle)] = f"opacity:{1 if visible else 0};transform:translate({fmt(dx)}px,{fmt(dy)}px)"
    css.append(f".{ident}c{{animation-name:{ident}c}}@keyframes {ident}c{{"
               + "".join(f"{key}{{{val}}}" for key, val in stops.items()) + "}")
    fy = baseline(final_row)
    body.append(f'<rect class="k {ident}c" x="{fmt(PAD_X + final_col * CW)}" y="{fmt(fy - 14)}" width="{fmt(CW)}" '
                f'height="18" fill="{C["text"]}" fill-opacity="0.85"/>')

    r = 12
    w, h = width - 1, height - 1
    dots = "".join(f'<circle cx="{22 + 20 * i}" cy="{TITLE_H / 2}" r="6" fill="{color}"/>'
                   for i, color in enumerate(C["dots"]))
    svg = [
        svgkit.svg_open(width, height, title, desc, ident=ident),
        svgkit.style_block("".join(css)),
        f'<defs><clipPath id="{ident}-clip"><rect x="0.5" y="0.5" width="{w}" height="{h}" rx="{r}"/></clipPath></defs>',
        f'<rect x="0.5" y="0.5" width="{w}" height="{h}" rx="{r}" fill="{C["bg"]}"/>',
        f'<path d="M0.5 {TITLE_H}V{0.5 + r}A{r} {r} 0 0 1 {0.5 + r} 0.5H{width - 0.5 - r}A{r} {r} 0 0 1 '
        f'{width - 0.5} {0.5 + r}V{TITLE_H}Z" fill="{C["titlebar"]}"/>',
        f'<path d="M0.5 {TITLE_H + 0.5}H{width - 0.5}" stroke="{C["border"]}"/>',
        dots,
        f'<text x="{width / 2}" y="{TITLE_H / 2 + 4.5}" text-anchor="middle" font-family="{svgkit.FONT_SANS}" '
        f'font-size="13" fill="{C["dim"]}">{svgkit.esc(window_title)}</text>',
        f'<g class="tx" clip-path="url(#{ident}-clip)" xml:space="preserve" font-family="{svgkit.FONT_MONO}" '
        f'font-size="{FONT_PX}"><g class="scr">{"".join(body)}</g></g>',
        f'<rect x="0.5" y="0.5" width="{w}" height="{h}" rx="{r}" fill="none" stroke="{C["border"]}"/>',
        "</svg>",
    ]
    return "".join(svg)


def quickstart() -> Term:
    doctor = capture("=== $ snp doctor   (fresh repo, BEFORE")
    install = capture("=== $ snp install --install-hooks")
    run = capture("=== $ snp run --all-files   (second run)")
    assert len(doctor) == 7 and len(install) == 1 and len(run) == 7 and all(map(is_status, run)), "captures changed"
    term = Term(seed=7)
    term.t = 300
    term.command("snp doctor", think=520, per_char=62)
    term.t += 260
    term.out(doctor, gap=60)
    term.t += 160
    term.command("snp install --install-hooks", think=480, per_char=50)
    term.t += 380
    term.out(install)
    term.t += 180
    term.command("snp run --all-files", think=480, per_char=52)
    term.t += 170
    term.hooks(run, step=150, run_ms=105)
    term.t += 160
    term.finish(hold=2800)
    return term


def commit() -> Term:
    blocked = capture("=== $ git add notes.txt && git commit -m demo   (notes.txt had trailing spaces")
    passed = capture("=== $ git add notes.txt && git commit -m demo   (again)")
    assert sum(map(is_status, blocked)) == 7 and blocked[0].endswith("Failed"), "captures changed"
    assert "Fixing notes.txt" in blocked and len(passed) == 7 and all(map(is_status, passed)), "captures changed"
    term = Term(seed=11)
    term.t = 300
    term.command('git commit -m "docs: add notes"', think=560, per_char=52)
    term.t += 200
    term.hooks(blocked, step=150, run_ms=105)
    term.t += 160
    term.command('git add notes.txt && git commit -m "docs: add notes"', think=1500, per_char=42)
    term.t += 200
    term.hooks(passed, step=150, run_ms=105)
    term.t += 140
    term.out(GIT_SUMMARY)
    term.t += 140
    term.finish(hold=3000)
    return term


DEMOS = {
    "terminal-quickstart": (
        quickstart, "tq", "snp quick start in a terminal",
        "Animated terminal. snp doctor lists its checks and ends with 0 problem(s); snp install --install-hooks prints "
        "'snp installed at .git/hooks/pre-commit'; snp run --all-files then shows all 7 hooks Passed.",
    ),
    "terminal-commit": (
        commit, "tc", "A commit stopped and fixed by snp",
        "Animated terminal. git commit runs the snp hook: trim trailing whitespace Failed and fixed notes.txt, so the "
        "commit stops while the other 6 hooks Passed. After git add notes.txt and the same commit again, all 7 hooks "
        "Passed and git records the commit.",
    ),
}


def build() -> dict[str, tuple[pathlib.Path, Term]]:
    built = {}
    for name, (make, ident, title, desc) in DEMOS.items():
        term = make()
        svg = render(term, ident, title, desc, f"{CWD} — zsh")
        path = svgkit.write(name, svg)
        size = path.stat().st_size
        assert size < 60_000, f"{path.name} is {size} bytes"
        assert term.cycle <= 20_000, f"{path.name} cycle is {term.cycle} ms"
        built[name] = (path, term)
    return built


def main() -> None:
    for name, (path, term) in build().items():
        print(f"  {path.name}: {WIDTH}x{term.height}, cycle {term.cycle / 1000:.2f} s, "
              f"{path.stat().st_size} bytes")


if __name__ == "__main__":
    main()
