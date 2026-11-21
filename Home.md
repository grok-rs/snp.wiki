<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/logo.png">
    <img alt="Pixel-art wizard on the bridge to main: a commit runs fmt, lint and test; the formatting fix passes, but lint and test fail, so his staff blocks the commit and main stays green." src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/logo.gif" width="880">
  </picture>
</p>

<p align="center">
  <b>snp</b> · <i>You Shell Not Pass</i><br>
  <i>"You shall not pass!"</i> — every git hook, guarding your commits.
</p>

<p align="center">
  <a href="https://github.com/grok-rs/snp/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/grok-rs/snp?label=release&color=f2c14e"></a>
  <a href="https://github.com/grok-rs/snp/actions/workflows/ci.yml"><img alt="CI status" src="https://github.com/grok-rs/snp/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://crates.io/crates/snp"><img alt="crates.io version of snp" src="https://img.shields.io/crates/v/snp?label=crates.io&color=f2c14e"></a>
  <a href="https://pypi.org/project/snp-cli/"><img alt="PyPI version of snp-cli" src="https://img.shields.io/pypi/v/snp-cli?label=PyPI%20snp-cli&color=f2c14e"></a>
  <a href="https://github.com/grok-rs/snp/blob/main/LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-f2c14e"></a>
</p>

