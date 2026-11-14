**Something not working? This page helps you find the cause fast and fix it.** Run `snp doctor` first, then look up
your symptom in the table below, or browse the FAQ. The canonical
[troubleshooting reference](https://github.com/grok-rs/snp/blob/main/docs/user/troubleshooting.md) has every last detail.

**On this page:** [Find your symptom](#find-your-symptom) · [Start with snp doctor](#start-with-snp-doctor) · [Common problems](#common-problems) · [Logs and crash reports](#logs-and-crash-reports) · [Exit codes](#exit-codes) · [FAQ](#faq) · [Getting help](#getting-help)

## Find your symptom

| Symptom | Quick fix | Details |
|---|---|---|
| `snp doctor` says a hook type "runs Python pre-commit, not snp" | `snp install` or `snp doctor --fix` | [→](#commits-still-run-python-pre-commit) |
| ``` `snp` not found.  Did you forget to activate your virtualenv? ``` | reinstall snp, then `snp install` | [→](#the-hook-says-snp-is-not-found) |
| ``` `pre-commit` not found. ``` or `No module named pre_commit` | `snp install` in that repository | [→](#commits-fail-after-removing-python-pre-commit) |
| Hooks fail in a GUI client, work in the terminal | absolute `entry` or the `env` key | [→](#commits-fail-in-a-gui-client-but-work-in-the-terminal) |
| The first commit after switching is slow | `snp install --install-hooks`; new CI cache key | [→](#the-first-run-is-slow-after-switching) |
| `snp refuses to use pre-commit's cache directory …` | point `SNP_HOME` elsewhere | [→](#snp-refuses-to-use-pre-commits-cache-directory) |
| `snp refuses to run as root from a store owned by uid …` | `SNP_ALLOW_FOREIGN_STORE=1` if intended | [→](#snp-refuses-a-cache-owned-by-another-user) |
| `snp: waiting for another snp run in this worktree…` | let the other run finish | [→](#a-run-waits-for-the-stash-of-another-run) |
| `snp: an earlier run was interrupted before it restored your unstaged changes …` | run the command the notice prints | [→](#unstaged-changes-after-a-crash-or-a-killed-run) |
| `[WARNING] git … is older than 2.31.0 …` | upgrade git, or `SNP_ALLOW_OLD_GIT=1` | [→](#warnings-about-old-git) |
| ``Cowardly refusing to install hooks with `core.hooksPath` set.`` | find out who set it, then unset it | [→](#snp-install-refuses-because-corehookspath-is-set) |
| `snp: no .snp.yaml or .pre-commit-config.yaml file was found …` | add a config, or pass `-c` | [→](#no-config-found-or-the-wrong-config-is-used) |
| `snp --version` prints `1.x`, or `pip install snp` did nothing useful | `cargo install --locked snp` or `pipx install snp-cli` | [→](#the-wrong-snp-runs) |
| Windows: a hook with `#!/bin/bash` cannot find its interpreter | put Git's `usr\bin` on `PATH` | [→](#windows-hooks-with-a-unix-shebang) |

## Start with snp doctor

`snp doctor` inspects snp, its cache, git and every hook script of the current repository. Without `--fix` it changes
nothing, so it is always safe to run. Here it is in a healthy repository, right after `snp install`:

```text
info  snp: 2.0.1 (pre-commit 4.7.0 compatible), /home/me/.cargo/bin/snp, invoked as snp
info  store: /home/me/.cache/snp (from default)
info  pre-commit on PATH: /home/me/.local/bin/pre-commit (Python pre-commit 4.1.0)
ok    snp on PATH: /home/me/.cargo/bin/snp
ok    git: 2.43.0
ok    .git/hooks/pre-commit: runs snp
ok    stash: no unrestored stash
0 problem(s): 0 error(s), 0 warning(s).
```

<sub>Captured with a build of `main` (2.0.1, not released yet); the store line shows the default location (no
`SNP_HOME` set). Your first line shows your own version.</sub>

### Reading the output

Each line is `level subject: message`. The last line counts the problems (errors plus warnings) and, when `--fix` can
repair something, ends with ``Run `snp doctor --fix` to repair this repository's hook scripts.``

| Level | Meaning | What to do |
|---|---|---|
| `ok` | The check passed. | Nothing. |
| `info` | A fact for context: versions, paths, which tool a hook type runs. | Nothing, unless it surprises you. |
| `warn` | Works, but probably not the way you expect (a hook type still runs Python pre-commit, git is older than 2.31). | Read it; `--fix` repairs hook scripts. |
| `error` | Something is broken: commits fail or run hooks twice, or unstaged work waits to be restored. | Fix it before you commit. |

`snp doctor` exits with 1 when any `error` remains, else 0. The wording of the lines is informative, not a stable
interface: in scripts, rely on the exit code.

### What it checks

| Area | What doctor reports |
|---|---|
| snp | version, path, the name it was invoked as; the first `snp` on `PATH` is not this one (an old 1.x, say) |
| Cache | where it is and why (`SNP_HOME`, `XDG_CACHE_HOME`, default); not writable; snp 1.x leftovers (`snp gc` removes them) |
| pre-commit | pre-commit's own cache (snp never uses it); what `pre-commit` on `PATH` is: Python pre-commit, the snp alias, a stale Windows hard link |
| git | version, with a warning below 2.31; `core.hooksPath` set (install refuses, husky detected) |
| Hook scripts | for each of the ten hook types, which tool git runs and whether a commit would work; a hook manager's script left in `.legacy` is an **error** |
| Config hooks, templates | git ≥ 2.54 config hooks that call `hook-impl` (an event that also has a hook manager's script is an **error**: hooks would run twice); the scripts `init.templateDir` gives future clones |
| Config | `entry: pre-commit …` hooks that need a `pre-commit` executable; `minimum_pre_commit_version` above 4.7.0 |
| Stash | stashes of interrupted runs that were never restored (an **error**) |

### Useful flags

| Command | What it does |
|---|---|
| `snp doctor --fix` | Switches every hook type of this repository to snp (like `snp install` for each installed type, keeping its options), then checks again. |
| `snp doctor --fast-path` | Explains, for every remote and `repo: builtin` hook, whether snp runs it natively and, if not, why. |
| `snp doctor --stash` | Checks the saved stashes of interrupted runs against your worktree. |
| `snp doctor --fix --stash` | Dismisses the recovery notices of those runs; the patches are kept. |
| `snp doctor -c FILE` | Checks against another config file. |

`--fast-path` adds one line per remote or `repo: builtin` hook before the summary. For a config with five
`repo: builtin` hooks:

```text
ok    fast path: trailing-whitespace: native (repo: builtin)
ok    fast path: end-of-file-fixer: native (repo: builtin)
ok    fast path: check-yaml: native (repo: builtin)
ok    fast path: check-added-large-files: native (repo: builtin)
ok    fast path: check-merge-conflict: native (repo: builtin)
0 problem(s): 0 error(s), 0 warning(s).
```

See [Fast Path and Builtin Hooks](Fast-Path-and-Builtin-Hooks) for what "native" means.

### From doctor to a fix

```mermaid
flowchart TD
    A["Something goes wrong"] --> B["snp doctor"]
    B --> C{"Any error or warn?"}
    C -->|hook scripts| D["snp doctor --fix"]
    C -->|stash| E["Run the printed restore command"]
    C -->|something else| F["Look it up below"]
    C -->|none| G["SNP_LOG=debug snp run"]
    G --> H["Open an issue"]
    D --> B
    E --> B
```

If doctor is clean but the problem stays, look the message up in [Common problems](#common-problems), then turn on
the [debug log](#logs-and-crash-reports).

## Common problems

### Commits still run Python pre-commit

**Symptom.** Commits print the usual hook lines, but `snp doctor` reports
`warn  .git/hooks/pre-commit: runs Python pre-commit, not snp`. snp prints what pre-commit prints, so the output alone
does not tell you which tool ran.

**Why.** The hook script in `.git/hooks/` is still pre-commit's. Installing snp changes nothing until you run
`snp install` in the repository.

**Fix.**

```sh
snp install            # switch the pre-commit hook type (or your default_install_hook_types)
snp doctor --fix       # or: switch every hook type pre-commit had installed, keeping its options
```

`snp run` started from a terminal also prints a hint in this case:
``hint: .git/hooks/pre-commit runs Python pre-commit, not snp; run `snp install` to switch``
(`SNP_NO_HINTS=1` silences it). The [Migration Guide](Migration-Guide) covers the full switch.

### The hook says snp is not found

**Symptom.** `git commit` fails with ``` `snp` not found.  Did you forget to activate your virtualenv? ```

**Why.** The hook script embeds the absolute path of the snp it was installed with, on a stable path such as
`~/.cargo/bin/snp` or `/opt/homebrew/bin/snp`. When that file is gone (snp was installed into a virtualenv or a
versioned directory that was removed), the script looks further:

```mermaid
flowchart TD
    A["git runs the hook script"] --> B{"SNP_BIN set and executable?"}
    B -->|yes| R["Run it"]
    B -->|no| C{"Embedded snp path exists?"}
    C -->|yes| R
    C -->|no| D{"snp on PATH?"}
    D -->|yes| R
    D -->|no| E{"pre-commit on PATH?"}
    E -->|yes| P["Run pre-commit instead"]
    E -->|no| F["Fail: snp not found"]
```

**Fix.** Reinstall snp, then let `snp install` write the new path into the script. Or point the scripts at an
executable with `SNP_BIN`:

```sh
snp install                            # after reinstalling snp
export SNP_BIN="$HOME/.cargo/bin/snp"  # or: hook scripts run this executable instead
```

### Commits fail after removing Python pre-commit

**Symptom.** After uninstalling Python pre-commit, commits fail with ``` `pre-commit` not found. ``` (or
`No module named pre_commit` for `pip --user`, system and project-venv installs). `snp doctor` shows an `error` line
saying `commits fail: …`.

**Why.** That repository's hook script was still written by pre-commit, and the program it calls is gone.

**Fix.** Switch the repository to snp:

```sh
snp install          # in each repository (snp doctor --fix switches every hook type)
```

With ``` `pre-commit` not found. ```, creating the alias (`snp self alias install`) also works: the old script then
finds a `pre-commit` on `PATH`, and that is snp.

If you used `pre-commit init-templatedir DIR`, run `snp init-templatedir DIR` too, so future clones get snp's script.

### Commits fail in a GUI client but work in the terminal

**Symptom.** A hook works from the terminal but fails in Tower, Fork, SourceTree, GitHub Desktop or your IDE.

**Why.** GUI clients start hooks with a minimal `PATH` (on macOS, launchd's `/usr/bin:/bin:/usr/sbin:/sbin`). snp itself
is found, because the hook script embeds its absolute path, but `language: system` hooks may not find their tools.

**Fix.** Give the hook an absolute `entry`:

```yaml
repos:
  - repo: local
    hooks:
      - id: shellcheck
        name: shellcheck
        entry: /opt/homebrew/bin/shellcheck   # an absolute entry is found with any PATH
        language: system
        types: [shell]
```

Or keep `entry: shellcheck` and give the hook its own `PATH` with the
[`env` extension key](Extensions#per-hook-environment):

```yaml
        env:
          PATH: /opt/homebrew/bin:/usr/bin:/bin   # literal value: $PATH is not expanded
```

On Windows, GUI clients may use MinGit or MinGit-BusyBox. snp's hook script is plain POSIX `sh` and runs under
BusyBox `ash` (pre-commit's bash script does not).

### The first run is slow after switching

**Symptom.** The first commit or `snp run` after switching prints `Initializing environment` and
`Installing environment` lines and takes a while.

**Why.** snp builds hook environments in its own cache (`~/.cache/snp`); it never reuses pre-commit's.

**Fix.** Build every environment once, ahead of time:

```sh
snp install --install-hooks
```

In CI, **change every cache key**: an immutable cache restored from pre-commit's key is never saved again, so snp's
cache would never persist. [CI Integration](CI-Integration#the-cache-key) has ready-made keys.

### snp refuses to use pre-commit's cache directory

**Symptom.** ``snp refuses to use pre-commit's cache directory …; set SNP_HOME to another directory``

**Why.** `SNP_HOME` points at pre-commit's cache. snp's cache has a different format, so it will not share a
directory with pre-commit.

**Fix.** Point `SNP_HOME` somewhere else, or unset it to get the default (`$XDG_CACHE_HOME/snp`, else `~/.cache/snp`):

```sh
unset SNP_HOME
```

`PRE_COMMIT_HOME` never moves snp's cache: CI recipes that set it must set `SNP_HOME` as well.

### snp refuses a cache owned by another user

**Symptom.** Typically in a CI container running as root:
`snp refuses to run as root from a store owned by uid …; set SNP_ALLOW_FOREIGN_STORE=1 to trust it`

**Why.** snp running as root will not use a cache directory that belongs to another user: that user could have
replaced the tools in it, and root would then run them. A non-root run only warns.

**Fix.** If that is what you want, say so; otherwise give root its own cache with `SNP_HOME`:

```sh
SNP_ALLOW_FOREIGN_STORE=1 snp run --all-files
```

### A run waits for the stash of another run

**Symptom.** `snp: waiting for another snp run in this worktree…`, and after 60 seconds (by default) the run fails with
`snp: another snp run in this worktree still holds …/snp-stash.lock after 60 s`.

**Why.** Two runs in the same worktree (an IDE commit next to a terminal one, say) take turns on the stash of unstaged
changes, so they cannot overwrite each other's work. The second one waits up to 60 s. A hook that itself calls
`snp run` does not wait: the nested run is recognised through `_SNP_STASH_LOCK`.

**Fix.** Let the other run finish (look for a background commit in your IDE). To wait longer, give a number of seconds,
at most 3600:

```sh
SNP_STASH_LOCK_TIMEOUT=300 git commit
```

### Unstaged changes after a crash or a killed run

**Symptom.** Every run prints, on stderr:
`snp: an earlier run was interrupted before it restored your unstaged changes; they are saved in <patch> … Restore with: git apply --whitespace=nowarn <patch>`,
followed by `snp: this notice repeats until those changes are back in the worktree; …`. `snp doctor` shows an `error`
line for the stash.

**Why.** snp saves your unstaged changes in a journaled patch before hooks run and puts them back afterwards; a hook
failure, <kbd>Ctrl</kbd>+<kbd>C</kbd> and even an snp crash still restore them. A run killed outright (`kill -9`, a
power loss) cannot, so the next run tells you where the work is.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/stash-guard-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/stash-guard-light.svg">
  <img alt="Six steps: lock the worktree, save unstaged edits to a durable patch, check out only those files, run hooks, re-apply the patch, unlock; if snp is killed, the next run prints the restore command." src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/stash-guard-light.svg" width="880">
</picture>
</p>

> [!IMPORTANT]
> snp never applies the patch by itself: you may have kept working since the crash. Copy the restore command from the
> notice; it can be longer than `git apply` (it may also re-add intent-to-add files).

**Fix.**

1. Copy the command from the notice and run it from the top of the worktree. `git apply` never overwrites anything
   that changed since: it applies around such edits, or refuses and changes nothing. If it refuses, the rest of the
   notice says how to keep a copy of the newer state and run the command again.
2. The next run notices that the changes are back, says so once
   (`snp: the unstaged changes saved in <patch> are back in the worktree; …`) and stops printing the notice.
3. Restored the work some other way, or do not want it? Dismiss the notice and keep the patch:

   ```sh
   snp doctor --stash          # is the saved work already back in the worktree?
   snp doctor --fix --stash    # dismiss the notice; the patch file stays
   ```

A dismissed patch still restores with `git apply --whitespace=nowarn <patch>` later; `snp cache gc` removes it after
30 days. [How It Works](How-It-Works#the-stash-guard) explains the stash guard in depth.

### Warnings about old git

**Symptom.** One line per run on stderr:
`[WARNING] git … is older than 2.31.0, the oldest git version snp is tested with. Set SNP_ALLOW_OLD_GIT=1 to silence this warning.`

**Why.** snp works with every git that pre-commit 4.7.0 works with. Below 2.31 it warns and uses fallbacks where
pre-commit crashes:

| git | Behaviour |
|---|---|
| ≥ 2.54 | everything, including config-based hooks |
| 2.31 – 2.53 | everything except config-based hooks |
| 2.19 – 2.30 | the warning above; fallbacks where pre-commit crashes |
| < 2.19 | as above, and a commit with unstaged changes is refused before anything is touched |

**Fix.** Upgrade git (2.31 or newer recommended). To keep an old git quietly, set `SNP_ALLOW_OLD_GIT=1`. Below 2.19,
commit with nothing unstaged.

### snp install refuses because core.hooksPath is set

**Symptom.** `snp install` prints ``[ERROR] Cowardly refusing to install hooks with `core.hooksPath` set.`` and the hint
`` hint: `git config --unset-all core.hooksPath` ``. `snp doctor` reports
`warn  core.hooksPath: install refuses while core.hooksPath is set (…)`, with `(husky)` when husky set it.

**Why.** Another tool points git at a different hooks directory. snp refuses exactly as pre-commit does, and
`snp doctor --fix` skips the repair for the same reason.

**Fix.** Check where the setting comes from; unset it only if you no longer need that tool, then install:

```sh
git config --show-origin --get-all core.hooksPath
git config --unset-all core.hooksPath
snp install
```

### No config found, or the wrong config is used

**Symptom.** `snp: no .snp.yaml or .pre-commit-config.yaml file was found in the repository root`, followed by
pre-commit's `=====> .pre-commit-config.yaml is not a file`. A commit stops with pre-commit's
`No .pre-commit-config.yaml file was found` instead. Or snp reads a different file than you expect.

**Why.** Without `-c/--config`, snp looks in the repository root for `.snp.yaml`, then `.snp.yml`, then
`.pre-commit-config.yaml`. When `.snp.yaml` and `.pre-commit-config.yaml` both exist, snp reads `.snp.yaml` and says so
once on stderr; both `.snp.yaml` and `.snp.yml` is an error. Hook scripts embed the file they were installed with.

**Fix.**

```sh
snp sample-config > .pre-commit-config.yaml   # start a config
snp config dump                               # the config snp reads, defaults filled in, overlay overrides listed
snp install                                   # again after renaming the config file
```

For a one-off commit in a repository without a config, `PRE_COMMIT_ALLOW_NO_CONFIG=1 git commit` skips instead of
failing. [Configuration](Configuration#config-file-name) explains the lookup in full.

### The wrong snp runs

**Symptom.** `snp --version` prints `1.x`, `snp doctor` warns `snp on PATH: … is not this snp (…)`, or
`pip install snp` / `uvx snp` gave you something that is not this tool.

**Why.** The crate name `snp` used to hold the unrelated snp 1.x, so an old `~/.cargo/bin/snp` may come first on
`PATH`. On PyPI, the name `snp` belongs to an unrelated, empty placeholder: this tool is `snp-cli`.

**Fix.**

```sh
cargo install --locked snp     # replaces snp 1.x with 2.x (or: cargo uninstall snp)
pipx install snp-cli           # the PyPI package of this tool (or: uv tool install snp-cli)
```

Repositories whose hook scripts still run snp 1.x show up in `snp doctor`; `snp doctor --fix` switches them.

### Windows: hooks with a Unix shebang

**Symptom.** A `script` hook with `#!/bin/bash` or `#!/usr/bin/env python` cannot find its interpreter. (pre-commit
fails here with ``Executable `/bin/bash` not found``.)

**Why.** Git for Windows runs hook scripts with its own `sh`. When the absolute interpreter does not exist, snp looks
the shebang's basename up on `PATH`, as Git for Windows does, so the interpreter must be on `PATH`.

**Fix.** Make sure Git's `usr\bin` folder is on `PATH`, or install the interpreter. Running `snp run` straight from
cmd or PowerShell uses only your own `PATH` (without Git's `usr\bin`), so a `#!/usr/bin/env bash` hook may find WSL's
`bash` there. See the [Windows notes](Installation#windows) on the Installation page and the full
[platform reference](https://github.com/grok-rs/snp/blob/main/docs/user/platforms.md#windows).

## Logs and crash reports

**Debug log.** `SNP_LOG` turns on snp's own log, on stderr, never mixed into hook output. `debug` records every
decision snp takes: fast path, cache hits, scheduling.

```sh
SNP_LOG=debug snp run --all-files
SNP_LOG=debug SNP_LOG_FILE="$HOME/snp-debug.log" git commit   # into a file instead of stderr
```

The levels are `error`, `warn`, `info`, `debug` and `trace`. Environment values are printed only for an allow-list of
variables, so the log is safe to share.

**Crash log.** An unexpected error prints `An unexpected error has occurred: …`, exits with 3 and writes a crash log,
as pre-commit does:

| | |
|---|---|
| File | `snp.log` (`pre-commit.log` under the `pre-commit` alias), overwritten by each crash |
| Where | the cache directory: `snp cache dir` prints it (default `~/.cache/snp`) |
| Contents | snp and git versions, the platform, the error and its causes (a Rust backtrace for a panic) |
| Never contains | environment variables |

**Self-test.** `snp self check` runs the built-in self-test of the installation: one `ok` or `FAIL` line per check,
exit 1 when a check fails.

## Exit codes

snp uses pre-commit's exit codes and never maps a failure to 0. The ones you meet while troubleshooting: **1** a hook
failed or modified files (or the config is invalid), **2** a usage error, such as an snp-only option used through the
`pre-commit` alias, **3** an unexpected error with a [crash log](#logs-and-crash-reports), and **130** an
interruption, after your unstaged changes were restored. The full table, including 143 and 129 for `SIGTERM` and
`SIGHUP`, is in [CLI Reference](CLI-Reference#exit-codes).

## FAQ

<details><summary><b>Can pre-commit and snp be installed side by side?</b></summary>

Yes. Every snp channel installs only `snp`, never a `pre-commit` executable, and snp keeps its own cache. In each
repository, the last `install` wins: `snp install` or `pre-commit install` decides which tool git runs. One caveat:
do not install `snp-cli` and `pre-commit` into the same Python environment if you also create the alias there; the
first `pre-commit` on `PATH` would win.

</details>

<details><summary><b>Do my teammates need snp?</b></summary>

No. snp reads the same `.pre-commit-config.yaml`, so teammates on Python pre-commit keep working, and pre-commit.ci
keeps running Python pre-commit. Hook scripts live in each clone, so everyone picks their own tool.

Keep the config valid for pre-commit: `repo: builtin` is rejected there, while extension keys only cause
pre-commit's usual `[WARNING] Unexpected key(s)` line. `snp validate-config --portable` lists those keys, and
`SNP_COMPAT_STRICT=1 snp run` shows what a pre-commit user sees.

</details>

<details><summary><b>Will snp read my pre-commit cache?</b></summary>

No. snp never reads or writes `~/.cache/pre-commit`; its cache is `$SNP_HOME`, else `$XDG_CACHE_HOME/snp`, else
`~/.cache/snp`. That is why the first run rebuilds hook environments (`snp install --install-hooks` does it ahead of
time). `PRE_COMMIT_HOME` does not move snp's cache.

</details>

<details><summary><b>How do I skip snp for one commit?</b></summary>

`SNP=0` (or `false`) makes snp's hook scripts do nothing for that command; a chained `.legacy` hook such as git-lfs's
still runs. A team can forbid it with `allow_disable: false` in the config. To skip only some hooks, use pre-commit's
`SKIP` or snp's `SNP_SKIP_GROUPS`:

```sh
SNP=0 git commit -m "wip"
SKIP=check-yaml,lint git commit -m "wip"
SNP_SKIP_GROUPS=slow git commit -m "wip"
```

</details>

<details><summary><b>How do I turn snp off in a repository?</b></summary>

`snp uninstall` removes snp's hook script (add `-t TYPE` for other hook types) and restores a foreign `.legacy`
script if there was one. Your config stays untouched.

</details>

<details><summary><b>Does snp work on Windows?</b></summary>

Yes: Windows x86_64 and arm64 are tier 1, with [Git for Windows](https://gitforwindows.org). A Cygwin or MSYS2 git is
not supported (snp stops with `snp does not support cygwin/msys2 git; use Git for Windows`). In WSL, use the Linux snp
with the Linux git. If an update replaced `snp.exe`, the `pre-commit.exe` alias hard link goes stale:
`snp self alias install --force` refreshes it.

</details>

<details><summary><b>Which hook languages are supported?</b></summary>

All of pre-commit's: snp has 21 language backends, with verified toolchain downloads, and creates Python environments
with uv by default (`SNP_PYTHON_INSTALLER=pip` is the escape hatch). As with pre-commit, a language toolchain is
needed only by the hooks that use it.

</details>

<details><summary><b>Can I use .snp.yaml and still share the repository with pre-commit users?</b></summary>

Not for the shared config: Python pre-commit never reads `.snp.yaml`. Keep `.pre-commit-config.yaml` when pre-commit
users share the repository; it can still use snp's extension keys. For personal tweaks, use an untracked
[local overlay](Configuration#local-overlay) (`.pre-commit-config.local.yaml`).

</details>

<details><summary><b>How do I go back to pre-commit?</b></summary>

Reinstall Python pre-commit if you removed it, run `snp self alias uninstall` if you created the alias, then run
`pre-commit install` in each repository: pre-commit replaces snp's script in place. In CI, restore the old steps and
change the cache key again. `snp clean` removes snp's cache; pre-commit's was never touched. Details:
[Rollback](Migration-Guide#rollback) in the Migration Guide.

</details>

<details><summary><b>Is my unstaged work safe if a hook crashes?</b></summary>

Yes. snp journals the stash of unstaged changes before it touches the worktree and restores it after a hook failure,
<kbd>Ctrl</kbd>+<kbd>C</kbd> or an snp crash. If the process is killed outright, the next run tells you where the work
is and how to restore it ([details](#unstaged-changes-after-a-crash-or-a-killed-run)).

</details>

<details><summary><b>Why do some messages still say pre-commit?</b></summary>

On purpose. File names (`.pre-commit-config.yaml`), `PRE_COMMIT_*` variables, and the lines
`pre-commit hook(s) made changes.` and `Your pre-commit configuration is unstaged.` never change, because CI scripts
grep for them. Through the `pre-commit` alias, snp prints exactly what pre-commit 4.7.0 prints. See
[Compatibility](Compatibility).

</details>

<details><summary><b>How do I see which hooks snp will run?</b></summary>

`snp list` prints every hook id with its name and groups (`--hook-stage` and `--group` narrow the list);
`snp config dump` prints the configuration snp reads, with every default filled in and your local overlay's overrides
listed at the top.

</details>

## Getting help

Still stuck? Search the [issues](https://github.com/grok-rs/snp/issues) or open a new one. A good report includes:

- [ ] `snp --version` and your OS
- [ ] the full output of `snp doctor` (plus `snp doctor --fast-path` if a pre-commit-hooks hook misbehaves)
- [ ] the crash log `snp.log` (in the directory `snp cache dir` prints), if snp exited with 3
- [ ] a `SNP_LOG=debug` log of the failing run
- [ ] how you ran it (terminal, GUI client, CI) and a minimal config that reproduces it

If snp's output differs from pre-commit 4.7.0's, check the
[DIVERGENCES register](https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md) first: a difference that is
not listed there is worth reporting. Before attaching a config or log, check it for anything private.

---
<p align="center"><a href="Compatibility">← Compatibility</a> · <a href="Home">Home</a></p>
