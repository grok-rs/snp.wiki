snp runs the hooks of [pre-commit-hooks](https://github.com/pre-commit/pre-commit-hooks) natively instead of building a Python environment for them, with the same output, file changes and exit codes. This page shows which hooks are covered, how snp decides, how to control it, and how `repo: builtin` drops the `rev` and the Python fallback altogether.

**On this page:** [What the fast path is](#what-the-fast-path-is) · [Which hooks run natively](#which-hooks-run-natively) · [How snp decides](#how-snp-decides) · [Controlling the fast path](#controlling-the-fast-path) · [`repo: builtin`](#repo-builtin) · [Switching with `snp migrate`](#switching-with-snp-migrate) · [How identity is proven](#how-identity-is-proven)

## What the fast path is

pre-commit-hooks is the most used hook repository. The first time pre-commit runs it, pre-commit clones the
repository, builds a virtualenv and `pip install`s the package; on every run, each hook then starts a Python
interpreter for every batch of files. snp skips all of that whenever its native port is verified identical for the
tag you pinned.

```mermaid
flowchart LR
    subgraph PC["pre-commit"]
        P1["git clone"] --> P2["create virtualenv"] --> P3["pip install"] --> P4["Python per batch"]
    end
    subgraph SN["snp, known tag"]
        S1["embedded manifest"] --> S2["native Rust hook"]
    end
```

You change nothing in your config: the fast path is on by default (`fast_path: auto`), and a config that uses it stays
a plain pre-commit config.

What stays the same:

- **Output, file modifications and exit codes** are those of the Python hook, byte for byte.
- **The cold-run transcript.** The `Initializing environment` and `Installing environment` lines print exactly when
  pre-commit would print them, even though nothing is installed. On a fresh cache, pre-commit 4.7.0 and snp print
  these same bytes (the D-PERF-03 differential test):

  ```text
  [INFO] Initializing environment for https://github.com/pre-commit/pre-commit-hooks.
  [INFO] Installing environment for https://github.com/pre-commit/pre-commit-hooks.
  [INFO] Once installed this environment will be reused.
  [INFO] This may take a few minutes...
  trim trailing whitespace.................................................Passed
  fix end of files.........................................................Passed
  check json...............................................................Passed
  ```

What differs is only what is on disk and what is spawned: for a known tag whose hooks all run natively, snp's cache
holds no clone and no virtualenv, nothing is fetched, and no Python process starts.

### What it buys you

The project's CI benchmark runs `run --all-files` on 960 files with 13 pre-commit-hooks hooks at v6.0.0. The cold run
deletes the cache before every run; every clone and Python install comes from local copies, so it measures
installation, not network time.

| Scenario | snp | pre-commit 4.7.0 | prek 0.5.10 |
|---|---:|---:|---:|
| Warm cache (B6) | 20.2 ms | 623 ms | 20.3 ms |
| Cold cache (B7) | 29.1 ms | 2,279 ms | 656 ms |

<sub>Median wall time, hyperfine, GitHub Actions ubuntu runner, 2026-11-20, commit `c20cc5e61c`. snp and prek
tie on the warm run, within 0.5 %. Every scenario, including those where snp is slower: [Performance](Performance).</sub>

## Which hooks run natively

The fast path covers the 16 tags of pre-commit-hooks from **v3.0.0 to v6.0.0** (v3.0.0, v3.0.1, v3.1.0, v3.2.0,
v3.3.0, v3.4.0, v4.0.0, v4.0.1, v4.1.0, v4.2.0, v4.3.0, v4.4.0, v4.5.0, v4.6.0, v5.0.0, v6.0.0). Older revisions run
the real Python hooks. snp knows how each hook behaves at each tag, so a pinned `v4.1.0` gets v4.1.0's behaviour and
messages, not v6.0.0's.

Every hook id has a native port except five that need CPython's own parser, plus a few versions shown in the
table. The last column says whether the id is also available as [`repo: builtin`](#repo-builtin).

| Hook id | What it does | Native | Builtin |
|---|---|---|---|
| **Whitespace and encoding** | | | |
| `trailing-whitespace` | trims trailing whitespace | ✅ | ✅ |
| `end-of-file-fixer` | makes a file empty or end in one newline | ✅ | ✅ |
| `mixed-line-ending` | replaces or checks mixed line endings | ✅ | ✅ |
| `fix-byte-order-marker` | removes a UTF-8 byte-order marker | ✅ | ✅ |
| `check-byte-order-marker` | forbids a UTF-8 byte-order marker; removed in v6.0.0 | ✅ | — |
| `fix-encoding-pragma` | adds a coding pragma; removed in v6.0.0 (use pyupgrade) | ✅ up to v4.5.0 | — |
| **Syntax** | | | |
| `check-json` | checks JSON syntax | ✅ | ✅ |
| `check-yaml` | checks YAML syntax | ✅ `auto` | ✅ |
| `check-toml` | checks TOML syntax | ✅ from v4.3.0, `auto` | ✅ |
| `check-xml` | checks XML syntax | ✅ `auto` | ✅ |
| `pretty-format-json` | formats JSON files | ✅ from v4.0.0 | ✅ |
| **Git and the repository** | | | |
| `check-added-large-files` | blocks giant files | ✅ | ✅ |
| `check-merge-conflict` | finds merge conflict markers | ✅ | ✅ |
| `check-case-conflict` | names that clash on case-insensitive file systems | ✅ | ✅ |
| `no-commit-to-branch` | blocks commits to protected branches | ✅ | ✅ |
| `forbid-new-submodules` | blocks new submodules | ✅ | ✅ |
| `forbid-submodules` | forbids any submodule (`language: fail`) | ✅ | ✅ |
| `check-illegal-windows-names` | rejects names Windows cannot store (`language: fail`) | ✅ | ✅ |
| `check-symlinks` | finds broken symlinks | ✅ | ✅ |
| `destroyed-symlinks` | finds symlinks turned into plain files | ✅ | ✅ |
| `check-executables-have-shebangs` | executables need a shebang | ✅ | ✅ |
| `check-shebang-scripts-are-executable` | scripts with a shebang must be executable | ✅ from v4.0.1 | ✅ |
| `check-vcs-permalinks` | links to VCS websites must be permalinks | ✅ | ✅ |
| **Secrets** | | | |
| `detect-private-key` | finds private keys | ✅ | ✅ |
| `detect-aws-credentials` | finds your AWS credentials | ✅ `auto` | ✅ |
| **Sorting and naming** | | | |
| `file-contents-sorter` | sorts the lines of the files you list | ✅ | ✅ |
| `requirements-txt-fixer` | sorts `requirements.txt` | ✅ from v3.1.0 | ✅ |
| `sort-simple-yaml` | sorts simple top-level YAML files | ✅ | ✅ |
| `name-tests-test` | checks that test files are named correctly | ✅ | ✅ |
| **Python source (needs CPython's parser)** | | | |
| `check-ast` | checks that files parse as Python | 🐍 | — |
| `check-builtin-literals` | literal syntax for empty builtin types | 🐍 | — |
| `check-docstring-first` | docstring before code | 🐍 | — |
| `debug-statements` | debugger imports and `breakpoint()` calls | 🐍 | — |
| `double-quote-string-fixer` | double-quoted strings to single quotes | 🐍 | — |

<sub>✅ native at every covered tag where the hook exists, unless the cell names a range · `auto`: native in the default
`auto` mode, delegated under `fast_path: exact` · 🐍 always runs the real Python hook · — no builtin. The v3.x
removal stubs `autopep8-wrapper`, `flake8` and `pyflakes`, which only print that they were removed, are native too.</sub>

## How snp decides

snp makes the decision per hook, before anything is installed. Every check must pass; at the first doubt, the hook
goes to the real Python implementation.

```mermaid
flowchart TD
    A["pre-commit-hooks hook"] --> B{"Fast path on?"}
    B -->|"off or excluded"| P["Run the real Python hook"]
    B -->|yes| C{"Code identified?"}
    C -->|"known tag"| D{"User override?"}
    C -->|"other rev, blobs verified"| D
    C -->|"no match"| P
    D -->|"entry, language, deps"| P
    D -->|no| E{"Port verified for tag?"}
    E -->|"no, or mode forbids"| P
    E -->|yes| F{"Arguments supported?"}
    F -->|no| P
    F -->|yes| N["Run natively"]
```

1. **Fast path on.** Not turned off by `fast_path: off`, `--no-fast-path` or `SNP_NO_FAST_PATH=1`, and the hook id is
   not in `fast_path_exclude`.
2. **Code identified.**
   - *Known tag:* `repo` is `github.com/pre-commit/pre-commit-hooks` (https, ssh or `git@github.com:` form, with or
     without `.git`) and `rev` is one of the 16 tags or its full 40-character commit, the form
     `pre-commit autoupdate --freeze` writes. snp uses its embedded copy of that tag's manifest: no clone, no
     network.
   - *Anything else* (a branch, a short SHA, an unknown tag, a fork, a mirror): snp clones it as pre-commit would and
     runs a hook natively only if the blob ids of its module, and of every module it imports, match a verified
     upstream version.
3. **No user override.** Neither the hook nor your [local overlay](Configuration#local-overlay) sets `entry` or
   `language` (any value, even the manifest's), a non-empty `additional_dependencies`, or `interactive: true`.
4. **Port verified for that tag.** The hook's behaviour at that tag has a verified port, and the mode allows it (see
   [modes](#modes-auto-exact-off)).
5. **Arguments supported.** Your `args` are ones the port reproduces. Arguments Python would reject still get Python's
   exact error message natively; only an option the port cannot reproduce sends the hook to Python.

A hook that goes to Python is cloned and installed at the same step as under pre-commit, so the transcript does not
change. With a known tag, snp clones the repository only when at least one of its selected hooks needs Python.

> [!NOTE]
> A moved upstream tag cannot inject code: a known tag runs from the data embedded in snp, and for any other revision
> snp reads only the blob ids of the clone.

## Controlling the fast path

Three root keys control the fast path; this config spells out the two defaults and sends one hook to Python:

```yaml
fast_path: auto                  # default; or exact, or off
fast_path_exclude: [check-yaml]  # hook ids that never run natively
fast_path_coalesce: false        # default; see below
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: check-yaml           # runs in Python: excluded above
      - id: end-of-file-fixer    # runs natively
```

Under Python pre-commit these keys only cause its usual `Unexpected key(s)` warning.

### Modes: auto, exact, off

| Mode | What runs natively |
|---|---|
| `auto` (default) | Every verified port, including the four parser-based hooks once their CI parity gate has passed. |
| `exact` | Every verified port except the four parser-based hooks, which run in Python. |
| `off` | Nothing: every pre-commit-hooks hook runs in Python, as under pre-commit. |

The four parser-based hooks, `check-yaml`, `check-toml`, `check-xml` and `detect-aws-credentials`, rely on snp's
re-implementations of the Python libraries they use (ruamel.yaml, tomllib, expat, configparser). CI compares them with
the Python hooks on test-suite and real-world files ([numbers below](#how-identity-is-proven)): currently `check-yaml`,
`check-toml` and `check-xml` show no difference, and `detect-aws-credentials` differs only in the order it lists its
findings (Python iterates a set). Choose `exact` if even that matters to you.

`repo: builtin` hooks are always native: the modes, `fast_path_exclude`, `--no-fast-path` and `SNP_NO_FAST_PATH` do
not apply to them.

### Turning it off

| You want to… | Use |
|---|---|
| keep one hook in Python | `fast_path_exclude: [<hook id>]` |
| keep every hook in Python for this repository | `fast_path: off` |
| run once without the fast path | `snp run --no-fast-path` (also `snp try-repo`) |
| turn it off in an environment, or under the `pre-commit` alias | `SNP_NO_FAST_PATH=1` |

`--no-fast-path` and `SNP_NO_FAST_PATH=1` only narrow: they can turn the fast path off, never back on. `--no-fast-path` is an snp-only option, so under the `pre-commit` alias use the variable.

For machines that may later run offline, `snp install-hooks --with-fallback` also builds the Python environments that
native hooks would fall back to, so `SNP_NO_FAST_PATH=1` keeps working without a network.

### Partition coalescing

pre-commit splits a long file list into several command lines and runs the hook once per batch. snp's native hooks
split the list the same way, so anything that depends on the split reads the same: a footer printed once per batch, or
a crash that stops only the rest of its own batch.

`fast_path_coalesce: true` runs each native hook (fast path and `repo: builtin`) once over all its files. That is
faster on very large file sets, but output that depends on the split can then differ from pre-commit's. Leave it off
unless your file sets are huge and byte parity with pre-commit does not matter to you.

### Checking the decisions

`snp doctor --fast-path` adds one line per remote and builtin hook after the usual checks. In the five-builtin-hook
demo repository of this wiki:

```text
ok    fast path: trailing-whitespace: native (repo: builtin)
ok    fast path: end-of-file-fixer: native (repo: builtin)
ok    fast path: check-yaml: native (repo: builtin)
ok    fast path: check-added-large-files: native (repo: builtin)
ok    fast path: check-merge-conflict: native (repo: builtin)
0 problem(s): 0 error(s), 0 warning(s).
```

Each line reads `<hook id>: <decision> (<reason>)`. The ones you are most likely to see:

| Decision and reason | Meaning |
|---|---|
| `native (repo: builtin)` | a builtin hook: always native |
| `native (pre-commit-hooks <tag>, tier A, epoch <n>)` | native from the embedded data of a known tag |
| `native (language: fail (no environment))` | `forbid-submodules`, `check-illegal-windows-names`: nothing to install |
| `delegate (disabled by user)` | `fast_path: off`, `SNP_NO_FAST_PATH` or `fast_path_exclude` |
| ``delegate (user override (`entry`))`` | the hook or overlay sets `entry`, `language`, `additional_dependencies` or `interactive` |
| ``delegate (mode `exact` does not allow this hook)`` | a parser-based hook under `fast_path: exact` |
| `delegate (unsupported argument: …)` | an option the port does not reproduce |
| `undecided (not cloned yet: decided after the clone (tier B))` | not cloned yet, and not a known tag the fast path can use |
| `language (not a pre-commit-hooks hook)` | any other repository: runs as usual |

For the full story of a run, `SNP_LOG=debug snp run` logs every decision on stderr.

## `repo: builtin`

A pre-commit-hooks block still needs a `rev`, and any hook that delegates still needs Python. `repo: builtin` is snp's
own copy of the v6.0.0 hooks: no `rev`, no clone, never Python, with a few upstream bugs fixed.

```yaml
repos:
  - repo: builtin
    hooks:
      - id: trailing-whitespace
      - id: check-yaml
        args: [--allow-multiple-documents]
```

With only builtin hooks and `language: system` local hooks there is nothing to build: `snp install --install-hooks` prints just
`snp installed at .git/hooks/pre-commit`. Here the builtin `trailing-whitespace` stops a commit, fixes the file, and the
second commit passes:

<p align="center">
<img alt="Animated terminal: git commit is blocked by the builtin trailing-whitespace hook, which fixes notes.txt; after git add, the second commit passes every hook." src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/terminal-commit.svg" width="880">
</p>

> [!IMPORTANT]
> Python pre-commit rejects `repo: builtin`. Use it only when everyone who runs the hooks, CI and pre-commit.ci
> included, uses snp. Otherwise keep the pre-commit-hooks block: the fast path already runs it natively.

| | pre-commit-hooks block | `repo: builtin` |
|---|---|---|
| Valid for Python pre-commit | yes | no |
| `rev` | required | not allowed |
| Behaviour | exactly the tag you pin | v6.0.0, plus the fixes below |
| Clone and Python | none with a known tag, unless a hook delegates | never |
| Fast-path modes and exclusions | apply | do not apply: always native |
| Hook ids | every id of the tag you pin | 27 of the 34 ids of v6.0.0 |

### Rules

- **No `rev`.** snp refuses it: `Expected rev to be absent when repo is 'builtin', found rev: …`.
- **`entry` and `additional_dependencies` are not allowed**, and `language` must be absent or `system`.
- **Same ids, same defaults** as pre-commit-hooks v6.0.0: names, file types and default stages come from its
  manifest; `args`, `files`, `exclude`, `stages` and the other hook keys work as usual. `interactive: true` is
  refused, since builtin hooks start no process.
- **Seven ids have no builtin:** the five that need CPython's parser (`check-ast`, `check-builtin-literals`,
  `check-docstring-first`, `debug-statements`, `double-quote-string-fixer`) and the two that v6.0.0 removed
  (`check-byte-order-marker`, `fix-encoding-pragma`). Using one fails with
  `` `<id>` is not present in repository builtin. `` and a pointer to a pre-commit-hooks block, which can sit next to
  the builtin one:

```yaml
repos:
  - repo: builtin
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v6.0.0
    hooks:
      - id: check-ast          # needs CPython's parser: no builtin
```

### Fixes and extra flags

Every builtin accepts the upstream v6.0.0 options with the same messages and exit codes. On top of that:

| Builtin | Fixes and extras compared with v6.0.0 |
|---|---|
| `trailing-whitespace` | `--check`; a file whose name ends in `.` is no longer treated as Markdown by default |
| `end-of-file-fixer` | `--check`; a read-only file that needs no change passes |
| `mixed-line-ending` | `--check` reports what `--fix` would do |
| `fix-byte-order-marker` | `--check`; works on bytes, so invalid UTF-8 after the marker no longer crashes |
| `check-json` | a document nested deeper than CPython allows is reported instead of crashing |
| `check-added-large-files` | non-ASCII file names are checked; reports in input order; `--include-renames` also checks staged renames |
| `check-executables-have-shebangs` | file names are matched literally, not as globs; one message per path |
| `check-merge-conflict` | also checks during a conflicted cherry-pick or revert; `--diff3` also reports diff3 base markers |

`--check` reports the files a fixer would change without touching them:

```yaml
repos:
  - repo: builtin
    hooks:
      - id: end-of-file-fixer
        args: [--check]        # report, never modify
      - id: check-merge-conflict
        args: [--diff3]
```

## Switching with `snp migrate`

Two commands rewrite the config in place, keeping formatting, comments and key order. Both take `-c` for another
config file and are snp-only (the `pre-commit` alias does not accept them).

### To builtin

```sh
snp migrate builtin
```

Every pre-commit-hooks block whose hooks all have a builtin, and set no `entry`, `language` or
`additional_dependencies`, becomes `repo: builtin`. Its `rev` goes away and a `# was:` comment keeps the old URL and
rev. This block:

```yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: mixed-line-ending
        args: ['--fix=lf']
```

becomes:

```yaml
repos:
  # was: https://github.com/pre-commit/pre-commit-hooks@v4.5.0
  - repo: builtin
    hooks:
      - id: trailing-whitespace
      - id: mixed-line-ending
        args: ['--fix=lf']
```

snp prints `Configuration has been migrated.`, or `Configuration is already migrated.` when nothing changed. For each
block it leaves upstream it says why first, for example:

- `` pre-commit-hooks (line 2) not converted: debug-statements, double-quote-string-fixer have no builtin ``
- `` pre-commit-hooks (line 8) not converted: hook check-yaml sets `language` ``

> [!TIP]
> A block converts whole or not at all. To switch a block that mixes builtin ids with, say, `check-ast`, move
> `check-ast` into its own pre-commit-hooks block, then run `snp migrate builtin` again.

A converted block behaves like v6.0.0 with the [fixes above](#fixes-and-extra-flags), whatever `rev` it had; the
`# was:` comment is what lets you go back.

### Back to upstream

```sh
snp migrate upstream
```

Every `repo: builtin` block gets back the URL and rev from its `# was:` comment. Without one, snp writes
`https://github.com/pre-commit/pre-commit-hooks` at `v6.0.0`, the newest tag it knows, and leaves a `# was: builtin`
marker so that `snp migrate builtin` turns the block back into `repo: builtin`. `language: system` lines are removed,
because pre-commit would run such hooks as system commands. When `rev` sits right after `repo` (the layout pre-commit's own tools write),
the round trip restores your file byte for byte.

## How identity is proven

"Identical" is tested, not assumed:

- **Generated data.** The manifests, per-tag behaviour and verified blob ids of all 16 tags are generated from the
  upstream sources, not copied by hand.
- **Recorded from the Python hooks.** Each port is checked against outputs recorded by running the real hooks in
  pinned pre-commit-hooks virtualenvs on CPython 3.13, version by version, including tricky file names, crash paths,
  batch splitting, and the argparse help and error texts of every console script at every tag.
- **Parity gates for the parser-based hooks.** One file per run, from standard test suites and real repository files:

  | Hook | Corpus runs | Differences |
  |---|---:|---|
  | `check-yaml` | 5,040 | none |
  | `check-xml` | 3,843 | none |
  | `check-toml` | 1,095 | none |
  | `detect-aws-credentials` | 370 | 3, all in line order |

- **End to end.** A differential test runs pre-commit 4.7.0 and snp on the same repository from a cold cache and
  asserts identical stdout, stderr and exit code, and a different cache
  ([D-PERF-03](https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-perf-03)).
- **File names parsed like Python.** Each port parses its arguments plus the file names with the console script's own
  argparse rules, so a tracked file named `-x.py` behaves exactly as in Python.
- **A proof for the end-of-file kernel.** The core of `end-of-file-fixer` is formally verified, and the model behind
  the proof is compared nightly with pre-commit-hooks v6.0.0 itself
  ([How It Works](How-It-Works#machine-checked-kernels)).

Where the Python hook crashes, the port may pass instead: a read-only file that needs no change passes
`end-of-file-fixer` instead of crashing it, a registered divergence
([D-CRASH-23](https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-crash-23)). How the whole tool is
compared with pre-commit is on [Compatibility](Compatibility#how-parity-is-tested).

**Exhaustive details:** [configuration.md: the fast path](https://github.com/grok-rs/snp/blob/main/docs/user/configuration.md#the-fast-path) · [`repo: builtin`](https://github.com/grok-rs/snp/blob/main/docs/user/configuration.md#repo-builtin) · [`snp doctor`](https://github.com/grok-rs/snp/blob/main/docs/user/reference/cli.md#snp-doctor) · [`snp migrate builtin`](https://github.com/grok-rs/snp/blob/main/docs/user/reference/cli.md#snp-migrate-builtin) · [`snp migrate upstream`](https://github.com/grok-rs/snp/blob/main/docs/user/reference/cli.md#snp-migrate-upstream) · [environment variables](https://github.com/grok-rs/snp/blob/main/docs/user/reference/environment.md) · design in [ARCHITECTURE.md §7](https://github.com/grok-rs/snp/blob/main/docs/ARCHITECTURE.md#7-native-hooks-snp-hooks-and-the-pre-commit-hooks-fast-path)

---
<p align="center"><a href="Extensions">← Extensions</a> · <a href="Home">Home</a> · <a href="CI-Integration">CI Integration →</a></p>