**snp** is a drop-in replacement for [pre-commit](https://pre-commit.com) 4.7.0, written in Rust: the same
`.pre-commit-config.yaml` and `.pre-commit-hooks.yaml`, the same commands, output and exit codes. It adds optional
[lefthook](https://github.com/evilmartians/lefthook)-style extensions and runs the most popular
[pre-commit-hooks](https://github.com/pre-commit/pre-commit-hooks) hooks natively, without starting Python. Your config
works as it is, and nothing changes for git until you run `snp install`.

<sub>The latest release, v2.0.0, targets pre-commit 4.6.2; the next release, 2.0.1, targets 4.7.0.</sub>

**On this page:** [Why snp](#why-snp) · [Quick start](#quick-start) ·
[How snp fits into a commit](#how-snp-fits-into-a-commit) · [Headline numbers](#headline-numbers) ·
[snp vs pre-commit](#snp-vs-pre-commit-at-a-glance) · [Explore the wiki](#explore-the-wiki) ·
[Project links](#project-links)

<p align="center">
  <img alt="Animated terminal: snp doctor reports 0 problems, snp install --install-hooks writes .git/hooks/pre-commit, and snp run --all-files shows all 7 hooks Passed." src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/terminal-quickstart.svg" width="880">
</p>
<p align="center"><sub>Check the repository, switch its hook scripts to snp, run every hook: real output, recorded on Linux.</sub></p>

<details><summary><b>The demo as text</b></summary>

```text
$ snp doctor
info  snp: 2.0.1 (pre-commit 4.7.0 compatible), /home/me/.cargo/bin/snp, invoked as snp
info  store: /home/me/.cache/snp (from default)
info  pre-commit on PATH: /home/me/.local/bin/pre-commit (Python pre-commit 4.1.0)
ok    snp on PATH: /home/me/.cargo/bin/snp
ok    git: 2.43.0
ok    stash: no unrestored stash
0 problem(s): 0 error(s), 0 warning(s).
$ snp install --install-hooks
snp installed at .git/hooks/pre-commit
$ snp run --all-files
trim trailing whitespace.................................................Passed
fix end of files.........................................................Passed
check yaml...............................................................Passed
check for added large files..............................................Passed
check for merge conflicts................................................Passed
lint.....................................................................Passed
unit tests...............................................................Passed
```

Each command's output is a real capture (Linux, git 2.43.0, a build of main: 2.0.1, unreleased) from a repository
whose `.snp.yaml` has five `repo: builtin` hooks and two local hooks, so `--install-hooks` has nothing to build. The
`store:` line is shown in full, as snp prints it for the default location; the animation shortens it.

</details>

## Why snp

<table>
  <tr>
    <td width="33%" valign="top">
      🎯 <b>Compatible to the byte</b><br>
      Invoked as <code>pre-commit</code>, snp prints exactly what pre-commit 4.7.0 prints for a config without snp
      extensions. Every deliberate difference is registered and tested.<br>
      <a href="Compatibility">Compatibility →</a>
    </td>
    <td width="33%" valign="top">
      🏎️ <b>Fast</b><br>
      A single executable, no Python start-up. A <code>git commit</code> through the installed hook took 22.5 ms
      instead of pre-commit's 169.1 ms in CI.<br>
      <a href="Performance">Performance →</a>
    </td>
    <td width="33%" valign="top">
      🔒 <b>Safe</b><br>
      No <code>unsafe</code> code, no panics on any input, verified downloads, and a journaled stash that keeps
      your unstaged work even through a crash.<br>
      <a href="How-It-Works">How It Works →</a>
    </td>
  </tr>
  <tr>
    <td width="33%" valign="top">
      🤝 <b>Side by side</b><br>
      snp keeps its own cache in <code>~/.cache/snp</code> and never touches pre-commit's. Installing it changes
      nothing until you run <code>snp install</code>.<br>
      <a href="Migration-Guide">Migration Guide →</a>
    </td>
    <td width="33%" valign="top">
      ✨ <b>lefthook-style extensions</b><br>
      Parallel priority buckets, groups, per-hook <code>env</code>, <code>stage_fixed</code>, conditions, timeouts
      and a local overlay. All optional: absent keys mean exact pre-commit behaviour.<br>
      <a href="Extensions">Extensions →</a>
    </td>
    <td width="33%" valign="top">
      ⚡ <b>Native fast path</b><br>
      Popular pre-commit-hooks hooks run natively with identical output, and <code>repo: builtin</code> needs no
      clone, no <code>rev</code> and no Python.<br>
      <a href="Fast-Path-and-Builtin-Hooks">Fast Path and Builtin Hooks →</a>
    </td>
  </tr>
</table>

## Quick start

Install snp. The installer downloads the archive for your platform, verifies its SHA-256 checksum and puts `snp` in
`~/.cargo/bin`:

```sh
curl --proto '=https' --tlsv1.2 -LsSf https://github.com/grok-rs/snp/releases/latest/download/snp-installer.sh | sh
snp --version
```

Other channels:

* **Windows (PowerShell):** `powershell -ExecutionPolicy Bypass -c "irm https://github.com/grok-rs/snp/releases/latest/download/snp-installer.ps1 | iex"`
* **Homebrew (macOS, Linux):** `brew install grok-rs/tap/snp`
* **crates.io:** `cargo install --locked snp` (or `cargo binstall snp`)
* **PyPI:** `pipx install snp-cli` or `uv tool install snp-cli` (the PyPI name `snp` is an unrelated placeholder)
* **Archives** for Linux (glibc and static musl), macOS and Windows, x86_64 and arm64, with checksums, SBOMs and
  attestations: [releases page](https://github.com/grok-rs/snp/releases)

Every channel installs only `snp`; none of them creates a `pre-commit` executable.

Then, in a repository with a `.pre-commit-config.yaml`:

```sh
snp doctor                    # which tool does git run today for each hook type?
snp install --install-hooks   # switch this repository's hook scripts to snp
snp run --all-files           # exactly `pre-commit run --all-files`
```

| Command | What it does |
|---|---|
| `snp doctor` | Checks all ten hook types and shows, for each hook script present, which tool git runs today (pre-commit, prek, snp or your own script) and whether commits keep working. It changes nothing. |
| `snp install --install-hooks` | Switches the default hook types (`pre-commit` unless `default_install_hook_types` says otherwise) to snp, replacing pre-commit's or prek's scripts in place, and builds every hook environment now, so the first commit is fast. |
| `snp run --all-files` | Runs every hook on every file, with the options, output and exit code of `pre-commit run --all-files`. |

* No config yet? Start from `snp sample-config > .pre-commit-config.yaml`.
* Scripts or IDEs that call `pre-commit`? `snp self alias install` makes that name run snp, byte-identical to
  pre-commit 4.7.0 (opt-in).
* In GitHub Actions, replace `pre-commit/action` with `grok-rs/snp-action` and change your cache keys:
  [CI Integration](CI-Integration).

> [!TIP]
> [Getting Started](Getting-Started) walks through your first five minutes, [Installation](Installation) covers every
> channel, and the [Migration Guide](Migration-Guide) has the full switch-over checklist and the rollback.

## How snp fits into a commit

```mermaid
flowchart TD
    A["git commit"] --> B[".git/hooks/pre-commit"]
    B -->|"exec snp hook-impl"| C["snp"]
    C --> D{"Which hook?"}
    D -->|"pre-commit-hooks, builtin"| E["Native fast path"]
    D -->|"any other hook"| F["Language environment"]
    E --> G{"All passed?"}
    F --> G
    G -->|"yes"| H["Commit created"]
    G -->|"no"| I["Commit blocked"]
```

* **The hook script** that `snp install` writes is a small POSIX `sh` script that embeds the path of `snp`, so GUI
  clients with a minimal `PATH` still find it.
* **Your unstaged changes** are set aside in a journaled stash before the hooks run and put back afterwards. If a run
  is killed before it can restore them, the next run tells you where they are saved and the exact command that
  restores them.
* **Each hook** from pre-commit-hooks runs natively when its native port is verified identical (`repo: builtin` hooks
  always do). Every other hook runs as pre-commit would run it, in its language environment, built once in snp's own
  cache.

## Headline numbers

Median wall time in CI, lower is better:

| Scenario | pre-commit 4.7.0 | snp | snp is |
|---|---:|---:|---:|
| `git commit` through the installed hook, 10 no-op hooks (B9) | 169.1 ms | 22.5 ms | **7.5× faster** |
| `run` with 10 no-op hooks, nothing staged (B3) | 159.6 ms | 17.0 ms | **9.4× faster** |
| `run --all-files`: 13 pre-commit-hooks hooks on 960 files (B6) | 902.5 ms | 27.6 ms | **33× faster** |
| The same, starting from an empty cache (B7) | 3,248.7 ms | 39.3 ms | **83× faster** |
| `run --all-files`: one hook on 50 000 files (B4) | 894.6 ms | 127.3 ms | **7.0× faster** |

The 13 hooks of B6 and B7 run on snp's native fast path, so an empty cache costs snp almost nothing, while pre-commit
first clones pre-commit-hooks and builds a Python environment for them.

<sub>Source: the <code>bench.yml</code> e2e job of PR #74's <a href="https://github.com/grok-rs/snp/actions/runs/44901845802">run 44901845802</a>,
2026-11-21, on a GitHub Actions ubuntu runner (linux-x86_64, gnu). snp built from the exact code merged as main <code>95ba5fc26b</code>;
pre-commit 4.7.0 on CPython 3.12.3. <code>hyperfine -N -w 5 -r 50</code> (fewer runs for slow scenarios), hermetic
environment, local mirrors, no network.</sub>

> [!NOTE]
> In the same run snp was faster than pre-commit in all 12 scenarios; its smallest lead, 1.4×, was when stashing a
> 10 MiB unstaged change (B8: 376.9 ms vs 529.3 ms). prek 0.5.11 was faster in 3 of the 12 (B2, B8, B11), and snp
> in the other 9. [Performance](Performance) shows all 12 scenarios and how they are measured.

## snp vs pre-commit at a glance

| Area | Same as pre-commit 4.7.0 | Added by snp (all optional) |
|---|---|---|
| Config files | `.pre-commit-config.yaml` and `.pre-commit-hooks.yaml`: same schema, defaults, validation messages and `[WARNING]` lines | `.snp.yaml` as an alternative name, [extension keys](Extensions), `repo: builtin`, a personal local overlay |
| Commands | all 16 commands with the same options: `run`, `install`, `autoupdate`, `gc`, `try-repo`, … | `doctor`, `list`, `config dump` / `schema`, `cache`, `migrate lefthook` / `builtin` / `upstream`, `self alias`, `self check`, `completions` |
| Output and exit codes | for a config without snp extensions: byte-identical when invoked as `pre-commit`, identical up to the tool's name when invoked as `snp` | `output: summary` (durations and counts) and `output: quiet` (failures only) |
| Hooks | all 21 hook languages | concurrent priority buckets, groups (`snp run --group`), per-hook `env`, `timeout`, `skip` / `only` conditions, `stage_fixed`, `root`, `interactive` |
| pre-commit-hooks | the hooks' output, file changes and exit codes | a native implementation instead of a Python environment |
| Environment variables | `SKIP`, `PRE_COMMIT_COLOR`, … keep their meaning | `SNP_*` variables such as `SNP_OUTPUT` and `SNP_SKIP_GROUPS` ([all of them](CLI-Reference#environment-variables)) |
| Cache | hook environments built on first use, or ahead of time by `install --install-hooks` | its own cache, `~/.cache/snp` (or `$SNP_HOME`); pre-commit's is never read or written |
| Hook scripts | the installed scripts behave identically | pre-commit's, prek's and snp 1.x scripts recognised and replaced in place; the script embeds snp's path and also runs under BusyBox `ash` |

Every deliberate difference from pre-commit has an ID, a reason and a differential test: see
[Compatibility](Compatibility) and the
[DIVERGENCES book](https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md).

## Explore the wiki

<table>
  <tr>
    <td width="33%" valign="top">🚀 <a href="Getting-Started"><b>Getting Started</b></a><br>Install, check a repository, install the hooks and make your first commit.</td>
    <td width="33%" valign="top">📦 <a href="Installation"><b>Installation</b></a><br>Every channel, verifying a release, completions, the <code>pre-commit</code> alias, uninstalling.</td>
    <td width="33%" valign="top">🔀 <a href="Migration-Guide"><b>Migration Guide</b></a><br>Switch from pre-commit, prek or lefthook step by step, and roll back any time.</td>
  </tr>
  <tr>
    <td width="33%" valign="top">⚙️ <a href="Configuration"><b>Configuration</b></a><br>Config file lookup, sharing a config with pre-commit, validation, the local overlay.</td>
    <td width="33%" valign="top">✨ <a href="Extensions"><b>Extensions</b></a><br>Priority buckets, groups, <code>env</code>, <code>stage_fixed</code>, conditions, timeouts, output modes.</td>
    <td width="33%" valign="top">⚡ <a href="Fast-Path-and-Builtin-Hooks"><b>Fast Path and Builtin Hooks</b></a><br>Native pre-commit-hooks, <code>repo: builtin</code>, and when snp falls back to Python.</td>
  </tr>
  <tr>
    <td width="33%" valign="top">🤖 <a href="CI-Integration"><b>CI Integration</b></a><br><code>snp-action</code>, cache keys, GitLab, Azure, CircleCI, containers, pre-commit.ci.</td>
    <td width="33%" valign="top">🧰 <a href="CLI-Reference"><b>CLI Reference</b></a><br>Every command with its key options, exit codes and environment variables.</td>
    <td width="33%" valign="top">📊 <a href="Performance"><b>Performance</b></a><br>CI benchmarks against pre-commit and prek, including where snp is slower.</td>
  </tr>
  <tr>
    <td width="33%" valign="top">🧠 <a href="How-It-Works"><b>How It Works</b></a><br>Brands, the run pipeline, the stash guard, the cache and the safety engineering.</td>
    <td width="33%" valign="top">🛡️ <a href="Compatibility"><b>Compatibility</b></a><br>The parity contract, the register of divergences, and how parity is tested.</td>
    <td width="33%" valign="top">🩺 <a href="Troubleshooting"><b>Troubleshooting</b></a><br><code>snp doctor</code>, common problems, logs, crash reports and the FAQ.</td>
  </tr>
</table>

## Project links

* 📦 [Releases](https://github.com/grok-rs/snp/releases): installers, archives, checksums, SBOMs
* 🐞 [Issues](https://github.com/grok-rs/snp/issues): bug reports and questions
* 📝 [Changelog](https://github.com/grok-rs/snp/blob/main/CHANGELOG.md): what changed in each release, and what is
  coming next
* ⚖️ [License](https://github.com/grok-rs/snp/blob/main/LICENSE): MIT
* 📚 [`docs/user`](https://github.com/grok-rs/snp/tree/main/docs/user): the canonical user documentation, with the
  [CLI reference](https://github.com/grok-rs/snp/blob/main/docs/user/reference/cli.md) and every last flag and edge
  case
* 🤖 [snp-action](https://github.com/grok-rs/snp/blob/main/docs/user/ci.md#snp-action): `grok-rs/snp-action`, the
  GitHub Action that replaces `pre-commit/action`

---
<p align="center"><a href="Getting-Started">Getting Started →</a></p>
