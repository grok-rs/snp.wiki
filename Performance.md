**This page compares snp with pre-commit 4.7.0 and prek 0.5.11 on twelve CI scenarios. It covers where snp is not ahead and why, what changed since the previous measurement, how the numbers are measured, and how CI keeps snp from getting slower.** The results come from one recorded GitHub Actions run, and you can rerun all of them yourself.

**On this page:** [At a glance](#at-a-glance) · [Full results](#full-results) · [Where snp is not ahead](#where-snp-is-not-ahead) · [What changed since 2026-11-20](#what-changed-since-2026-11-20) · [Why snp is fast](#why-snp-is-fast) · [How it is measured](#how-it-is-measured) · [How performance is guarded](#how-performance-is-guarded) · [Reproduce the numbers](#reproduce-the-numbers) · [Measure your own repository](#measure-your-own-repository)

## At a glance

The `bench` workflow measured these medians on 2026-11-21 in the e2e job of PR #74's [run 44901845802](https://github.com/grok-rs/snp/actions/runs/44901845802), the exact code merged as `main` commit [`95ba5fc26b`](https://github.com/grok-rs/snp/commit/95ba5fc26b08), on a GitHub-hosted Ubuntu runner with 4 CPUs:

| What you do | snp | pre-commit 4.7.0 | snp speed-up |
|---|---:|---:|---:|
| `git commit` through the installed hook, 10 no-op hooks (B9) | 22.53 ms | 169.08 ms | 7.5× |
| First run on a fresh store: 13 pre-commit-hooks hooks, 960 files (B7) | 39.31 ms | 3,248.72 ms | 82.6× |
| The same run with a warm store (B6) | 27.55 ms | 902.47 ms | 32.8× |
| Start-up: `snp --version` (B1) | 1.12 ms | 118.40 ms | 106× |

- **Against pre-commit 4.7.0:** snp is faster on all 12 scenarios, from 1.40× (B8, stashing a 10 MiB unstaged change) to 106× (`--version`).
- **Against prek 0.5.11:** snp is faster on 9 scenarios (B1, B3, B4, B5, B6, B7, B9, B10, B12u), and prek is faster on 3: B2, B8 and B11.
- **Memory:** snp's peak RSS is below pre-commit's and prek's on every scenario where RSS is measured (B3, B4, B6, B12u).

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/perf-chart-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/perf-chart-light.svg">
  <img alt="Log-scale bar chart: snp is faster than pre-commit 4.7.0 in all 12 CI scenarios, 1.4× to 106× (--version: 1.12 ms vs 118 ms; the 10 MiB unstaged stash: 377 vs 529 ms)." src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/perf-chart-light.svg" width="880">
</picture>
</p>

> [!NOTE]
> These results are for snp built from the code of `main` (not a release), measured on one shared CI runner. Absolute times change from machine to machine: this runner was much slower than the one of the previous record. pre-commit, the same version in both runs, took 30 to 75 % longer on every scenario (its `--version` took 118.40 ms here and 87.12 ms there). Compare tools within one run, not numbers from different runs.

## Full results

All times are medians in milliseconds, and **bold** marks the fastest tool in each row. Peak RSS is in MiB and was measured on five scenarios. [The scenarios](#the-scenarios) table gives each scenario's fixture and command. A *store* is a tool's cache of clones and hook environments: a fresh store is an empty cache, a warm one already holds everything ([snp's store](How-It-Works#the-store)).

| ID | Scenario | snp | pre-commit | prek | snp vs pre-commit | Peak RSS, MiB<br><sub>snp / pre-commit / prek</sub> |
|---|---|---:|---:|---:|---:|---:|
| B1 | `--version` | **1.12** | 118.40 | 1.87 | 106× faster | — |
| B2 | run one no-op hook | 11.56 | 138.93 | **8.32** | 12.0× faster | — |
| B3 | run 10 no-op hooks, nothing staged | **16.99** | 159.64 | 26.01 | 9.4× faster | 9.1 / 28.6 / 12.0 |
| B4 | one hook on 50 000 files | **127.26** | 894.62 | 174.98 | 7.0× faster | 19.4 / 54.4 / 22.9 |
| B5 | B4 with `types` filters | **123.84** | 871.06 | 165.12 | 7.0× faster | — |
| B6 | 13 pre-commit-hooks hooks, 960 files, warm store | **27.55** | 902.47 | 32.00 | 32.8× faster | 11.0 / 29.4 / 14.3 |
| B7 | B6 on a fresh store | **39.31** | 3,248.72 | 949.90 | 82.6× faster | — |
| B8 | stash a 10 MiB unstaged change | 376.85 | 529.29 | **341.78** | 1.40× faster | 84.8 / 84.8 / 84.8 <sup>1</sup> |
| B9 | `git commit` through the installed hook | **22.53** | 169.08 | 34.13 | 7.5× faster | — |
| B10 | `validate-config`, 1 000 hooks | **19.75** | 226.13 | 103.97 | 11.4× faster | — |
| B11 | `gc`, 500 repos used by 200 configs | 25.50 | 219.95 | **17.57** | 8.6× faster | — |
| B12u | 20 Unicode patterns, 20 000 non-ASCII paths | **419.68** | 1,305.33 | 612.26 | 3.1× faster | 18.1 / 39.0 / 20.6 |

<sup>1</sup> RSS is the peak of the largest single process in the tree. On B8 that process is git computing the diff of the 10 MiB file, for all three tools, so this number tells you nothing about the tools themselves. snp's own heap peak on B8 has a separate budget (`budgets.toml` records 0.48 MiB).

## Where snp is not ahead

### Where prek is faster

| Scenario | snp | prek | prek ahead by | Why |
|---|---:|---:|---:|---|
| B2 run one hook | 11.56 | 8.32 | 1.4× | snp starts seven git processes (pre-commit's parity and stash-safety checks); prek starts fewer |
| B8 10 MiB stash | 376.85 | 341.78 | 10 % | snp keeps two steps that prek skips: a listing of the patch's files, and the `fsync`s of the patch and its journal (see below) |
| B11 `gc` | 25.50 | 17.57 | 1.5× | both read all 500 manifests, but prek keeps repositories by hashing (repo, rev) from the configs, while snp validates every config and manifest as pre-commit does, because an invalid manifest or a missing hook id changes what is kept |

B6 and B12u, ties in the previous record, now go to snp: it takes 14 % less time than prek on B6 and 31 % less on B12u.

**B8, stashing a 10 MiB change.** Each tool has to stash the unstaged change, run the hooks and restore it. snp is 1.40× faster than pre-commit (376.85 vs 529.29 ms) and 10 % behind prek (341.78 ms). Since ADR-119, snp no longer takes pre-commit's baseline `git diff` after the stash's checkout when its stat snapshot proves that diff empty, as it does here; that diff hashed the 10 MiB file once more, and prek does not take it either. Since ADR-117, snp lists the patch's files while the patch is made durable, and on Linux it writes a large patch back to disk while git still prints it, so the final `fsync` has only the tail left.

What snp still does and prek does not, as `bench/budgets.toml` records: it lists the patch's files with `git apply --numstat` so that the checkout rewrites only those (D-DATA-19), and it `fsync`s the 21 MB patch and its journal before it touches your worktree, so that a crash cannot lose the change (the [stash guard](How-It-Works#the-stash-guard), ADR-067). The check that nothing changed right before the checkout costs only a pass over stat stamps here (ADR-097). Counted in instructions, snp's whole process tree now runs 2,292 million against prek's 2,467 million (2,655 million before ADR-119), so the remaining gap is not extra computation.

**What the gate does with these misses.** Each row is a `[[known_miss]]` entry in `bench/budgets.toml`. That one check warns with its reason instead of failing, and the gate reports when the check starts passing so the entry can be removed. Every other check still applies, so a listed scenario that gets slower still fails the regression check. Adding an entry is a reviewed decision; removing entries is the goal. In this run the known misses for B4, B6 and B12u against prek passed; they are removed once the check holds on every runner. The entries for B5 against prek and B8 against pre-commit are gone.

Two counter checks also warned as known misses: `statx` calls on B6 and B7 rose by 1,077 against the base commit. ADR-131's file cache checks each reuse of a file's contents with one `statx` on the path, and that trade removes about 15,800 other system calls on B6 (`openat` 6,880 → 2,435, measured locally). The entries go once the base commit carries the cache.

**Budgets.** Two budgets warned, both known misses. B2's hard 10 ms budget: with its seven git processes B2 has measured 7.9 to 10.7 ms across CI runner VMs and 16 ms on slower machines, and this slow runner measured 11.56 ms. B9 should stay within B3 + 3 ms (19.99 ms) and measured 22.53 ms. That budget charges git's own commit to snp: `git commit --no-verify` alone is about three quarters of B9 − B3. The run now measures that reference in the same rounds, for information (ADR-136): B9 minus the commit without hooks (4.34 ms) minus B3 measured alongside (17.03 ms) left 1.03 ms of hook overhead. A soft breach, or a known miss on a hard budget, is reported as a warning, not a failure.

## What changed since 2026-11-20

Between the previous record (commit `c20cc5e61c`, [run 44786555834](https://github.com/grok-rs/snp/actions/runs/44786555834)) and this one, the fifth round of performance work landed on `main` (PRs #61 to #74, with ADR-119 from #59 just before), and two benchmark tools were updated. Hook output did not change.

- **Fewer `git diff` calls.** Where the stat snapshot is not used, git's index can prove that a hook changed nothing, so the per-hook `git diff` is skipped (B12u, B4, B5; [ADR-134](https://github.com/grok-rs/snp/blob/main/docs/DECISIONS.md)). A run whose hooks all run in process takes its baseline diff only when a hook is about to write (B6, B7; ADR-132). After the stash's checkout, the baseline diff is skipped when the stat snapshot proves it empty, now also on macOS and with attributes files that convert nothing (B8; ADR-119, ADR-133).
- **A file cache** keeps file contents across consecutive in-process hooks, so the 13 native hooks of B6 no longer open every file again (B6, B7; ADR-131).
- **Config loading.** `gc` and non-strict `validate-config` load configs only to check them, the embedded manifests are pre-validated, cfgv maps hash with one process-seeded hasher (ADR-111), the YAML parser borrows tags and scalar text (ADR-138), file reads are pre-sized, and many smaller allocations are gone (B10, B11).
- **The hook script** (template v3) finds its directory without a subshell, one fork less per commit (ADR-135). The paired rounds cannot show it, because the bench installs the new script for both builds.
- **The benchmark method** (ADR-136): B11's 500 repositories are now `https` URLs that git redirects to local clones, instead of local paths, which changed B11 for every tool. Fixture files get old modification times, so no fixture index is racily clean. B9 also measures `git commit --no-verify`, for information. These are fixture corrections, not speedups.
- **The tools:** prek 0.5.10 → 0.5.11, which itself added diff skipping, read-only hook grouping and a file cache; hyperfine 1.19.0 → 2.0.0; the pinned uv is 0.13.7 and pip 26.3.
- Release builds stay position-independent behind a new hardening gate (ADR-137), and overflow checks stay on (ADR-114). Neither changes these numbers.

This run's paired rounds give the before-and-after on one runner. A pull request is measured against its base commit, here `main` at `f9f47ae` (with ADR-119 and the tool updates, without the rest of this round): both builds alternate in the same rounds, on the same fixtures. Across the two runs only ratios compare. snp's time as a share of each competitor's (lower is better), and the paired change of snp's own median:

| Scenario | vs pre-commit, before → now | vs prek, before → now | snp vs base, paired |
|---|---:|---:|---:|
| B10 `validate-config`, 1 000 hooks | 0.116 → 0.087 | 0.26 → 0.19 | −31.7 % |
| B12u Unicode patterns | 0.410 → 0.322 | 1.00 → 0.69 | −29.7 % |
| B11 `gc` | 0.165 → 0.116 | 2.50 → 1.45 | −27.4 % |
| B6 13 pre-commit-hooks hooks | 0.032 → 0.031 | 1.00 → 0.86 | −26.3 % |
| B7 B6 on a fresh store | 0.013 → 0.012 | 0.04 → 0.04 | −19.0 % |
| B5 B4 with `types` filters | 0.127 → 0.142 | 0.77 → 0.75 | −3.0 % |
| B4 one hook on 50 000 files | 0.129 → 0.142 | 0.79 → 0.73 | −2.9 % |
| B8 10 MiB stash | 0.722 → 0.712 | 1.13 → 1.10 | +0.4 % (ADR-119 is in the base) |
| B2 run one hook | 0.075 → 0.083 | 1.69 → 1.39 | +0.3 % |

Read the before → now columns with care. On B1–B5 and B9, snp's share of pre-commit's time rose by 9 to 19 % although the paired rounds show no slowdown there (all within ±3 %), and on B6 it fell only 6 % although snp itself got 26 % faster: each tool slowed down by a different amount on this runner. The prek column also mixes in prek 0.5.11's own changes, and B11's in the fixture change.

## Why snp is fast

snp does the same work as pre-commit, with the same hooks and the same output, but with less overhead. The table lists the reasons the design documents give. [ARCHITECTURE §12.2](https://github.com/grok-rs/snp/blob/main/docs/ARCHITECTURE.md#12-performance-and-memory-plan) lists all 17 techniques, and each one is guarded by an equivalence test.

| What snp does | What it avoids | Where you see it |
|---|---|---|
| Ships as one static binary and answers `--version` before any initialisation | starting a Python interpreter on every call | B1: 1.12 ms vs 118.40 ms |
| Runs [pre-commit-hooks](https://github.com/pre-commit/pre-commit-hooks) hooks natively (the [fast path](Fast-Path-and-Builtin-Hooks)), tags v3.0.0 to v6.0.0 | the clone, the virtualenv, the Python processes and the network | B6, B7: all 13 hooks run inside snp |
| Makes one combined `git rev-parse` call and runs read-only git queries concurrently, using the answers in pre-commit's order | waiting on git calls one after another | B3: 7 git processes for 10 hooks (8 with fewer than 3 CPUs) |
| On a clean `--all-files` run, takes file modes from git's index when git's configuration guarantees they are current (never the executable bit) | an `lstat` of every tracked file | B4: 99 `statx` calls for 50 000 files in this run (ADR-106) |
| On Unix, detects hook changes from file stat data, one `lstat` per input (`SNP_DIFF_MODE=git` switches back) | a `git diff` after every hook | B3 runs no `git diff` at all |
| On larger trees, proves from git's index that a hook changed nothing (ADR-134) | a `git diff` after every hook process | B12u: 19 of its 20 per-hook `git diff` calls skipped |
| Keeps file contents for consecutive in-process hooks, checked with one `statx` per reuse (ADR-131) | opening and reading every file once per hook | B6: 2,435 `openat` calls instead of 6,880 (measured locally) |
| Streams the stash patch to disk | holding the patch in memory (20+ MiB here) | B8: heap peak 0.48 MiB for a 10 MiB change |
| Uses dedicated matchers for simple patterns (prefix, suffix, contains), a DFA tier and a forward-only prefilter in front of the backtracking engine, with a pattern cache | backtracking over every path | B12u: backtracking runs fell from 20 000 to 1 060 per run (ADR-098, ADR-108) |

Smaller items include a lazy store (no file system work until something is written) and regex engines that are built only when needed (validation only parses). snp also uses one global job pool, clones and installs in parallel, and ships a fat-LTO release build.

**Why the cold-store gap is so large (B7).** B7 deletes the store before every run. pre-commit then clones pre-commit-hooks, builds a virtualenv and installs the package, here from a local mirror and wheelhouse, so network time is not even counted. For a known tag snp needs no clone and no virtualenv, so its cold run costs only about 12 ms more than its warm one (39.31 vs 27.55 ms). snp still prints the same `Initializing` and `Installing` lines that pre-commit prints.

**On Windows** there is no stat-based shortcut: a real `git diff` (10–30 ms) follows every hook. For that reason the Windows budgets for B2 and B3 are ratios to pre-commit rather than absolute times.

## How it is measured

The `e2e` job of [`.github/workflows/bench.yml`](https://github.com/grok-rs/snp/blob/main/.github/workflows/bench.yml) runs `cargo xtask bench`, which drives hyperfine against all three tools in a single job on a single runner.

| Item | In this run |
|---|---|
| Runner | GitHub-hosted `ubuntu-24.04`, linux-x86_64, 4 CPUs, git 2.56.1 |
| snp | built from the code of `main` at `95ba5fc26b` (PR #74's merge) with the fat-LTO `dist` profile (glibc, system allocator) |
| pre-commit | 4.7.0 on CPython 3.12.3 |
| prek | 0.5.11, hash-locked |
| Timer | hyperfine 2.0.0 with `-N` (no intermediate shell) |
| Statistic | median (p50) of the measured runs |

### Runs and rounds

- **pre-commit and prek:** 5 warm-up runs and 50 measured runs per scenario. The slow scenarios use 2 + 20 (B4, B5, B6, B8, B11, B12u) or 1 + 5 (B7).
- **snp:** the same number of runs, paired with the base commit's snp (the commit before a push, or a pull request's base: in this run `main` at `f9f47ae`), built the same way on the same runner. The two binaries alternate in up to 10 rounds (base then head, head then base, …), and each binary does its warm-up runs once, in its first round. snp's median pools the runs from all rounds.

```mermaid
flowchart LR
    A["Round 1: base, head"] --> B["Round 2: head, base"]
    B --> C["… up to 10 rounds"]
    C --> D["pre-commit runs"]
    D --> E["prek runs"]
    E --> F["Next scenario"]
```

Interleaving means that if the runner slows down during a scenario, both binaries are affected alike. When base and head were measured minutes apart, unchanged code failed the gate about once in 15 scenarios. With interleaving that dropped to about zero, and a +10 % change is still caught.

### A hermetic, offline environment

- Each tool gets its own `HOME` and git config (no system git config), the `C.UTF-8` locale, a minimal `PATH` and its own store (`SNP_HOME`, `PRE_COMMIT_HOME`, `PREK_HOME`).
- No measurement touches the network. Every clone of pre-commit-hooks is redirected to a local bare mirror, and every Python install resolves from a local wheelhouse with package indexes turned off. A pinned uv comes first on the `PATH`, so neither prek nor snp downloads its own.
- `GIT_CEILING_DIRECTORIES` keeps git inside each fixture, and every fixture must resolve to its own repository before it is used.
- Fixtures are generated deterministically (fixed identity and dates, an LCG for the file corpora), so every machine gets the same trees and the same commit SHAs. Their files get old modification times, so no index is racily clean and no tool has to hash files again (ADR-136).
- `setup` runs every scenario once per tool before measuring. A tool that cannot run a scenario is recorded as unavailable, and the gate fails rather than passing silently.
- B8 leaves a stash patch behind after every run. The harness deletes the previous run's patches before each run, but never a patch that an interrupted run still needs.

### Peak memory

RSS is the median of 10 runs under `/usr/bin/time -v`. Each run records the peak resident set of the largest single process the tool waited for, which is a maximum, not a sum. If a git child uses more memory than the tool, the git child is what gets reported (B8). So the number can only overstate snp's own memory, which is why the hard RSS budgets on B4, B6 and B12u fail closed.

### The scenarios

Runs are given as warm-up + measured runs. `noop10` and `pch960` reuse prek's own benchmark corpora.

| ID | Fixture | Command | Runs | Also measured |
|---|---|---|---:|---|
| B1 | `noop10`: 10 local `true` hooks, `always_run`, `pass_filenames: false` | `--version` | 5 + 50 | nightly: syscalls |
| B2 | `noop10` | `run noop-01` | 5 + 50 | — |
| B3 | `noop10` | `run` | 5 + 50 | RSS; nightly: syscalls, allocations |
| B4 | `files50k`: 50 000 tracked files, one `true` hook with filenames | `run --all-files` | 2 + 20 | RSS |
| B5 | `files50k` with `types` / `types_or` / `exclude_types` | `run --all-files --config types.yaml` | 2 + 20 | — |
| B6 | `pch960`: 960 clean files, 13 pre-commit-hooks hooks at v6.0.0 | `run --all-files` | 2 + 20 | RSS |
| B7 | `pch960`, store removed before every run | `run --all-files` | 1 + 5 | — |
| B8 | `stash10m`: a 10 MiB unstaged rewrite of a tracked file + one staged change | `run` | 2 + 20 | RSS (git's); nightly: snp's heap peak |
| B9 | `noop10` with the tool's own installed hook | `git commit --allow-empty` | 5 + 50 | snp: `--no-verify` and B3 in the same rounds (information) |
| B10 | `validate1000`: 1 000 local hooks | `validate-config big.yaml` | 5 + 50 | — |
| B11 | `gc500`: 500 hook repositories used by 200 configs, all installed; the configs name `https` URLs that git redirects to local clones | `gc` | 2 + 20 | — |
| B12u | `unicode20`: 20 000 non-ASCII paths, 20 hooks with Unicode `files` patterns; snp runs with `SNP_JOBS=32` | `run --all-files` | 2 + 20 | RSS |

## How performance is guarded

A benchmark is only useful if it can fail. CI measures snp again on every pull request that changes code, on every push to `main` and every night. Then `cargo xtask bench gate` turns the numbers into a pass, a warning or a failure.

### When CI measures

| Event | What runs | snp is compared with |
|---|---|---|
| Pull request that changes `crates/`, the Cargo files, `bench/` or the bench code | micro benchmarks and all 12 scenarios; the results table is posted as a PR comment | the PR's base commit, interleaved on the same runner |
| Push to `main` | the same; the run record is added to the history | the previous commit, interleaved on the same runner |
| Nightly, 03:41 UTC | the same, plus syscall counts and dhat allocations, plus the musl job | the stored history (advisory) |

The musl job measures B1, B3, B4, B6 and B12u of the static musl build twice, once with the system allocator and once with mimalloc. The allocator that ships (currently the system one) is held to the same never-slower rule.

### What fails the gate

| Check | Fails when | Applies to |
|---|---|---|
| Budgets | a hard budget is breached (a soft breach only warns) | every run |
| Never slower | snp's median is above pre-commit's or prek's on any scenario, or a competitor could not be measured there | every run |
| Paired regression | the head is significantly slower than the base commit, by more than 5 % and 0.1 ms (see below) | pull requests, pushes |
| Counters | compared with the base, clones grow by more than 10 % and at least 5, or `statx` / `newfstatat` by more than 2 % and at least 50 | pull requests, pushes |
| History regression | snp's median is more than 5 % and 0.1 ms above the last record, with disjoint 95 % confidence intervals | warns on CI; fails on your own machine |
| Drift | the same rule, checked against the record with the median time among the last 10 | nightly; warns on CI |
| Missing data | a scenario with a hard budget is missing from the record | every run |

### The paired regression rule

For each round, the gate computes the ratio of the head's time to the base's time and then takes the median of those ratios:

```mermaid
flowchart TD
    A["Per-round ratios, head vs base"] --> B{"Over 5% and 0.1 ms?"}
    B -->|no| P["Pass"]
    B -->|yes| C{"Significant?"}
    C -->|yes| F["Fail"]
    C -->|no| W["Warning"]
```

The 0.1 ms test applies the median ratio to the base's median time, so it asks whether the slowdown is worth more than 0.1 ms. *Significant* means the 95 % interval of the median ratio lies entirely above 1. The 0.1 ms floor is twice the largest difference seen between two measurements on one runner (0.045 ms over 22 CI runs), so it only matters for scenarios under 2 ms.

The stored history comes from other runner VMs, which differ by far more than 5 % for an identical binary, so CI only reads it as advice. **Drift** closes the last gap: without it, a series of slowdowns each just under 5 % would pass forever, because every passing run becomes the next baseline.

### Budgets

These are the Linux budgets from `bench/budgets.toml`, with snp's results from this run:

| Scenario | Budget | Kind | This run | Status |
|---|---|---|---:|---|
| B1 | ≤ 3 ms | hard | 1.12 ms | ✅ within |
| B2 | ≤ 10 ms | hard, known miss | 11.56 ms | ⚠️ over by 1.6 ms (known miss, warning) |
| B3 | ≤ 25 ms | hard | 16.99 ms | ✅ within |
| B4 | ≤ 0.2 × pre-commit (178.92 ms) | soft | 127.26 ms | ✅ within |
| B5 | ≤ 1.3 × B4 (165.44 ms) | soft | 123.84 ms | ✅ within |
| B6 | ≤ 60 ms | soft | 27.55 ms | ✅ within |
| B7 | ≤ 1 000 ms | soft | 39.31 ms | ✅ within |
| B9 | ≤ B3 + 3 ms (19.99 ms) | soft, known miss | 22.53 ms | ⚠️ over by 2.5 ms (known miss, warning) |
| B10 | ≤ 50 ms | soft | 19.75 ms | ✅ within |
| B11 | ≤ 1 000 ms | soft | 25.50 ms | ✅ within |
| B4 RSS | ≤ 30 MB (28.61 MiB) | hard | 19.4 MiB | ✅ within |
| B6 RSS | ≤ 25 MB (23.84 MiB) | hard | 11.0 MiB | ✅ within |
| B12u RSS | ≤ 30 MB (28.61 MiB) | hard | 18.1 MiB | ✅ within |

The nightly run adds more hard budgets: B1 ≤ 64 syscalls, B3 ≤ 4230 syscalls over the whole process tree, B3 ≤ 2 MB allocated, and a B8 heap peak no more than 2 MB above B3's. It also checks soft allocation ceilings.

macOS has soft budgets (B1 ≤ 5 ms, B2 ≤ 15 ms, B3 ≤ 40 ms), and so does Windows (B1 ≤ 15 ms, B2 ≤ 0.4 × and B3 ≤ 0.5 × pre-commit). The CI timing jobs run on Linux, and the gate checks the budgets of whichever OS it runs on.

### Below the end-to-end level

- **Micro benchmarks** (criterion, `gate --micro`) check exact targets:
  - parsing the hook-impl arguments in under 5 µs
  - at least 1,000,000 tier-1 path searches per second
  - classifying 50 000 files with 10 filters in 40 ms or less (hard only on the reference machine)
  - rejecting a YAML alias bomb or 10,000-deep nesting in under 100 ms

  A missing or stale result fails, so a renamed benchmark cannot pass on old numbers.
- **perf-smoke** (`ci` workflow, every pull request and push to `main`): release-mode `perf_*` tests that catch a 3× regression of the same targets, plus a guard on the stash's memory with a 24 MB patch.
- **Spawn budgets** (integration tests) count every process snp starts: 0 for B1, at most 8 for B2 and 17 for B3 (18 with fewer than 3 CPUs), one partition for B4, and at most 13 for B6 with no process other than git. An accidental per-file spawn fails here long before it shows up as time.
- **Counters** (`--counts`): strace counts clones, `statx`, `newfstatat`, opens, directory reads and execs. The first three are gated against the base commit. The exec list diff shows any git call a change adds or drops, so reviewers can spot it.

## Reproduce the numbers

You need git, a Rust toolchain (the repository pins it in `rust-toolchain.toml`), uv, and `/usr/bin/time` for the memory runs. `--counts` and `--syscalls` also need strace (Linux).

```sh
git clone https://github.com/grok-rs/snp && cd snp   # builds from a clean clone (cfgv and identify are workspace crates)
cargo xtask oracle install              # pre-commit 4.7.0 on CPython 3.12.3 (target/oracle/pc470-py312)
cargo xtask bench setup                 # hyperfine 2.0.0, prek 0.5.11, fixtures, snp (dist), warm stores
cargo xtask bench run                   # target/bench/results/current.json
cargo xtask bench gate                  # budgets + regression against the last history record
```

> [!WARNING]
> The bench is expensive to run. `setup` and `run` build snp with the fat-LTO `dist` profile, and `setup` compiles hyperfine. `run --dhat` adds a second complete release build: several GB, and the longest build of all. Each of these takes `--jobs N`, so pass it when other work runs on the machine. Only `setup` uses the network.

`setup`, `run` and `gate` each take `--help`. Useful options include `--scenarios B1,B3`, `--tools snp,prek`, `--snp PATH` (use an existing binary instead of building one), `--counts`, `--syscalls`, `--dhat` and `gate --compare A.json B.json`. Everything is written under `target/bench/`.

<details><summary><b>Compare two builds the way CI does</b></summary>

Build the base commit's snp in a second checkout, then measure both binaries in interleaved rounds:

```sh
cargo xtask bench setup --snp target/dist/snp --base-snp ../base/target/dist/snp
cargo xtask bench run --snp target/dist/snp --base-snp ../base/target/dist/snp --counts
cargo xtask bench gate --advisory-history
```

`--advisory-history` turns the checks against your stored history into warnings, as on CI. The paired rounds and the counters still gate.

</details>

## Measure your own repository

The CI scenarios are synthetic. To see what snp changes for your own repository, start with these two commands:

```sh
snp doctor --fast-path          # which pre-commit-hooks hooks run natively, and why
snp run --all-files --summary   # adds wall time and per-hook durations at the end
```

The summary footer looks like this. In this demo, five `sleep` hooks with 3.2 s of total work finished in 1.82 s because they ran in two [priority buckets](Extensions#priority-and-parallel-buckets):

```text
===============================================================================
Summary: 5 passed, 0 failed, 0 skipped in 1.82s
- format: 0.6s
- lint: 0.8s
- typecheck: 0.5s
- unit tests: 1.0s
- scan secrets: 0.3s
```

To time both tools end to end with the same tool CI uses:

```sh
hyperfine -N --warmup 3 'pre-commit run --all-files' 'snp run --all-files'
```

> [!TIP]
> Run it on a clean checkout where every hook passes, because a hook that fixes files changes the next run. Check that `snp doctor` reports a Python `pre-commit on PATH`: if you created snp's `pre-commit` alias, both commands run snp.

Three settings can change your own numbers:

- Keep pre-commit-hooks on a tag from v3.0.0 to v6.0.0 (or use `repo: builtin`), so its hooks can run natively. See [Fast Path and Builtin Hooks](Fast-Path-and-Builtin-Hooks).
- Put independent slow hooks in the same `priority` bucket so they run concurrently. See [Extensions](Extensions#priority-and-parallel-buckets).
- Run `snp install --install-hooks` once, so hook environments are built before your first commit.

## Learn more

- [bench/README.md](https://github.com/grok-rs/snp/blob/main/bench/README.md): scenarios, the gate rules and the `cargo xtask bench` options
- [bench/budgets.toml](https://github.com/grok-rs/snp/blob/main/bench/budgets.toml): every gated number, with the known misses and their reasons
- [ARCHITECTURE §12](https://github.com/grok-rs/snp/blob/main/docs/ARCHITECTURE.md#12-performance-and-memory-plan): budgets, techniques, and measurement
- [DECISIONS](https://github.com/grok-rs/snp/blob/main/docs/DECISIONS.md): ADR-043 (budgets), ADR-090 and ADR-091 (what CI can judge, known misses), ADR-099 (paired rounds), ADR-100 (counters, B8 memory)
- [How It Works](How-It-Works): the run pipeline and the stash guard behind these numbers

---
<p align="center"><a href="CLI-Reference">← CLI Reference</a> · <a href="Home">Home</a> · <a href="How-It-Works">How It Works →</a></p>
