**Run snp in CI and get the same exit codes and hook output as `pre-commit run`; snp itself needs no Python.** This page covers the GitHub Action, the cache key you must change, recipes for GitLab, Azure Pipelines and CircleCI, containers, pre-commit.ci, and the few behaviours that depend on the `CI` variable.

**On this page:** [How a CI job runs](#how-a-ci-job-runs) · [GitHub Actions](#github-actions) · [The cache key](#the-cache-key) · [Other CI systems](#other-ci-systems) · [Containers and root](#containers-and-root) · [pre-commit.ci](#pre-commitci) · [CI-aware behaviour](#ci-aware-behaviour) · [See also](#see-also)

## How a CI job runs

In CI, this command gives the same exit code and the same hook output as the corresponding `pre-commit run`:

```sh
snp run --show-diff-on-failure --color=always --all-files
```

snp needs no Python and no pip. It does not read `CI`, `GITHUB_ACTIONS` or similar variables, except for the few
extensions listed under [CI-aware behaviour](#ci-aware-behaviour) (and `TRAVIS`, which pre-commit reads too). When you
switch, two things always change: the command and the cache.

| | pre-commit | snp |
|---|---|---|
| Command | `pre-commit run …` | `snp run …` (or keep the name with `snp self alias install`) |
| Cache directory | `~/.cache/pre-commit` (`$PRE_COMMIT_HOME`) | `~/.cache/snp` (`$SNP_HOME`) |
| GitHub Action | `pre-commit/action` | `grok-rs/snp-action` |
| Cache key | `pre-commit-3\|…` in `pre-commit/action` | a new key, such as `snp-1\|…` |

> [!IMPORTANT]
> **Change every cache key.** GitHub Actions, Azure Pipelines and CircleCI caches are immutable: a key that pre-commit
> already saved is restored on a hit and never saved again. snp's cache would then never be persisted, and every run
> would stay cold until the config changes.

This is what a job with an immutable cache does. GitLab re-uploads its cache instead, so the last decision does not
apply there.

```mermaid
flowchart TD
    A["Checkout"] --> B["Install snp"]
    B --> C{"Cache key exists?"}
    C -->|yes| D["Restore ~/.cache/snp"]
    C -->|no| E["Start with an empty cache"]
    D --> F{"Which files?"}
    E --> F
    F -->|all| G["snp run --all-files"]
    F -->|changed| H["snp run --from-ref --to-ref"]
    G --> I["Exit code sets job status"]
    H --> I
    I --> J{"Key was new?"}
    J -->|yes| K["Save ~/.cache/snp"]
    J -->|no| L["Cache stays as it was"]
```

## GitHub Actions

### Use snp-action

`grok-rs/snp-action` replaces `pre-commit/action` with a one-line change; `extra_args` has the same name and default.
A complete workflow:

```yaml
# .github/workflows/snp.yml
name: snp

on:
  pull_request:
  push:
    branches: [main]

jobs:
  snp:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: grok-rs/snp-action@v1
        # with:
        #   extra_args: --all-files      # default, as in pre-commit/action
        #   version: latest              # or an exact release such as 2.0.0
        #   cache: "true"
```

The action needs no Python. In order, it:

1. downloads the snp release archive for the runner and its `.sha256` file;
2. verifies the SHA-256 checksum (a mismatch fails the step);
3. adds `snp` to `PATH` and prints `snp --version`;
4. restores snp's cache directory under the key described in [The cache key](#the-cache-key) (unless
   `cache: "false"`), and saves it at the end of the job when the key was new;
5. runs `snp run --show-diff-on-failure --color=always ${extra_args}`.

It works on Linux, macOS and Windows runners, x86_64 and arm64.

<details><summary><b>Which archive the action downloads</b></summary>

| Runner | Archive |
|---|---|
| Linux x64 | `snp-x86_64-unknown-linux-musl.tar.xz` (static) |
| Linux ARM64 | `snp-aarch64-unknown-linux-musl.tar.xz` (static) |
| macOS ARM64 | `snp-aarch64-apple-darwin.tar.xz` |
| macOS x64 | `snp-x86_64-apple-darwin.tar.xz` |
| Windows x64 | `snp-x86_64-pc-windows-msvc.zip` |
| Windows ARM64 | `snp-aarch64-pc-windows-msvc.zip` |

Any other runner fails with `snp-action: no snp release for <os>/<arch>`.

</details>

### Inputs and outputs

| Input | Default | What it does |
|---|---|---|
| `extra_args` | `--all-files` | Options passed to `snp run`: the same input, with the same default, as `pre-commit/action`. |
| `version` | `latest` | The snp release to use: `latest` or a version such as `2.0.0`. |
| `cache` | `"true"` | Cache snp's cache directory between runs (`true` or `false`). |

| Output | Value |
|---|---|
| `snp-path` | Absolute path of the snp executable the action installed. |

The cached directory is the one snp uses: `SNP_HOME`, else `$XDG_CACHE_HOME/snp`, else `~/.cache/snp`. If you set
`SNP_HOME` or `XDG_CACHE_HOME` in the workflow's or the job's `env` (or through `$GITHUB_ENV` before this step), the
action caches that directory instead.

Some useful values for `extra_args`:

| Goal | `extra_args` |
|---|---|
| Every file (the default) | `--all-files` |
| Only what a pull request changed | `--from-ref "$BASE" --to-ref HEAD` ([example](#check-only-the-changed-files)) |
| One hook | `--all-files check-yaml` |
| One group of hooks | `--all-files --group quick` |
| Hooks of the `manual` stage | `--all-files --hook-stage manual` |
| A summary footer in the log | `--all-files --summary` |

> [!WARNING]
> `extra_args` is parsed by bash as shell words, as `pre-commit/action` parses it: quotes group words
> (`--files "a b.py"`), and `$VAR` and `$(...)` expand. It is shell code written by the workflow's author, with either
> action, and must never contain untrusted text such as a pull-request title or a branch name.

### Migrate from pre-commit/action

Swap one line and keep your `extra_args`:

<table>
<tr>
<td><b>Before</b></td>
<td><b>After</b></td>
</tr>
<tr>
<td valign="top">

```yaml
- uses: actions/checkout@v4
- uses: pre-commit/action@v3.0.1
  with:
    extra_args: --all-files
```

</td>
<td valign="top">

```yaml
- uses: actions/checkout@v4
- uses: grok-rs/snp-action@v1
  with:
    extra_args: --all-files
```

</td>
</tr>
</table>

Output and exit codes are those of `pre-commit run`; only the tool's name differs in its own messages (for example
``reproduce locally with: `snp run --all-files`.``). Then go through the rest of the workflow:

- [ ] If you cache by hand, cache `~/.cache/snp` and use a new key ([The cache key](#the-cache-key)).
- [ ] Replace `PRE_COMMIT_HOME` with `SNP_HOME`, or set both: `PRE_COMMIT_HOME` does not move snp's cache, and `SNP_HOME` must not point at pre-commit's cache directory (snp refuses it).
- [ ] Steps that call `pre-commit` directly: call `snp` instead, or create the alias with `snp self alias install`.
- [ ] If pre-commit.ci or a teammate still runs Python pre-commit, keep the config valid for it ([pre-commit.ci](#pre-commitci)).

### Check only the changed files

`--from-ref` and `--to-ref` run the hooks on the files changed between two commits. To check only what a pull request
changes, put the base commit in an environment variable and let bash expand it (`$VAR` expands in `extra_args`, as
the warning above explains):

```yaml
# .github/workflows/snp-pr.yml
name: snp (changed files)

on: pull_request

jobs:
  snp:
    runs-on: ubuntu-latest
    env:
      BASE: ${{ github.event.pull_request.base.sha }}
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0               # the base commit must be in the clone
      - uses: grok-rs/snp-action@v1
        with:
          extra_args: --from-ref "$BASE" --to-ref HEAD
```

### Without the action

Install snp with the release installer, cache its directory yourself and run it:

```yaml
- uses: actions/checkout@v4
- name: Install snp
  run: curl --proto '=https' --tlsv1.2 -LsSf https://github.com/grok-rs/snp/releases/latest/download/snp-installer.sh | sh
- uses: actions/cache@v4
  with:
    path: ~/.cache/snp
    key: snp-1|${{ runner.os }}|${{ runner.arch }}|${{ env.pythonLocation }}|${{ hashFiles('.pre-commit-config.yaml') }}
- run: snp run --show-diff-on-failure --color=always --all-files
```

The installer verifies the archive's SHA-256 checksum and places `snp` in `$CARGO_HOME/bin` (by default
`~/.cargo/bin`). It is the Linux and macOS installer; on Windows runners use the action, or the PowerShell installer
from [Installation](Installation).

## The cache key

The action and the recipe above use the same key, `snp-1|<os>|<arch>|<pythonLocation>|<config hash>`:

| Part | Why it is there |
|---|---|
| `snp-1` | The version of the key scheme, the counterpart of `pre-commit-3` in `pre-commit/action`. It differs from every key pre-commit used, which is what makes the first snp run save its cache. |
| `runner.os`, `runner.arch` | Hook environments contain platform binaries. |
| `env.pythonLocation` | Matters only for Python hooks set up with `actions/setup-python` (empty otherwise), as with pre-commit. |
| `hashFiles('.pre-commit-config.yaml')` | A changed config gets a new key, so its cache is built and saved afresh. |
| ~~snp version~~ | Leave it out: snp's cache is versioned internally, so an upgrade never misuses old data, and a per-release key would only force cold caches. |

Both hash `.pre-commit-config.yaml`, and the action has no input to change that. If your repository uses `.snp.yaml`
instead, write `hashFiles('.snp.yaml')` in a recipe of your own. To see where snp keeps its cache on any machine, run
`snp cache dir`.

**What a cache miss costs.** The project's CI benchmark (GitHub Actions ubuntu runner, 2026-11-20, commit
`c20cc5e61c`, hyperfine medians) runs `run --all-files` on 960 files with 13 pre-commit-hooks hooks at v6.0.0. The cold
run deletes the cache before every run and installs from local mirrors only, so it measures installation, not network
time:

| Cache | snp | pre-commit 4.7.0 | prek 0.5.10 |
|---|---:|---:|---:|
| Warm (B6) | 20 ms | 623 ms | 20 ms |
| Cold (B7) | 29 ms | 2,279 ms | 656 ms |

snp's cold run stays close to its warm run: on the fast path, the hooks of a known pre-commit-hooks tag need no clone
and no Python environment ([Fast Path and Builtin Hooks](Fast-Path-and-Builtin-Hooks)). snp and prek tie on the warm run, within 0.5 %; see
[Performance](Performance) for every scenario, including the ones where snp is slower.

## Other CI systems

Everywhere, the same two rules apply: cache snp's directory instead of pre-commit's, and give immutable caches a new
key. The recipes below assume snp is already installed in the job's image or by an earlier step
([Installation](Installation)); only the cache settings and the command change.

> [!NOTE]
> `PRE_COMMIT_HOME` does not move snp's cache: recipes that set it must set `SNP_HOME` as well (or instead).

<details><summary><b>GitLab CI</b></summary>

GitLab caches are re-uploaded, so no key change is needed. Set `SNP_HOME` inside the project directory, cache that
path, and replace `pre-commit` with `snp` in `script:`.

```yaml
snp:
  variables:
    SNP_HOME: ${CI_PROJECT_DIR}/.cache/snp     # was PRE_COMMIT_HOME: ${CI_PROJECT_DIR}/.cache/pre-commit
  cache:
    paths:
      - ${SNP_HOME}
  script:
    - snp run --show-diff-on-failure --all-files
```

</details>

<details><summary><b>Azure Pipelines</b></summary>

Point `SNP_HOME` at the cached path and add a token to the key of `Cache@2`. Keep the other parts of your pre-commit
recipe's key, such as its `"$(PY)"` variable.

```yaml
variables:
  SNP_HOME: $(Pipeline.Workspace)/snp-cache

steps:
  - task: Cache@2
    inputs:
      key: snp-1 | .pre-commit-config.yaml | "$(PY)"     # was: pre-commit | .pre-commit-config.yaml | "$(PY)"
      path: $(SNP_HOME)
  - script: snp run --show-diff-on-failure --all-files
```

</details>

<details><summary><b>CircleCI</b></summary>

Cache `~/.cache/snp` and change the key prefix.

```yaml
steps:
  - checkout
  - restore_cache:
      keys:
        - snp-1-{{ checksum ".pre-commit-config.yaml" }}   # was v1-pc-cache-{{ checksum ".pre-commit-config.yaml" }}
  - run: snp run --show-diff-on-failure --all-files
  - save_cache:
      key: snp-1-{{ checksum ".pre-commit-config.yaml" }}
      paths:
        - ~/.cache/snp
```

</details>

| CI | pre-commit recipe | With snp |
|---|---|---|
| Travis CI, AppVeyor | cache `$HOME/.cache/pre-commit` / `%USERPROFILE%\.cache\pre-commit` | cache `$HOME/.cache/snp` / `%USERPROFILE%\.cache\snp` |
| tox / nox | `deps = pre-commit`, `commands = pre-commit run --all-files` | `deps = snp-cli`, `commands = snp run --all-files`; add `SNP_HOME` to `passenv` if you set it |

The PyPI distribution is `snp-cli`; `pip install snp` installs an unrelated, empty placeholder.

## Containers and root

snp checks who owns its cache before it runs anything from it. A CI container running as root against a cache volume
owned by another user is refused, because that user could have replaced tools in the cache (pre-commit would happily
write root-owned files into a user's cache).

| snp runs as | The cache belongs to | Result |
|---|---|---|
| the same user | the same user | used |
| a non-root user | another user | used, with one warning on stderr |
| root | a non-root user | refused (exit 1) unless `SNP_ALLOW_FOREIGN_STORE=1` |
| anyone | any owner, if world-writable without the sticky bit | refused |

The refusal names the escape hatch:

```text
An error has occurred: FatalError: snp refuses to run as root from a store owned by uid <n>: <path>; set SNP_ALLOW_FOREIGN_STORE=1 to trust it
```

Set `SNP_ALLOW_FOREIGN_STORE=1` when sharing that cache is intended; otherwise give root its own cache with `SNP_HOME`.

A few more things worth knowing in containers:

* **Any Linux image.** The static musl archives run in any Linux image, including Alpine and distroless ones, and
  snp-action installs them on Linux runners. snp itself needs only `git` on `PATH`.
* **Old git.** Below git 2.31 snp prints one warning per run on stderr; `SNP_ALLOW_OLD_GIT=1` silences it.
* **No network.** `SNP_OFFLINE=1` makes snp never access the network, so anything that needs a download fails instead.
  Fill the cache beforehand with `snp install-hooks`; add `--with-fallback` if offline runs may set
  `SNP_NO_FAST_PATH=1`.
* **Proxies.** Downloads honour `HTTPS_PROXY`, `NO_PROXY`, `SSL_CERT_FILE` and `SSL_CERT_DIR`.

## pre-commit.ci

[pre-commit.ci](https://pre-commit.ci) runs Python pre-commit on its own infrastructure; snp cannot be plugged into
it, and does not need to be. The two coexist:

* snp accepts the `ci:` section of the config and keeps it intact through `snp autoupdate` and `snp migrate-config`.
* snp's `autoupdate` rewrites `rev:` lines byte-identically to pre-commit's, so local `snp autoupdate` runs and
  pre-commit.ci's weekly autoupdate commits do not ping-pong.
* `ci.skip` uses hook ids, as `SKIP` does.

As long as pre-commit.ci (or a teammate) runs Python pre-commit, keep the config valid for it: no `repo: builtin`, and
extension keys only where a `[WARNING] Unexpected key(s) present …` line under pre-commit is acceptable. Two checks
help: `snp validate-config --portable` also lists the snp extension keys pre-commit would warn about, and
`SNP_COMPAT_STRICT=1` makes snp ignore every extension, as pre-commit does. More in
[Sharing a config with pre-commit](Configuration#sharing-a-config-with-pre-commit).

## CI-aware behaviour

### What the CI variable switches

Only these extensions read `CI`. It counts as set when it is non-empty and not `0` or `false`. If your CI system does
not set it, set it yourself in the job's environment.

| Feature | `CI` set | `CI` not set |
|---|---|---|
| `fail_on_changes: ci` | a hook that modifies files fails | modifying files does not fail the hook |
| `fail_on_changes: non-ci` | modifying files does not fail the hook | a hook that modifies files fails |
| `{ci: true}` in `skip` / `only` | holds | does not hold |
| `{ci: false}` in `skip` / `only` | does not hold | holds |
| [Local overlay](Configuration#local-overlay) | ignored, with a note on stderr | applied (when untracked) |

`fail_on_changes` also takes `always` (pre-commit's behaviour, the default) and `never`; `true` means `always` and
`false` means `never`. Set it as a root key or per hook.

In CI, a local overlay is skipped with this note on stderr, unless `SNP_LOCAL_CONFIG` names it:

```text
snp: ignoring local config <path>: CI is set (name it in SNP_LOCAL_CONFIG to use it in CI)
```

### Fix locally, fail in CI

A formatter that fixes files is convenient on your machine and a red flag in CI, where it means someone committed
unformatted code. These snp extension keys express both, plus a slow suite that runs only in CI:

```yaml
repos:
  - repo: local
    hooks:
      - id: format
        name: format
        entry: cargo fmt --
        language: system
        types: [rust]
        stage_fixed: true         # re-stage what the formatter fixed
        fail_on_changes: ci       # but a needed fix fails the hook in CI
      - id: test
        name: test
        entry: cargo test
        language: system
        pass_filenames: false
        only: {ci: true}          # locally this prints a Skipped line
```

Under Python pre-commit these keys only produce its usual `[WARNING] Unexpected key(s) present …` line. All keys are
explained in [Extensions](Extensions).

### Interactive hooks without a terminal

Hooks marked `interactive: true` (a commit-message prompt such as `cz --hook`) read the keyboard. A CI job has no
terminal, so snp prints one line on stderr and runs the hook like any other, with an empty stdin and captured output:

```text
snp: interactive: no terminal is available; running 'commitizen' without a terminal
```

`SNP_NO_TTY=1` does the same without the note. This depends on the terminal, not on `CI`: cron jobs and IDEs without
a terminal behave the same way.

### Readable logs

`output: summary` (root key), `SNP_OUTPUT=summary` or `--summary` add a footer with the wall time, per-hook durations
and counts, handy at the bottom of a long log. With the action, use `extra_args: --all-files --summary`.

```text
===============================================================================
Summary: 7 passed, 0 failed, 0 skipped in 0.01s
- trim trailing whitespace: 0s
- fix end of files: 0s
…
```

`output: quiet` (or `SNP_OUTPUT=quiet`) prints only failure blocks. `SNP_OUTPUT` overrides the root key. The full
example and the precedence rules are in [Output modes](Extensions#output-modes).

`--show-diff-on-failure` runs `git diff` when a run fails and has left changes in the working tree, so the log shows
exactly what the hooks changed. With
`--all-files` the diff is introduced by these lines, branded for snp (without `--all-files`, only the last one):

```text
pre-commit hook(s) made changes.
If you are seeing this message in CI, reproduce locally with: `snp run --all-files`.
To run `snp` as part of git workflow, use `snp install`.
All changes made by hooks:
```

The first line, `pre-commit hook(s) made changes.`, is never rebranded, so CI scripts that grep for it keep working.

### Parallel jobs

| Setting | Effect |
|---|---|
| default | The job pool has one slot per CPU, and the count honours a container's cgroup limits. |
| `-j N` / `--jobs N` or `SNP_JOBS=N` | Sets the size of the job pool. |
| `PRE_COMMIT_NO_CONCURRENCY` (any value) | Hooks get `jobs = 1`, as in pre-commit. |
| `TRAVIS` (set, without `PRE_COMMIT_NO_CONCURRENCY`) | Hooks get `jobs = 2`, as in pre-commit. |

### Exit codes and debugging

snp's exit code is the step's result: pre-commit's codes (0 success, 1 a hook failed or modified files, 2 a usage
error, 3 an unexpected error, 130 interrupted), and never 0 for a failure. The full table is in
[CLI Reference](CLI-Reference#exit-codes).

When a CI step is cancelled with a SIGINT sent to snp alone, snp forwards it to the running hooks before it restores
the stash ([D-DATA-18](https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-data-18)). To see why
something ran, or why the cache was not used, add `SNP_LOG=debug`: it logs every decision (fast path, cache hits,
scheduling) on stderr, or into `SNP_LOG_FILE`, and prints environment values only for an allow-list of variables.
A crash writes `snp.log` into the cache directory.

## See also

* [CI integration](https://github.com/grok-rs/snp/blob/main/docs/user/ci.md): the canonical guide this page follows.
* [snp-action source](https://github.com/grok-rs/snp/tree/main/packaging/snp-action): `action.yml`, `run.sh` and
  `cache-dir.sh`, reviewed and versioned with snp.
* [Configuration reference](https://github.com/grok-rs/snp/blob/main/docs/user/configuration.md) and
  [Environment variables](https://github.com/grok-rs/snp/blob/main/docs/user/reference/environment.md): every key and
  variable mentioned here.
* [`snp run` options](https://github.com/grok-rs/snp/blob/main/docs/user/reference/cli.md#snp-run) and the wiki's
  [CLI Reference](CLI-Reference).
* [Migration Guide](Migration-Guide) for the local side of the switch, [Troubleshooting](Troubleshooting) when a run
  misbehaves.

---
<p align="center"><a href="Fast-Path-and-Builtin-Hooks">← Fast Path and Builtin Hooks</a> · <a href="Home">Home</a> · <a href="CLI-Reference">CLI Reference →</a></p>
