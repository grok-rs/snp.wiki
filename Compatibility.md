**What "drop-in replacement for pre-commit" means, in precise terms.** This page sets out the parity contract, the
register of every deliberate difference and why each one exists, how parity is tested against the real pre-commit,
and which hook languages and platforms snp supports. Read it before you switch a team or a CI pipeline over.

**On this page:** [The contract](#the-contract) · [Two names, one binary](#two-names-one-binary) ·
[Deliberate divergences](#deliberate-divergences) · [Not divergences](#not-divergences) ·
[Python behaviour reproduced](#python-behaviour-reproduced) · [How parity is tested](#how-parity-is-tested) ·
[Supported hook languages](#supported-hook-languages) · [Platforms](#platforms) ·
[Check your own repository](#check-your-own-repository)

> [!NOTE]
> The compatibility target moves with snp's releases: **v2.0.0 targets pre-commit 4.6.2; the next release, 2.0.1,
> targets 4.7.0.** The two pre-commit versions differ only in how `language: node` installs run `npm install`, and snp
> already behaved like 4.7.0 there. This page describes `main`, so it says 4.7.0.

## The contract

snp's reference is **pre-commit 4.7.0** together with the libraries it pins: cfgv 3.5.0, identify 2.6.20 and PyYAML
6.0.3 with libyaml. snp implements all 16 pre-commit commands, and it makes six promises:

| Promise | What it means for you |
|---|---|
| **Same inputs** | Every `.pre-commit-config.yaml` and `.pre-commit-hooks.yaml` that pre-commit accepts, snp accepts with the same meaning. Every one it rejects, snp rejects with the same message, except where pre-commit crashes. |
| **Same bytes** | For a config that uses no snp extension, invoked as `pre-commit`, snp's stdout, stderr and exit code are byte-identical to pre-commit's. Invoked as `snp`, they are identical apart from the tool's name. |
| **Same side effects** | The working tree (bytes and file modes), the index, refs, the stash list and the behaviour of installed hook scripts all end up identical. |
| **Registered divergences** | snp differs only where pre-commit crashes, hangs, loses data or has a security bug, or where an owner decision forces it. Each difference has an ID, a rationale and a test. |
| **Fail closed** | No divergence turns a failure into success unless every selected hook actually ran and passed. |
| **Additive extensions** | snp-only keys, options and commands never change what a config that does not use them produces. They also never break an abbreviation of a pre-commit option: `--all` still means `--all-files`. |

The user-facing summary is [docs/user/compatibility.md][user-compat]. The normative policy, including how each promise
is proven, is [docs/COMPATIBILITY.md][compat-policy].

### What is compared, and how strictly

Not every byte can be identical: durations and temporary file names differ from run to run, even between two runs of
pre-commit. So every output falls into one of three tiers:

| Tier | Compared | Covers |
|---|---|---|
| **A** byte-exact | every byte | everything not listed below: hook output, `Passed`/`Failed` lines, error messages, exit codes, files written |
| **B** semantic | same exit code and stream, structure compared | texts that contain Python internals: the crash-log body below its version block, Python tracebacks (compared by their last line), localized Windows `[WinError N]` texts |
| **C** ignored | not compared | values that differ by design or by chance: durations, temporary file names and process ids, cache root paths (the caches differ), installer chatter between `Installing environment` lines |

Some of pre-commit's own output is not deterministic, for example the iteration order of a Python `set`, or exactly
where the file list is split when it comes within a few bytes of the command-line limit. In those places snp always
prints one of the outputs pre-commit could print.

## Two names, one binary

Scripts and CI jobs often check pre-commit's exact output, so snp can print exactly that. It can also name itself in
its own messages. The binary picks one of two **brands** from the name it was invoked under (the basename of
`argv[0]`, without `.exe` on Windows). No environment variable overrides the choice.

| Invoked as | Brand | Behaviour |
|---|---|---|
| `pre-commit` (the alias, a copy or a link) | **compat** | pre-commit 4.7.0 byte for byte: `--version` prints `pre-commit 4.7.0`, help and error texts are pre-commit's, and snp-only commands and options are rejected with pre-commit's own `invalid choice` / `unrecognized arguments` errors. |
| anything else (`snp`) | **snp** | the same behaviour and layout, every snp command and option available, and the tool named `snp` in its own messages. |

You create the alias with `snp self alias install` (see [the `pre-commit` alias](Installation#the-pre-commit-alias)). Hook scripts written through the
alias keep the compat brand on every commit. Environment variables (`SNP_*`) work in both brands.

In the snp brand, a fixed list of texts names `snp` instead of `pre-commit`. A few examples:

| pre-commit (and the compat brand) | snp brand |
|---|---|
| `pre-commit 4.7.0` (from `--version`) | `snp X.Y.Z` (snp's own version) |
| `pre-commit installed at .git/hooks/pre-commit` | `snp installed at .git/hooks/pre-commit` |
| ``reproduce locally with: `pre-commit run --all-files`.`` | ``reproduce locally with: `snp run --all-files`.`` |
| `usage: pre-commit run …`, `pre-commit: error: …` | `usage: snp run …`, `snp: error: …` (re-wrapped for the shorter name, exactly as argparse would wrap it) |
| `Try upgrading identify and pre-commit?` | `Try upgrading snp?` |
| crash log `pre-commit.log` | `snp.log` |

**Never renamed, in either brand:** the file names `.pre-commit-config.yaml` and `.pre-commit-hooks.yaml`, the
environment variables `PRE_COMMIT_*` and `SKIP`, the lines `pre-commit hook(s) made changes.` and `Your pre-commit
configuration is unstaged.` (CI scripts grep for them), and `https://pre-commit.com/…` URLs. The complete substitution
list is §3.3 of [docs/COMPATIBILITY.md][compat-policy]. More on brands: [How It Works](How-It-Works#one-binary-two-brands).

## Deliberate divergences

Sometimes the byte-identical answer is the wrong one: pre-commit crashes, hangs, silently loses your unstaged work or
has a security bug. snp fixes those cases, plus the few that its own design forces (see the admission rule below), and
writes every difference down in a public **register of divergences**. On `main` the register holds **91 entries**.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/divergence-donut-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/divergence-donut-light.svg">
  <img alt="91 deliberate divergences from pre-commit 4.7.0: CRASH 26, DATA 17 and SEC 10 (53, 58%: pre-commit crashes, data loss, security bugs); EXT 9, PLAT 7, STORE and BRAND 6, DIAG 6, TIERB 6, PERF 4" src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/divergence-donut-light.svg" width="880">
</picture>
</p>

### The admission rule

A difference from pre-commit 4.7.0 is admitted to the register only when one of these holds:

1. **pre-commit crashes or hangs** (an exit-3 traceback, a double fault, a hang). snp behaves sensibly and fails closed.
2. **pre-commit loses or corrupts your data**: the working tree, the index, unstaged work, config files or hook scripts.
3. **pre-commit has a security bug**: path traversal, injection, unverified downloads, unbounded resources.
4. **An owner decision forces it**: snp's own cache, its own name, no `unsafe` code, performance, or an extension
   that is active only when you use it.

Each entry has an ID, a rationale that names the pre-commit code that misbehaves, examples, and a test that must
**keep diverging**: a differential scenario, or unit tests where the command line cannot reach the difference. If a
difference stops reproducing, the build fails. So does a difference that has no entry. The register cannot drift out
of date in either direction.

### The register at a glance

| Class | Entries | Admitted because | For example |
|---|---:|---|---|
| CRASH | 26 | pre-commit crashes or hangs | a FIFO passed with `--files` is classified instead of hanging forever ([D-CRASH-09][d-crash-09]) |
| DATA | 17 | pre-commit loses or corrupts user data | on `SIGTERM`, snp restores your unstaged changes before it exits ([D-DATA-02][d-data-02]) |
| SEC | 10 | pre-commit has a security bug | node, go, rustup and ruby helper downloads are checksum-verified ([D-SEC-08][d-sec-08]) |
| STORE and BRAND | 6 | snp's own cache (3) and its own name (3) | the cache is `~/.cache/snp`, never pre-commit's ([D-STORE-01][d-store-01]) |
| PLAT | 7 | no `unsafe` code, or a platform crash fix | on Windows, a config on another drive no longer crashes ([D-PLAT-06][d-plat-06]) |
| PERF | 4 | speed, invisible in hook output | pre-commit-hooks hooks run [natively](Fast-Path-and-Builtin-Hooks) with identical output ([D-PERF-03][d-perf-03]) |
| EXT | 9 | visible only when you use an snp extension | extension keys take effect instead of warning ([D-EXT-01][d-ext-01]) |
| DIAG | 6 | stderr-only notes; stdout and exit codes unchanged | a warning on git older than 2.31 ([D-DIAG-01][d-diag-01]) |
| TIERB | 6 | Python-internal bytes that cannot be reproduced | the crash-log body is an error chain, not a Python traceback ([D-MISC-08][d-misc-08]) |
| **Total** | **91** | | |

Counts follow the register's sections in [docs/COMPATIBILITY.md][compat-policy] §5. A few IDs carry a prefix that
differs from their section: D-DATA-04 is in STORE, D-MISC-02 in BRAND, and D-MISC-04 to D-MISC-09 are in TIERB. Two
entries also serve a second purpose: D-EXT-04 protects data, and D-PLAT-03 is security relevant.

### Five examples

**[D-CRASH-01][d-crash-01]: a pre-release in `minimum_pre_commit_version`.** pre-commit means to validate this key,
but a value it cannot parse escapes its validator and crashes it:

```yaml
minimum_pre_commit_version: "4.6.3rc1"
repos: []
```

`pre-commit validate-config .pre-commit-config.yaml` exits **3** and writes a crash log:

```text
An unexpected error has occurred: ValueError: invalid literal for int() with base 10: '3rc1'
Check the log at <store>/pre-commit.log
```

snp reports the same Python message as an ordinary validation error and exits **1**:

```text

==> File .pre-commit-config.yaml
==> At Config()
==> At key: minimum_pre_commit_version
=====> invalid literal for int() with base 10: '3rc1'
```

The config is still rejected, under the same key and with the same text. It just no longer looks like a bug in the tool.

**[D-DATA-19][d-data-19]: changes hidden by a clean filter survive the stash.** Before your hooks run, pre-commit saves
your unstaged changes as a patch and then checks out the *whole* tree. A change `git diff` cannot see, such as a line
a clean filter strips or an edit in an `--assume-unchanged` file, is not in the patch, and the checkout overwrites it.
snp checks out only the patch's files. This fix is new on `main` (the next release, 2.0.1).

<details><summary><b>The reproduction from the D-DATA-19 entry</b></summary>

```text
$ git config filter.strip.clean 'grep -v SECRET'; echo 'secret.cfg filter=strip' > .gitattributes
$ printf 'key=1\nSECRET=hunter2\n' > secret.cfg; echo change >> foo     # secret.cfg looks unchanged to git
$ pre-commit run
[WARNING] Unstaged files detected.
[INFO] Stashing unstaged files to /s/patch1794587008-1190673.
identity.............................................(no files to check)Skipped
[INFO] Restored changes from /s/patch1794587008-1190673.
$ cat secret.cfg
key=1
$ snp run
[WARNING] Unstaged files detected.
[INFO] Stashing unstaged files to /s/patches/patch1794587008-1190673.
identity.............................................(no files to check)Skipped
[INFO] Restored changes from /s/patches/patch1794587008-1190673.
$ cat secret.cfg
key=1
SECRET=hunter2
```

The transcripts match (the patch paths differ only because the caches differ). The one difference is the
`SECRET=hunter2` line: pre-commit loses it, snp keeps it.

</details>

**[D-SEC-10][d-sec-10]: a catastrophic regex cannot stall your commit indefinitely.** With
`files: '(?:(?=a)a+)+(?<!a)b'` and a file named 26 × `a` plus `b`, CPython's `re` spends about 5.4 s on that one
name before pre-commit finds no match and skips the hook, and every extra `a` doubles the time (40 of them: about a
day). snp matches patterns that need no backtracking with a linear-time engine. For a pattern that does, it stops
after 10⁸ steps (about 2.5 s here) and fails the run (exit 1) instead of waiting:

```text
An error has occurred: snp: regular expression '(?:(?=a)a+)+(?<!a)b' exceeded the backtracking limit on 'aaaaaaaaaaaaaaaaaaaaaaaaaab'
```

**[D-STORE-01][d-store-01]: a cache of its own.** pre-commit keeps its cache in `$PRE_COMMIT_HOME` or
`~/.cache/pre-commit` (with an SQLite database). snp uses `$SNP_HOME`, else `$XDG_CACHE_HOME/snp`, else `~/.cache/snp`
(on Windows `%USERPROFILE%\.cache\snp`), uses no SQLite, and never reads or writes pre-commit's cache. That is why the
two tools can be installed side by side, and why CI caches need a new path and key (see [CI Integration](CI-Integration)).

**[D-EXT-09][d-ext-09]: the `.snp.yaml` file name.** A repository that uses only snp can name its config `.snp.yaml`.
In the snp brand it wins over `.pre-commit-config.yaml`, with the stderr note `snp: using .snp.yaml; ignoring
.pre-commit-config.yaml (pass -c/--config to choose)`. Through the alias it is read only when
`.pre-commit-config.yaml` is absent. Until you create the file, nothing changes, which is what makes it an EXT entry.

### The full register

The **[DIVERGENCES book][book]** lists all 91 entries, one chapter per class. Each entry gives pre-commit's behaviour,
snp's behaviour, the rationale and examples. It is generated from the register and `docs/divergences/*.md` and checked
in CI, so it stays current.

## Not divergences

Some things look different from pre-commit but are deliberate parity:

* `try-repo` uses a throwaway cache, as pre-commit does, so its `Initializing` and `Installing` lines print on every run.
* Native fast-path hooks parse their arguments with pre-commit's argparse rules for each batch of files, so file names
  that look like options behave exactly as in Python.
* Hook ids containing `:` are plain ids (there is no selector syntax).
* Where pre-commit's order is random (the files of a merge conflict come from a Python `set`), snp uses first-seen
  order, which is one of pre-commit's possible outputs.
* Hooks in a parallel [priority bucket](Extensions) still print in config order, identical to a sequential run.
* Every optimisation snp makes (stat-based change detection, parallel clones and installs with an ordered transcript,
  a cached `git --version`, …) is exact: an equivalence test checks it against the plain path, and it never changes
  output.

### Considered and kept identical

During the compatibility audit, some tempting changes were rejected because they would break parity. snp therefore:

* ignores `NO_COLOR`, `FORCE_COLOR` and `CLICOLOR_FORCE`, as pre-commit does (use `--color` or `PRE_COMMIT_COLOR`);
* keeps pre-commit's `Unexpected key(s)` warning for unknown keys, including `x-*` keys;
* keeps Python's output buffering when stdout is a pipe, rather than printing in strict chronological order;
* prints CRLF line endings for `print()` output on Windows, as Python does;
* prints no snp bug URLs or upgrade hints in the compat brand;
* names its flag `--git-config-hooks`, because `--config-hooks` would have made the `--conf` abbreviation ambiguous.

## Python behaviour reproduced

Much of pre-commit's observable behaviour comes from Python itself: which regexes are valid, how a usage error is
worded, how YAML is typed. snp reproduces the Python versions that pre-commit's users actually run:

| Behaviour | Follows |
|---|---|
| `files`, `exclude` and pygrep regular expressions: accepted patterns, matches, error messages | CPython 3.12 `re` |
| usage, help and error texts of the CLI, `pygrep` and the pre-commit-hooks scripts | CPython 3.13 argparse |
| YAML loading and dumping, including the typing of plain scalars | PyYAML 6.0.3 with libyaml |
| config and manifest validation messages | cfgv 3.5.0 |
| file type tags used by `types:` | identify 2.6.20 |
| `repr()`, `shlex`, path handling, text decoding | CPython |
| the deterministic shuffle of file lists before they are split into batches | CPython's `random` |

These behaviours are checked against test vectors generated by the real interpreters and committed to the repository,
so the tests themselves need no Python. A few regex edges are registered rather than reproduced, among them patterns
that crash pre-commit's validator ([D-CRASH-04][d-crash-04]), the backtracking limit above ([D-SEC-10][d-sec-10]) and
a handful of corner cases that never occurred in the test corpus ([D-MISC-06][d-misc-06]).

## How parity is tested

The contract would mean little without proof. The promises above are checked chiefly by running the same scenario
through snp **and** through the real pre-commit 4.7.0, then comparing everything a user can observe.

### Two oracles

The reference pre-commit installations, called oracles, are built from a hash-locked requirements file by
`cargo xtask oracle install`. They are never taken from `PATH`:

| Oracle | What it is | Used for |
|---|---|---|
| `pc470-py312` | pre-commit 4.7.0 on CPython 3.12.3 | runtime behaviour, regex accept/reject and matching |
| `pc470-py313` | pre-commit 4.7.0 on CPython 3.13 (≥ 3.13.14) | argparse help, usage and error texts |

### One scenario, two tools

The differential harness, `snp-difftest`, builds each scenario's repositories at the **same absolute path** for both
tools, with fixed commit dates (so commit SHAs are identical). Every step runs in a hermetic environment
(`LC_ALL=C.UTF-8`, `TZ=UTC`, `PYTHONHASHSEED=0`, a private home and cache), pinned to the same four CPUs on Linux so
CPU-derived job counts agree.

Each scenario runs in **both brands**. The compat brand is compared directly with the oracle. The snp brand is
compared with the oracle's output after the brand substitutions are applied (and with argparse re-wrapped for the
name `snp`). After every step the harness compares stdout, stderr and exit code, the working tree (bytes, exec bits,
symlink targets), the index, refs, the stash list, the config and `.git/config` bytes, the installed hook scripts (by
name and mode) and the logical cache contents.

```mermaid
flowchart TD
  S["Scenario YAML"] --> M["Same repo, same path"]
  M --> O["pre-commit 4.7.0 oracle"]
  M --> N["snp, both brands"]
  O --> C{"Everything identical?"}
  N --> C
  C -->|yes| E1{"Divergence expected?"}
  C -->|no| E2{"Divergence expected?"}
  E1 -->|no| P1["Pass"]
  E1 -->|yes| F1["Fail: stale divergence"]
  E2 -->|yes| P2["Pass if expected checks hold"]
  E2 -->|no| F2["Fail: unlisted difference"]
```

<details><summary><b>What a divergence test looks like (D-CRASH-09)</b></summary>

```yaml
expect_divergence: D-CRASH-09
name: divergences/D-CRASH-09-fifo-via-files
since: "4.6.2"
requires: {git: ">=2.31", net: false, tools: [], os: [linux, macos], pty: false}
repos: {}
work:
  files: {}
  fifos: [ff]
  config: |
    repos:
    -   repo: local
        hooks:
        -   id: echo
            name: echo
            entry: echo
            language: system
  commit: [".pre-commit-config.yaml"]
  stage: []
steps:
  - tool: [run, --files, ff]
    timeout: 5
compare:
  stdout: exact
  stderr: exact
  exit: exact
  tree: true
  index: true
  refs: true
expected:
  oracle:
    timed_out: true
    stdout: ""
  snp:
    exit: 0
    stdout: |
      echo.....................................................................Passed
```

pre-commit hangs on the FIFO and is killed after 5 seconds. snp classifies it and the hook passes. If both sides ever
behave the same, this test fails.

</details>

### Curated and generated suites

| Suite | What | When |
|---|---|---|
| curated | more than 230 scenarios in 19 areas (run, install, stash, platform, crash recipes, interplay with pre-commit, prek and snp 1.x hook scripts, …) plus the register's divergence tests | every push to `main` and every pull request, on Linux, macOS and Windows |
| generated | 2,000 randomly generated scenarios; a failure is shrunk to a minimal `scenario.yaml` and a `repro.sh` | nightly |
| self-check | the oracle run against itself, to check that the harness is deterministic | with the curated suite |

The generated suite exists to find the difference nobody has thought of. It sets aside exactly four documented
differences, and each of them is still checked elsewhere. See [tests/differential/README.md][difftest-readme].

### Beyond the differential tests

| Layer | What | When |
|---|---|---|
| unit | committed CPython vectors for regex, argparse, `repr`, `shlex`, paths, YAML and the shuffle | every push |
| integration | every row of the research test catalogs is a named test | every push |
| property and fuzz | proptest (including `--jobs 1` vs `--jobs 32` byte equality); cargo-fuzz targets that must not panic or hang | every push (short), nightly (long) |
| fault injection | `kill -9` at each step of stash, install and cache writes; signals; broken pipes; a full disk; concurrent runs | every push (POSIX) |
| platform | the test suite on Linux x86_64 and arm64, macOS arm64 and Intel, Windows x86_64 and arm64; the git-dependent tests against git 2.18.5, 2.30, 2.31, 2.34, 2.39, 2.43, 2.54 and the latest release (plus the latest Git for Windows) | every pull request |
| proofs | Verus proofs of selected kernels; Lean models, compared with CPython nightly | every push (Verus), on relevant changes (Lean) |

The testing architecture is described in full in §13 of [docs/ARCHITECTURE.md][arch-testing].

## Supported hook languages

snp supports every `language:` value pre-commit 4.7.0 accepts: 21 backends, plus the old aliases `system` and
`script`. As with pre-commit, a language's toolchain matters only for the hooks that use it, and the rules for
`language_version` and `additional_dependencies` are pre-commit's own.

| `language:` | `language_version` | `additional_dependencies` | Provided by | Registered differences |
|---|---|---|---|---|
| `conda` | `default` only | yes | `conda`, `mamba` or `micromamba` | — |
| `coursier` | `default` only | yes | `cs` or `coursier` | — |
| `dart` | `default` only | yes | `dart` | — |
| `docker` | `default` only | no | `docker build` of the hook repository | build skipped when the image exists ([D-PERF-04][d-perf-04]); a failing rootless probe means "not rootless" ([D-CRASH-21][d-crash-21]) |
| `docker_image` | `default` only | no | `docker run` of the named image | a failing rootless probe means "not rootless" ([D-CRASH-21][d-crash-21]) |
| `dotnet` | `default` only | no | `dotnet` | — |
| `fail` | `default` only | no | snp itself, no process | — |
| `golang` | any | yes | system `go`, else a go.dev download | download checksum-verified ([D-SEC-08][d-sec-08]) |
| `haskell` | `default` only | yes | `cabal` | — |
| `julia` | ignored | yes | `julia` | — |
| `lua` | `default` only | yes | `luarocks` | — |
| `node` | any | yes | system `node` and `npm`, else a nodejs.org download | download checked against `SHASUMS256.txt` ([D-SEC-08][d-sec-08]); explicit `system` works on Windows ([D-CRASH-20][d-crash-20]) |
| `perl` | `default` only | yes | `cpan` | — |
| `pygrep` | `default` only | no | snp itself, CPython 3.12 regex rules | an invalid pattern prints one error line, not a traceback per batch ([D-MISC-05][d-misc-05]) |
| `python` | any | yes | a uv-built virtualenv, pip as fallback | uv instead of virtualenv + pip ([D-PERF-01][d-perf-01]); a missing requested interpreter is downloaded ([D-CRASH-19][d-crash-19]); installer without git's `GIT_*` variables ([D-SEC-05][d-sec-05]) |
| `r` | `default` only | yes | `Rscript` with renv | — |
| `ruby` | any | yes | system `ruby` and `gem`, else rbenv and ruby-build | helper archives checksum-verified ([D-SEC-08][d-sec-08]); installer without `GIT_*` ([D-SEC-05][d-sec-05]); Windows: system Ruby only, as in pre-commit |
| `rust` | any | yes | system `cargo`, else rustup | rustup-init checksum-verified ([D-SEC-08][d-sec-08]); installer without `GIT_*` ([D-SEC-05][d-sec-05]) |
| `swift` | `default` only | no | `swift build` | Unix only, as in pre-commit |
| `unsupported` (alias `system`) | `default` only | no | the `entry` command from `PATH` | — |
| `unsupported_script` (alias `script`) | `default` only | no | a script in the hook repository (yours for `repo: local`) | Windows: a missing absolute shebang interpreter falls back to `PATH` ([D-PLAT-02][d-plat-02]) |

A few entries are not tied to one language: environment directory names are sanitised so a `language_version` cannot
reach outside the cache ([D-SEC-01][d-sec-01]), an unset or empty `PATH` no longer puts the current directory on a
hook's `PATH` ([D-SEC-07][d-sec-07]), and non-UTF-8 output from version probes such as `node --version` is decoded
leniently instead of crashing ([D-CRASH-13][d-crash-13]).

> [!TIP]
> Toolchain downloads can be steered: `SNP_PYTHON_INSTALLER=pip` restores pip's resolver, `SNP_PYTHON_DOWNLOADS=never`
> turns off interpreter downloads, `SNP_NODE_MIRROR` picks a Node.js mirror (still checksum-verified),
> `SNP_PREFER_SYSTEM_TOOLCHAINS=1` prefers installed toolchains, and `SNP_DOCKER_ALWAYS_BUILD=1` rebuilds docker images
> on every run. All of them are listed in the [environment variable reference][env-ref].

## Platforms

| Platform | Support |
|---|---|
| Linux x86_64 and arm64 (glibc) | tier 1, the reference platform |
| Linux x86_64 and arm64 (static musl) | tier 1 for releases: any distribution, containers, WSL |
| macOS Apple silicon | tier 1 |
| macOS Intel | tier 2, built and tested while GitHub offers Intel runners |
| Windows x86_64 and arm64, with Git for Windows | tier 1 |
| WSL 1 and 2 | supported as Linux: use the Linux snp with the Linux git |
| Windows with Cygwin or MSYS2 git | unsupported: snp stops with a clear error ([D-PLAT-08][d-plat-08]) |

| git | What you get |
|---|---|
| 2.54 and newer | everything, including config-based hooks (`snp install --git-config-hooks`) |
| 2.31 to 2.53 | everything except config-based hooks |
| 2.19 to 2.30 | one warning per run ([D-DIAG-01][d-diag-01]) and fallbacks where pre-commit crashes ([D-CRASH-26][d-crash-26]) |
| older than 2.19 | as above, and a commit with unstaged changes is refused before anything is touched ([D-DATA-17][d-data-17]) |

The [platform support section of Installation](Installation#platform-support) has the full target list, and
[docs/user/platforms.md][platforms] has the Windows and macOS details (colour in Git Bash and IDEs, launchd's minimal
`PATH`, junctions, batch-file quoting).

## Check your own repository

You can check what parity means for your own repository in a minute:

```sh
snp validate-config --portable .pre-commit-config.yaml   # lists snp extension keys pre-commit would warn about
SNP_COMPAT_STRICT=1 snp run --all-files                  # ignore every snp extension, as a pre-commit teammate would
snp doctor                                               # the first line names the pre-commit version this snp targets
```

Two things are not portable back to pre-commit: `repo: builtin` blocks (pre-commit rejects them; see
[Fast Path and Builtin Hooks](Fast-Path-and-Builtin-Hooks)) and extension *values* that pre-commit validates, such as
an unknown `language` or `stages` value. If you find a difference that is not in the register, it is a bug: please
[report it](https://github.com/grok-rs/snp/issues) with both tools' output. [Troubleshooting](Troubleshooting#logs-and-crash-reports)
shows how to collect logs.

[user-compat]: https://github.com/grok-rs/snp/blob/main/docs/user/compatibility.md
[compat-policy]: https://github.com/grok-rs/snp/blob/main/docs/COMPATIBILITY.md
[book]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md
[platforms]: https://github.com/grok-rs/snp/blob/main/docs/user/platforms.md
[env-ref]: https://github.com/grok-rs/snp/blob/main/docs/user/reference/environment.md
[arch-testing]: https://github.com/grok-rs/snp/blob/main/docs/ARCHITECTURE.md#13-testing-architecture
[difftest-readme]: https://github.com/grok-rs/snp/blob/main/tests/differential/README.md
[d-crash-01]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-crash-01
[d-crash-04]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-crash-04
[d-crash-09]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-crash-09
[d-crash-13]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-crash-13
[d-crash-19]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-crash-19
[d-crash-20]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-crash-20
[d-crash-21]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-crash-21
[d-crash-26]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-crash-26
[d-data-02]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-data-02
[d-data-17]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-data-17
[d-data-19]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-data-19
[d-sec-01]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-sec-01
[d-sec-05]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-sec-05
[d-sec-07]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-sec-07
[d-sec-08]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-sec-08
[d-sec-10]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-sec-10
[d-store-01]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-store-01
[d-plat-02]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-plat-02
[d-plat-06]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-plat-06
[d-plat-08]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-plat-08
[d-perf-01]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-perf-01
[d-perf-03]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-perf-03
[d-perf-04]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-perf-04
[d-ext-01]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-ext-01
[d-ext-09]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-ext-09
[d-diag-01]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-diag-01
[d-misc-05]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-misc-05
[d-misc-06]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-misc-06
[d-misc-08]: https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-misc-08

---
<p align="center"><a href="How-It-Works">← How It Works</a> · <a href="Home">Home</a> · <a href="Troubleshooting">Troubleshooting →</a></p>
