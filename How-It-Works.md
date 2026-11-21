**A visual tour of snp's internals, for curious users and contributors.** Follow a commit from git's hook script to the exit code, see how snp protects your unstaged work, where it keeps its cache, how it runs hooks, how the code is organised and what keeps it safe. [Further reading](#further-reading) lists the design documents behind each section.

**On this page:** [Brands](#one-binary-two-brands) · [Run pipeline](#the-run-pipeline) · [Stash guard](#the-stash-guard) · [Store](#the-store) · [Processes](#processes) · [Crates](#the-crates) · [Safety](#safety-engineering) · [Further reading](#further-reading)

## One binary, two brands

Scripts, CI jobs and IDEs that call `pre-commit` and parse its output must keep working when snp takes over. So snp ships one binary that decides at start-up which tool it is, from the name it was started under (`argv[0]`). There is no environment variable that overrides it.

```mermaid
flowchart LR
    A["snp run"] --> D{"argv[0] name<br>is pre-commit?"}
    B["pre-commit run<br>through the alias"] --> D
    H["hook script<br>runs its embedded path"] --> D
    D -->|no| S["snp brand"]
    D -->|yes| P["compat brand"]
    S --> E["shared engine, cache, extensions"]
    P --> E
```

| | snp brand | compat brand |
|---|---|---|
| Started as | `snp` (any name other than `pre-commit`) | `pre-commit`: a symlink, hard link or copy of snp |
| Messages | pre-commit's layout and texts, with `snp` where a text names the tool | byte-identical to pre-commit 4.7.0, apart from cache paths, the crash-log body and registered divergences |
| `--version` | `snp` and its own version | `pre-commit 4.7.0` |
| Commands and flags | pre-commit's, plus `doctor`, `list`, `cache`, `config`, `migrate`, `self`, `completions`, `--jobs`, `--group`, … | exactly pre-commit's 16 commands and their flags; snp-only ones fail with pre-commit's own errors |
| Config file lookup | `.snp.yaml`, `.snp.yml`, then `.pre-commit-config.yaml` | `.pre-commit-config.yaml` first |
| Crash log | `snp.log` | `pre-commit.log` |
| Extension keys, `SNP_*` variables | work | work the same |
| Cache | snp's own ([The store](#the-store)) | the same |

Detection compares the base name of `argv[0]` with `pre-commit`: exactly on Unix, case-insensitively and without `.exe` on Windows. For this decision snp never asks the OS for its own path, because Linux resolves symlinks and that would hide the alias.

The brand also lives on in hook scripts: `pre-commit install` through the alias embeds the alias path, so every commit keeps the compat brand, while `snp install` embeds an `snp` path. You create the alias with `snp self alias install` (see [Installation](Installation)).

## The run pipeline

When you run `git commit`, git starts `.git/hooks/pre-commit`, a small POSIX `sh` script written by `snp install`. It executes `snp hook-impl`, which runs the same pipeline as `snp run`:

```mermaid
flowchart TD
    A["git commit"] --> B[".git/hooks/pre-commit"]
    B --> C["snp hook-impl"]
    C --> D["Find repo and config"]
    D --> E["Recovery scan, preflight"]
    E --> F["Stash unstaged changes"]
    subgraph stashed ["While your unstaged work is stashed"]
        G["Resolve hooks"] --> H["Select hooks"]
        H --> I["Install environments"]
        I --> J["Select and classify files"]
        J --> K["Run hooks"]
        K --> L["Report in config order"]
        L --> M["stage_fixed staging"]
    end
    F --> G
    M --> N["Restore unstaged changes"]
    N --> O["Exit code"]
```

| Stage | What happens |
|---|---|
| Hook script | Finds snp: `$SNP_BIN`, then the path embedded at install time, then `snp` on `PATH`, then `pre-commit` on `PATH`. |
| `hook-impl` | Runs a chained `<type>.legacy` hook first (git-lfs, for example), then honours the `SNP=0` kill switch, which skips snp's hooks. |
| Find repo and config | One combined `git rev-parse`; picks the config file. The config is read on a helper thread while the first git queries run. |
| Recovery scan, preflight | Reports stashes of interrupted runs; stops on unmerged files or an unstaged config, as pre-commit does. |
| Stash | Saves your unstaged changes and checks out the staged content (next section). |
| Resolve hooks | Clones missing repositories (eligible ones prefetched in the background), merges each hook with its manifest entry, decides the native fast path. |
| Select hooks | By hook id, stage and `--group`; `SKIP` and `skip`/`only` conditions mark hooks `Skipped`. |
| Install environments | Builds missing environments in the cache; distinct ones in parallel, messages still in config order. |
| Select and classify files | Takes the file list for the mode and tags files with file-identify types, lazily. |
| Run hooks | One after another by default; with `priority`, the hooks of one bucket run concurrently on one job pool. |
| Report | Status lines and failure blocks in config order. stdout matches pre-commit's; snp-only notes go to stderr. |
| Restore and exit | `stage_fixed` staging, stash restore, then exit code 0 or 1 (or the error's own code). |

With `--all-files` or `--files` nothing is stashed. The restore runs on every exit path: when a hook fails, when you press <kbd>Ctrl</kbd>+<kbd>C</kbd>, and even after an internal error. The exact 21-step sequence is §3.1 of [ARCHITECTURE.md](https://github.com/grok-rs/snp/blob/main/docs/ARCHITECTURE.md).

<details><summary><b>The hook script's search for snp (excerpt)</b></summary>

```sh
if [ -n "${SNP_BIN:-}" ] && [ -x "$SNP_BIN" ]; then
    exec "$SNP_BIN" "$@"
elif [ -x "$SNP_EXE" ]; then
    exec "$SNP_EXE" "$@"
elif command -v snp > /dev/null 2>&1; then
    exec snp "$@"
elif command -v pre-commit > /dev/null 2>&1; then
    exec pre-commit "$@"
fi
```

`SNP_EXE` is the path snp was run by, or the `PATH` entry for the same file; it is never canonicalised to a versioned install directory, so upgrades keep commits working, including in GUI clients with a minimal `PATH`. The script is LF-only on every OS and written atomically. If no binary is found it prints `` `snp` not found.  Did you forget to activate your virtualenv? `` and fails the commit, unless `SNP=0` is set.

</details>

### Choosing and classifying files

| Mode | File list |
|---|---|
| `git commit` (the default) | the staged files (`git diff --staged --name-only`) |
| `--all-files` | every tracked file (`git ls-files`) |
| `--files a b` | the files you name |
| `--from-ref A --to-ref B` | the files changed between the two refs |
| during a merge | the conflicting files |

Each hook then filters that list: the config's and the hook's `files`/`exclude` regexes with Python's `re` semantics (snp has its own CPython 3.12-compatible parser), then `types`, `types_or` and `exclude_types`, three bitset operations over [file-identify](https://github.com/grok-rs/file-identify) tags (identify 2.6.20's tables).

Tags are computed in tiers, and a hook pays only for the tiers its filter needs:

| Tier | Cost | Tags |
|---|---|---|
| name | no I/O | from the file name: `python`, `yaml`, … |
| stat | one `lstat` | `file`, `directory`, `symlink`, `executable`, … |
| head | one open and read | `text`/`binary`, and interpreter tags from a shebang |

A file deleted by an earlier hook is skipped instead of crashing the run, and non-UTF-8 file names travel as raw bytes (pre-commit exits 3 on both: D-CRASH-08, D-CRASH-12).

### Work snp skips, exactly

pre-commit reports `files were modified by this hook` when the output of `git diff` changes across a hook. snp keeps that rule but avoids most of the `git diff` calls, and does the same for other repeated work. Every shortcut has a soundness argument and a test against the plain path; any doubt falls back to the plain path.

| Instead of | snp | Safety net |
|---|---|---|
| a `git diff` after every hook | compares a stat snapshot of every tracked file and every `git diff` input (index, git config, attributes); files touched in the last 2 s are content-hashed | 10 000-iteration randomized test against real `git diff`; `SNP_DIFF_MODE=git` |
| a `git diff` after a read-only native hook | skips it: these hooks (`check-*`, pygrep, fail, meta, …) write nothing | used only for snp's in-process hooks, never for a hook process |
| a `git diff` before the first hook | when every hook runs in process, one at a time and without `stage_fixed`, takes it only when the first native hook is about to write (ADR-132) | any other run takes it before the first hook, as before |
| a `git diff` after every hook where the stat snapshot is not used | proves from git's index, with one `lstat` per entry, that `git diff` would print nothing, by the same rules git applies (ADR-134) | Unix and allow-listed filesystems only; anything not proven (a racily clean entry, fsmonitor, a sparse index, …) takes the real `git diff` |
| reading a file again for every native hook | keeps its contents for the next in-process hooks; every reuse is checked with one `statx` (device, inode, size, times), and a file changed in the last 2 s is not kept (ADR-131) | Unix and allow-listed filesystems only; dropped before any hook process runs |
| a Python venv for pre-commit-hooks hooks | runs native Rust ports with identical output | per-epoch golden tests and CI parity gates; a hook that fails a gate runs in Python |
| reading every file to tag it | computes only the tag tiers a filter needs | property test against full identification |
| loading the config after the git queries | loads it during them | used only for the exact file the run picks; an unstaged config stops the run first |

The stat snapshot is used only on Unix, on allow-listed local filesystems (ext4, xfs, btrfs, apfs, …) and up to 16 384 tracked files; above that, the index proof above can still skip a hook's `git diff`. Windows, network and FUSE filesystems always run the real `git diff`. For measured results, see [Performance](Performance).

## The stash guard

A commit checks only what you staged, so the changes you have not staged must be out of the hooks' way and come back afterwards. snp follows pre-commit's algorithm and messages, and adds durability, a journal, a lock, signal safety and a narrower checkout. This is the code that holds the only copy of your unstaged work.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/stash-guard-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/stash-guard-light.svg">
  <img alt="Six steps: lock the worktree, save unstaged edits to a durable patch, check out only those files, run hooks, re-apply the patch, unlock; if snp is killed, the next run prints the restore command." src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/stash-guard-light.svg" width="880">
</picture>
</p>

### Step by step

1. **Lock the worktree.** snp takes `<git dir>/snp-stash.lock` (each linked worktree has its own). If another run holds it, snp prints `snp: waiting for another snp run in this worktree…` on stderr once and waits up to 60 s (`SNP_STASH_LOCK_TIMEOUT`, at most 1 h) before failing. A hook that itself runs snp skips the lock: it inherits the lock's random token in `_SNP_STASH_LOCK`, which counts only while the lock is really held.
2. **Open a journal.** Right before the first change to your worktree, snp creates a journal in `<cache>/patches/` and a pointer to it in the git directory, so any snp can find it later, even one using another cache (a GUI client, for example). Each state is written *before* the git command it describes.
3. **Set intent-to-add files aside.** Files added with `git add -N` are recorded in the journal, then removed from the index with `git rm --cached`, as pre-commit does.
4. **Save the patch.** `git write-tree` records the index, and `git diff-index --binary` streams your unstaged changes into a new file `patches/patch<secs>-<pid>` (mode 0600, never overwriting another run's patch). No changes means nothing to stash. On git older than 2.19, a non-empty stash is refused at this point, before anything changes.
5. **Make it durable, then re-check.** The patch, journal and pointer are flushed to disk, and while that runs snp lists the patch's files (`git apply --numstat -z`) from the written patch; on Linux a large patch is already being written back to disk while git still prints it, so the final flush has only the tail left (ADR-117). snp then checks that nothing changed in the meantime: with stat stamps where they can prove it (Linux), otherwise with a second `diff-index` compared byte for byte. If an editor autosave landed in between, snp rewrites the patch (at most 3 times; then the run stops without changing anything). A full disk also stops the run here, before your worktree is touched. Only then do you see pre-commit's own `[WARNING] Unstaged files detected.` and `[INFO] Stashing unstaged files to <path>.`
6. **Check out only the patch's files.** `git -c submodule.recurse=0 checkout --pathspec-from-file=- --pathspec-file-nul` resets exactly the files the patch holds, one `:(literal)` pathspec each (git older than 2.25 gets the same pathspecs as arguments, in chunks of at most 24 KiB). pre-commit's `git checkout -- .` rewrites every file that looks modified and loses changes `git diff` cannot see (hidden by a clean filter, or in an `--assume-unchanged` file); snp leaves them alone (D-DATA-19). Right after the checkout, pre-commit takes a `git diff` as the baseline for the first hook. Where the stat snapshot is used, snp skips that diff when the snapshot proves it empty: the checkout rewrote only the files `diff-index` had found changed, and no attributes file converts their content (ADR-119, ADR-133). Otherwise it runs the real diff.
7. **Run the hooks** on the staged content. With `stage_fixed`, accepted fixes are staged afterwards (journaled first).
8. **Restore.** `git apply --whitespace=nowarn <patch>`, retried with `core.autocrlf=false`. These git commands run in their own process group and are never signalled, so a second <kbd>Ctrl</kbd>+<kbd>C</kbd> cannot interrupt them. On success you see `[INFO] Restored changes from <patch>.`, intent-to-add files are re-added, the journal and pointer are deleted and the lock is released. The patch file stays, as with pre-commit, until `snp gc` prunes it after 30 days.
9. **Roll back on conflict.** If a hook fixed the same lines you changed, the patch no longer applies. snp prints pre-commit's `[WARNING] Stashed changes conflicted with hook auto-fixes... Rolling back fixes...`, checks out the patch's files plus every file `git diff` shows changed, and applies again.
10. **Never drop it.** If even that fails, the patch, journal and pointer are kept forever and stderr names the patch: `[ERROR] Your unstaged changes are saved in <patch>; restore them with: git apply --whitespace=nowarn <patch>`.

### Crashes, signals and recovery

| Event | What happens to your unstaged work |
|---|---|
| a hook fails, or snp hits an error | restored before snp exits |
| <kbd>Ctrl</kbd>+<kbd>C</kbd>, `SIGTERM`, `SIGHUP` | hooks are stopped, then the stash is restored, then snp exits (130) or dies by the same signal (143/129); pre-commit does not restore on `SIGTERM`/`SIGHUP` (D-DATA-02) |
| a bug panics inside snp | restored first, then `An unexpected error has occurred: PanicException: …` and exit 3 |
| `kill -9`, power loss, closing a Windows console | nothing can run, but the durable patch, journal and pointer stay on disk for the next run |

After an interrupted run, every later run in that worktree prints on stderr where your changes are and how to restore them (shortened here; snp fills in the real paths):

```text
snp: an earlier run was interrupted before it restored your unstaged changes; they are saved in <patch> (index tree <tree>). Restore with: git apply --whitespace=nowarn <patch>; if git apply reports that the patch does not apply, …
snp: this notice repeats until those changes are back in the worktree; to dismiss it and keep the patch, run: snp doctor --fix --stash
```

> [!IMPORTANT]
> snp never applies the patch by itself, because you may have kept working. The printed command is all-or-nothing: it never overwrites a hook's fix or work you did after the crash.

Once you have run the command, the next run sees that the changes are back, says so once and retires the notice. Whether a run is still alive is decided by the worktree lock, never by a process id (ids are reused). The commands around it:

| Command | Effect |
|---|---|
| `snp doctor` | lists interrupted stashes (`ok    stash: no unrestored stash` when there are none) |
| `snp doctor --stash` | checks each interrupted stash against the worktree |
| `snp doctor --fix --stash` | dismisses the notices and keeps the patches; `snp gc` removes them 30 days later |

More help: [Troubleshooting](Troubleshooting) and the canonical [troubleshooting page](https://github.com/grok-rs/snp/blob/main/docs/user/troubleshooting.md).

## The store

snp keeps clones, hook environments, toolchains and stash patches in its own cache, the store. It never reads or writes pre-commit's cache, so both tools can live side by side.

| Priority | Location |
|---:|---|
| 1 | `$SNP_HOME` |
| 2 | `$XDG_CACHE_HOME/snp` (on every OS) |
| 3 | `~/.cache/snp` on Linux and macOS, `%USERPROFILE%\.cache\snp` on Windows |

`PRE_COMMIT_HOME` never moves it. If the path resolves to pre-commit's cache, snp refuses with `snp refuses to use pre-commit's cache directory <path>; set SNP_HOME to another directory`. `snp cache dir` prints the location and `snp cache size` its size.

```text
~/.cache/snp/                  0700, created only when something must be written
├─ README
├─ store-v1.json               format and absolute path (detects a moved cache)
├─ .lock                       shared by runs, exclusive for gc and clean
├─ snp.log                     last crash log (pre-commit.log under the alias)
├─ repos-v1/<key>/             one per (repo, rev, additional_dependencies)
│  ├─ .snp-repo.json           commit marker, written last
│  ├─ src/                     the clone, detached at rev
│  └─ envs/<lang>-<version>/   environments; .snp-install-state.json written last
├─ keys-v1/                    markers that keep "Initializing"/"Installing" lines identical to pre-commit's
├─ configs-v1/                 configs that used this cache (for gc)
├─ tools-v1/<tool>/<version>/  shared toolchains: uv, node, go, rustup, rbenv/ruby-build
├─ cache-v1/                   git-version and probe facts; uv, go, npm caches
├─ patches/                    stash patches and run journals
├─ spill/                      unnamed temporary files for large hook output
├─ scratch/                    clones and extractions in progress
└─ trash/                      retired directories waiting for deletion
```

**No database.** pre-commit tracks its cache in a SQLite file; snp uses directories named by a hash and a marker file written last. A `<key>` is the first 32 hex digits of a blake3 hash over the repository, the rev and the dependency list. A clone is built in `scratch/` and renamed into place, so a `kill -9` leaves only a scratch directory (swept after an hour), never an entry that looks complete but is not.

- **One prefix per dependency list.** Installers modify their prefix, so every distinct `additional_dependencies` list gets its own key, cloned locally from the base clone (hard links, no network).
- **Local repositories by absolute path.** `repo: ../tools` is keyed by its canonical absolute path, so two projects never share one entry by accident (pre-commit's do: D-DATA-08).

| Lock | Held by | Why |
|---|---|---|
| `.lock`, shared | every run from its first use of a repository until exit | gc can never delete a repository in use |
| `.lock`, exclusive | `gc`, `clean` | — |
| `repos-v1/<key>.lock` | a clone or environment install | different repositories install in parallel |
| `tools-v1/<tool>.lock` | a toolchain download | one download per tool and version |
| `<git dir>/snp-stash.lock` | the stash guard | two commits in one worktree never stash over each other |

When a run has to wait for a cache lock, it prints `[INFO] Locking snp directory` once.

- **`snp gc`** (or `snp cache gc`) marks the repositories still used by the configs in `configs-v1/`, moves the rest to `trash/` and deletes them, then sweeps leftovers, unused toolchains and restored stash patches older than 30 days. A patch named by an unrestored journal is never removed.
- **`snp clean`** (or `snp cache clean`) removes snp's whole cache except run journals, unrestored stash patches, patches less than an hour old, `.lock` and files snp did not create, and always prints `Cleaned <path>.`. Neither command touches `~/.pre-commit` or pre-commit's cache (D-STORE-02).

## Processes

snp uses plain threads, no async runtime: scoped threads, one global job pool for hook processes, and separate limiters for downloads and environment installs, so installs never starve hooks.

### Sequential by default, buckets on request

Without extension keys, hooks run one after another in config order, exactly as in pre-commit; parallelism happens only inside one hook, across its file partitions. With the `priority` key, hooks of equal priority form a bucket that runs concurrently, a bucket finishes before the next starts, and the output still appears in config order. See [Extensions](Extensions).

### One job pool, pre-commit's partitions

```mermaid
flowchart LR
    A["Files for one hook"] --> B["Shuffle like pre-commit"]
    B --> C["Split by command length"]
    C --> D["Partitions on the job pool"]
    D --> E["Outputs joined in order"]
```

- **Same partitions as pre-commit.** Where pre-commit shuffles a file list (not for `require_serial` hooks), snp uses Python's exact algorithm and seed, then splits by the same command-line length budget. The pool size never changes argv or output, and native hooks get the partitions their Python versions would get.
- **One pool bounds everything.** Its permits limit all running hook processes and native partitions together. The size is `-j`/`SNP_JOBS`, otherwise the CPU count with cgroup quotas applied (a 2-CPU container on a 64-core host runs 2 hooks at once, not 64), clamped to the open-file limit.
- **Results** are joined in partition order; the hook's exit code is the largest one by absolute value, the first if tied.

### How a hook process starts

| Aspect | Rule |
|---|---|
| Command | the resolved absolute executable with an argv list, never a shell |
| stdin | an empty pipe (`use_stdin`: a copy of git's hook input; `interactive`: the terminal) |
| stdout and stderr | one shared pipe, so their order is kept; with `--color` on Unix, one pty per partition |
| Memory | captured output shares one 64 MiB budget (`SNP_OUTPUT_BUDGET`); beyond it, output spills to an unnamed temporary file |
| Process group | snp's own, so a terminal <kbd>Ctrl</kbd>+<kbd>C</kbd> reaches hooks as with pre-commit; a separate group for hooks with `timeout` and for the stash's git commands |

### Timeouts and signals

| Event | What snp does | Exit |
|---|---|---:|
| `timeout` expires | `SIGTERM` to the hook's process group, `SIGKILL` 2 s later; the hook fails with `- hook timed out after <d>` | 1 |
| <kbd>Ctrl</kbd>+<kbd>C</kbd> in the terminal | hooks already got `SIGINT` from the kernel and are not signalled twice; no new hook starts; leftovers are killed after 2 s (`SNP_KILL_GRACE`); stash restored | 130 |
| `SIGINT` sent to snp alone (an IDE or CI cancel) | forwarded to every running hook, then as above | 130 |
| `SIGTERM`, `SIGHUP` | forwarded when another process sent them; stash restored; snp dies by the same signal | 143, 129 |
| another <kbd>Ctrl</kbd>+<kbd>C</kbd> during the restore | one stderr notice; the restore's git commands never receive it | — |

Before restoring, snp kills what cancelled hooks left behind: on Linux it is a child subreaper, on Windows hooks run in a job object. On macOS a process that escaped its hook (a formatter started by a shell entry, say) cannot be found and may still write after the restore: a documented residual risk (D-DATA-02). The patch is kept, so your work stays recoverable.

### Interactive hooks

A hook with `interactive: true` talks to your terminal directly: its stdin is the terminal (or `/dev/tty`; `CONIN$` on Windows) and its output is never captured. It stays in snp's foreground process group, so prompts are never stopped by the terminal, and it runs alone. snp prints `<name>....(interactive)` before it starts. Without a usable terminal, or with `SNP_NO_TTY=1`, the hook runs like any other.

## The crates

snp is one Cargo workspace of 26 crates plus `xtask` (build-time tasks); the fuzz targets live in a separate `fuzz/` crate. Every compile-heavy dependency lives in exactly one crate (`regex` in snp-pyre, `ureq`/`rustls`/`tar`/`zip` in snp-net), so they compile in parallel and editing another crate never rebuilds them.

```mermaid
flowchart TB
    subgraph L1 ["Entry point"]
        n_bin["snp binary"]
    end
    subgraph L2 ["Orchestration"]
        n_run["snp-run"]
        n_cmd["snp-cmd · snp-migrate"]
        n_repo["snp-repo"]
    end
    subgraph L3 ["Domain"]
        n_config["snp-config"]
        n_stash["snp-stash"]
        n_store["snp-store"]
        n_files["snp-files"]
        n_hooks["snp-hooks · snp-hooks-data"]
        n_lang["snp-lang"]
    end
    subgraph L4 ["Platform and Python"]
        n_py["snp-pycompat · snp-pyre<br>snp-yaml · snp-pyparsers"]
        n_cli["snp-argparse · snp-cli"]
        n_git["snp-git"]
        n_proc["snp-proc · snp-os · snp-net"]
        n_core["snp-core"]
    end
    L1 --> L2
    L2 --> L3
    L3 --> L4
```

Arrows point from a layer to the layer it builds on (it may also use any layer further down); no crate depends on a layer above its own. The three test-tooling crates are left out. `cargo xtask check-dag` enforces the exact dependency list (ARCHITECTURE §1.2) in CI. snp also builds on two sibling crates: [cfgv-rs](https://github.com/grok-rs/cfgv-rs) (config validation) and [file-identify](https://github.com/grok-rs/file-identify) (file type tags).

The bottom layer re-implements the parts of Python that show in pre-commit's output: CPython 3.12's `re` grammar, CPython 3.13's argparse texts, PyYAML, `shlex`, path handling and the random shuffle of file lists. The CLI is an argparse port driven by static tables; clap is not linked into the binary.

<details><summary><b>All 26 crates, one line each</b></summary>

| Crate | Layer | What it does |
|---|---|---|
| `snp` | Entry point | the binary: brand from `argv[0]`, parse, dispatch, error envelope, crash log, top-level guard |
| `snp-run` | Orchestration | run pipeline, scheduler, output renderer, `hook-impl`, meta hooks, `try-repo`, `install-hooks`, `list` |
| `snp-cmd` | Orchestration | `install`/`uninstall`, `autoupdate`, `gc`/`clean`, `validate-*`, `doctor`, `self`, `cache`, `config` and other commands |
| `snp-migrate` | Orchestration | `snp migrate lefthook`, `builtin` and `upstream` converters |
| `snp-repo` | Orchestration | hook resolution, clones, fast-path decisions, environment install orchestration |
| `snp-config` | Domain | config schemas (cfgv), typed model, merging, extension keys, local overlay, `migrate-config` |
| `snp-stash` | Domain | the stash guard and the stat-based change detection |
| `snp-store` | Domain | cache location, layout, keys, markers, locks, gc/clean core |
| `snp-files` | Domain | the file table (one arena, lazy tag tiers), classifier, hook filters |
| `snp-hooks` | Domain | native hooks: pygrep, fail, hazmat, the pre-commit-hooks ports, `repo: builtin` |
| `snp-hooks-data` | Domain | generated data: pre-commit-hooks tag profiles, manifests, verified blob table |
| `snp-lang` | Domain | the `Language` trait and the 21 language backends |
| `snp-pycompat` | Platform and Python | Python standard-library semantics: `shlex`, `os.path`, the MT19937 shuffle, `repr`, text width |
| `snp-pyre` | Platform and Python | Python `re` front end (CPython 3.12), two regex engines, fast paths, cache |
| `snp-yaml` | Platform and Python | PyYAML `SafeLoader`/`SafeDumper` compatibility over libyaml-safer |
| `snp-pyparsers` | Platform and Python | CPython-compatible JSON, YAML, TOML and XML checks, difflib, INI |
| `snp-argparse` | Platform and Python | argparse-compatible parser, help formatter and textwrap port |
| `snp-cli` | Platform and Python | pre-commit's and snp's command tables with verbatim help texts |
| `snp-core` | Platform and Python | shared vocabulary, immutable environment snapshot, cancellation, errors, the printer |
| `snp-os` | Platform and Python | durable file operations, file locks, terminal and colour, home and realpath |
| `snp-proc` | Platform and Python | process spawning (pipe and pty), signals, job pool, xargs, executable lookup, timeouts |
| `snp-git` | Platform and Python | every git invocation, behind a seam that tests can script |
| `snp-net` | Platform and Python | verified downloads, safe archive extraction; the only crate that touches the network |
| `snp-difftest` | Tooling, not shipped | differential test harness against the pre-commit oracles |
| `snp-testkit` | Tooling, tests only | hermetic test environment, git fixture builder |
| `snp-probe` | Tooling, tests only | a cross-platform probe hook used by tests |

</details>

## Safety engineering

snp's design rests on a list of invariants, each with an owner, a mechanism and a test family; weakening one needs a new architecture decision. The ones you benefit from most:

| Promise | How | Checked by |
|---|---|---|
| no `unsafe` code | `unsafe_code = "forbid"` in every crate | `cargo xtask check-unsafe` in CI |
| no panic reachable from input | strict lint set, bounded recursion | fuzzing |
| your unstaged work survives any single failure | durable, re-verified patch, journal, lock, restore on every exit path | fault-injection, `kill -9`, signal and disk-full matrices |
| fail closed | no error path exits 0 unless every selected hook ran and passed | property tests over injected faults |
| parity by default | every difference from pre-commit 4.7.0 is registered | differential tests |
| untrusted input never reaches a shell | argv-only spawning, validated names and archives | a security test suite |
| downloaded bytes are verified before use | TLS plus sha256 | checksum-mismatch tests |
| crash-consistent files in the cache | marker written last; write, fsync, rename | the `kill -9` matrix |
| deterministic output | config-order printer | `--jobs 1` and `--jobs 32` print the same bytes |

### No unsafe code

Every snp crate forbids `unsafe`, without exception. `cargo xtask check-unsafe` also scans `crates/`, `xtask/`, `fuzz/` and `proofs/` for `unsafe` blocks, `extern` blocks, unsafe attributes and any attribute that relaxes the lint. Platform features come from safe APIs of audited dependencies (`rustix`, `signal-hook`, `ctrlc`, `winapi-util`, `process-wrap`). Where that is impossible, snp accepts a registered divergence instead: a Windows junction is tagged `symlink`, for example (D-PLAT-12).

### No panics on any input

Clippy denies `unwrap`, `expect`, `panic!`, slice indexing, unchecked arithmetic and the standard-library calls that can panic; recursion on input is bounded (YAML depth 512, regex nesting 484). As a last line of defence, release builds unwind: a panic restores the stash first, then prints `An unexpected error has occurred: PanicException: …`, writes a crash log and exits 3. Rust's panic exit code 101 never appears.

### Fuzzing

The [`fuzz/`](https://github.com/grok-rs/snp/tree/main/fuzz) crate has 60 cargo-fuzz targets: the YAML and config loaders, the regex engine, the argparse port, `shlex`, git output and pre-push parsers, archive extraction, the stash journal parser, the lefthook converter, and every native pre-commit-hooks hook on arbitrary bytes. Each must show no panic, no hang over 5 s and stay under 512 MB with 256 KiB thread stacks, in a short run per push and longer runs nightly.

### Differential tests against pre-commit

`snp-difftest` runs each scenario through snp and through real pre-commit 4.7.0 (two oracles, on CPython 3.12 and 3.13, built hash-locked, never taken from `PATH`), in both brands, at the same absolute path with fixed dates and CPU counts. It compares stdout, stderr and exit codes byte for byte, plus worktree bytes and modes, the index, refs, the stash list and config files.

Every known difference must be listed in the divergence register with its own scenario, and the run fails both on an unlisted difference and on a listed one that no longer reproduces. Curated scenarios run on every push, generated ones nightly. See [Compatibility](Compatibility).

### Machine-checked kernels

snp proves selected pure functions, called *kernels*, with [Verus](https://github.com/verus-lang/verus), directly on the source file that ships (ADR-095). Proof annotations are stripped by the compiler in every normal build, so they add no dependency. [Lean 4](https://lean-lang.org) proves theorems about models of the Python behaviour and of the stash protocol.

| Kernel | Crate | Proved |
|---|---|---|
| K1 xargs partition | snp-proc | no file is lost, duplicated or reordered, and every command line stays within its budget |
| K2 archive entry names | snp-net | an accepted name has no `..` component, no separator inside a component and no NUL byte, so the name alone cannot lead out of the target directory |
| K3 end-of-file-fixer | snp-hooks | only trailing line endings are ever removed; fixing twice changes nothing |
| K5 git `-z` output split | snp-pycompat, snp-git | the parsed records are exactly the NUL-separated records, in order |
| K6 end-of-file tail scan | snp-hooks | the decision matches K3's spec, reading only the end of the file |
| K7 stash pathspec lists | snp-git | the stash checks out exactly the patch's files; no empty path, which would select the whole tree, reaches git |
| K8 gc patch protection | snp-store | `gc` and `clean` never remove a patch an unrestored journal names |
| K3, K4 models (Lean) | snp-hooks, snp-pycompat | the end-of-file-fixer and `shlex.split` specs equal transliterations of the Python code |
| K9 stash protocol (Lean) | snp-stash | at model level: round trip, complete rollback, no silent loss, and a counterexample showing pre-commit's whole-tree checkout loses a filter-hidden change |

The Verus run (170 verified items, 39 registered mutants that must each fail) blocks every merge and every release (ADR-096); the Lean models are checked against CPython nightly and re-proved before each release. The work already paid off: Verus found that snp's partitioning accepted an over-long argument at the largest possible length limit, where Python raises an error, and the code now follows Python.

> [!NOTE]
> These proofs cover kernels, not snp as a whole. Each claim reads "kernel X satisfies spec Y": the specs themselves are trusted, the link from a Lean model to the Rust code is tested rather than proved, and I/O, git behaviour, concurrency, the regex engines and YAML are out of scope. [VERIFICATION.md](https://github.com/grok-rs/snp/blob/main/docs/VERIFICATION.md) lists what each kernel guarantees and what it does not.

### Verified downloads

pre-commit runs downloaded toolchains unverified (D-SEC-08); snp checks every byte before it is unpacked.

| Tool | Verified by |
|---|---|
| uv | a sha256 embedded in the snp release |
| Node.js | `SHASUMS256.txt` fetched over TLS |
| Go | the per-file sha256 in go.dev's release list, over TLS |
| rustup-init | its `.sha256` file over TLS; rustup then verifies the toolchains |
| rbenv, ruby-build | archives and sha256 embedded in snp |
| CPython | through uv, only when a version you asked for is missing |

A mismatch fails the install and names the URL, the expected and the actual digest. Archives are extracted in two passes that reject absolute paths, `..`, devices and links escaping the directory, and strip setuid bits. A plain `http://` mirror needs `SNP_ALLOW_INSECURE_MIRROR=1`, and even then the checksums still come over TLS.

### Contained deletion in the store

- Environment directory names are sanitised or hashed, so `language_version: ../../x` cannot point outside the cache (in pre-commit it can make the install step delete arbitrary directories: D-SEC-01).
- Every deletion goes through one function that stays inside a given directory (file-descriptor relative on Unix, no symlink following), and `gc`/`clean` first move directories to `trash/` instead of deleting in place.
- The cache is created with mode 0700; a world-writable one is refused, and running as root against a cache owned by another user needs `SNP_ALLOW_FOREIGN_STORE=1`.
- Patches and journals are created exclusively with mode 0600; spilled hook output lives in unnamed files that vanish if snp is killed.

### Crash logs

An unexpected error prints `An unexpected error has occurred: …` and `Check the log at <cache>/snp.log` (`pre-commit.log` under the alias), then exits 3. The log follows pre-commit's layout: a version block, then the error with its source chain, or a Rust backtrace for a panic. It is overwritten each time, never followed through a symlink, and never contains environment variables. `SNP_LOG=debug` adds a decision log on stderr that prints values only for an allow-list of variables, so it is safe to share.

## Further reading

- [ARCHITECTURE.md](https://github.com/grok-rs/snp/blob/main/docs/ARCHITECTURE.md): the authoritative design. Invariants (§0.2), crates (§1), run pipeline (§3), stash guard (§4), store (§5), signals (§10), security (§11), testing (§13).
- [DECISIONS.md](https://github.com/grok-rs/snp/blob/main/docs/DECISIONS.md): the architecture decision records, for example ADR-016, 067, 093 and 097 (stash), ADR-023 and 058 (brands), ADR-024 (store), ADR-065 (process control), ADR-095 and 096 (proofs).
- [COMPATIBILITY.md](https://github.com/grok-rs/snp/blob/main/docs/COMPATIBILITY.md): the parity contract, branding and the register of every deliberate divergence.
- [VERIFICATION.md](https://github.com/grok-rs/snp/blob/main/docs/VERIFICATION.md) and [proofs/README.md](https://github.com/grok-rs/snp/blob/main/proofs/README.md): what is proved, how, and how to run the proofs.
- In this wiki: [Compatibility](Compatibility), [Extensions](Extensions), [Performance](Performance), [Troubleshooting](Troubleshooting).

---
<p align="center"><a href="Performance">← Performance</a> · <a href="Home">Home</a> · <a href="Compatibility">Compatibility →</a></p>
