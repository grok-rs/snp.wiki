**Go from nothing to a guarded first commit in about five minutes.** You install snp, check your setup, add a config,
install the git hook and watch it stop a bad commit, with real output at every step. Already using pre-commit? The
same steps work, and the [Migration Guide](Migration-Guide) covers the rest of the switch.

**On this page:** [Before you start](#before-you-start) · [1. Install](#step-1-install-snp) ·
[2. Check](#step-2-check-your-setup) · [3. Config](#step-3-add-a-config) · [4. Hook](#step-4-install-the-git-hook) ·
[5. Run](#step-5-run-every-hook-once) · [6. Commit](#step-6-make-your-first-guarded-commit) ·
[During a commit](#what-happens-during-a-commit) · [Everyday controls](#everyday-controls) · [Where next](#where-next)

```mermaid
flowchart LR
    A["Install snp"] --> B["snp doctor"] --> C["Add a config"] --> D["snp install"] --> E["snp run --all-files"] --> F["git commit"]
```

## Before you start

| You need | Details |
|---|---|
| **git** on your `PATH` | snp works with every git that pre-commit 4.7.0 works with; 2.31 or newer is recommended. On Windows use [Git for Windows](https://gitforwindows.org) (a Cygwin or MSYS2 git is not supported). |
| **A git repository** | Your project, or a scratch one to experiment in: `git init snp-demo && cd snp-demo` |
| **Toolchains for your hooks' languages** | Needed only by the hooks that use them, exactly as with pre-commit. |

You do **not** need Python or a virtualenv: snp is a single executable. Hooks from `repo: builtin` are built into snp,
so they need nothing else at all: no clone, no `rev`, no language runtime.

<details><summary><b>What each git version gets</b></summary>

| git | Behaviour |
|---|---|
| 2.54 or newer | everything, including config-based hooks (`snp install --git-config-hooks`) |
| 2.31 – 2.53 | everything except config-based hooks |
| 2.19 – 2.30 | one warning per run on stderr (`SNP_ALLOW_OLD_GIT=1` silences it), and fallbacks where pre-commit crashes |
| older than 2.19 | as 2.19 – 2.30, and a commit with unstaged changes is refused before anything is touched |

Check yours with `git --version`. On WSL, use the Linux snp with the Linux git. Details:
[platform support](https://github.com/grok-rs/snp/blob/main/docs/user/platforms.md).

</details>

## Step 1: Install snp

```sh
# Linux and macOS
curl --proto '=https' --tlsv1.2 -LsSf https://github.com/grok-rs/snp/releases/latest/download/snp-installer.sh | sh
```

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy Bypass -c "irm https://github.com/grok-rs/snp/releases/latest/download/snp-installer.ps1 | iex"
```

The installer downloads the release archive for your platform, verifies its SHA-256 checksum and puts `snp` in
`$CARGO_HOME/bin` (by default `~/.cargo/bin`), which is usually already on your `PATH`. Prefer a package manager?

| Channel | Command |
|---|---|
| Homebrew (macOS, Linux) | `brew install grok-rs/tap/snp` |
| pipx | `pipx install snp-cli` |
| uv | `uv tool install snp-cli` |
| crates.io | `cargo install --locked snp` |

> [!WARNING]
> On PyPI the package is called **`snp-cli`**. The PyPI name `snp` belongs to an unrelated, empty placeholder:
> `pip install snp` and `uvx snp` do not install this tool.

Check that your shell finds it:

```sh
snp --version
```

It prints `snp` and the version you installed, for example `snp 2.0.0`. If it prints a 1.x version, an old snp 1.x
comes first on your `PATH`; [Installation](Installation) explains how to replace it.

Installing snp changes nothing yet. Every channel installs only the `snp` executable (no `pre-commit` command), and git
keeps running whatever hooks it ran before until you reach Step 4. The [Installation](Installation) page covers every
channel, release verification, shell completions and the optional `pre-commit` alias.

## Step 2: Check your setup

`snp doctor` inspects snp, its cache, git and every hook script of the current repository, and tells you what it
found. It changes nothing (unless you add `--fix`). Run it inside your repository:

```sh
snp doctor
```

```text
info  snp: 2.0.1 (pre-commit 4.7.0 compatible), /home/me/.cargo/bin/snp, invoked as snp
info  store: /home/me/.cache/snp (from default)
info  pre-commit on PATH: /home/me/.local/bin/pre-commit (Python pre-commit 4.1.0)
ok    snp on PATH: /home/me/.cargo/bin/snp
ok    git: 2.43.0
ok    stash: no unrestored stash
0 problem(s): 0 error(s), 0 warning(s).
```

<sub>Real output from a build of main (the unreleased 2.0.1) on Linux, in a repository that already had a config but no
hook script yet. Your versions and paths will differ.</sub>

Every line reads `level subject: message`. The level tells you whether to act:

| Level | Meaning | Counted as a problem |
|---|---|:---:|
| `ok` | Checked, and all is well. | no |
| `info` | A fact worth knowing; nothing to do. | no |
| `warn` | Something to look at, such as a hook script that still runs Python pre-commit. | yes |
| `error` | Something is broken, for example commits would fail. `snp doctor` then exits with 1. | yes |

<details><summary><b>What each line means</b></summary>

| Line | What it tells you |
|---|---|
| `snp: …` | The snp that is running: its version, the pre-commit version it matches, its path and the name it was invoked as. |
| `store: …` | Where snp keeps its cache, and why there (`SNP_HOME`, `XDG_CACHE_HOME` or the default). It is separate from pre-commit's `~/.cache/pre-commit`, so both tools can live side by side. |
| `pre-commit on PATH: …` | What the `pre-commit` command is on this machine: Python pre-commit (snp leaves it alone), the snp alias, or `not found`. |
| `snp on PATH: …` | The first `snp` on your `PATH` is the one running. A `warn` here means another one, such as an old 1.x, comes first. |
| `git: …` | The version of the git that snp found. Below 2.31 this line is a `warn`. |
| `stash: …` | No interrupted run has left unstaged changes waiting to be restored. |
| `0 problem(s): …` | The totals: warnings plus errors. |

</details>

There is no line for `.git/hooks/pre-commit` yet: doctor reports only the hook types that have a script, and you
install one in Step 4. Depending on your repository and machine you may see other lines too:

* `warn  config …: does not load: …`: the repository has no config yet, and the totals count it as a warning.
  Expect it in a brand-new repository; Step 3 adds the config.
* `` info  pre-commit cache: … exists; snp does not use it (`pre-commit clean` removes it) ``: pre-commit's cache is
  there; snp never reads or writes it.
* `warn  .git/hooks/pre-commit: runs Python pre-commit, not snp`: the repository already uses pre-commit. Step 4
  switches it, and `snp doctor --fix` switches every hook type at once.

## Step 3: Add a config

snp reads the same config as pre-commit. Pick the row that matches your repository:

| Your repository… | Do this |
|---|---|
| already has a `.pre-commit-config.yaml` | Nothing: snp reads it as it is. Go to [Step 4](#step-4-install-the-git-hook). |
| is shared with people or CI that still run Python pre-commit | [Option A](#option-a-a-config-pre-commit-can-read-too): start from `snp sample-config`. |
| will be checked by snp only | [Option B](#option-b-an-snp-only-config): write a `.snp.yaml` with `repo: builtin`. |

### Option A: A config pre-commit can read too

```sh
snp sample-config > .pre-commit-config.yaml
```

That writes pre-commit's sample config:

```yaml
# See https://pre-commit.com for more information
# See https://pre-commit.com/hooks.html for more hooks
repos:
-   repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v3.2.0
    hooks:
    -   id: trailing-whitespace
    -   id: end-of-file-fixer
    -   id: check-yaml
    -   id: check-added-large-files
```

Both snp and Python pre-commit read this file. snp can run hooks of
[pre-commit-hooks](https://github.com/pre-commit/pre-commit-hooks) like these natively, without a Python environment
and with the same output (the [fast path](Fast-Path-and-Builtin-Hooks)); `snp doctor --fast-path` shows, hook by hook,
whether it does. `snp autoupdate` moves `rev` to the latest tag, as `pre-commit autoupdate` does.

### Option B: An snp-only config

Create `.snp.yaml`. This is the config used for every example on this page:

```yaml
repos:
  - repo: builtin
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-merge-conflict
  - repo: local
    hooks:
      - id: lint
        name: lint
        entry: "true"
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

* **`repo: builtin`** gives you snp's native versions of the pre-commit-hooks hooks (same ids, same defaults): no
  `rev`, no clone, no Python. Seven pre-commit-hooks ids have no builtin version
  ([Fast Path and Builtin Hooks](Fast-Path-and-Builtin-Hooks#repo-builtin) lists them). Python pre-commit rejects
  `repo: builtin`, so use it only where everyone runs snp.
* **`repo: local`** runs commands from your machine or repository. `entry: "true"` is a stand-in command that always
  succeeds: replace it with your real one, such as `make lint` or `cargo test`.
* **`groups`** is an snp extension: it lets you run a subset of hooks, such as `snp run --group quick`
  ([Everyday controls](#everyday-controls)).

Check what snp sees. `snp list` shows each hook's id, its name and its groups:

```sh
snp list
```

```text
trailing-whitespace      trim trailing whitespace
end-of-file-fixer        fix end of files
check-yaml               check yaml
check-added-large-files  check for added large files
check-merge-conflict     check for merge conflicts
lint                     lint [quick]
unit-tests               unit tests [slow]
```

### Which file snp reads

Without `-c/--config`, snp looks in the repository root for the first of these:

1. `.snp.yaml`
2. `.snp.yml`
3. `.pre-commit-config.yaml`

If both `.snp.yaml` and `.pre-commit-config.yaml` exist, snp reads `.snp.yaml` and says so once on stderr. Python
pre-commit never reads `.snp.yaml`. Everything about the config file, validation and the extension keys is on the
[Configuration](Configuration) page.

## Step 4: Install the git hook

This is the step that hands your commits to snp:

```sh
snp install --install-hooks
```

```text
snp installed at .git/hooks/pre-commit
```

`--install-hooks` is optional: it also builds every hook environment now, so your first commit does not wait for it.
The demo config has nothing to build (builtin hooks and `language: system` commands), so plain `snp install` prints
the same single line.

What `snp install` does:

* It writes `.git/hooks/pre-commit`, a small POSIX `sh` script that calls snp with your config's file name. The script
  embeds the absolute path of the snp you ran, on a stable path such as `~/.cargo/bin/snp`, so upgrades and GUI git
  clients with a minimal `PATH` keep working. If that path disappears, it falls back to `snp` on `PATH`.
* It installs the `pre-commit` hook type only, unless your config lists others in `default_install_hook_types`. Add
  more with `-t`, for example `snp install -t pre-push`.
* It replaces a hook script written by pre-commit, prek or snp 1.x in place. A hook script of your own is kept as
  `.git/hooks/pre-commit.legacy` and still runs first, as with pre-commit.
* It refuses, exactly as pre-commit does, when `core.hooksPath` is set (husky sets it, for example).

Run `snp doctor` again and the hook now has its own line:

```text
ok    .git/hooks/pre-commit: runs snp
```

> [!TIP]
> git does not copy hook scripts when you clone, so everyone runs `snp install` once in their own clone. Run it again
> after renaming the config file (the script names it), and use `snp uninstall` to remove snp's hook script.

## Step 5: Run every hook once

During a commit, hooks check only the files you staged. Run them once over the whole repository to bring the files you
already have in line:

```sh
snp run --all-files
```

`--all-files` covers every file git tracks, committed or staged, so `git add` brand-new files first, your new config
included. In the demo repository, `README.md` had trailing spaces and no final newline. The first run:

```text
trim trailing whitespace.................................................Failed
- hook id: trailing-whitespace
- exit code: 1
- files were modified by this hook

Fixing README.md

fix end of files.........................................................Failed
- hook id: end-of-file-fixer
- exit code: 1
- files were modified by this hook

Fixing README.md

check yaml...............................................................Passed
check for added large files..............................................Passed
check for merge conflicts................................................Passed
lint.....................................................................Passed
unit tests...............................................................Passed
```

How to read a result:

| Line | Meaning |
|---|---|
| `trim trailing whitespace....Failed` | The hook's name and its result: `Passed`, `Failed` or `Skipped` (`(no files to check)Skipped` when no file matches the hook). |
| `- hook id: trailing-whitespace` | The id you use with `SKIP` or `snp run <hook-id>`. |
| `- exit code: 1` | The hook's exit code. |
| `- files were modified by this hook` | The hook is a *fixer* and changed files. That counts as a failure. |
| `Fixing README.md` | The hook's own output. |

snp exits with 1 because two hooks failed. They were fixers, though, and they have already repaired `README.md`. Look
at the change, stage it and run again:

```sh
git diff README.md
git add README.md
snp run --all-files
```

```text
trim trailing whitespace.................................................Passed
fix end of files.........................................................Passed
check yaml...............................................................Passed
check for added large files..............................................Passed
check for merge conflicts................................................Passed
lint.....................................................................Passed
unit tests...............................................................Passed
```

Every hook passes and snp exits with 0. Hooks fix files in your working tree but do not stage them: reviewing and
adding the fix is up to you. (If you would rather have fixes staged automatically during a commit, see `stage_fixed`
in [Extensions](Extensions#re-staging-fixes).)

## Step 6: Make your first guarded commit

Now let the hook do its job. Create a file with a mistake, stage it and commit:

```sh
printf 'remember the milk   \n' > notes.txt   # a line with trailing spaces
git add notes.txt
git commit -m demo
```

<p align="center">
  <img alt="Animated terminal: git commit is stopped because trim trailing whitespace Failed and fixed notes.txt; after git add notes.txt and the same commit, all 7 hooks Passed and the commit is made." src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/terminal-commit.svg" width="880">
</p>

What happened:

1. **The commit was blocked.** git ran `.git/hooks/pre-commit`, which ran snp. `trailing-whitespace` found the
   trailing spaces and reported `Failed`, so snp exited with 1 and git aborted the commit. Nothing was committed.
2. **The file was fixed.** The hook removed the spaces from `notes.txt` in your working tree (`Fixing notes.txt`). The
   fix is not staged yet.
3. **You stage the fix** with `git add notes.txt`.
4. **You commit again.** Every hook passes, snp exits with 0 and git creates the commit.

<details><summary><b>The output of both commits as text</b></summary>

`git add notes.txt && git commit -m demo` (blocked, exit code 1):

```text
trim trailing whitespace.................................................Failed
- hook id: trailing-whitespace
- exit code: 1
- files were modified by this hook

Fixing notes.txt

fix end of files.........................................................Passed
check yaml...............................................................Passed
check for added large files..............................................Passed
check for merge conflicts................................................Passed
lint.....................................................................Passed
unit tests...............................................................Passed
```

`git add notes.txt && git commit -m demo` again (commit created, exit code 0):

```text
trim trailing whitespace.................................................Passed
fix end of files.........................................................Passed
check yaml...............................................................Passed
check for added large files..............................................Passed
check for merge conflicts................................................Passed
lint.....................................................................Passed
unit tests...............................................................Passed
```

</details>

If you followed Step 5, your config was still staged and went into this commit. That is why `check yaml` reports
`Passed`; with no YAML file staged it would read `(no files to check)Skipped`. Either way, make sure the config is
committed, so everyone who clones the repository gets the same hooks.

If a commit stops with `Your pre-commit configuration is unstaged.` and `` `git add .snp.yaml` to fix this ``,
the config has changes you have not staged: stage them and commit again, exactly as with pre-commit.

That's it: your repository is guarded.

## What happens during a commit

Hooks should check exactly what you are about to commit, not the edits you have not staged. So before the hooks run,
snp sets unstaged changes aside and puts them back afterwards:

```mermaid
sequenceDiagram
    actor You
    participant Git as git
    participant Script as Hook script
    participant Snp as snp
    participant Hooks as Your hooks
    You->>Git: git commit
    Git->>Script: run .git/hooks/pre-commit
    Script->>Snp: snp hook-impl
    opt unstaged changes exist
        Snp->>Snp: stash unstaged changes
    end
    Snp->>Hooks: run each hook on the staged files
    Hooks-->>Snp: Passed, Failed or files modified
    opt changes were stashed
        Snp->>Snp: restore unstaged changes
    end
    Snp-->>Git: exit code 0 or 1
    alt exit code 0
        Git-->>You: commit created
    else exit code 1
        Git-->>You: commit aborted, fixes left in your files
    end
```

* snp stashes only when you have unstaged changes; with none, there is nothing to set aside.
* snp journals the stash on disk before it changes anything. If a run is killed before it can restore your changes,
  the next run tells you where they are saved and prints the exact command that brings them back.
* `snp run` without `--all-files` or `--files` checks the staged files the same way, so you can try a commit without
  making one.

The full mechanism is on [How It Works](How-It-Works).

## Everyday controls

| You want to… | Run | Good to know |
|---|---|---|
| Check what you staged, without committing | `snp run` | The same files and stash as a commit. |
| Skip one hook for one commit | `SKIP=check-yaml git commit -m "…"` | Comma-separate several ids. The hook prints a `Skipped` line. pre-commit's variable, so it works with both tools. |
| Bypass the hooks for one commit | `git commit --no-verify -m "…"` | git's own flag (`-n`): git does not run its pre-commit and commit-msg hooks at all. |
| Turn snp off for one command | `SNP=0 git commit -m "…"` | snp's kill switch (`SNP=false` works too) for every hook script snp installed, so `SNP=0 git push` works too. A `.legacy` hook still runs. |
| Run one hook | `snp run trailing-whitespace --all-files` | Hook ids or aliases; you can name several. Without `--all-files` it checks the staged files. |
| Run a group of hooks | `snp run --all-files --group quick` | Groups come from the `groups` key. Repeat `--group` to add more. |
| Leave a group out | `snp run --all-files --no-group slow` | Or set `SNP_SKIP_GROUPS=slow`. |
| See how long each hook took | `SNP_OUTPUT=summary snp run --all-files` | Adds a footer with counts and per-hook durations. |

With the demo config, the `quick` group is just the `lint` hook:

```sh
snp run --all-files --group quick
```

```text
lint.....................................................................Passed
```

`SKIP=… git commit` is POSIX shell syntax. In PowerShell, set the variable first with `$env:SKIP = "check-yaml"`, and
remove it afterwards with `Remove-Item Env:SKIP`.

A team that never wants hooks switched off can forbid the kill switch in the config:

```yaml
allow_disable: false   # SNP=0 is then ignored, with a note on stderr
```

Every option and every environment variable is listed in the [CLI Reference](CLI-Reference)
([environment variables](CLI-Reference#environment-variables)).

## Where next

<table>
  <tr>
    <td width="50%" valign="top">🔀 <a href="Migration-Guide"><b>Migration Guide</b></a><br>Already use pre-commit? Switch every hook type, your scripts and CI, and roll back any time.</td>
    <td width="50%" valign="top">⚙️ <a href="Configuration"><b>Configuration</b></a><br>How snp finds its config, sharing it with pre-commit, validation and the personal local overlay.</td>
  </tr>
  <tr>
    <td width="50%" valign="top">✨ <a href="Extensions"><b>Extensions</b></a><br>Parallel priority buckets, groups, per-hook <code>env</code>, <code>stage_fixed</code>, conditions and timeouts.</td>
    <td width="50%" valign="top">🤖 <a href="CI-Integration"><b>CI Integration</b></a><br>Run the same hooks in CI with <code>snp-action</code>, plus GitLab, Azure and CircleCI recipes.</td>
  </tr>
</table>

Something not working? Run `snp doctor` first, then see [Troubleshooting](Troubleshooting).

---
<p align="center"><a href="Home">← Home</a> · <a href="Installation">Installation →</a></p>
