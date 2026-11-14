How snp finds and reads its config file, how to keep one file working for pre-commit users too, how to check it, and
which snp-only settings you can add: for the whole team in the shared file, or just for you in a local overlay.

**On this page:** [Your first config](#your-first-config) · [Config file name](#config-file-name) · [Sharing with pre-commit](#sharing-a-config-with-pre-commit) · [Validating](#validating-and-inspecting) · [Root keys](#root-level-extension-keys) · [Hook keys](#hook-level-extension-keys) · [Local overlay](#local-overlay) · [Environment variables](#environment-variables)

## Your first config

snp reads `.pre-commit-config.yaml` and the `.pre-commit-hooks.yaml` manifests of hook repositories exactly as
pre-commit 4.7.0 does: the same schema, the same defaults, the same validation messages, the same `[WARNING]` lines.
If you already have a config, it works as it is.

```yaml
# .pre-commit-config.yaml — valid for pre-commit and snp alike
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
  - repo: local
    hooks:
      - id: pytest
        name: pytest
        entry: pytest -q
        language: system
        types: [python]
        pass_filenames: false
```

pre-commit's own documentation of [the config file](https://pre-commit.com/#plugins) and of
[creating new hooks](https://pre-commit.com/#creating-new-hooks) applies unchanged, so this page covers only what snp
adds. Starting from nothing? `snp sample-config` prints pre-commit's sample config.

> [!NOTE]
> On top of pre-commit's schema, snp understands a small set of **extension keys**, all optional.
> **Absent extension keys mean exact pre-commit behaviour.**

## Config file name

pre-commit reads `.pre-commit-config.yaml` and nothing else (unless `-c` names another file). snp also accepts a file
named after itself, so a repository that relies on snp's extensions can say so in its file name. Choose one:

- **`.pre-commit-config.yaml`** when pre-commit users share the repository.
- **`.snp.yaml`** when the repository uses snp only (Python pre-commit never reads `.snp.yaml`).

Without `-c/--config`, `snp` looks in the repository root for `.snp.yaml`, then `.snp.yml`, then
`.pre-commit-config.yaml`. The `pre-commit` alias puts `.pre-commit-config.yaml` first. In full:

```mermaid
flowchart TD
    A{"-c / --config given?"} -->|yes| Z["Read that file"]
    A -->|no| B{"SNP_COMPAT_STRICT=1?"}
    B -->|yes| P["Read .pre-commit-config.yaml"]
    B -->|no| C{"Invoked as pre-commit?"}
    C -->|yes| D{".pre-commit-config.yaml exists?"}
    D -->|yes| P
    D -->|no| E{"Both .snp.yaml and .snp.yml?"}
    C -->|no| E
    E -->|yes| X["Error: keep one"]
    E -->|no| F{".snp.yaml or .snp.yml?"}
    F -->|yes| S["Read the snp file"]
    F -->|no| P
```

The same rules as a table:

| In the repository root | `snp` reads | the `pre-commit` alias reads |
|---|---|---|
| `.pre-commit-config.yaml` only | `.pre-commit-config.yaml` | `.pre-commit-config.yaml` |
| `.snp.yaml` (or `.snp.yml`) only | that file | that file |
| `.snp.yaml` and `.pre-commit-config.yaml` | `.snp.yaml`, with a note on stderr | `.pre-commit-config.yaml`, silently |
| `.snp.yaml` and `.snp.yml` | error (exit 1) | error, unless `.pre-commit-config.yaml` exists |
| none of them (for a command that needs a config) | pre-commit's error, after a note | pre-commit's error |

The rules in detail:

- **`-c/--config` always wins.** `SNP_COMPAT_STRICT=1` turns the lookup off: only `.pre-commit-config.yaml` is read.
- **One file for every command.** `run`, `install`, `install-hooks`, `autoupdate`, `migrate-config`, `list`,
  `config dump`, `doctor` and `migrate builtin` / `migrate upstream` all use the file found, and messages name it, for
  example `` `git add .snp.yaml` to fix this ``.
- **`.snp.yaml` next to `.pre-commit-config.yaml`:** `snp` reads `.snp.yaml` and says so once on stderr:

  ```text
  snp: using .snp.yaml; ignoring .pre-commit-config.yaml (pass -c/--config to choose)
  ```

- **Through the `pre-commit` alias** snp behaves as pre-commit wherever pre-commit works: `.pre-commit-config.yaml`
  always wins there, silently, and `.snp.yaml` is read only when `.pre-commit-config.yaml` does not exist.
- **Both `.snp.yaml` and `.snp.yml`:** an error, `both .snp.yaml and .snp.yml exist; keep one, or choose with -c/--config`.
- **No config at all:** a command that needs one (`run`, `list`, `install-hooks`, …) prints pre-commit's error
  (`=====> .pre-commit-config.yaml is not a file`), preceded on stderr by
  `snp: no .snp.yaml or .pre-commit-config.yaml file was found in the repository root`. `install`, `uninstall` and
  `doctor` work without a config, and print no note.
- **Where each name is looked up:** `.pre-commit-config.yaml` is found as pre-commit finds it (the current directory
  first, then the repository root); `.snp.yaml` is always the root's file. There is no `.pre-commit-config.yml`
  fallback, in snp or in pre-commit.
- **`init-templatedir`** has no repository to look in: its scripts name `.pre-commit-config.yaml` unless you pass `-c`.
- **The local overlay** of `.snp.yaml` is `.snp.local.yaml` (see [Local overlay](#local-overlay)).

> [!TIP]
> Renamed `.pre-commit-config.yaml` to `.snp.yaml`? Run `snp install` again: the installed hook scripts embed the
> file they found (`--config=.snp.yaml`).

<details><summary><b>Meta hooks with <code>.snp.yaml</code></b></summary>

The meta hooks `check-hooks-apply` and `check-useless-excludes` keep pre-commit's `files: ^\.pre-commit-config\.yaml$`
and default argument, as they do for any `-c` file. With `.snp.yaml`, override both:

```yaml
  - repo: meta
    hooks:
      - id: check-hooks-apply
        files: ^\.snp\.yaml$
        args: [.snp.yaml]
      - id: check-useless-excludes
        files: ^\.snp\.yaml$
        args: [.snp.yaml]
```

</details>

## Sharing a config with pre-commit

Extension keys are plain keys in the same file, so one config can serve a mixed team: snp acts on them, and Python
pre-commit warns about them and carries on.

```mermaid
flowchart LR
    F["One shared config"] --> S["snp"]
    F --> P["Python pre-commit"]
    S --> S1["Extension keys take effect"]
    P --> P1["Warns, then ignores them"]
```

Take a config with one root key and one hook key added:

```yaml
output: summary              # snp: print a summary footer
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
  - repo: local
    hooks:
      - id: pytest
        name: pytest
        entry: pytest -q
        language: system
        types: [python]
        pass_filenames: false
        priority: 10         # snp: scheduling order
```

Under Python pre-commit, an extension key only produces pre-commit's usual warning and changes nothing else: root keys
are reported when the config is loaded, hook keys when the hooks run, like this:

```text
[WARNING] Unexpected key(s) present on local => pytest: priority
```

**Two things are not portable:**

1. **`repo: builtin`**: pre-commit rejects it.
2. **Extension values that pre-commit validates**: an unknown `language` or `stages` value is an error in pre-commit.

Three tools tell you where you stand:

| You want to… | Run |
|---|---|
| List the snp keys a pre-commit user would be warned about | `snp validate-config --portable .pre-commit-config.yaml` |
| Also catch unknown (for example misspelled) hook keys | `snp validate-config --strict .pre-commit-config.yaml` |
| See what a teammate on pre-commit sees | `SNP_COMPAT_STRICT=1 snp run --all-files` |

`--portable` validates the file as pre-commit 4.7.0 would. For the config above:

```text
$ snp validate-config --portable .pre-commit-config.yaml
[WARNING] Unexpected key(s) present at root: output
[WARNING] Unexpected key(s) present on local => pytest: priority
```

Warnings leave the exit code at 0. A config with `repo: builtin` fails instead (exit 1), with the error pre-commit
would print:

```text
$ snp validate-config --portable .pre-commit-config.yaml

==> File .pre-commit-config.yaml
==> At Config()
==> At key: repos
==> At Repository(repo='builtin')
=====> Missing required key: rev
```

`--strict` reports the unknown hook keys that pre-commit only warns about when it runs the hook, such as `priorty:`
written instead of `priority:`:

```text
$ snp validate-config --strict .pre-commit-config.yaml
[WARNING] Unexpected key(s) present on local => pytest: priorty
```

`SNP_COMPAT_STRICT=1` makes snp itself ignore every extension, the local overlay and `.snp.yaml`, exactly as pre-commit
does. Unknown keys, including `x-*` keys, keep pre-commit's warnings in snp too.

## Validating and inspecting

Four commands check or show a config without running any hook:

| Command | What it does | In pre-commit? |
|---|---|---|
| `snp validate-config FILE…` | Checks config files: prints pre-commit's error block and exits 1 when one is invalid. | yes; `--strict` and `--portable` are snp only |
| `snp validate-manifest FILE…` | The same for `.pre-commit-hooks.yaml` manifests, for hook authors. | yes; same snp-only options |
| `snp config dump` | Prints the configuration snp reads, every default filled in and the local overlay's overrides listed. `--json` prints JSON. | snp only |
| `snp config schema` | Prints the JSON schema of the config, extension keys included. | snp only |

Pass the file names to the `validate-*` commands: they check exactly the files you name (with none, they check
nothing and exit 0).

```sh
snp validate-config .pre-commit-config.yaml
snp validate-manifest .pre-commit-hooks.yaml
```

`snp config dump` reads the config that `run` would read (or the one named with `-c`). When a local overlay is active,
the dump starts with a comment that names the file and every field it overrides:

```text
$ snp config dump
snp: using local overrides from .pre-commit-config.local.yaml
# snp: local overrides from /home/me/project/.pre-commit-config.local.yaml
#   overridden: hooks.pytest.entry
#   overridden: hooks.pytest.args
repos:
-   repo: local
…
```

With `--json`, the same information sits under the top-level key `_snp_local_overrides`. Add `--no-local-config` to
see the config without your overlay.

### Editor integration

`snp config schema` prints a JSON Schema (draft 2020-12) that covers pre-commit's config keys plus snp's extension
keys. Like both tools, it allows unknown keys, since they only produce warnings. Save it and point your editor's YAML
schema setting at the file:

```sh
snp config schema > snp-config.schema.json
```

## Root-level extension keys

These keys sit at the top level of the config, next to `repos`, and apply to the whole run.

| Key | Value | Default | Effect |
|---|---|---|---|
| `priorities` | map name → integer | `{}` | Names you can use in a hook's `priority`. |
| `minimum_snp_version` | version | — | Older snp versions refuse the config: `snp {v} is required but snp {installed} is installed.` (exit 1). |
| `fail_on_changes` | `always`, `never`, `ci`, `non-ci` (or `true`/`false`) | `always` | Default for every hook: whether a hook that modifies files fails. |
| `skip` / `only` | conditions | — | Conditions for the whole run (skip it, or run it only when they hold), evaluated once. |
| `allow_disable` | boolean | `true` | `false` makes snp ignore the `SNP=0` kill switch (with a note on stderr). |
| `fast_path` | `off`, `exact`, `auto` | `auto` | How the native fast path for pre-commit-hooks hooks is used; `off` disables it. |
| `fast_path_exclude` | list of hook ids | `[]` | Hooks never run natively. |
| `fast_path_coalesce` | boolean | `false` | Native hooks run once instead of once per command-line partition: faster on huge file sets, but partition-dependent output may then differ from pre-commit's. |
| `output` | `default`, `summary`, `quiet` | `default` | `summary` adds a footer with wall time, per-hook durations and counts; `quiet` prints only failure blocks. `SNP_OUTPUT` overrides it. |

`minimum_pre_commit_version` keeps its pre-commit meaning; snp counts as the pre-commit version it targets.
`fail_on_changes: ci` fails only when `CI` is set to something other than empty, `0` or `false`; `non-ci` is the
reverse. The fast-path keys are explained in
[Fast Path and Builtin Hooks](Fast-Path-and-Builtin-Hooks#controlling-the-fast-path).

```yaml
minimum_snp_version: "2.0.0"   # older snp versions refuse this config
priorities:                    # names usable in a hook's `priority`
  fast: 0
  slow: 10
skip: [merge, rebase]          # skip the whole run while merging or rebasing
allow_disable: false           # SNP=0 cannot switch the hooks off
output: summary                # footer with durations (SNP_OUTPUT overrides it)
repos:
  - repo: local
    hooks:
      - id: lint
        name: lint
        entry: make lint
        language: system
        pass_filenames: false
        priority: fast
```

## Hook-level extension keys

These keys go on a hook, next to `id`, and change how that one hook runs. They use prek's names where prek defined
them (`priority`, `groups`, `env`, and the root key `priorities`). [Extensions](Extensions) explains each one with
examples.

| Key | In one line |
|---|---|
| `priority` | Lower runs first; hooks with equal priority form a bucket and run concurrently. Output stays in config order. |
| `env` | Environment variables for the hook (literal values, no `$VAR` expansion). |
| `groups` | Tags for selecting hooks with `snp run --group`, `--require-group` and `--no-group`. |
| `stage_fixed` | Re-stages the files a fixer modified, in the `pre-commit` stage. |
| `skip` / `only` | Skips the hook (or runs it only) on conditions: git state such as a merge or rebase, branch, variable, CI, a command. |
| `timeout` | Wall-clock limit such as `30s` or `1m30s` (at most 24 h). |
| `fail_text` | A hint line appended to the failure block. |
| `root` | Runs the hook in a subdirectory, with only the files under it. |
| `use_stdin` | Gives the hook a copy of the git hook's stdin, such as the ref lines of `pre-push`. |
| `fail_on_changes` | Whether modifying files fails this hook (defaults to the root value). |
| `interactive` | Gives the hook the terminal, for prompts such as commitizen's `cz --hook`. |

`follow` is reserved and rejected with "not available in this version".

## Local overlay

Sometimes you want a personal tweak, such as skipping a slow hook or running a tool inside Docker, without editing the
file your team shares. The local overlay is a personal, untracked file next to the config that adjusts hooks for one
working copy.

| Config | Overlay, in the config's directory |
|---|---|
| `.pre-commit-config.yaml` (or a `-c` file with another name) | `.pre-commit-config.local.yaml`, else `.pre-commit-config.local.yml` |
| `.snp.yaml` or `.snp.yml` | `.snp.local.yaml`, else `.snp.local.yml` |
| any | the file named by `SNP_LOCAL_CONFIG` (a relative path counts from the config's directory) |

Keep it out of git without touching `.gitignore`:

```sh
echo .pre-commit-config.local.yaml >> .git/info/exclude
```

A full example:

```yaml
# .pre-commit-config.local.yaml — add it to .git/info/exclude
hooks:                         # keyed by hook alias, else id; an id matching several hooks applies to all of them
  pytest:
    skip: true                 # or any condition
  mypy:
    entry: "docker compose run --rm app {entry}"   # {entry} = the merged entry of the hook
    args: ["--strict"]         # replaces the args
    env: {MYPY_CACHE_DIR: /tmp/mypy}               # merged, the overlay wins
    priority: 10               # any hook-level key except id, alias and repo
skip_groups: [slow]
fail_on_changes: never
repos: []                      # appended after the config's repos
```

At the top level, `skip_groups` skips the hooks of those groups, `fail_on_changes` replaces the config's root default,
and `repos` are appended after the config's own. Hook entries are applied last, after the hook repository's manifest
and your config are merged. That is why `{entry}` expands to the final entry, for remote and builtin hooks too:

```mermaid
flowchart LR
    M["Hook manifest<br/>.pre-commit-hooks.yaml"] --> C["Shared config"]
    C --> O["Local overlay"]
    O --> H["Hook that runs"]
```

Whether the overlay is used:

| Situation | Overlay used? |
|---|---|
| Untracked file next to the config | yes, announced once on stderr |
| The file is tracked by git | no, with a note on stderr |
| `CI` is set | no, with a note on stderr |
| Named by `SNP_LOCAL_CONFIG` | yes, even when tracked or in CI |
| `--no-local-config`, or `SNP_LOCAL_CONFIG` empty or `0` | no |
| `SNP_COMPAT_STRICT=1` | no |

`--no-local-config` is an option of `snp run`, `snp try-repo` and `snp config dump`. A few more rules:

- **Always visible.** An active overlay is announced once on stderr and marked in `snp config dump`, so it never
  changes a run silently:

  ```text
  snp: using local overrides from .pre-commit-config.local.yaml
  ```

- **Typos warn.** An entry for a hook that does not exist prints `snp: local config overrides unknown hook '<id>'`.
- **Fast path.** An overlay that sets `language`, `entry` or `additional_dependencies` takes the hook off the
  [fast path](Fast-Path-and-Builtin-Hooks), exactly as the same key in the config would.

<details><summary><b>The notes snp prints about an ignored overlay</b></summary>

```text
snp: ignoring local config <file>: it is tracked by git (local overrides are per developer; untrack it or name it in SNP_LOCAL_CONFIG)
snp: ignoring local config <file>: CI is set (name it in SNP_LOCAL_CONFIG to use it in CI)
snp: ignoring local config <file>: SNP_LOCAL_CONFIG names a file that does not exist
```

</details>

## Environment variables

pre-commit's variables (`SKIP`, `PRE_COMMIT_COLOR`, `PRE_COMMIT_NO_CONCURRENCY`, `PRE_COMMIT_ALLOW_NO_CONFIG`, …) keep
their meaning, and every variable works the same under both names of the binary. One exception to note when you
migrate: `PRE_COMMIT_HOME` does not move snp's cache; `SNP_HOME` does.

The snp variables that interact with your config:

| Variable | Effect |
|---|---|
| `SNP_COMPAT_STRICT=1` | Ignore every extension key, the local overlay and `.snp.yaml`, exactly as pre-commit does. |
| `SNP_LOCAL_CONFIG=<path>` | Use this overlay file; empty or `0` disables the overlay. |
| `SNP_OUTPUT` | `default`, `summary` or `quiet`, overriding the root `output` key. |
| `SNP_SKIP_GROUPS=a,b` | Exclude hook groups, like the overlay's `skip_groups`. |
| `SNP_NO_FAST_PATH=1` | Never run pre-commit-hooks hooks natively, like `fast_path: off`. |
| `SNP=0` | Installed hook scripts do nothing (kill switch), unless the config sets `allow_disable: false`. |
| `SNP_NO_TTY=1` | `interactive` hooks run like any other hook, with their output captured. |
| `CI` | Read only by extensions: `fail_on_changes: ci` / `non-ci`, `{ci: …}` conditions and the local overlay. |

The other snp variables come in four groups: general (`SNP_HOME`, `SNP_JOBS`, `SNP_BIN`, …), diagnostics (`SNP_LOG`,
`SNP_LOG_FILE`), the stash of unstaged changes and processes (`SNP_STASH_LOCK_TIMEOUT`, `SNP_KILL_GRACE`, …), and
downloads and toolchains (`SNP_OFFLINE`, `SNP_UV`, `SNP_NODE_MIRROR`, …).
[CLI Reference](CLI-Reference#environment-variables) lists them all.

**Full reference:** [configuration.md](https://github.com/grok-rs/snp/blob/main/docs/user/configuration.md) ·
[environment.md](https://github.com/grok-rs/snp/blob/main/docs/user/reference/environment.md) ·
[cli.md](https://github.com/grok-rs/snp/blob/main/docs/user/reference/cli.md)

---
<p align="center"><a href="Migration-Guide">← Migration Guide</a> · <a href="Home">Home</a> · <a href="Extensions">Extensions →</a></p>
