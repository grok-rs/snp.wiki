snp understands a small set of **optional hook keys**, inspired by [lefthook](https://github.com/evilmartians/lefthook): run independent hooks side by side, pick hooks by group, stage a formatter's fixes, skip hooks by condition, prompt on the terminal, and more. This page takes them one at a time: the problem each key solves, a minimal example, then the exact rules.

**On this page:** [At a glance](#at-a-glance) · [Portable by design](#portable-by-design) · [Priority buckets](#priority-and-parallel-buckets) · [Groups](#groups) · [env](#per-hook-environment) · [stage_fixed](#re-staging-fixes) · [skip / only](#conditions) · [More keys](#more-hook-keys) · [Interactive hooks](#interactive-hooks) · [Output modes](#output-modes) · [Complete example](#a-complete-example) · [Key reference](#key-reference)

## At a glance

| You want to… | Use |
|---|---|
| run independent hooks at the same time | [`priority`](#priority-and-parallel-buckets) (with root `priorities`) |
| run only the quick hooks, or leave out the slow ones | [`groups`](#groups) |
| give one hook its own environment variables | [`env`](#per-hook-environment) |
| commit a formatter's fixes without a second `git add` | [`stage_fixed`](#re-staging-fixes) |
| skip a hook while rebasing, or run it only in CI | [`skip` / `only`](#conditions) |
| stop a hook that hangs | [`timeout`](#timeouts) |
| tell people how to fix a failure | [`fail_text`](#failure-hints) |
| run a hook inside a subproject of a monorepo | [`root`](#subdirectories) |
| hand git's hook input (the `pre-push` ref lines) to a hook | [`use_stdin`](#hook-stdin) |
| decide whether modifying files fails a hook | [`fail_on_changes`](#whether-changes-fail-a-hook) |
| show a prompt during `git commit` | [`interactive`](#interactive-hooks) |
| get a timing summary, or see only failures | [root `output`](#output-modes) |

## Portable by design

Every key here is optional: a config without them behaves exactly as under pre-commit 4.7.0. A config *with* them still works under Python pre-commit, which prints its usual warning and ignores the key (hook keys when the hooks run, root keys when the config loads):

```text
[WARNING] Unexpected key(s) present on local => pytest: priority
```

So a team can share one `.pre-commit-config.yaml` while some people run snp and others pre-commit.

- `snp validate-config --portable` lists the extension keys pre-commit would warn about.
- prek's keys `priority`, `priorities`, `groups` and `env` keep prek's names and meaning.
- Coming from lefthook? `snp migrate lefthook` turns `lefthook.yml` into these keys; see [Coming from lefthook](Migration-Guide#coming-from-lefthook).
- The hook-level keys also work in your personal [local overlay](Configuration#local-overlay), which accepts any hook key except `id`, `alias` and `repo`.
- Not portable: `repo: builtin`, which pre-commit rejects (see [Fast Path and Builtin Hooks](Fast-Path-and-Builtin-Hooks)).

> [!TIP]
> `SNP_COMPAT_STRICT=1 snp run` makes snp ignore every extension key, the local overlay and `.snp.yaml`, exactly as pre-commit does. Use it to see what a teammate on pre-commit gets.

## Priority and parallel buckets

**The problem:** pre-commit runs hooks one after another, so a formatter, a linter and a type checker that never touch each other's files still wait for each other. `priority` lets them run at the same time.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/buckets-timeline-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/buckets-timeline-light.svg">
  <img alt="Gantt chart: 5 hooks take 3.2 s one after another, but 1.82 s in snp priority buckets (format, lint, typecheck together, then unit tests and scan secrets); output stays in config order." src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/buckets-timeline-light.svg" width="880">
</picture>
</p>

Here is the config behind that picture. The hooks only sleep, so the timing is easy to follow:

```yaml
priorities:
  fast: 0
repos:
  - repo: local
    hooks:
      - {id: fmt, name: format, entry: "sleep 0.6", language: system, pass_filenames: false, priority: fast}
      - {id: lint, name: lint, entry: "sleep 0.8", language: system, pass_filenames: false, priority: fast}
      - {id: types, name: typecheck, entry: "sleep 0.5", language: system, pass_filenames: false, priority: fast}
      - {id: test, name: unit tests, entry: "sleep 1.0", language: system, pass_filenames: false, priority: 5, timeout: 10m}
      - {id: secrets, name: scan secrets, entry: "sleep 0.3", language: system, pass_filenames: false, priority: 5}
output: summary
```

```text
$ snp run -c buckets.yaml --all-files
format...................................................................Passed
lint.....................................................................Passed
typecheck................................................................Passed
unit tests...............................................................Passed
scan secrets.............................................................Passed
===============================================================================
Summary: 5 passed, 0 failed, 0 skipped in 1.82s
- format: 0.6s
- lint: 0.8s
- typecheck: 0.5s
- unit tests: 1.0s
- scan secrets: 0.3s
```

The `fast` bucket (format, lint, typecheck) takes as long as its slowest hook, 0.8 s; bucket `5` (unit tests, scan secrets) takes 1.0 s. That is 1.82 s of wall time for 3.2 s of work.

**The rules**

- `priority` is an integer ≥ 0, or a name from the root `priorities` map. An unknown name is a config error (`` priority name 'x' is not defined in the top-level `priorities` ``).
- Lower priorities run first. Hooks with the same priority form a **bucket** and run concurrently.
- A bucket is a barrier: it finishes completely before the next one starts.
- Output stays in config order. A hook's block prints once it and every hook above it are done, so the blocks are identical to those of a sequential run.
- All buckets share one global job pool that caps how many processes run at once: the number of CPUs (cgroup-aware) by default, or `-j/--jobs` / `SNP_JOBS`.
- With `fail_fast`, a failure inside a bucket lets the hooks already running finish (their lines print), and later buckets don't start.
- An [interactive](#interactive-hooks) hook always runs alone, like a bucket of its own.

> [!TIP]
> A hook without `priority` uses its position in the config as its priority (the first hook is 0, the second 1, …). That is why a config without the key runs exactly like pre-commit. It also means a hook with `priority: 2` shares a bucket with the third hook if that one has no `priority`, so once you start bucketing, give every hook a priority.

## Groups

**The problem:** some hooks take seconds, others minutes. Groups let you label hooks and choose which ones run, without editing the config.

```yaml
      - id: lint
        name: lint
        entry: "true"          # stands in for your real command
        language: system
        pass_filenames: false
        groups: [quick]
      - id: unit-tests
        name: unit tests
        entry: "true"
        language: system
        pass_filenames: false
        groups: [slow]
```

In a repository whose config also has five `repo: builtin` hooks, `snp list` shows each hook's groups in brackets:

```text
$ snp list
trailing-whitespace      trim trailing whitespace
end-of-file-fixer        fix end of files
check-yaml               check yaml
check-added-large-files  check for added large files
check-merge-conflict     check for merge conflicts
lint                     lint [quick]
unit-tests               unit tests [slow]
```

`--group` runs only the hooks of that group:

```text
$ snp run --all-files --group quick
lint.....................................................................Passed
```

| You write | What runs |
|---|---|
| `--group quick` | hooks in `quick` |
| `--group quick --group web` | hooks in `quick` **or** `web` |
| `--require-group quick --require-group web` | hooks in `quick` **and** `web` |
| `--no-group slow` | every hook except those in `slow` (wins over the two flags above) |
| `--group @ungrouped` | hooks without any group (`@ungrouped` works in all three flags) |
| `SNP_SKIP_GROUPS=slow` | everything, but hooks in `slow` print `Skipped` (comma-separate several) |
| overlay `skip_groups: [slow]` | the same, from your local overlay |

- The flags work on `snp run` and `snp list`, so `snp list --group quick` previews a selection. Hooks the flags leave out print nothing, while `SNP_SKIP_GROUPS` and `skip_groups` skip hooks the way `SKIP` does.
- A `--group` or `--require-group` name that no hook carries fails like an unknown hook id, with ``No hook in group `G` (known groups: …)`` and exit code 1, so a typo never quietly runs nothing.
- Group names are non-empty, contain no whitespace and don't start with `@` (reserved for selectors such as `@ungrouped`).

## Per-hook environment

**The problem:** a hook needs a variable (`RUST_BACKTRACE`, a cache directory), and wrapping the entry in `sh -c` just to set it is clumsy. `env` sets it for that hook only.

```yaml
      - id: test
        name: cargo test
        entry: cargo test
        language: system
        pass_filenames: false
        env:
          RUST_BACKTRACE: "1"
          CARGO_TERM_COLOR: always
```

- The variables are applied after the language environment, so yours win.
- Values are literal strings: no `$VAR` expansion, so `"$HOME/bin"` reaches the hook as written. Quote numbers (`"1"`).
- They also apply to the hook's `{run: …}` [conditions](#conditions).
- Names must be non-empty and contain no `=`. In the local overlay, `env` is merged with the config's, and the overlay wins.

## Re-staging fixes

**The problem:** a formatter fixes a staged file, pre-commit fails the hook because files were modified, and you have to `git add` and commit again. `stage_fixed` stages the fix for you, and the commit goes through.

```yaml
      - id: rustfmt
        name: cargo fmt
        entry: cargo fmt --
        language: system
        types: [rust]
        stage_fixed: true      # same as `verify`
```

| Value | Effect |
|---|---|
| `true` or `verify` | Stage the fixes. If the hook exited non-zero after fixing, run it once more first: it must pass without changing anything. |
| `trust` | Stage the fixes without that second run. |
| `false` (default) | pre-commit's behaviour: modified files fail the hook. |

Many fixers exit non-zero when they change a file (pre-commit-hooks' fixers exit 1). `verify` costs one extra run for them but catches a fixer that could not fix everything. `trust` skips it. A hook that exits 0 after fixing is accepted directly in both modes.

```mermaid
flowchart TD
    A["Hook changed its staged files"] --> B{"Other files changed too?"}
    B -- yes --> F1["Failed, nothing staged"]
    B -- no --> C{"Exit code 0?"}
    C -- yes --> S["Passed, fixes staged"]
    C -- no --> D{"Which mode?"}
    D -- trust --> S
    D -- verify --> R["Run the hook again"]
    R --> E{"Exit 0, no new changes?"}
    E -- yes --> S
    E -- no --> F2["Failed, second run shown"]
```

**The rules**

- It acts only in the `pre-commit` stage, when snp runs on the staged files under its stash guard (which sets any unstaged changes aside): a normal `git commit`, or `snp run` without `--all-files`, `--files`, `--stdin-files` or `--from-ref`/`--to-ref`. Anywhere else the key is ignored.
- Only files among the hook's own staged inputs are staged. A hook that changed none of them gets its normal result.
- An accepted hook reports `Passed`, with the line `- files were modified by this hook (stage_fixed: staged after the last hook)`.
- The staging happens once, after the last hook. A fix that a later hook changes again is not staged (stderr: `snp: stage_fixed: <path> was changed by a later hook; not staged`).
- With unstaged changes, snp first checks that they still apply on top of the fixes. If they don't, nothing is staged and the run fails (stderr: `snp: stage_fixed: the unstaged changes would not apply over the fixes; nothing was staged`). The staging step is journaled like the stash itself, so an interrupted run can be recovered (see [the stash guard](How-It-Works#the-stash-guard)).
- Inside a priority bucket, active `stage_fixed` hooks run one at a time before the bucket's other hooks, so snp can tell which hook changed which file.
- A `fail_on_changes` set on the hook (or a root value other than `always`) still applies: with `fail_on_changes: ci` the hook passes with its fixes staged on your machine, and fails in CI.

## Conditions

**The problem:** some hooks make no sense in certain situations: tests while resolving a merge, a release check outside release branches. `skip` and `only` decide at run time.

| Condition | Holds when |
|---|---|
| `merge`, `rebase`, `merge-commit`, `cherry-pick`, `revert`, `bisect` | git is in that state |
| `{ref: <glob>}` | the current branch (short name) matches the glob; `*` also matches `/`; never on a detached HEAD |
| `{env: NAME}` | the variable is set and non-empty |
| `{ci: true}` / `{ci: false}` | `CI` is (not) set to something other than empty, `0` or `false` |
| `{run: <command>}` | the command exits 0 (`sh -c`, in the repository root, 30 s limit, cached for the run) |

Keys of one map must **all** hold (AND); items of a list are alternatives (OR):

```yaml
skip:
  - merge
  - {ref: "release/*", env: HOTFIX}   # on a release branch *and* HOTFIX set
```

More patterns:

| Setting | Effect |
|---|---|
| `only: [{ci: true}, {ref: main}]` | runs in CI, or on `main` |
| `only: {run: "command -v docker"}` | runs only where docker is installed |
| `skip: {env: QUICK}` | skipped while `QUICK` is non-empty, e.g. `QUICK=1 git commit` |

- A hook is skipped when any `skip` condition holds, or when `only` is set and none of its conditions holds.
- A skipped hook prints pre-commit's yellow `Skipped` line, and its environment is not even installed.
- At the **root** of the config, `skip` / `only` apply to the whole run and are evaluated once: when they skip the run, every hook prints `Skipped`.
- In the local overlay, `skip: true` simply turns a hook off for your working copy.

## More hook keys

### Timeouts

**The problem:** a hung hook blocks `git commit` forever. `timeout` caps a hook's wall-clock time.

```yaml
        timeout: 10m           # also 500ms, 30s, 1m30s, 2h
```

- The limit covers the whole hook. The hook runs in its own process group, which gets TERM, then KILL 2 s later (`SNP_KILL_GRACE` changes the grace period).
- The hook then fails with `- hook timed out after <d>` (Go-style durations, so `timeout: 90s` reports `1m30s`) and counts for `fail_fast`.
- The value must be greater than 0 and at most 24 h.

### Failure hints

`fail_text` adds a line `- <fail_text>` to the hook's failure block, so people know what to do next:

```yaml
        fail_text: run `cargo test` locally to reproduce
```

### Subdirectories

**The problem:** in a monorepo, a tool must run from its project's directory and expects paths relative to it. `root` handles both.

```yaml
      - id: eslint
        name: eslint (web)
        entry: npx eslint
        language: system
        types_or: [javascript, jsx, ts, tsx]
        root: web              # runs in web/, gets src/app.ts instead of web/src/app.ts
```

- The hook runs in `<repo>/<root>` and receives only the files under it, relative to it (`web` does not include `webapp/`).
- `root` must be a relative directory inside the repository: no `..`, not absolute.
- A missing directory fails the hook with `- root directory 'web' does not exist`.

### Hook stdin

Normally a hook's stdin is empty, as in pre-commit. With `use_stdin: true` the hook receives a copy of the stdin git gave the hook script, such as the ref lines of `pre-push`:

```yaml
      - id: check-push
        name: check pushed refs
        entry: scripts/check-push.sh
        language: script
        stages: [pre-push]
        always_run: true
        pass_filenames: false
        use_stdin: true
```

More than 64 MiB of input fails closed: snp refuses to run the hooks rather than truncate it.

### Whether changes fail a hook

`fail_on_changes` decides whether modifying files fails a hook. Set it per hook, or at the root of the config (or of your overlay) as the default for every hook.

| Value | Modified files fail the hook… |
|---|---|
| `always` or `true` (default) | always, as in pre-commit |
| `never` or `false` | never |
| `ci` | only when `CI` is set to something other than empty, `0` or `false` |
| `non-ci` | only when it is not |

## Interactive hooks

**The problem:** git runs hooks with stdin on `/dev/null` and pre-commit captures their output, so a prompt such as commitizen's `cz --hook` can neither ask nor read. `interactive: true` (lefthook's key of the same name) connects the hook to your terminal:

```yaml
      - id: commitizen
        name: commitizen
        language: system
        entry: sh -c 'test -n "$PRE_COMMIT_COMMIT_MSG_SOURCE" || exec npx cz --hook' --
        stages: [prepare-commit-msg]
        always_run: true
        pass_filenames: false
        interactive: true
```

The `test -n` guard skips the prompt when git already has a message (`git commit -m`, a merge, an amend).

Install the hook type with `snp install -t prepare-commit-msg`, or list it in `default_install_hook_types`. Hooks without `stages` run in every stage, so also set `default_stages: [pre-commit]` to keep your other hooks out of `prepare-commit-msg`. During `git commit` you see:

```text
commitizen........................................................(interactive)
? Select the type of change that you're committing: feat
commitizen...............................................................Passed
```

- **Input.** The hook's stdin is the terminal: snp's own stdin when that is a terminal, otherwise `/dev/tty` (on Windows the console input, `CONIN$`). Prompt libraries that switch to raw mode work.
- **Output.** stdout and stderr go straight to the terminal; nothing is captured. snp prints the `(interactive)` line before the hook (in `quiet` mode too) and the usual status line after it. The failure block holds what snp knows without the output: hook id, exit code, timeout line, your `fail_text`, and the duration with `--verbose`.
- **Scheduling.** The hook runs alone: hooks of the same priority before it finish first, the ones after it start afterwards, and its xargs partitions run one after another. It never runs on the fast path.
- **<kbd>Ctrl</kbd>+<kbd>C</kbd>** at the prompt reaches the hook once and ends the run like any interruption: the stash is restored, exit code 130.
- **`timeout`** still applies, but the hook stays in snp's process group (it must, to read the terminal), so TERM and KILL reach only the hook's own process. Hence `exec npx cz --hook` rather than `npx cz --hook` inside `sh -c`. After a killed hook, snp restores the terminal modes.
- **No terminal** (CI, cron, an IDE without one, `git commit &`): snp prints one line on stderr, `snp: interactive: no terminal is available; running 'commitizen' without a terminal`, and runs the hook like any other hook. `SNP_NO_TTY=1` does the same without the note (lefthook's `no_tty`).
- **Hooks without a process** can't be interactive: `interactive: true` is refused for meta hooks, `repo: builtin` hooks and `language: fail` / `pygrep` hooks. With `use_stdin` as well, the terminal wins.

## Output modes

The root key `output` picks how much snp prints:

| Mode | Prints |
|---|---|
| `default` | exactly pre-commit's output |
| `summary` | the same, plus a footer with the counts, the wall time and each hook's duration |
| `quiet` | only the blocks of failed hooks (and `(interactive)` lines) |

`snp run --summary` wins over `SNP_OUTPUT`, which wins over the `output` key. Under `SNP_COMPAT_STRICT=1` the output is always `default`.

```text
$ SNP_OUTPUT=summary snp run --all-files
trim trailing whitespace.................................................Passed
fix end of files.........................................................Passed
check yaml...............................................................Passed
check for added large files..............................................Passed
check for merge conflicts................................................Passed
lint.....................................................................Passed
unit tests...............................................................Passed
===============================================================================
Summary: 7 passed, 0 failed, 0 skipped in 0.01s
- trim trailing whitespace: 0s
- fix end of files: 0s
- check yaml: 0s
- check for added large files: 0s
- check for merge conflicts: 0s
- lint: 0s
- unit tests: 0s
```

## A complete example

A Rust service with a TypeScript front end in `web/`: formatters first (staging their fixes), linters side by side, tests last, and a commit-message prompt.

```yaml
# .snp.yaml (this repository uses snp only)
default_install_hook_types: [pre-commit, prepare-commit-msg]
default_stages: [pre-commit]   # hooks without `stages` run only before the commit
priorities:
  fix: 0        # formatters first
  check: 10     # then the linters, side by side
  test: 20      # tests last
output: summary
repos:
  - repo: local
    hooks:
      - id: rustfmt
        name: cargo fmt
        entry: cargo fmt --
        language: system
        types: [rust]
        priority: fix
        stage_fixed: true          # re-stage what the formatter fixed
        groups: [quick]
      - id: eslint
        name: eslint (web)
        entry: npx eslint --fix
        language: system
        types_or: [javascript, jsx, ts, tsx]
        root: web                  # runs in web/ with paths relative to it
        priority: fix
        stage_fixed: true          # fails if eslint cannot fix everything
        groups: [quick, web]
      - id: clippy
        name: clippy
        entry: cargo clippy --all-targets -- -D warnings
        language: system
        types: [rust]
        pass_filenames: false
        priority: check
        groups: [quick]
      - id: tsc
        name: typecheck (web)
        entry: npx tsc --noEmit
        language: system
        types_or: [ts, tsx]
        pass_filenames: false
        root: web
        priority: check            # same bucket as clippy: both run at once
        groups: [web]
      - id: test
        name: cargo test
        entry: cargo test
        language: system
        pass_filenames: false
        priority: test
        groups: [slow]
        timeout: 10m
        env: {RUST_BACKTRACE: "1"}
        skip: [merge, rebase]      # not while merging or rebasing
        fail_text: run `cargo test` locally to reproduce
      - id: commitizen
        name: commitizen
        language: system
        entry: sh -c 'test -n "$PRE_COMMIT_COMMIT_MSG_SOURCE" || exec npx cz --hook' --
        stages: [prepare-commit-msg]
        always_run: true
        pass_filenames: false
        interactive: true
```

With it, `snp run --group quick` gives fast feedback, `snp run --group web` checks only the front end, and `SNP_SKIP_GROUPS=slow git commit` skips the tests for one commit. Python pre-commit never reads `.snp.yaml`; keep `.pre-commit-config.yaml` as the name if teammates still use pre-commit.

## Key reference

### Hook-level keys

| Key | Values | Default | Section |
|---|---|---|---|
| `priority` | integer ≥ 0, or a name from root `priorities` | the hook's position in the config | [Priority](#priority-and-parallel-buckets) |
| `groups` | list of names | `[]` | [Groups](#groups) |
| `env` | map of name → string | `{}` | [env](#per-hook-environment) |
| `stage_fixed` | `true` (= `verify`), `verify`, `trust`, `false` | `false` | [Re-staging fixes](#re-staging-fixes) |
| `skip` / `only` | a condition or a list of conditions | — | [Conditions](#conditions) |
| `timeout` | duration such as `500ms`, `30s`, `1m30s`; at most 24 h | none | [Timeouts](#timeouts) |
| `fail_text` | string | — | [Failure hints](#failure-hints) |
| `root` | relative directory | — | [Subdirectories](#subdirectories) |
| `use_stdin` | boolean | `false` | [Hook stdin](#hook-stdin) |
| `fail_on_changes` | `always`, `never`, `ci`, `non-ci` (or `true` / `false`) | the root value (`always`) | [Whether changes fail](#whether-changes-fail-a-hook) |
| `interactive` | boolean | `false` | [Interactive hooks](#interactive-hooks) |

`follow` is reserved: snp rejects it with "… is not available in this version".

### Root-level keys that go with them

| Key | Values | Default | Effect |
|---|---|---|---|
| `priorities` | map of name → integer | `{}` | names usable in `priority` |
| `skip` / `only` | conditions | — | conditions for the whole run, evaluated once |
| `fail_on_changes` | as the hook key | `always` | default for every hook |
| `output` | `default`, `summary`, `quiet` | `default` | output mode; `SNP_OUTPUT` overrides it |

The other root keys (`minimum_snp_version`, `allow_disable`, `fast_path` and friends) are covered in [Configuration](Configuration) and [Fast Path and Builtin Hooks](Fast-Path-and-Builtin-Hooks).

**Exhaustive details:** [configuration.md: hook-level extension keys](https://github.com/grok-rs/snp/blob/main/docs/user/configuration.md#hook-level-extension-keys) · [conditions](https://github.com/grok-rs/snp/blob/main/docs/user/configuration.md#conditions) · [interactive hooks](https://github.com/grok-rs/snp/blob/main/docs/user/configuration.md#interactive-hooks) · [root-level keys](https://github.com/grok-rs/snp/blob/main/docs/user/configuration.md#root-level-extension-keys) · [environment variables](https://github.com/grok-rs/snp/blob/main/docs/user/reference/environment.md) · [`snp run` options](https://github.com/grok-rs/snp/blob/main/docs/user/reference/cli.md#snp-run) · design rationale in [DECISIONS.md](https://github.com/grok-rs/snp/blob/main/docs/DECISIONS.md)

---
<p align="center"><a href="Configuration">← Configuration</a> · <a href="Home">Home</a> · <a href="Fast-Path-and-Builtin-Hooks">Fast Path and Builtin Hooks →</a></p>
