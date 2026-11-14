**Every snp command on one page: what it does, the options you will actually reach for, exit codes and environment variables.** If you know pre-commit, every command you know works the same way; ✨ marks what snp adds. For every last flag, the generated [CLI reference](https://github.com/grok-rs/snp/blob/main/docs/user/reference/cli.md) prints each command's `--help` exactly, rendered from the parser tables the binary itself uses.

**On this page:** [Command map](#command-map) · [Two names, one binary](#two-names-one-binary) · [Global options](#global-options) · [Commands](#commands) · [Exit codes](#exit-codes) · [Environment variables](#environment-variables) · [Full reference](#full-reference)

## Command map

snp has every command of pre-commit 4.7.0, plus a few of its own (✨ snp-only, explained [below](#two-names-one-binary)). Here they are, grouped by what you use them for:

```mermaid
mindmap
  root((snp))
    Run hooks
      run · try-repo · list ✨
    Configuration
      autoupdate · config ✨ · sample-config
      validate-config · validate-manifest
    Install and uninstall
      install · install-hooks
      uninstall · init-templatedir
    Cache
      cache ✨ · clean · gc
    Migrate
      migrate ✨ · migrate-config
    Diagnose
      doctor ✨ · help
    snp itself
      self ✨ · completions ✨
    Advanced
      hazmat · hook-impl
```

| Purpose | Commands |
|---|---|
| Run hooks | [`run`](#snp-run) · [`try-repo`](#snp-try-repo) · [`list`](#snp-list) ✨ |
| Configuration | [`autoupdate`](#snp-autoupdate) · [`config`](#snp-config) ✨ · [`sample-config`](#snp-sample-config) · [`validate-config`](#snp-validate-config) · [`validate-manifest`](#snp-validate-manifest) |
| Install and uninstall | [`install`](#snp-install) · [`install-hooks`](#snp-install-hooks) · [`uninstall`](#snp-uninstall) · [`init-templatedir`](#snp-init-templatedir) |
| Cache | [`cache`](#snp-cache) ✨ · [`clean`](#snp-clean) · [`gc`](#snp-gc) |
| Migrate | [`migrate`](#snp-migrate) ✨ · [`migrate-config`](#snp-migrate-config) |
| Diagnose | [`doctor`](#snp-doctor) ✨ · [`help`](#snp-help) |
| snp itself | [`self`](#snp-self) ✨ · [`completions`](#snp-completions) ✨ |
| Advanced | [`hazmat`](#snp-hazmat) · [`hook-impl`](#snp-hook-impl) (internal) |

Three commands cover most days:

```sh
snp doctor                    # which tool does git run today for each hook type?
snp install --install-hooks   # switch this repository's hook scripts to snp
snp run --all-files           # the same as `pre-commit run --all-files`
```

<p align="center">
<img alt="Animated terminal: snp doctor reports 0 problems, snp install --install-hooks writes .git/hooks/pre-commit, and snp run --all-files shows all 7 hooks Passed." src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/terminal-quickstart.svg" width="880">
</p>

## Two names, one binary

The same executable answers to two names, and the name decides which commands exist. That way anything that calls `pre-commit` gets exactly pre-commit 4.7.0's commands, options and messages, while `snp` gets the extras.

| Invoked as | Brand | Commands and options | `--version` prints |
|---|---|---|---|
| `snp` (any name but `pre-commit`) | snp | everything on this page | snp's own version |
| `pre-commit` (the [alias](#snp-self), a copy or a link) | compat | exactly pre-commit 4.7.0's | `pre-commit 4.7.0` |

**✨ snp-only** marks a command or option that exists only under the `snp` name. Under the `pre-commit` name it is rejected with pre-commit's own `invalid choice` or `unrecognized arguments` error (exit 2), just as pre-commit 4.7.0 would reject it. Everything without the marker is accepted under both names. `SNP_*` environment variables work under both names too. More in [Compatibility](Compatibility).

## Global options

The top-level parser has two options of its own:

| Option | What it does |
|---|---|
| `-h`, `--help` | Show the help and exit (every command has it) |
| `-V`, `--version` | Print the version and exit |

Most commands also share these two:

| Option | Accepted by | What it does |
|---|---|---|
| `--color {auto,always,never}` | the commands that come from pre-commit (all but `help`) | Colour the output. Default `auto`; `PRE_COMMIT_COLOR` applies when the option is absent |
| `-c`, `--config CONFIG` | every command that reads the config | Use this config file. Without it, snp looks for `.snp.yaml`, `.snp.yml`, then `.pre-commit-config.yaml` in the repository root ([Configuration](Configuration)) |

Good to know:

* `snp` with no command runs `snp run`, as pre-commit does.
* Long options accept any unambiguous prefix, as in pre-commit: `--all` means `--all-files`. snp's extra options never break an abbreviation pre-commit accepts.
* `HOOK_TYPE` below is one of the ten hook types pre-commit supports: `commit-msg`, `post-checkout`, `post-commit`, `post-merge`, `post-rewrite`, `pre-commit`, `pre-merge-commit`, `pre-push`, `pre-rebase`, `prepare-commit-msg`. `STAGE` is one of those or `manual`.
* The usage lines on this page leave out `-h` and `--color`; `...` means the item before it can be repeated.

## Commands

Alphabetical, as in the generated reference, with `help` and the internal `hook-impl` last. The [command map](#command-map) groups them by purpose.

### `snp autoupdate`

Updates the `rev:` of each hook repository in your config to its latest tag. The `rev:` lines are rewritten byte-identically to pre-commit's, so local runs and pre-commit.ci's autoupdate commits do not ping-pong.

**Usage:** `snp autoupdate [-c CONFIG] [--bleeding-edge] [--freeze] [--repo REPO]... [-j JOBS]`

| Option | What it does |
|---|---|
| `--bleeding-edge` | Update to the tip of `HEAD` instead of the latest tag |
| `--freeze` | Store frozen commit hashes in `rev` instead of tag names |
| `--repo REPO` | Only update this repository; repeat for several |
| `-j`, `--jobs JOBS` | Number of threads (default 1) |

```sh
snp autoupdate
snp autoupdate --freeze --repo https://github.com/pre-commit/pre-commit-hooks
```

### `snp cache`

✨ snp-only. Inspects or cleans snp's cache: `$SNP_HOME`, else `$XDG_CACHE_HOME/snp`, else `~/.cache/snp`. snp never uses pre-commit's cache.

| Subcommand | What it does |
|---|---|
| `snp cache dir` | Print the cache directory (whether or not it exists yet) |
| `snp cache size` | Print the total size of the cache |
| `snp cache gc` | Remove unused repositories and environments (same as [`snp gc`](#snp-gc)) |
| `snp cache clean` | Remove the whole cache (same as [`snp clean`](#snp-clean)) |

```sh
snp cache dir
snp cache size
```

### `snp clean`

Removes snp's whole cache and prints `Cleaned <cache directory>.`; the next run builds the hook environments again. pre-commit's cache is never touched.

**Usage:** `snp clean`

### `snp completions`

✨ snp-only. Prints a shell completion script for `bash`, `zsh`, `fish` or `powershell`.

```sh
snp completions bash > ~/.local/share/bash-completion/completions/snp
snp completions zsh  > "${fpath[1]}/_snp"
snp completions fish > ~/.config/fish/completions/snp.fish
snp completions powershell >> $PROFILE
```

### `snp config`

✨ snp-only. Prints the configuration snp really uses, or its JSON schema.

| Subcommand | What it does |
|---|---|
| `snp config dump [-c CONFIG] [--json] [--no-local-config]` | Print the configuration snp reads, with every default filled in and an active local overlay's overrides listed in a header. `--json` prints JSON instead of YAML ([example](Configuration#validating-and-inspecting)) |
| `snp config schema` | Print the JSON schema of the config, extension keys included, for [editor integration](Configuration#editor-integration) |

```sh
snp config dump --no-local-config   # the shared config, without your personal overlay
snp config schema > pre-commit-config.schema.json
```

### `snp doctor`

✨ snp-only. Checks snp, the cache, git and every hook script of the current repository, without changing anything (unless you add `--fix`). Start here when something looks off. Each line reads `level subject: message` (`ok`, `info`, `warn` or `error`); the exit code is 1 when there is an error.

**Usage:** `snp doctor [-c CONFIG] [--fix] [--fast-path] [--stash]`

| Option | What it does |
|---|---|
| `--fix` | Switch every installed hook type to snp (like `snp install` for each, keeping its options), then check again |
| `--fast-path` | Explain for every hook whether it runs natively, and why not |
| `--stash` | Check the stashes of interrupted runs against the worktree; with `--fix`, dismiss their notices |

```text
$ snp doctor
info  snp: 2.0.1 (pre-commit 4.7.0 compatible), /home/me/.cargo/bin/snp, invoked as snp
info  store: /home/me/.cache/snp (from default)
info  pre-commit on PATH: /home/me/.local/bin/pre-commit (Python pre-commit 4.1.0)
ok    snp on PATH: /home/me/.cargo/bin/snp
ok    git: 2.43.0
ok    .git/hooks/pre-commit: runs snp
ok    stash: no unrestored stash
0 problem(s): 0 error(s), 0 warning(s).
```

This capture comes from a build of main; the first line shows the version you installed. What each check means: [Troubleshooting](Troubleshooting#start-with-snp-doctor).

### `snp gc`

Removes cached hook repositories that none of the configs snp has run with still uses, and prints `N repo(s) removed.` It also clears leftovers of snp 1.x.

**Usage:** `snp gc`

### `snp hazmat`

Small helpers for hook `entry` lines, inherited from pre-commit and meant for rare use. In a config, `entry: pre-commit hazmat …` works without any `pre-commit` executable: snp runs the helper itself.

| Tool | What it does |
|---|---|
| `hazmat cd SUBDIR CMD... --` | Run the command inside `SUBDIR`, with the `SUBDIR/` prefix stripped from every file name |
| `hazmat ignore-exit-code CMD...` | Run the command and always exit 0 |
| `hazmat n1 CMD... --` | Run the command once per file name |

`cd` and `n1` split on the last `--`: the command comes before it, the file names after it (without one they fail with ``hazmat entry must end with `--` ``). If the hook has `args`, put the `--` at the end of `args` rather than `entry`. `cd` fails on a file outside `SUBDIR/`, so limit the hook with `files:`:

```yaml
repos:
  - repo: local
    hooks:
      - id: frontend-lint
        name: frontend lint
        entry: pre-commit hazmat cd frontend npx eslint --
        language: system
        files: ^frontend/
```

### `snp init-templatedir`

Writes snp's hook scripts into a git template directory, so every future clone starts with snp installed. Clones made earlier keep their old scripts: fix those with `snp install` or `snp doctor --fix`.

**Usage:** `snp init-templatedir [-c CONFIG] [--no-allow-missing-config] [-t HOOK_TYPE]... DIRECTORY`

| Option | What it does |
|---|---|
| `-t`, `--hook-type HOOK_TYPE` | Hook type to write; repeat for several |
| `--no-allow-missing-config` | Assume cloned repositories should have a config |
| `-c`, `--config CONFIG` | Config file the scripts name (default `.pre-commit-config.yaml`) |

```sh
git config --global init.templateDir ~/.git-template
snp init-templatedir ~/.git-template
```

### `snp install`

Installs snp's script into `.git/hooks/`, so git runs snp whenever that hook fires (by default, on every commit). Scripts written by pre-commit, prek or snp 1.x are recognised and replaced in place, keeping their options; a script of your own moves to `<hook>.legacy`, as with pre-commit. With `core.hooksPath` set (husky, for example), `install` refuses, as pre-commit does.

**Usage:** `snp install [-c CONFIG] [-f] [--install-hooks] [-t HOOK_TYPE]... [--allow-missing-config] [--git-config-hooks]`

| Option | What it does |
|---|---|
| `-t`, `--hook-type HOOK_TYPE` | Hook type to install; repeat for several (default: the config's `default_install_hook_types`, else `pre-commit`) |
| `--install-hooks` | Also build every hook environment now, so the first commit is fast |
| `-f`, `--overwrite` | Overwrite existing hooks / remove migration mode |
| `--allow-missing-config` | In a repository without a config, the hook skips instead of failing |
| `--git-config-hooks` ✨ | Write `hook.<name>.command` git config entries (git 2.54+) instead of hook scripts |

```text
$ snp install
snp installed at .git/hooks/pre-commit
```

```sh
snp install --install-hooks -t pre-commit -t pre-push
```

### `snp install-hooks`

Builds the environment of every hook in the config ahead of time, without touching the hook scripts. `snp install --install-hooks` does both in one go.

**Usage:** `snp install-hooks [-c CONFIG] [--with-fallback]`

| Option | What it does |
|---|---|
| `--with-fallback` ✨ | Also install the Python environments that natively run hooks would fall back to, for offline use with `SNP_NO_FAST_PATH` |

```sh
snp install-hooks
```

### `snp list`

✨ snp-only. Lists the hooks of the configuration (id, name and groups) without running anything.

**Usage:** `snp list [-c CONFIG] [--json] [--hook-stage STAGE] [--group G]... [--require-group G]... [--no-group G]...`

| Option | What it does |
|---|---|
| `--json` | Print JSON instead of text |
| `--hook-stage STAGE` | Only list the hooks of this stage |
| `--group`, `--require-group`, `--no-group` | Filter by group, exactly as [`snp run`](#snp-run) does |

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

### `snp migrate`

✨ snp-only. Converts configurations: from lefthook, or between pre-commit-hooks and `repo: builtin`.

| Subcommand | What it does |
|---|---|
| `snp migrate lefthook` | Convert a lefthook config into `.snp.yaml` (or a plain `.pre-commit-config.yaml` with `--portable`) and report everything that could not be converted exactly |
| `snp migrate builtin [-c CONFIG]` | Switch pre-commit-hooks repositories to [`repo: builtin`](Fast-Path-and-Builtin-Hooks): no clone, always native. A block that cannot switch stays, and snp prints why |
| `snp migrate upstream [-c CONFIG]` | Switch `repo: builtin` back to pre-commit-hooks |

<details><summary><b>All options of <code>snp migrate lefthook</code></b></summary>

| Option | What it does |
|---|---|
| `--root DIR` | Repository root (default: the current git repository) |
| `-c`, `--config FILE` | lefthook configuration to convert (default: lefthook's lookup) |
| `-o`, `--output FILE` | Where to write the result (default `.snp.yaml`, or `.pre-commit-config.yaml` with `--portable`; `-` for stdout) |
| `--portable` | Emit only keys pre-commit 4.x understands |
| `--local` | Also convert `lefthook-local.yml` into the local overlay beside the output |
| `--strict` | Fail (exit 2) when a feature cannot be converted faithfully |
| `--install` | Afterwards remove lefthook's hooks and install snp's |
| `-f`, `--force` | Overwrite an existing output file |

</details>

```sh
snp migrate lefthook --local --install
snp migrate builtin
```

> [!WARNING]
> Python pre-commit rejects `repo: builtin`. Run `snp migrate builtin` only in repositories where nobody uses pre-commit any more (pre-commit.ci included); `snp migrate upstream` undoes it.

Step-by-step migration: [Migration Guide](Migration-Guide).

### `snp migrate-config`

Converts an old list-style config to the current map form, as `pre-commit migrate-config` does.

**Usage:** `snp migrate-config [-c CONFIG]`

### `snp run`

Runs the hooks. `snp` with no command means `snp run`. Without file options it checks the staged files, as a commit does; these options pick other files:

```mermaid
flowchart LR
  A["snp run"] --> B{"Which files?"}
  B -->|"-a, --all-files"| C["All files in the repo"]
  B -->|"--files"| D["The files you name"]
  B -->|"--stdin-files ✨"| E["Names read from stdin"]
  B -->|"--from-ref + --to-ref"| F["Files changed between refs"]
  B -->|"none of these"| G["Staged files"]
```

**Usage:** `snp run [options] [HOOK ...]`

**Which files** (`--all-files`, `--files` and `--stdin-files` exclude each other)

| Option | What it does |
|---|---|
| `-a`, `--all-files` | Run on all the files in the repo |
| `--files FILE...` | Run on these files |
| `--stdin-files [{nul,lines}]` ✨ | Read the file names from stdin: one per line (`lines`, the default) or NUL-separated (`nul`) |
| `-s`, `--from-ref`, `--source REF` | With `--to-ref`: the original ref of a `from_ref...to_ref` diff |
| `-o`, `--to-ref`, `--origin REF` | With `--from-ref`: the destination ref of that diff |

**Which hooks**

| Option | What it does |
|---|---|
| `HOOK ...` | Run only these hook ids or aliases (pre-commit takes one; several ✨) |
| `--hook-stage STAGE` | Run the hooks of this stage, for example `manual` or `pre-push` |
| `--group G` ✨ | Only hooks in this group; repeat to select any of several. `@ungrouped` selects hooks without groups |
| `--require-group G` ✨ | Only hooks in this group; repeat to require every group |
| `--no-group G` ✨ | Skip hooks in this group; repeatable, wins over the two above |

**How it runs**

| Option | What it does |
|---|---|
| `-c`, `--config CONFIG` | Use this config file |
| `--color {auto,always,never}` | Colour the output (default `auto`) |
| `-v`, `--verbose` | Print every hook's output and duration, even when it passes |
| `--show-diff-on-failure` | When hooks fail, run `git diff` right afterwards |
| `--fail-fast` | Stop after the first failing hook |
| `-j`, `--jobs JOBS` ✨ | Number of hooks to run in parallel (default: the number of CPUs) |
| `--no-fast-path` ✨ | Run pre-commit-hooks in their Python environments instead of snp's native implementations |
| `--summary` ✨ | Print a summary of the hook results at the end |
| `--no-local-config` ✨ | Ignore the local overlay file |

<details><summary><b>Options that git hook scripts pass (you rarely type these)</b></summary>

| Option | Hook type | What it carries |
|---|---|---|
| `--remote-branch REMOTE_BRANCH` | `pre-push` | Remote branch ref used by `git push` |
| `--local-branch LOCAL_BRANCH` | `pre-push` | Local branch ref used by `git push` |
| `--remote-name REMOTE_NAME` | `pre-push` | Remote name used by `git push` |
| `--remote-url REMOTE_URL` | `pre-push` | Remote URL used by `git push` |
| `--pre-rebase-upstream PRE_REBASE_UPSTREAM` | `pre-rebase` | The upstream the series was forked from |
| `--pre-rebase-branch PRE_REBASE_BRANCH` | `pre-rebase` | The branch being rebased (unset when rebasing the current branch) |
| `--commit-msg-filename COMMIT_MSG_FILENAME` | `commit-msg` | The message file to check |
| `--prepare-commit-message-source PREPARE_COMMIT_MESSAGE_SOURCE` | `prepare-commit-msg` | Source of the commit message (git's second argument) |
| `--commit-object-name COMMIT_OBJECT_NAME` | `prepare-commit-msg` | Commit object name (git's third argument) |
| `--checkout-type CHECKOUT_TYPE` | `post-checkout` | `1` for a branch checkout, `0` for a file checkout |
| `--is-squash-merge IS_SQUASH_MERGE` | `post-merge` | Whether the merge was a squash merge |
| `--rewrite-command REWRITE_COMMAND` | `post-rewrite` | The command that invoked the rewrite |

</details>

```sh
snp run --all-files                              # every hook on every file
snp run trailing-whitespace --files README.md    # one hook, one file
snp run --from-ref origin/main --to-ref HEAD     # only what your branch changed
git ls-files -z -- '*.py' | snp run --stdin-files=nul
```

```text
$ snp run --all-files --group quick
lint.....................................................................Passed
```

`--stdin-files` takes an optional value, so put hook ids before it: `snp run lint --stdin-files`. To skip hooks for one run, set `SKIP=id1,id2` (or `SNP_SKIP_GROUPS=slow` for whole groups).

<details><summary><b>Example: the summary footer</b> (<code>--summary</code>, <code>SNP_OUTPUT=summary</code> or the root key <code>output: summary</code>)</summary>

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

</details>

### `snp sample-config`

Prints a starter `.pre-commit-config.yaml`, the same one pre-commit prints. It pins pre-commit-hooks at `v3.2.0`, so run `snp autoupdate` afterwards to move to the latest tag.

```sh
snp sample-config > .pre-commit-config.yaml
snp autoupdate
```

### `snp self`

✨ snp-only. Manages the snp installation itself.

| Subcommand | What it does |
|---|---|
| `snp self alias install [--dir DIR] [-f]` | Create a `pre-commit` alias of snp in `DIR` (default: snp's own directory): a symbolic link on Unix, a hard link or copy on Windows |
| `snp self alias uninstall` | Remove the alias, restoring a `pre-commit.snp-backup` if there is one |
| `snp self alias status` | Show what `pre-commit` resolves to |
| `snp self check` | Run the built-in self-test of the installation |

An existing `pre-commit` that is not snp is never replaced silently: `alias install` refuses, and `-f`/`--force` keeps the old one as `pre-commit.snp-backup`. Under the alias, snp is in the compat brand ([Two names, one binary](#two-names-one-binary)).

```sh
snp self alias install
snp self alias status
```

### `snp try-repo`

Runs the hooks of a repository without adding it to your config, which is handy while you develop a hook. It takes every `snp run` option, plus `--ref`/`--rev REF` to pick a revision (default: `HEAD`). It uses a throwaway cache, as pre-commit does, so the `Initializing`/`Installing` lines print on every run.

**Usage:** `snp try-repo [--ref REF] [run options] REPO [HOOK ...]`

```sh
snp try-repo ../my-hooks --all-files
snp try-repo https://github.com/pre-commit/pre-commit-hooks trailing-whitespace --ref v6.0.0 --all-files
```

### `snp uninstall`

Removes snp's hook scripts and restores a `.legacy` script of your own if there is one. Going back to Python pre-commit? `pre-commit install` alone also works: it recognises snp's script and replaces it in place.

**Usage:** `snp uninstall [-c CONFIG] [-t HOOK_TYPE]... [--git-config-hooks]`

| Option | What it does |
|---|---|
| `-t`, `--hook-type HOOK_TYPE` | Hook type to remove; repeat for several |
| `--git-config-hooks` ✨ | Remove the git config hook entries instead of hook scripts |

```sh
snp uninstall -t pre-commit -t pre-push
```

### `snp validate-config`

Checks config files without running anything, with pre-commit's messages; an invalid file exits 1.

**Usage:** `snp validate-config [--strict] [--portable] [FILENAMES ...]`

| Option | What it does |
|---|---|
| `--strict` ✨ | Also report unknown hook keys (pre-commit only warns when it runs the hook) |
| `--portable` ✨ | Also list the snp extension keys that pre-commit would warn about |

```sh
snp validate-config --portable .pre-commit-config.yaml
```

### `snp validate-manifest`

The same check for the `.pre-commit-hooks.yaml` manifest of a hook repository, with the same ✨ `--strict` and `--portable` options.

**Usage:** `snp validate-manifest [--strict] [--portable] [FILENAMES ...]`

```sh
snp validate-manifest --strict .pre-commit-hooks.yaml
```

### `snp help`

Prints the help of a command: `snp help run` is the same as `snp run --help`. `snp help` alone prints the top-level help with the list of commands.

**Usage:** `snp help [COMMAND]`

### `snp hook-impl`

Internal: the command that the installed hook scripts call. You do not run it by hand, and `snp --help` names it without describing it.

**Usage:** `snp hook-impl [-c CONFIG] --hook-type HOOK_TYPE [--hook-dir HOOK_DIR] [--skip-on-missing-config] [REST ...]`

The one place you may write it yourself is a config-based hook (git 2.54+). Keep the name pre-commit's documentation uses (`hook.pre-commit.<type>`), so the entry is replaced instead of a second one being added:

```sh
git config set --global hook.pre-commit.pre-commit.command 'snp hook-impl --hook-type pre-commit --'
```

`snp install --git-config-hooks` writes these entries for the current repository.

## Exit codes

snp exits with pre-commit's codes, and never turns a failure into 0.

| Code | Meaning |
|---:|---|
| 0 | Success |
| 1 | A hook failed or modified files, or an error pre-commit reports with exit 1 (invalid config, …) |
| 2 | Invalid command line (usage error), including a ✨ command or option used under the `pre-commit` name |
| 3 | An unexpected error; a crash log `snp.log` (`pre-commit.log` under the alias) is written in the cache directory |
| 130 | Interrupted (<kbd>Ctrl</kbd>+<kbd>C</kbd>), after your unstaged changes were restored |

Stopped by `SIGTERM` or `SIGHUP` (a container stop, a closed terminal), snp restores your unstaged changes first and then ends by that signal, so shells report 143 or 129.

Two snp-only commands use these codes too: `snp doctor` exits 1 when it finds an error, and `snp migrate lefthook --strict` exits 2 when a feature cannot be converted faithfully. A crash? Please attach the crash log to a [bug report](https://github.com/grok-rs/snp/issues).

## Environment variables

Variables work the same under both names of the binary. `SNP_STASH_LOCK_TIMEOUT` and `SNP_KILL_GRACE` take a number of seconds (larger values are capped at the maximum shown) and `SNP_OUTPUT_BUDGET` a number of bytes; an invalid value falls back to the default.

### pre-commit's variables

These keep exactly the meaning they have in pre-commit, except the last two rows: snp never uses `PRE_COMMIT_HOME` as its cache, and reads `CI` only for its extensions.

| Variable | Meaning |
|---|---|
| `SKIP` | Comma-separated hook ids (or aliases) not to run |
| `PRE_COMMIT_COLOR` | `auto`, `always` or `never`, as `--color` |
| `TERM` | `TERM=dumb` disables colour under `auto` |
| `PRE_COMMIT_NO_CONCURRENCY` | When set (to anything), hooks get `jobs = 1` |
| `TRAVIS` | When set (and `PRE_COMMIT_NO_CONCURRENCY` is not), hooks get `jobs = 2` |
| `PRE_COMMIT_ALLOW_NO_CONFIG` | Non-empty: a hook script run without a config skips instead of failing (the per-run form of `--allow-missing-config`) |
| `PRE_COMMIT_RUNNING_LEGACY` | Set for a `.legacy` hook run in migration mode |
| `_PRE_COMMIT_SKIP_POST_CHECKOUT` | `post-checkout` runs do nothing (set while the stash of unstaged changes is restored) |
| `PRE_COMMIT_USE_MAMBA`, `PRE_COMMIT_USE_MICROMAMBA` | Use mamba or micromamba for `language: conda` |
| `PATH`, `PATHEXT` | Executable lookup, with pre-commit's rules |
| `HOME`, `USERPROFILE` | Home directory (`~`) |
| `XDG_CACHE_HOME` | Parent of the default cache directory (`$XDG_CACHE_HOME/snp`) |
| `COLUMNS` | Width of help, usage and error texts (status lines never follow the terminal width) |
| `PRE_COMMIT_HOME` | **Not** a location for snp: read only to refuse using pre-commit's cache |
| `CI` | Read only by extensions (`fail_on_changes: ci`, `{ci: …}` conditions, the local overlay) |

Deliberately ignored, for parity with pre-commit: `NO_COLOR`, `FORCE_COLOR`, `CLICOLOR_FORCE`, `RUST_LOG`, `PREK_*`. `PYTHON_CPU_COUNT` is ignored too (pre-commit reads it only on macOS and Windows under Python 3.13+); set `SNP_JOBS` instead. `PYTHONWARNINGS` is passed to hooks unchanged.

### snp's variables

| Variable | Default | Meaning |
|---|---|---|
| **General** | | |
| `SNP_HOME` | `$XDG_CACHE_HOME/snp`, else `~/.cache/snp` | The cache directory; a relative value resolves against the directory snp started in |
| `SNP` | — | `0` or `false`: hook scripts installed by snp do nothing (kill switch), unless the config sets `allow_disable: false` |
| `SNP_BIN` | — | Hook scripts run this executable instead of the embedded snp path |
| `SNP_ALLOW_NO_CONFIG` | — | Alias of `PRE_COMMIT_ALLOW_NO_CONFIG` |
| `SNP_RUNNING_LEGACY` | — | Set for legacy hooks (next to `PRE_COMMIT_RUNNING_LEGACY`) |
| `SNP_JOBS` | the CPU count (cgroup-aware) | Size of the job pool, as `-j`/`--jobs` |
| `SNP_SKIP_GROUPS` | — | Comma-separated hook groups to exclude |
| `SNP_OUTPUT` | `default` | `default`, `summary` or `quiet`; overrides the root `output` key |
| `SNP_NO_TTY` | — | `1`: `interactive` hooks run like any other hook, without a terminal |
| `SNP_COMPAT_STRICT` | — | `1`: ignore every extension key, the local overlay and `.snp.yaml`, exactly as pre-commit does |
| `SNP_LOCAL_CONFIG` | `.pre-commit-config.local.yaml` beside the config (`.snp.local.yaml` beside `.snp.yaml`) | Path of the local overlay; empty or `0` disables it |
| `SNP_NO_HINTS` | — | Non-empty: no ``hint: … runs …, not snp`` line on `run` |
| `SNP_NO_FAST_PATH` | — | `1`: never run pre-commit-hooks natively (as `--no-fast-path`) |
| `SNP_ALLOW_OLD_GIT` | — | `1`: no warning for git older than 2.31 |
| `SNP_ALLOW_FOREIGN_STORE` | — | `1`: allow root to use a cache directory owned by another user |
| `SNP_PYTHON_WARNINGS` | — | `0`: hide the Python `FutureWarning` lines that pre-commit's regex engine would print |
| **Diagnostics** | | |
| `SNP_LOG` | off | `error`, `warn`, `info`, `debug` or `trace`: snp's own log on stderr, never mixed into hook output; `debug` logs every decision |
| `SNP_LOG_FILE` | — | Write the log to this file instead of stderr |
| **Stash and processes** | | |
| `SNP_STASH_LOCK_TIMEOUT` | `60` seconds (≤ 3600) | How long a run waits for another run's stash in the same worktree before failing |
| `SNP_STASH_VERIFY` | — | `1`: after restoring, check that the patch round-trips (warning only) |
| `SNP_KILL_GRACE` | `2` seconds (≤ 60) | Time between interrupting hooks (<kbd>Ctrl</kbd>+<kbd>C</kbd>, `timeout`) and killing them |
| `SNP_OUTPUT_BUDGET` | `67108864` bytes (64 MiB) | Memory for captured hook output across all running hooks; the rest spills to a temporary file |
| `SNP_DIFF_MODE` | — | `git`: always detect hook modifications with `git diff`, like pre-commit (no stat-based shortcut) |
| `SNP_VERIFY_BASELINE` | — | `1`: cross-check the stat-based shortcut against a real `git diff` (CI self-test) |
| **Downloads and toolchains** | | |
| `SNP_OFFLINE` | — | `1`: never access the network; anything that needs a download fails |
| `SNP_PREFETCH` | — | `0`: do not clone hook repositories in the background ahead of time |
| `SNP_UV` | — | The `uv` executable for Python environments (else next to snp, else `uv` ≥ 0.8.0 on `PATH`, else a pinned, verified download) |
| `SNP_PYTHON_INSTALLER` | `auto` | `auto`, `uv` or `pip`; `pip` is the escape hatch for resolver differences |
| `SNP_PYTHON_DOWNLOADS` | — | `never`: do not download a missing Python interpreter that a hook requests |
| `SNP_PREFER_SYSTEM_TOOLCHAINS` | — | `1`: prefer installed toolchains over downloads |
| `SNP_NODE_MIRROR` | `https://nodejs.org/dist` | Mirror for Node.js downloads, still verified against `SHASUMS256.txt` from the TLS origin |
| `SNP_NODE_SHASUMS_URL`, `SNP_GO_JSON_URL` | the official origins | https checksum manifests for mirrors |
| `SNP_ALLOW_INSECURE_MIRROR` | — | `1`: allow an `http://` mirror; it then only serves bytes the TLS checksum manifest verifies |
| `SNP_DOCKER_ALWAYS_BUILD` | — | `1`: run `docker build` for `language: docker` hooks on every run |

Downloads also honour `HTTPS_PROXY`, `NO_PROXY`, `SSL_CERT_FILE` and `SSL_CERT_DIR`. snp exports to hooks exactly the variables pre-commit exports, plus `_SNP_STASH_LOCK` while it holds the stash (so a nested `snp run` inside a hook does not deadlock) and `SNP_RUNNING_LEGACY=1` for legacy hooks.

## Full reference

* [CLI reference](https://github.com/grok-rs/snp/blob/main/docs/user/reference/cli.md): every command's complete `--help`, generated from the parser tables, with the snp-only items marked.
* [Environment variables](https://github.com/grok-rs/snp/blob/main/docs/user/reference/environment.md): the canonical list behind the tables above.
* [Troubleshooting](Troubleshooting) for when a command fails, and [Compatibility](Compatibility) for the parity contract behind the two names.

---
<p align="center"><a href="CI-Integration">← CI Integration</a> · <a href="Home">Home</a> · <a href="Performance">Performance →</a></p>
