**This page compares snp with pre-commit 4.7.0 and prek 0.5.10 on twelve CI scenarios. It covers where snp is not ahead and why, what changed since the previous measurement, how the numbers are measured, and how CI keeps snp from getting slower.** The results come from one recorded GitHub Actions run, and you can rerun all of them yourself.

**On this page:** [At a glance](#at-a-glance) · [Full results](#full-results) · [Where snp is not ahead](#where-snp-is-not-ahead) · [What changed since 2026-11-14](#what-changed-since-2026-11-14) · [Why snp is fast](#why-snp-is-fast) · [How it is measured](#how-it-is-measured) · [How performance is guarded](#how-performance-is-guarded) · [Reproduce the numbers](#reproduce-the-numbers) · [Measure your own repository](#measure-your-own-repository)

## At a glance

The `bench` workflow measured these medians on 2026-11-15 ([run 43679145928](https://github.com/grok-rs/snp/actions/runs/43679145928), commit [`10f0e1a142`](https://github.com/grok-rs/snp/commit/10f0e1a1421f), a GitHub-hosted Ubuntu runner with 4 CPUs):

| What you do | snp | pre-commit 4.7.0 | snp speed-up |
|---|---:|---:|---:|
| `git commit` through the installed hook, 10 no-op hooks (B9) | 19.31 ms | 137.89 ms | 7.1× |
| First run on a fresh store: 13 pre-commit-hooks hooks, 960 files (B7) | 42.21 ms | 2,691.81 ms | 63.8× |
| The same run with a warm store (B6) | 31.33 ms | 731.43 ms | 23.3× |
| Start-up: `snp --version` (B1) | 0.90 ms | 97.68 ms | 109× |

- **Against pre-commit 4.7.0:** snp is faster on all 12 scenarios, from 1.07× (B8, stashing a 10 MiB unstaged change) to 109× (`--version`).
- **Against prek 0.5.10:** snp is faster on 8 scenarios (B1, B3, B4, B5, B7, B9, B10, B12u). prek is faster on 4: B2, B6 (by 3 %), B8 and B11.
- **Memory:** snp's peak RSS is below pre-commit's and prek's on every scenario where RSS is measured (B3, B4, B6, B12u).

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/perf-chart-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/perf-chart-light.svg">
  <img alt="Log-scale bar chart: snp is faster than pre-commit 4.7.0 in all 12 CI scenarios, 1.1× to 109× (--version: 0.90 ms vs 98 ms; the 10 MiB unstaged stash: 418 vs 448 ms)." src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/perf-chart-light.svg" width="880">
</picture>
</p>

> [!NOTE]
> These results are for snp built from `main` (not a release), measured on one shared CI runner. Absolute times change from machine to machine: this runner was slower than the one of the previous record for every tool (pre-commit's `--version` took 97.68 ms here and 90.38 ms there). Compare tools within one run, not numbers from different runs.

## Full results

All times are medians in milliseconds, and **bold** marks the fastest tool in each row. Peak RSS is in MiB and was measured on five scenarios. [The scenarios](#the-scenarios) table gives each scenario's fixture and command. A *store* is a tool's cache of clones and hook environments: a fresh store is an empty cache, a warm one already holds everything ([snp's store](How-It-Works#the-store)).

| ID | Scenario | snp | pre-commit | prek | snp vs pre-commit | Peak RSS, MiB<br><sub>snp / pre-commit / prek</sub> |
|---|---|---:|---:|---:|---:|---:|
| B1 | `--version` | **0.90** | 97.68 | 1.57 | 109× faster | — |
| B2 | run one no-op hook | 9.81 | 114.02 | **5.76** | 11.6× faster | — |
| B3 | run 10 no-op hooks, nothing staged | **14.15** | 131.27 | 21.13 | 9.3× faster | 9.1 / 28.7 / 12.0 |
| B4 | one hook on 50 000 files | **116.12** | 762.26 | 159.77 | 6.6× faster | 19.4 / 54.4 / 22.6 |
| B5 | B4 with `types` filters | **111.23** | 744.45 | 150.36 | 6.7× faster | — |
| B6 | 13 pre-commit-hooks hooks, 960 files, warm store | 31.33 | 731.43 | **30.50** | 23.3× faster | 11.5 / 29.5 / 13.6 |
| B7 | B6 on a fresh store | **42.21** | 2,691.81 | 780.66 | 63.8× faster | — |
| B8 | stash a 10 MiB unstaged change | 417.99 | 448.06 | **292.35** | 1.07× faster | 84.8 / 84.8 / 84.8 <sup>1</sup> |
| B9 | `git commit` through the installed hook | **19.31** | 137.89 | 27.95 | 7.1× faster | — |
| B10 | `validate-config`, 1 000 hooks | **24.04** | 181.70 | 83.68 | 7.6× faster | — |
| B11 | `gc`, 500 repos used by 200 configs | 39.28 | 157.18 | **15.34** | 4.0× faster | — |
| B12u | 20 Unicode patterns, 20 000 non-ASCII paths | **549.92** | 1,121.86 | 576.77 | 2.0× faster | 19.4 / 39.1 / 20.0 |

<sup>1</sup> RSS is the peak of the largest single process in the tree. On B8 that process is git computing the diff of the 10 MiB file, for all three tools, so this number tells you nothing about the tools themselves. snp's own heap peak on B8 has a separate budget (`budgets.toml` records 0.48 MiB).

## Where snp is not ahead

### Where prek is faster

| Scenario | snp | prek | prek ahead by | Why |
|---|---:|---:|---:|---|
| B2 run one hook | 9.81 | 5.76 | 1.7× | snp starts seven git processes (pre-commit's parity and stash-safety checks); prek starts fewer |
| B6 13 pre-commit-hooks hooks | 31.33 | 30.50 | 3 % | within runner variation; earlier runs had snp 17–26 % behind |
| B8 10 MiB stash | 417.99 | 292.35 | 1.4× | most of the time is spent in the git processes of the stash protocol (16 per run), not in snp itself |
| B11 `gc` | 39.28 | 15.34 | 2.6× | prek's `gc` hashes repo keys from the configs and never loads manifests; pre-commit and snp parse every used manifest |

**B8, stashing a 10 MiB change.** Each tool has to stash the unstaged change, run the hooks and restore it. snp is now slightly faster than pre-commit (417.99 vs 448.06 ms) and still behind prek. Right before it checks out the clean tree, snp makes sure nothing changed since it computed the patch, so that an editor saving a file in that window loses nothing (the [stash guard](How-It-Works#the-stash-guard), ADR-067). On Linux it now proves that from the files' stat stamps instead of computing the 10 MiB diff a second time, and still falls back to the full diff whenever there is doubt (ADR-097). snp's own process executes only about 19 million instructions on B8; the rest of the time is git's.

**What the gate does with these misses.** Each row is a `[[known_miss]]` entry in `bench/budgets.toml`. That one check warns with its reason instead of failing, and the gate reports when the check starts passing so the entry can be removed. Every other check still applies, so a listed scenario that gets slower still fails the regression check. Adding an entry is a reviewed decision; removing entries is the goal. In this run the known misses for B4, B5 and B12u against prek and for B8 against pre-commit all passed; they are removed once several runs agree.

**Budgets.** B2 also has a known miss on its hard 10 ms budget: with its seven git processes it measures 7.9 to 10.7 ms depending on the CI runner VM. This run measured 9.81 ms, within the budget. One soft budget was over: B9 should stay within B3 + 3 ms (17.15 ms) and measured 19.31 ms. A soft breach is reported as a warning, not a failure.

## What changed since 2026-11-14

Between the previous record (commit `89d0822f87`) and this one, three rounds of performance work landed on `main`: [ADR-097 to ADR-105](https://github.com/grok-rs/snp/blob/main/docs/DECISIONS.md) (stash re-verification, regex prefilter, classification, git fan-out), ADR-106 to ADR-112 (trusted index modes, the forward-only regex prefilter, meta-only classification, YAML loading) and a set of smaller hook, parser and spawn changes. No output changed.

The two runs used different runner VMs, so only ratios within each run compare. snp's time as a share of each competitor's (lower is better):

| Scenario | vs pre-commit, before → now | vs prek, before → now | Main cause |
|---|---:|---:|---|
| B4 one hook on 50 000 files | 0.197 → 0.152 | 1.06 → 0.73 | a clean `--all-files` run trusts the file modes in git's index instead of `lstat`-ing every file (ADR-106): snp's `statx` calls 50 075 → 73 |
| B5 B4 with `types` filters | 0.187 → 0.149 | 1.01 → 0.74 | the same, plus classification from file metadata alone when the filters allow it (ADR-110) |
| B12u Unicode patterns | 0.515 → 0.490 | 1.29 → 0.95 | the regex prefilter runs on a forward-only engine (ADR-108); snp executes 55 % fewer instructions |
| B8 10 MiB stash | 1.16 → 0.93 | 1.56 → 1.43 | the patch is re-verified by stat stamps instead of a second diff (ADR-097) |
| B6 13 pre-commit-hooks hooks | 0.038 → 0.043 | 1.21 → 1.03 | faster check-yaml, check-xml, trailing-whitespace, detect-private-key and mixed-line-ending |
| B11 `gc` | 0.244 → 0.250 | 3.80 → 2.56 | faster YAML loading and config lookups (ADR-112) |
| B3 10 no-op hooks | 0.101 → 0.108 | 0.77 → 0.67 | one `lstat` per diff-oracle input: snp's `statx` calls 454 → 311 |

On the scenarios that start few processes (B1–B3, B9), snp gained against prek but lost a little against pre-commit; pre-commit's time is mostly Python start-up, which varies with the runner.

## Why snp is fast

snp does the same work as pre-commit, with the same hooks and the same output, but with less overhead. The table lists the reasons the design documents give. [ARCHITECTURE §12.2](https://github.com/grok-rs/snp/blob/main/docs/ARCHITECTURE.md#12-performance-and-memory-plan) lists all 17 techniques, and each one is guarded by an equivalence test.

| What snp does | What it avoids | Where you see it |
|---|---|---|
| Ships as one static binary and answers `--version` before any initialisation | starting a Python interpreter on every call | B1: 0.90 ms vs 97.68 ms |
| Runs [pre-commit-hooks](https://github.com/pre-commit/pre-commit-hooks) hooks natively (the [fast path](Fast-Path-and-Builtin-Hooks)), tags v3.0.0 to v6.0.0 | the clone, the virtualenv, the Python processes and the network | B6, B7: all 13 hooks run inside snp |
| Makes one combined `git rev-parse` call and runs read-only git queries concurrently, using the answers in pre-commit's order | waiting on git calls one after another | B3: 7 git processes for 10 hooks (8 with fewer than 3 CPUs) |
| On a clean `--all-files` run, takes file modes from git's index when git's configuration guarantees they are current (never the executable bit) | an `lstat` of every tracked file | B4: 73 `statx` calls for 50 000 files (ADR-106) |
| On Unix, detects hook changes from file stat data, one `lstat` per input (`SNP_DIFF_MODE=git` switches back) | a `git diff` after every hook | B3 runs no `git diff` at all |
| Streams the stash patch to disk | holding the patch in memory (20+ MiB here) | B8: heap peak 0.48 MiB for a 10 MiB change |
| Uses dedicated matchers for simple patterns (prefix, suffix, contains), a DFA tier and a forward-only prefilter in front of the backtracking engine, with a pattern cache | backtracking over every path | B12u: backtracking runs fell from 20 000 to 1 060 per run (ADR-098, ADR-108) |

Smaller items include a lazy store (no file system work until something is written) and regex engines that are built only when needed (validation only parses). snp also uses one global job pool, clones and installs in parallel, and ships a fat-LTO release build.

**Why the cold-store gap is so large (B7).** B7 deletes the store before every run. pre-commit then clones pre-commit-hooks, builds a virtualenv and installs the package, here from a local mirror and wheelhouse, so network time is not even counted. For a known tag snp needs no clone and no virtualenv, so its cold run costs only about 11 ms more than its warm one (42.21 vs 31.33 ms). snp still prints the same `Initializing` and `Installing` lines that pre-commit prints.

**On Windows** there is no stat-based shortcut: a real `git diff` (10–30 ms) follows every hook. For that reason the Windows budgets for B2 and B3 are ratios to pre-commit rather than absolute times.

## How it is measured

The `e2e` job of [`.github/workflows/bench.yml`](https://github.com/grok-rs/snp/blob/main/.github/workflows/bench.yml) runs `cargo xtask bench`, which drives hyperfine against all three tools in a single job on a single runner.

| Item | In this run |
|---|---|
| Runner | GitHub-hosted `ubuntu-24.04`, linux-x86_64, 4 CPUs, git 2.56.1 |
| snp | built from `main` at `10f0e1a142` with the fat-LTO `dist` profile (glibc, system allocator) |
| pre-commit | 4.7.0 on CPython 3.12.3 |
| prek | 0.5.10, hash-locked |
| Timer | hyperfine 1.19.0 with `-N` (no intermediate shell) |
| Statistic | median (p50) of the measured runs |

### Runs and rounds

- **pre-commit and prek:** 5 warm-up runs and 50 measured runs per scenario. The slow scenarios use 2 + 20 (B4, B5, B6, B8, B11, B12u) or 1 + 5 (B7).
- **snp:** the same number of runs, paired with the base commit's snp, which is the commit before the push, built the same way on the same runner. The two binaries alternate in up to 10 rounds (base then head, head then base, …), and each binary does its warm-up runs once, in its first round. snp's median pools the runs from all rounds.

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
- Fixtures are generated deterministically (fixed identity and dates, an LCG for the file corpora), so every machine gets the same trees and the same commit SHAs.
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
| B9 | `noop10` with the tool's own installed hook | `git commit --allow-empty` | 5 + 50 | — |
| B10 | `validate1000`: 1 000 local hooks | `validate-config big.yaml` | 5 + 50 | — |
| B11 | `gc500`: 500 hook repositories used by 200 configs, all installed | `gc` | 2 + 20 | — |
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
| B1 | ≤ 3 ms | hard | 0.90 ms | ✅ within |
| B2 | ≤ 10 ms | hard, known miss | 9.81 ms | ✅ within |
| B3 | ≤ 25 ms | hard | 14.15 ms | ✅ within |
| B4 | ≤ 0.2 × pre-commit (152.45 ms) | soft | 116.12 ms | ✅ within |
| B5 | ≤ 1.3 × B4 (150.96 ms) | soft | 111.23 ms | ✅ within |
| B6 | ≤ 60 ms | soft | 31.33 ms | ✅ within |
| B7 | ≤ 1 000 ms | soft | 42.21 ms | ✅ within |
| B9 | ≤ B3 + 3 ms (17.15 ms) | soft | 19.31 ms | ⚠️ over by 2.2 ms (warning) |
| B10 | ≤ 50 ms | soft | 24.04 ms | ✅ within |
| B11 | ≤ 1 000 ms | soft | 39.28 ms | ✅ within |
| B4 RSS | ≤ 30 MB (28.61 MiB) | hard | 19.4 MiB | ✅ within |
| B6 RSS | ≤ 25 MB (23.84 MiB) | hard | 11.5 MiB | ✅ within |
| B12u RSS | ≤ 30 MB (28.61 MiB) | hard | 19.4 MiB | ✅ within |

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
- **Spawn budgets** (integration tests) count every process snp starts: 0 for B1, at most 8 for B2 and 18 for B3, one partition for B4, and at most 13 for B6 with no process other than git. An accidental per-file spawn fails here long before it shows up as time.
- **Counters** (`--counts`): strace counts clones, `statx`, `newfstatat`, opens, directory reads and execs. The first three are gated against the base commit. The exec list diff shows any git call a change adds or drops, so reviewers can spot it.

## Reproduce the numbers

You need git, a Rust toolchain (the repository pins it in `rust-toolchain.toml`), uv, and `/usr/bin/time` for the memory runs. `--counts` and `--syscalls` also need strace (Linux).

```sh
git clone https://github.com/grok-rs/snp && cd snp   # builds from a clean clone (cfgv and identify are workspace crates)
cargo xtask oracle install              # pre-commit 4.7.0 on CPython 3.12.3 (target/oracle/pc470-py312)
cargo xtask bench setup                 # hyperfine 1.19.0, prek 0.5.10, fixtures, snp (dist), warm stores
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
