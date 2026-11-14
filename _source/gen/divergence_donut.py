"""divergence-donut-{light,dark}.svg: the register of deliberate divergences from pre-commit, by class.

Data: computed from a snapshot of the snp repository (SNAP below, or the SNP_SNAPSHOT environment variable):
  * docs/divergences/D-*.md          one rationale file per divergence ID (the file count),
  * docs/COMPATIBILITY.md section 5  the normative register: one "### 5.N CLASS" table per class (the class counts),
  * tests/differential/divergences/  one guard per ID: a differential scenario, or `status: unit` unit tests.
Counts follow the register's sections (one per class), which do not always match the ID prefix (D-DATA-04 sits in
STORE and BRAND, the D-MISC IDs in STORE and BRAND or TIERB); a row whose "— class X" mark names another class
(D-EXT-04, D-PLAT-03) still counts once, in its section, and the footnote says so. Every run that can read SNAP
rewrites _source/divergence-counts.json; without SNAP the generator reads that file, so the wiki can be rebuilt later.
main() also prints the alt text for the wiki page's <img>, computed from the same data.

Chart: a donut with one arc per class, sorted by count (ties in register order), starting at 12 o'clock and going
clockwise, 2 px canvas-coloured gaps between arcs; the total in the centre; a direct-labelled list on the right in
the same order (swatch, class, what admits it, count). The arcs draw in sequence at a constant angular speed
(stroke-dashoffset), each list row fades in with its arc, the centre count fades in last. Plays once; reduced
motion shows the final chart.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import svgkit  # noqa: E402

import datetime  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402

NAME = "divergence-donut"
SNAP = pathlib.Path(os.environ.get(
    "SNP_SNAPSHOT",
    "/tmp/claude-1000/-home-dromix-projects-snp/1ca9615b-e567-43ee-bbdf-c4adac7586b9/scratchpad/snp-main"))
COUNTS = svgkit.WIKI / "_source" / "divergence-counts.json"

# What admits each register class, in plain English (docs/COMPATIBILITY.md section 4; same wording as the
# Compatibility wiki page). A class missing here falls back to the register heading's own description.
MEANING = {
    "CRASH": "pre-commit crashes or hangs; snp handles it",
    "DATA": "pre-commit loses or corrupts user data",
    "SEC": "pre-commit has a security bug",
    "STORE and BRAND": "snp's own cache and its own name",
    "PLAT": "no unsafe code, or a platform crash fix",
    "PERF": "speed, invisible in hook output",
    "EXT": "visible only when you use an snp extension",
    "DIAG": "stderr-only notes; stdout and exit codes unchanged",
    "TIERB": "Python-internal bytes that cannot be reproduced",
}
# The classes admitted because pre-commit itself is wrong there (COMPATIBILITY K4 a-c): warm hues, and the subtitle.
BUG_CLASSES = ("CRASH", "DATA", "SEC")

# Colour per class (the colour follows the class, never its rank), as (light token, dark token) from svgkit.PALETTES
# or svgkit.TERMINAL ("T:" prefix). Warm hues for the pre-commit-bug classes, cool hues for the rest. Chosen with the
# dataviz palette validator for the current clockwise order: every adjacent pair (including PERF -> CRASH) has an
# unsimulated OKLab dE >= 15 and protan/deutan dE >= 7.4 in both themes; labels carry the identity anyway.
COLOURS = {
    "CRASH": ("danger", "danger"),
    "DATA": ("accent", "accent"),
    "SEC": ("T:dots0", "danger_bg"),
    "EXT": ("compare", "text2"),
    "PLAT": ("success", "success"),
    "STORE and BRAND": ("T:turq_bg", "T:turq_bg"),
    "DIAG": ("T:dots2", "success_bg"),
    "TIERB": ("compare2", "compare2"),
    "PERF": ("text2", "compare"),
}
SPARE_COLOURS = (("orange", "orange"), ("muted", "muted"), ("warning", "warning"))

# ---- geometry ---------------------------------------------------------------------------------------------------
W = 880
PAD = 24
R_OUT = 122                # outer radius of the ring
RING = 28                  # ring thickness
R_MID = R_OUT - RING / 2
GAP = 2.0                  # px of canvas between arcs (at the ring's mid radius)
CX = PAD + 20 + R_OUT
LIST_X = CX + R_OUT + 42   # swatch column
X_RIGHT = W - PAD - 6      # counts end here
HEAD_Y = 112               # baseline of the list's column headers
ROW_TOP = HEAD_Y + 10
ROW_H = 32

# ---- animation (seconds) ----------------------------------------------------------------------------------------
T_START = 0.4
T_SWEEP = 2.4              # the whole ring, at constant angular speed
T_ROW = 0.45
T_CENTRE = 0.7
T_TRACK_OUT = 0.3          # the guide track fades out once the ring is closed


# ---- data -------------------------------------------------------------------------------------------------------
def _register(text: str) -> tuple[str, list[dict]]:
    """Parse docs/COMPATIBILITY.md section 5: the reference version and one entry per '### 5.N' class table."""
    sec = re.search(r"^## 5\. .*?$(.*?)^## 6\.", text, re.M | re.S)
    if not sec:
        raise SystemExit("divergence_donut: section 5 (the register) not found in COMPATIBILITY.md")
    head = re.search(r"^## 5\. .*?pre-commit (\d+\.\d+\.\d+)", text, re.M)
    classes = []
    for m in re.finditer(r"^### (5\.\d+) (.+?) — (.+?)$(.*?)(?=^### |\Z)", sec.group(1), re.M | re.S):
        rows = re.findall(r"^\| (D-[A-Z]+-\d+) \|(.*)$", m.group(4), re.M)
        ids = [rid for rid, _ in rows]
        # A row may name its class explicitly ("… — class DATA"); that class can differ from the section's.
        marks = {rid: mk.group(1) for rid, rest in rows if (mk := re.search(r"— class ([A-Z]+)\b", rest))}
        classes.append({"section": m.group(1), "class": m.group(2).strip(), "title": m.group(3).strip(),
                        "count": len(ids), "ids": ids, "marked": marks})
    return (head.group(1) if head else ""), classes


def from_snapshot(snap: pathlib.Path) -> dict:
    files = sorted(p for p in (snap / "docs" / "divergences").glob("D-*.md"))
    file_ids = [p.stem for p in files]
    prefix_counts: dict[str, int] = {}
    for fid in file_ids:
        prefix = fid.rsplit("-", 1)[0]
        prefix_counts[prefix] = prefix_counts.get(prefix, 0) + 1
    version, classes = _register((snap / "docs" / "COMPATIBILITY.md").read_text(encoding="utf-8"))
    reg_ids = [i for c in classes for i in c["ids"]]

    unit = differential = 0
    for rid in reg_ids:
        guard = snap / "tests" / "differential" / "divergences" / f"{rid}.yaml"
        if guard.is_file() and re.search(r"^status: unit\b", guard.read_text(encoding="utf-8"), re.M):
            unit += 1
        elif guard.is_file():
            differential += 1

    # IDs whose prefix is not their register class ("STORE and BRAND" covers D-STORE and D-BRAND), and rows whose
    # explicit "— class X" mark names a class other than their section's (counted once, in the section).
    outside = {}
    second_class = {}
    for c in classes:
        parts = {part.strip() for part in c["class"].split(" and ")}
        own = {f"D-{part}" for part in parts}
        for rid in c["ids"]:
            if rid.rsplit("-", 1)[0] not in own:
                outside[rid] = c["class"]
        for rid, mark in c.get("marked", {}).items():
            if mark not in parts:
                second_class[rid] = mark

    newest = max(p.stat().st_mtime for p in files)  # git archive sets mtimes to the commit time
    return {
        "source": "docs/divergences/*.md, docs/COMPATIBILITY.md section 5, tests/differential/divergences/*.yaml",
        "snapshot": "origin/main",
        "date": datetime.datetime.fromtimestamp(newest, tz=datetime.timezone.utc).date().isoformat(),
        "reference": f"pre-commit {version}" if version else "pre-commit",
        "files": len(file_ids),
        "register_ids": len(reg_ids),
        "files_not_in_register": sorted(set(file_ids) - set(reg_ids)),
        "register_ids_without_file": sorted(set(reg_ids) - set(file_ids)),
        "guards": {"differential_scenarios": differential, "unit_tests": unit},
        "prefix_counts": dict(sorted(prefix_counts.items())),
        "outside_prefix": outside,
        "second_class": second_class,
        "classes": classes,
    }


def load() -> dict:
    if (SNAP / "docs" / "divergences").is_dir() and (SNAP / "docs" / "COMPATIBILITY.md").is_file():
        data = from_snapshot(SNAP)
        COUNTS.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"read {SNAP}; wrote {COUNTS}")
    else:
        data = json.loads(COUNTS.read_text(encoding="utf-8"))
        print(f"{SNAP} not found; read {COUNTS}")
    if data["files"] != data["register_ids"]:
        print(f"note: {data['files']} rationale files but {data['register_ids']} register IDs; "
              "the chart uses the register", file=sys.stderr)
    return data


# ---- drawing helpers --------------------------------------------------------------------------------------------
_NARROW = set("il.,:;!|'1 ()-")
_WIDE = set("mwMW%")


def text_w(s: str, size: float, bold: bool = False) -> float:
    """Rough advance width of a system sans; used only for layout decisions."""
    em = 0.0
    for ch in s:
        if ch in _NARROW:
            em += 0.30
        elif ch in _WIDE:
            em += 0.82
        elif ch.isupper():
            em += 0.68
        else:
            em += 0.55
    return em * size * (1.06 if bold else 1.0)


def colour(theme: str, token: str) -> str:
    if token.startswith("T:"):
        key = token[2:]
        if key.startswith("dots"):
            return svgkit.TERMINAL["dots"][int(key[4:])]
        return svgkit.TERMINAL[key]
    return svgkit.PALETTES[theme][token]


def class_colour(theme: str, cls: str, spare: list) -> str:
    pair = COLOURS.get(cls)
    if pair is None:  # a class this generator does not know yet: take the next spare hue
        pair = spare.pop(0) if spare else ("muted", "muted")
        COLOURS[cls] = pair
    return colour(theme, pair[0] if theme == "light" else pair[1])


def polar(angle_deg: float, r: float, cy: float) -> tuple[float, float]:
    a = math.radians(angle_deg)
    return CX + r * math.cos(a), cy + r * math.sin(a)


def arc_path(a0: float, a1: float, r: float, cy: float) -> str:
    x0, y0 = polar(a0, r, cy)
    x1, y1 = polar(a1, r, cy)
    large = 1 if a1 - a0 > 180 else 0
    return f"M{x0:.2f} {y0:.2f}A{r} {r} 0 {large} 1 {x1:.2f} {y1:.2f}"


def plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def pack(segments: list[str], size: float, max_w: float) -> list[str]:
    """Lay out ' · '-separated segments in lines no wider than max_w, breaking inside a segment only when it alone
    is too wide; a line never starts with a lower-case letter."""
    lines: list[str] = []
    cur = ""
    for seg in segments:
        trial = f"{cur} · {seg}" if cur else seg
        if text_w(trial, size) <= max_w:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        cur = ""
        for word in seg.split(" "):
            trial = f"{cur} {word}" if cur else word
            if cur and text_w(trial, size) > max_w:
                lines.append(cur)
                cur = word
            else:
                cur = trial
    if cur:
        lines.append(cur)
    return [line[:1].upper() + line[1:] for line in lines]


# ---- the chart --------------------------------------------------------------------------------------------------
def ordered(d: dict) -> list[dict]:
    """The non-empty classes in ring order: by count, ties in register order."""
    order = {c["section"]: i for i, c in enumerate(d["classes"])}
    return sorted((c for c in d["classes"] if c["count"]), key=lambda c: (-c["count"], order[c["section"]]))


def alt_text(d: dict) -> str:
    """The <img alt> for the wiki page (≤ 200 characters): what the chart shows, every count included."""
    classes = ordered(d)
    total = sum(c["count"] for c in classes)
    bug = [c for c in classes if c["class"] in BUG_CLASSES]
    rest = [c for c in classes if c["class"] not in BUG_CLASSES]
    nb = sum(c["count"] for c in bug)
    bug_s = [f"{c['class']} {c['count']}" for c in bug]
    return (f"{total} deliberate divergences from {d['reference']}: "
            + ", ".join(bug_s[:-1]) + (" and " if len(bug_s) > 1 else "") + bug_s[-1]
            + f" ({nb}, {round(100 * nb / total)}%: pre-commit crashes, data loss, security bugs); "
            + ", ".join(f"{c['class']} {c['count']}" for c in rest))


def build(theme: str, d: dict) -> str:
    p = svgkit.PALETTES[theme]
    classes = ordered(d)
    total = sum(c["count"] for c in classes)
    n = len(classes)
    bugs = sum(c["count"] for c in classes if c["class"] in BUG_CLASSES)
    spare = list(SPARE_COLOURS)
    for c in classes:
        c["colour"] = class_colour(theme, c["class"], spare)
        c["label"] = c["class"]
        c["meaning"] = MEANING.get(c["class"], c["title"])

    ref = d["reference"]
    title = f"Every deliberate difference from {ref}, by class"
    # Membership, not cause: other classes hold pre-commit bugs too (PLAT admits platform crash fixes), so "53 exist
    # because pre-commit crashes…" would undercount. The class names tie the sentence to the three warm rows.
    bug_names = [c["class"] for c in classes if c["class"] in BUG_CLASSES]
    bug_list = ", ".join(bug_names[:-1]) + (" and " if len(bug_names) > 1 else "") + bug_names[-1]
    subtitle = (f"{bugs} of the {total} ({round(100 * bugs / total)}%) are in the {bug_list} classes: "
                f"pre-commit crashes, loses data or has a security bug there.")
    g = d["guards"]
    guards = f"{g['differential_scenarios']} differential scenarios"
    if g["unit_tests"]:
        guards += f", {plural(g['unit_tests'], 'unit test')}"
    # Which count the chart uses (the register's), and the IDs whose prefix is not their class.
    by_class: dict[str, list[str]] = {}
    for rid, cls in d["outside_prefix"].items():
        by_class.setdefault(cls, []).append(rid)
    moved = []
    for i, (cls, ids) in enumerate(by_class.items()):
        verb = ("is in " if len(ids) == 1 else "are in ") if i == 0 else "in "
        moved.append(f"{', '.join(_compact(ids))} {verb}{cls}")
    count_src = "counted per register section (COMPATIBILITY.md §5)"
    if d["files"] != d["register_ids"]:
        count_src += f", {d['register_ids']} IDs ({d['files']} rationale files)"
    footnote = [
        f"Source: docs/divergences ({d['snapshot']}, {d['date']})",
        f"every divergence is guarded by a test ({guards})",
        count_src + (f": {', '.join(moved)}" if moved else ""),
    ]
    # Rows the register marks with a second class (D-EXT-04 is always on and class DATA, so the EXT row's meaning
    # does not hold for it): say so rather than let the "Admitted because" column overstate.
    second = [f"{rid} as class {cls}" for rid, cls in d.get("second_class", {}).items()]
    if second:
        footnote.append("each entry counts once, in its section; the register also marks "
                        + (", ".join(second[:-1]) + " and " if len(second) > 1 else "") + second[-1])
    foot_lines = pack(footnote, 13, W - 2 * PAD)

    list_bottom = ROW_TOP + n * ROW_H
    cy = (HEAD_Y - 14 + list_bottom) / 2
    foot_y = max(list_bottom, cy + R_OUT) + 38
    H = int(foot_y + 20 * (len(foot_lines) - 1) + 24)

    rows_desc = "; ".join(f"{c['label']} {c['count']} ({c['meaning']})" for c in classes)
    desc = (f"Donut chart of the {total} deliberate divergences of snp from {ref}, one arc per register class, "
            f"largest first: {rows_desc}. {subtitle} {'; '.join(footnote)}.")

    # Fades animate fill-/stroke-opacity, not opacity: headless Chrome (svgkit.render_png) runs `opacity`
    # animations on the compositor clock, so QA frames would show the rows late.
    css = (
        f"text{{font-family:{svgkit.FONT_SANS};fill:{p['text']}}}"
        f".t{{font-size:17px;font-weight:600}}"
        f".st{{font-size:14px;fill:{p['text2']}}}"
        f".hd{{font-size:13px;fill:{p['muted']}}}"
        f".cl{{font-size:14px;font-weight:600}}"
        f".mn{{font-size:13px;fill:{p['text2']}}}"
        f".ct{{font-size:15px;font-weight:600;font-variant-numeric:tabular-nums}}"
        f".big{{font-size:48px;font-weight:700;letter-spacing:-1px}}"
        f".cap{{font-size:14px;fill:{p['text2']}}}"
        f".ft{{font-size:13px;fill:{p['muted']}}}"
        f".rule{{stroke:{p['grid']};stroke-width:1}}"
        # The track only guides the eye while the arcs draw; its final (static) state is hidden, so the gaps
        # between finished arcs are true canvas colour, as in the reduced-motion picture.
        f".track{{fill:none;stroke:{p['canvas2']};stroke-width:{RING};stroke-opacity:0;"
        f"animation:trk {T_START + T_SWEEP + T_TRACK_OUT:.2f}s linear both}}"
        f"@keyframes trk{{0%,{100 * (T_START + T_SWEEP) / (T_START + T_SWEEP + T_TRACK_OUT):.1f}%"
        f"{{stroke-opacity:1}}to{{stroke-opacity:0}}}}"
        f".arc{{fill:none;stroke-width:{RING};stroke-dasharray:100 101;animation:draw linear both}}"
        f".row{{animation:row {T_ROW}s ease-out both}}"
        f".ctr{{transform-box:fill-box;transform-origin:50% 50%;"
        f"animation:pop {T_CENTRE}s cubic-bezier(.16,1,.3,1) both;animation-delay:{T_START + T_SWEEP - 0.35:.2f}s}}"
        f"@keyframes draw{{from{{stroke-dashoffset:100}}to{{stroke-dashoffset:0}}}}"
        f"@keyframes row{{from{{fill-opacity:0;stroke-opacity:0;transform:translateX(-8px)}}"
        f"to{{fill-opacity:1;stroke-opacity:1;transform:none}}}}"
        f"@keyframes pop{{from{{fill-opacity:0;transform:scale(.9)}}to{{fill-opacity:1;transform:none}}}}"
    )

    out = [svgkit.svg_open(W, H, title, desc, ident=f"divdonut-{theme}"), svgkit.style_block(css)]
    out.append(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="{p["canvas"]}" '
               f'stroke="{p["border"]}"/>')
    out.append(f'<text class="t" x="{PAD}" y="{PAD + 18}">{svgkit.esc(title)}</text>')
    out.append(f'<text class="st" x="{PAD}" y="{PAD + 42}">{svgkit.esc(subtitle)}</text>')

    # The ring: a faint track (visible while the arcs draw), then the arcs.
    out.append(f'<circle class="track" cx="{CX}" cy="{cy:.1f}" r="{R_MID}"/>')
    gap_deg = math.degrees(GAP / R_MID)
    angle = -90.0
    t = T_START
    for c in classes:
        span = 360.0 * c["count"] / total
        dur = T_SWEEP * c["count"] / total
        c["delay"] = t
        path = arc_path(angle + gap_deg / 2, angle + span - gap_deg / 2, R_MID, cy)
        out.append(f'<path class="arc" d="{path}" pathLength="100" stroke="{c["colour"]}" '
                   f'style="animation-duration:{dur:.3f}s;animation-delay:{t:.3f}s"/>')
        angle += span
        t += dur

    # Centre: the total.
    out.append(f'<g class="ctr"><text class="big" x="{CX}" y="{cy - 2:.1f}" text-anchor="middle">{total}</text>'
               f'<text class="cap" x="{CX}" y="{cy + 22:.1f}" text-anchor="middle">deliberate</text>'
               f'<text class="cap" x="{CX}" y="{cy + 40:.1f}" text-anchor="middle">divergences</text></g>')

    # The list: column headers, then one row per class in ring order.
    x_cls = LIST_X + 22
    x_mn = x_cls + 0.95 * max(text_w(c["label"], 14, True) for c in classes) + 16  # text_w runs ~5 % wide
    out.append(f'<text class="hd" x="{x_cls}" y="{HEAD_Y}">Class</text>')
    out.append(f'<text class="hd" x="{x_mn:.0f}" y="{HEAD_Y}">Admitted because</text>')
    out.append(f'<text class="hd" x="{X_RIGHT}" y="{HEAD_Y}" text-anchor="end">Entries</text>')
    out.append(f'<line class="rule" x1="{LIST_X}" y1="{ROW_TOP}" x2="{X_RIGHT + 4}" y2="{ROW_TOP}"/>')
    for i, c in enumerate(classes):
        top = ROW_TOP + i * ROW_H
        mid = top + ROW_H / 2
        out.append(f'<g class="row" style="animation-delay:{c["delay"]:.3f}s">'
                   f'<rect x="{LIST_X}" y="{mid - 6:.1f}" width="12" height="12" rx="3" fill="{c["colour"]}"/>'
                   f'<text class="cl" x="{x_cls}" y="{mid + 5:.1f}">{svgkit.esc(c["label"])}</text>'
                   f'<text class="mn" x="{x_mn:.0f}" y="{mid + 4.5:.1f}">{svgkit.esc(c["meaning"])}</text>'
                   f'<text class="ct" x="{X_RIGHT}" y="{mid + 5:.1f}" text-anchor="end">{c["count"]}</text>'
                   f'<line class="rule" x1="{LIST_X}" y1="{top + ROW_H}" x2="{X_RIGHT + 4}" y2="{top + ROW_H}"/>'
                   f'</g>')

    for i, line in enumerate(foot_lines):
        out.append(f'<text class="ft" x="{PAD}" y="{foot_y + 20 * i:.0f}">{svgkit.esc(line)}</text>')
    out.append("</svg>")
    return "".join(out)


def _compact(ids: list[str]) -> list[str]:
    """['D-MISC-04', 'D-MISC-05', 'D-MISC-06'] -> ['D-MISC-04…06']: runs of consecutive numbers per prefix."""
    out: list[str] = []
    run: list[tuple[str, int]] = []

    def flush() -> None:
        if not run:
            return
        pre, a = run[0]
        b = run[-1][1]
        out.append(f"{pre}-{a:02d}" if a == b else f"{pre}-{a:02d}…{b:02d}")
        run.clear()

    for rid in sorted(ids):
        pre, num = rid.rsplit("-", 1)
        if run and (run[-1][0] != pre or run[-1][1] + 1 != int(num)):
            flush()
        run.append((pre, int(num)))
    flush()
    return out


def main() -> None:
    d = load()
    for theme in ("light", "dark"):
        path = svgkit.write(NAME, build(theme, d), theme)
        print(f"wrote {path} ({path.stat().st_size} bytes)")
    alt = alt_text(d)
    print(f"alt ({len(alt)} chars): {alt}")
    if len(alt) > 200:
        print("note: the alt text is longer than 200 characters (STYLE.txt); shorten it on the page", file=sys.stderr)


if __name__ == "__main__":
    main()
