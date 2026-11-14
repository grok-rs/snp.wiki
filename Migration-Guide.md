**Move a repository, or a whole team, from pre-commit to snp without touching your config, and move back whenever you like.** Coming from prek or lefthook? Jump to [Coming from prek](#coming-from-prek) or [Coming from lefthook](#coming-from-lefthook).

**On this page:** [Why it is low-risk](#why-it-is-low-risk) · [Before and after](#before-and-after) · [Checklist](#checklist) · [Hook scripts](#what-snp-install-does-to-existing-hook-scripts) · [Templates and config hooks](#template-directories-and-config-hooks) · [The alias](#scripts-and-tools-that-call-pre-commit) · [Cache](#the-cache) · [git versions](#git-versions) · [CI](#ci) · [Team rollout](#rolling-out-to-a-team) · [Rollback](#rollback) · [From prek](#coming-from-prek) · [From lefthook](#coming-from-lefthook)

## Why it is low-risk

Your `.pre-commit-config.yaml` needs no change: snp reads it exactly as pre-commit 4.7.0 does. Only three things
change: which program git runs when it fires a hook, which program your scripts and CI call, and which cache directory
is used. You decide when each one changes, and you can undo each one.

| Guarantee | What it means for you |
|---|---|
| **Same config** | Nothing to convert. snp never writes snp-only syntax into `.pre-commit-config.yaml`; its `autoupdate` and `migrate-config` output is pre-commit's. |
| **Side by side** | Every install channel installs only `snp`. None creates a `pre-commit` executable, so your current pre-commit setup keeps working. |
| **Own cache** | snp builds hook environments in `~/.cache/snp` and never touches pre-commit's `~/.cache/pre-commit`. |
| **Nothing until you say so** | Installing snp changes nothing until you run `snp install` (or create the `pre-commit` alias). |
| **Reversible** | Every step can be undone: see [Rollback](#rollback). |

## Before and after

The hook script in `.git/hooks/` is the switch. `snp install` rewrites it to call snp. Tools that type `pre-commit`
keep reaching Python pre-commit until you create the alias. Dotted arrows are the old path, thick arrows the new one:

```mermaid
flowchart LR
    git["git commit"] --> hook["hook script"]
    hook -.->|"before"| py["Python pre-commit"]
    hook ==>|"after snp install"| snp["snp"]
    tools["Makefile, tox, IDE"] -.->|"pre-commit"| py
    tools ==>|"pre-commit alias"| snp
    py --> cfg[".pre-commit-config.yaml"]
    snp --> cfg
    py --> pc["~/.cache/pre-commit"]
    snp --> sc["~/.cache/snp"]
```

Both tools read the same `.pre-commit-config.yaml`; each keeps its own cache.

## Checklist

The short version, for one repository:

```sh
snp doctor                    # which tool does git run today for each hook type?
snp install --install-hooks   # switch this repository's hook scripts to snp
snp run --all-files           # run every hook on every file, as pre-commit run --all-files does
```

<p align="center">
<img alt="Animated terminal: snp doctor reports 0 problems, snp install --install-hooks writes .git/hooks/pre-commit, and snp run --all-files shows all 7 hooks Passed." src="https://raw.githubusercontent.com/wiki/grok-rs/snp/assets/terminal-quickstart.svg" width="880">
</p>

The full checklist, in order:

- [ ] **Install snp** and check it with `snp --version` (see [Installation](Installation)).
- [ ] **Inspect the repository:** `snp doctor` checks all ten hook types and shows, for each hook script present, which tool git runs today and whether commits keep working.
- [ ] **Switch the hook scripts:** `snp install --install-hooks`, or `snp doctor --fix` for every hook type pre-commit or prek had installed.
- [ ] **Template directory and config hooks:** `snp init-templatedir DIR` if you once ran `pre-commit init-templatedir DIR`, and re-point any `hook.pre-commit.*` config hooks ([details](#template-directories-and-config-hooks)).
- [ ] **Scripts and tools that call `pre-commit`:** call `snp` instead, or keep the name with `snp self alias install` ([details](#scripts-and-tools-that-call-pre-commit)).
- [ ] **CI:** use `grok-rs/snp-action@v1` instead of `pre-commit/action`, and **change every cache key** ([details](#ci)).
- [ ] **pre-commit.ci:** nothing to switch; keep the config valid for Python pre-commit while anyone still uses it.
- [ ] **Optional cleanup**, once every repository's hook scripts are switched: `pre-commit clean`, then `pipx uninstall pre-commit` (or however you installed it).
- [ ] **Rollback** stays possible at any time ([Rollback](#rollback)).

Switching the hook scripts comes in two flavours. `snp install --install-hooks` installs the default hook types (those of
`default_install_hook_types`, else `pre-commit`) and builds every hook environment now, so the first commit is fast.
`snp doctor --fix` switches **every** hook type that pre-commit or prek had installed, keeping their options
(`--config`, `--allow-missing-config`), then checks again.

> [!WARNING]
> Remove Python pre-commit only after switching the hook scripts in **every** repository. A hook script still written
> by pre-commit then fails with `` `pre-commit` not found. `` (the alias rescues this case only) or, for `pip --user`,
> system and project-venv installs, with `No module named pre_commit`. `snp doctor` reports such a script as an error,
> and `snp doctor --fix` repairs it.

## What `snp install` does to existing hook scripts

pre-commit refuses to overwrite a hook script it does not recognise and moves it to `<hook>.legacy` instead. snp does
the same for your own hooks, but it **recognises the scripts of pre-commit, prek and snp 1.x** and replaces them in
place, keeping their options. No `.legacy` chain is left behind that would run the old tool too.

```mermaid
flowchart TD
    start["snp install"] --> hp{"core.hooksPath set?"}
    hp -->|"yes"| refuse["Refuses, as pre-commit does"]
    hp -->|"no"| kind{"Existing hook script?"}
    kind -->|"none"| write["Writes snp's script"]
    kind -->|"pre-commit, prek, snp 1.x"| replace["Replaced in place, options kept"]
    kind -->|"your own hook"| legacy["Moved to .legacy"]
    legacy --> first["Your hook runs first"]
```

```text
$ snp install
Replaced hook script from pre-commit at .git/hooks/pre-commit (Python: /home/me/.local/pipx/venvs/pre-commit/bin/python)
snp installed at .git/hooks/pre-commit
```

- **Your own hook keeps working.** A user hook in `.legacy` keeps running first, exactly as with pre-commit
  ("migration mode").
- **Leftovers are cleaned up.** A `.legacy` file that is itself a manager script (left over by an earlier migration) is
  removed and reported: `Removed .git/hooks/pre-commit.legacy: it is a hook script from pre-commit, not a user hook`.
- **Other hook types are listed** when they still run another tool:
  ``Note: .git/hooks/pre-push still runs pre-commit; run `snp install -t pre-push` to switch it to snp``.
- **`core.hooksPath`** set (by husky, for example) makes `install` refuse exactly as pre-commit does; `snp doctor`
  names the setting and its origin.

The script snp writes is a small POSIX `sh` script (it also works under the BusyBox `ash` some Git GUIs bundle). It
embeds the absolute path of the `snp` it was installed with, on a stable path such as `~/.cargo/bin/snp` or
`/opt/homebrew/bin/snp`, so upgrades keep commits working and GUI clients with a minimal `PATH` still find snp.

If that path disappears, the script falls back to `snp` on `PATH`, then to a `pre-commit` on `PATH`, and only then
fails with `` `snp` not found.  Did you forget to activate your virtualenv? `` ([search order](Troubleshooting#the-hook-says-snp-is-not-found)).

## Template directories and config hooks

`pre-commit init-templatedir DIR` writes hook scripts into `DIR/hooks/` that **every future clone** copies. Overwrite
them with snp's:

```sh
snp init-templatedir ~/.git-template
```

Clones made earlier keep their copies: fix them per repository with `snp install` or `snp doctor --fix`. Template
scripts name `.pre-commit-config.yaml` unless you pass `-c`, because there is no repository to look in.

git 2.54 and newer also support hooks declared in the git configuration. pre-commit's documentation names them
`hook.pre-commit.<type>`; re-point them under the **same name**, so the entry is replaced instead of duplicated:

```sh
git config set --global hook.pre-commit.pre-commit.command 'snp hook-impl --hook-type pre-commit --'
```

To use config hooks instead of hook scripts in one repository, `snp install --git-config-hooks` writes entries of its
own, named `hook.snp-<type>`, into that repository's git config. `snp doctor` reports an error when one event has both
a config hook and a hooks-directory script that call a hook manager, because git would run both.

## Scripts and tools that call `pre-commit`

Makefiles, tox, nox, IDE settings and docs that call `pre-commit` keep calling Python pre-commit until you decide
otherwise. You have three options:

| Option | What to do | What you get |
|---|---|---|
| **Call `snp`** | replace `pre-commit` with `snp` | `snp run --all-files` accepts exactly the options of `pre-commit run --all-files` |
| **Keep the name** | `snp self alias install` | every `pre-commit …` that resolves to the alias runs snp in the compat brand: pre-commit 4.7.0 to the byte, snp-only commands and options rejected |
| **Python environments** | depend on `snp-cli` instead of `pre-commit` (tox, nox, `requirements-dev.txt`) and call `snp` | no Python pre-commit in the environment |

```text
$ snp self alias install
Created /home/me/.cargo/bin/pre-commit -> /home/me/.cargo/bin/snp
$ snp self alias status
pre-commit -> /home/me/.cargo/bin/pre-commit (snp alias (this snp))
```

- **Hooks that call pre-commit.** `entry: pre-commit hazmat …` works without any `pre-commit` executable (snp runs
  `hazmat` natively); other `entry: pre-commit …` hooks need the alias, exactly as they need Python pre-commit today.
- **Safety rails.** The alias never replaces an existing `pre-commit` silently, warns when another `pre-commit` comes
  earlier on `PATH`, and does not belong in a Python environment that also has Python pre-commit installed (the first
  `pre-commit` on `PATH` would win). Details, and the Windows hard-link refresh, are in
  [the `pre-commit` alias](Installation#the-pre-commit-alias) on the Installation page.

## The cache

snp keeps its own cache and never touches pre-commit's:

| | pre-commit | snp |
|---|---|---|
| Location | `$PRE_COMMIT_HOME`, else `$XDG_CACHE_HOME/pre-commit`, else `~/.cache/pre-commit` | `$SNP_HOME`, else `$XDG_CACHE_HOME/snp`, else `~/.cache/snp` (Windows: `%USERPROFILE%\.cache\snp`) |
| Format | SQLite database + directories | versioned, hash-keyed directories, no SQLite |
| Crash log | `pre-commit.log` | `snp.log` (`pre-commit.log` under the `pre-commit` alias) |

- **The first run builds environments again**, this time in snp's cache. `snp install --install-hooks` does that ahead
  of time. Hooks from pre-commit-hooks (v3.0.0 to v6.0.0) can skip the environment entirely: snp runs a verified
  native port instead ([Fast Path and Builtin Hooks](Fast-Path-and-Builtin-Hooks)).
- **`PRE_COMMIT_HOME` does not move snp's cache.** Set `SNP_HOME` for that.
- **pre-commit's cache is off-limits.** If `SNP_HOME` points at it, snp refuses:
  `snp refuses to use pre-commit's cache directory …; set SNP_HOME to another directory`.
- **Root and someone else's cache.** Running as root (in a CI container, say) against a cache directory owned by
  another user is refused; set `SNP_ALLOW_FOREIGN_STORE=1` if that is intended.

## git versions

snp works with every git that pre-commit 4.7.0 works with. Older versions get extra care:

| git | What snp does |
|---|---|
| 2.54 or newer | Everything, including hooks declared in the git configuration ([see above](#template-directories-and-config-hooks)). |
| 2.31 to 2.53 | Everything except config hooks. 2.31 or newer is the recommended minimum. |
| 2.19 to 2.30 | Prints one warning per run on stderr (`SNP_ALLOW_OLD_GIT=1` silences it) and uses fallbacks where pre-commit crashes, for example `run --all-files` ([D-CRASH-26](https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-crash-26)). |
| below 2.19 | As 2.19 to 2.30, and also refuses to stash unstaged changes, before touching anything: git cannot report intent-to-add files there, and pre-commit then strands your work in a patch file ([D-DATA-17](https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-data-17)). Commit with nothing unstaged, or upgrade git. |

## CI

Two things change in CI: the command and the cache.

- **The command.** In GitHub Actions, replace `pre-commit/action` with `grok-rs/snp-action@v1` (`extra_args` has the
  same name and default). Without the action, install snp and run
  `snp run --show-diff-on-failure --color=always --all-files`: same exit code and hook output as the matching
  `pre-commit run`.
- **The cache key.** Change every cache key. With an immutable cache (GitHub Actions, Azure Pipelines, CircleCI), a
  key that pre-commit already saved is restored on a hit and never saved again, so snp's cache would never be stored.
- **`SNP_HOME`.** Recipes that set `PRE_COMMIT_HOME` must set `SNP_HOME` as well.
- **pre-commit.ci** needs nothing: it keeps running Python pre-commit on its own infrastructure.

Ready-to-copy recipes: [CI Integration](CI-Integration).

## Rolling out to a team

Because snp and pre-commit share one config, a team does not have to switch on the same day:

```mermaid
timeline
    title A gradual switch
    Some developers : run snp install in their clones : config stays valid for pre-commit
    The team : CI moves to snp with a new cache key : shared scripts use snp or the alias
    Everyone : Python pre-commit can be removed : optional .snp.yaml and builtin hooks
```

- **One config, one clone at a time.** Hook scripts live in each clone's `.git/hooks/`, so every developer runs
  `snp install` (or `snp doctor --fix`) in their own clone while the shared `.pre-commit-config.yaml` stays as it is.
- **pre-commit users keep working** while the config stays valid for Python pre-commit: no `repo: builtin`, and
  extension keys only where a `[WARNING] Unexpected key(s) present …` line under pre-commit is acceptable.
  `snp validate-config --portable` lists the snp extension keys pre-commit would warn about, and
  `SNP_COMPAT_STRICT=1 snp run --all-files` shows what a teammate on pre-commit sees (details:
  [Configuration](Configuration#sharing-a-config-with-pre-commit)).
- **Set a floor** once the config relies on snp. Older snp versions then refuse it with
  `snp {v} is required but snp {installed} is installed.` (exit 1); Python pre-commit only warns about the unknown
  root key, and `minimum_pre_commit_version` keeps its pre-commit meaning.

  ```yaml
  minimum_snp_version: '2.0.0'
  ```

- **Bridge shared scripts with the alias.** A Makefile target that runs `pre-commit run --all-files` works for
  everyone: it reaches Python pre-commit for teammates who have not switched, and snp for those who ran
  `snp self alias install` (with the alias first on `PATH`).
- **Spot a clone that was not switched.** `snp run` started from a terminal prints
  ``hint: .git/hooks/pre-commit runs Python pre-commit, not snp; run `snp install` to switch``, and `snp doctor` shows
  every hook type.
- **The last `install` wins** while both tools are installed: `snp install` and `pre-commit install` each take the
  hook script over from the other.
- **pre-commit.ci and autoupdate get along.** snp preserves the `ci:` section, and `snp autoupdate` rewrites `rev:`
  lines byte-identically to pre-commit's, so local runs and pre-commit.ci's weekly autoupdate commits do not
  ping-pong.
- **Rename to `.snp.yaml` only when nobody runs Python pre-commit any more**, pre-commit.ci included: Python pre-commit
  never reads it. Run `snp install` again after renaming, because the hook scripts embed the config file name.

## Rollback

Back to Python pre-commit, in this order:

1. **Reinstall Python pre-commit** if you removed it: `pipx install pre-commit` (or `uv tool install pre-commit`, …).
2. **Remove the alias** if you created it: `snp self alias uninstall` prints `Removed …/pre-commit` and restores a
   `pre-commit.snp-backup`.
3. **Switch each repository back** with `pre-commit install` (add `-t TYPE` for every other hook type you use).
   pre-commit recognises snp's script and replaces it in place (`pre-commit installed at .git/hooks/pre-commit`, no
   `.legacy`). Alternatively, run `snp uninstall` first: it removes snp's script and restores a foreign `.legacy`.
4. **Template directory and config hooks:** run `pre-commit init-templatedir DIR` if you use a template directory, and
   revert `hook.pre-commit.*.command` config hooks.
5. **CI:** restore `pre-commit/action` or the old commands and **change the cache key again**.
6. **Clean up:** `snp clean` removes snp's cache (`Cleaned /home/me/.cache/snp.`). pre-commit's cache was never
   touched.

Configs need nothing: snp never writes snp-only syntax into `.pre-commit-config.yaml`. If you added snp-only
features yourself, `snp migrate upstream` switches `repo: builtin` back to pre-commit-hooks
([details](Fast-Path-and-Builtin-Hooks#back-to-upstream)), and a config you renamed
to `.snp.yaml` must get its old name back, since Python pre-commit never reads `.snp.yaml`.

> [!TIP]
> Need the hooks out of the way for one command rather than a rollback? `SNP=0 git commit -m "wip"` makes snp's hook
> scripts do nothing for that command, unless the config sets `allow_disable: false`.

## Coming from prek

prek and snp recognise each other's hook scripts, so switching in either direction is one command per repository:

- **To snp:** `snp install` recognises prek's hook scripts and replaces them in place. prek-only options the script
  used are reported and dropped:
  `Note: the replaced prek hook used prek-only options (…); they are not supported and were dropped`.
- **`snp doctor --fix`** switches prek's hook scripts too, except one that uses prek-only options: `snp doctor` warns
  that it `cannot adopt` it, and `snp install -t TYPE` switches it, dropping those options as above.
- **Back to prek:** `prek install`; prek recognises snp's script as well.
- **Environment:** snp deliberately ignores `PREK_*` variables, for parity with pre-commit.

snp keeps its own cache here too, so in CI switch to the snp command and cache snp's directory under a new key
([CI Integration](CI-Integration)). For measured speed differences between the tools, see [Performance](Performance).

## Coming from lefthook

lefthook has its own config format, so snp converts it rather than reading it. `snp migrate lefthook` turns
`lefthook.yml` into a `.snp.yaml` that uses the snp extension keys (priorities, groups, `env`, `stage_fixed`,
conditions, `interactive`) and reports everything it could not convert exactly.

### Convert

```sh
snp migrate lefthook -o -                  # preview: print the result, write nothing
snp migrate lefthook                       # write .snp.yaml
snp migrate lefthook --local --install     # also lefthook-local.yml, then swap the git hooks
```

| Option | Effect |
|---|---|
| *(none)* | Writes `.snp.yaml`; snp finds it without `-c`. The report goes to stderr, and its notes also appear as comments in the file. |
| `--local` | Also converts `lefthook-local.yml` into the local overlay `.snp.local.yaml`. |
| `--portable` | Writes `.pre-commit-config.yaml` (and, with `--local`, `.pre-commit-config.local.yaml`) with only the keys pre-commit 4.x understands, for repositories Python pre-commit also runs. |
| `--strict` | Exits 2 and writes nothing when a feature cannot be converted faithfully. |
| `--install` | Afterwards removes lefthook's hooks and installs snp's. |
| `-o FILE` | Any output name; the overlay follows it. `-o -` prints to stdout. |
| `-f` | Overwrites an existing output file (refused otherwise). |

snp finds the lefthook config the way lefthook does (`lefthook.yml`, `.lefthook.yml` or `.config/lefthook.yml`, also
as `.yaml`, `.json`, `.jsonc` or `.toml`) and merges in its `extends` files.

`--install` removes lefthook's hook scripts (restoring any `<hook>.old`), runs `git lfs update --force` when the
repository uses git-lfs, and runs `snp install` for every converted hook type, which chains the git-lfs hooks as
`.legacy`. When git-lfs is in use, the report also explains how to do these git-lfs steps by hand.

<details><summary><b>Full <code>snp migrate lefthook --help</code></b></summary>

```text
usage: snp migrate lefthook [-h] [--root DIR] [-c FILE] [-o FILE] [--portable]
                            [--local] [--strict] [--install] [-f]

options:
  -h, --help         show this help message and exit
  --root DIR         Repository root (default: the current git repository).
  -c, --config FILE  lefthook configuration to convert (default: lefthook's
                     lookup).
  -o, --output FILE  Where to write the result (default: .snp.yaml, .pre-
                     commit-config.yaml with --portable; `-` for stdout).
  --portable         Emit only keys pre-commit 4.x understands.
  --local            Also convert lefthook-local.yml into the local overlay
                     beside the output (.snp.local.yaml, .pre-commit-
                     config.local.yaml with --portable).
  --strict           Fail (exit 2) when a feature cannot be converted
                     faithfully.
  --install          Afterwards remove lefthook's hooks and install snp's.
  -f, --force        Overwrite an existing output file.
```

</details>

### A worked example

Take this `lefthook.yml` (the converter's own worked-example fixture):

```yaml
pre-commit:
  parallel: true
  jobs:
    - name: eslint
      glob: "*.{js,ts}"
      run: yarn eslint --fix {staged_files}
      stage_fixed: true
    - name: rubocop
      root: backend/
      glob: "*.rb"
      exclude: [config/routes.rb]
      run: bundle exec rubocop -A --force-exclusion -- {staged_files}
      env: {RUBOCOP_OPTS: "--parallel"}
      tags: [backend, style]
commit-msg:
  commands:
    lint-msg:
      run: npx commitlint --edit {1}
      skip: [merge, rebase]
pre-push:
  commands:
    test:
      run: yarn test
      fail_text: "Run `yarn test` locally"
      timeout: 5m
```

`snp migrate lefthook` prints this report on stderr:

```text
snp-migrate: warning: pre-commit/rubocop: exclude 'config/routes.rb' is matched from the repo root (lefthook semantics) and never matches under root 'backend/'
Converted 4 jobs from 3 lefthook hooks into 4 hooks (1 warnings, 0 lossy conversions).
```

<details><summary><b>The generated <code>.snp.yaml</code></b></summary>

```yaml
# Generated by `snp migrate lefthook` from lefthook.yml
fail_on_changes: never   # snp-migrate: lefthook default; pre-commit semantics would fail modified files
default_install_hook_types: [commit-msg, pre-commit, pre-push]
repos:
  - repo: local
    hooks:
      - id: eslint
        name: eslint
        language: system
        entry: yarn eslint --fix
        files: '^(?i:(?:.*\.(?:js|ts)))$'
        stages: [pre-commit]
        require_serial: true
        priority: 0
        stage_fixed: true
      # snp-migrate: warning: pre-commit/rubocop: exclude 'config/routes.rb' is matched from the repo root (lefthook semantics) and never matches under root 'backend/'
      - id: rubocop
        name: rubocop
        language: system
        entry: bundle exec rubocop -A --force-exclusion --
        files: '^(?i:(?:.*\.rb))$'
        exclude: '^(?:config/routes\.rb)$'
        stages: [pre-commit]
        require_serial: true
        priority: 0
        root: backend
        env: {RUBOCOP_OPTS: --parallel}
        groups: [backend, style]
      - id: lint-msg
        name: lint-msg
        language: system
        entry: npx commitlint --edit
        stages: [commit-msg]
        require_serial: true
        skip: [merge, rebase]
      - id: test
        name: test
        language: system
        entry: yarn test
        pass_filenames: false
        stages: [pre-push]
        fail_text: Run `yarn test` locally
        timeout: 5m
```

</details>

The two parallel jobs share one priority bucket (`priority: 0`), `tags` became `groups`, and `{staged_files}` became
the file names snp passes to the hook. With `--portable` the same input loses `stage_fixed`, `tags`, the `skip`
conditions, `fail_text` and `timeout`, each reported as a `lossy` note, and a sixth `lossy` note says that pre-commit
fails hooks that modify files.

### How lefthook keys map to snp

| lefthook | snp | Notes |
|---|---|---|
| a pre-commit hook type (`pre-commit:`, `commit-msg:`, …) | `stages: [<hook>]` | every converted hook type is listed in `default_install_hook_types` |
| any other hook name (`lint:`, `pre-receive:`) | `stages: [manual]`, `groups: [<name>]` | run it with `snp run --hook-stage manual --group <name>` |
| `commands`, `jobs`, `scripts` | one `repo: local` hook each | id from the job name: `changed go files` → `changed-go-files` |
| `run` | `entry` | `{staged_files}` (pre-commit), `{push_files}` (pre-push) and `{1}` (commit-msg, prepare-commit-msg) become the file names snp passes |
| other `{1}`, `{2}`, … | `$PRE_COMMIT_*` variables | `test -n "{2}"` in `prepare-commit-msg` → `test -n "$PRE_COMMIT_COMMIT_MSG_SOURCE"` |
| `glob`, `exclude` | `files`, `exclude` | translated to regular expressions |
| `file_types` | `types`, `types_or`, `exclude_types` | `not executable` → `exclude_types: [executable]` |
| `parallel: true` | `priority` | parallel jobs share a bucket (`priority: 0`); later sequential steps get `10`, `20`, … |
| `piped: true` | `fail_fast: true` | |
| `tags` | `groups` | a tag with whitespace or a leading `@` is dropped with a warning |
| `root`, `skip`, `only` | same keys | |
| `env` | `env` | values containing `$` are exported in an `sh -c` wrapper instead, since snp's `env` is literal |
| `stage_fixed` | `stage_fixed` | `pre-commit` hook only |
| `interactive`, `use_stdin`, `fail_text` | same keys | an interactive prompt still appears during `git commit` ([interactive hooks](Extensions#interactive-hooks)) |
| `timeout` | `timeout` | at most 24 h; a longer one is dropped (`lossy`) |
| `follow: true` | `verbose: true` | |
| `fail_on_changes` | `fail_on_changes` | lefthook's default (never fail) becomes a root `fail_on_changes: never` |
| `templates`, `extends` | resolved while converting | |
| `lefthook-local.yml` | `.snp.local.yaml` | with `--local` |

### What is not converted

Every gap is reported, as a `warning` (converted faithfully, but worth knowing) or as `lossy` (lefthook behaviour the
output does not reproduce, the kind `--strict` refuses):

- **`remotes`** are never fetched: the output gets a `# snp-migrate: TODO remote …` comment; convert those configs and
  add their hooks.
- **`setup`** commands are not converted.
- **Global options** such as `min_version`, `colors`, `no_tty`, `output`, `rc`, `skip_lfs` and
  `assert_lefthook_installed` are dropped. Close equivalents: `snp run --summary` or `SNP_OUTPUT` for `output`,
  `SNP_NO_TTY=1` for `no_tty`, and your shell profile for `rc`.
- **`--portable`** drops every snp extension key, and hooks that modify files now fail, as pre-commit does.

Then run `snp list` to review the converted hooks and `snp run --all-files` to try them. More on the extension keys
the output uses: [Extensions](Extensions).

---

Exhaustive reference: [docs/user/migration.md](https://github.com/grok-rs/snp/blob/main/docs/user/migration.md) ·
[CLI reference: `snp migrate lefthook`](https://github.com/grok-rs/snp/blob/main/docs/user/reference/cli.md#snp-migrate-lefthook)

---
<p align="center"><a href="Installation">← Installation</a> · <a href="Home">Home</a> · <a href="Configuration">Configuration →</a></p>
