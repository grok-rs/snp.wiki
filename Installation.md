**Everything about getting snp onto a machine:** every install channel, how to verify what you downloaded, shell completions, the opt-in `pre-commit` alias, supported platforms, and how to remove snp again. In a hurry? The two one-liners under [Quick install](#quick-install) are all most people need.

**On this page:** [Quick install](#quick-install) · [Choose a channel](#choose-a-channel) · [Install by channel](#install-by-channel) · [Verify a release](#verify-a-release) · [Shell completions](#shell-completions) · [The `pre-commit` alias](#the-pre-commit-alias) · [Platform support](#platform-support) · [Uninstall](#uninstall)

## Quick install

snp is a single executable, `snp` (`snp.exe` on Windows). It needs `git` on your `PATH` and nothing else: no Python, no virtualenv. Your hooks still need their own language toolchains, exactly as they do with pre-commit.

Linux and macOS:

```sh
curl --proto '=https' --tlsv1.2 -LsSf https://github.com/grok-rs/snp/releases/latest/download/snp-installer.sh | sh
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -c "irm https://github.com/grok-rs/snp/releases/latest/download/snp-installer.ps1 | iex"
```

Then check that it works:

```sh
snp --version      # prints "snp" and the version, e.g. "snp 2.0.0" for the v2.0.0 release
snp self check     # runs the built-in self-test of the installation
```

Installing changes nothing yet. Your repositories keep running whatever their hook scripts run until you run `snp install` in them ([Getting Started](Getting-Started) walks you through that).

Every channel on this page installs **only** `snp`. None of them creates a `pre-commit` command, so an existing pre-commit setup is never taken over behind your back. The `pre-commit` name is [opt-in](#the-pre-commit-alias).

> [!NOTE]
> **Which version?** The latest release is [![latest release](https://img.shields.io/github/v/release/grok-rs/snp?label=release&color=f2c14e)](https://github.com/grok-rs/snp/releases). v2.0.0 (2026-11-02) targets pre-commit 4.6.2; the next release, 2.0.1, targets 4.7.0, which `main` and this wiki describe. Building snp with Cargo needs Rust 1.98 or newer for v2.0.0 and Rust 1.100 or newer from 2.0.1 on.

## Choose a channel

| Channel | Command | Platforms or requirement | Updates via |
|---|---|---|---|
| Release installer, shell | the `curl … \| sh` one-liner [above](#quick-install) | Linux, macOS | run the installer again |
| Release installer, PowerShell | the `irm … \| iex` one-liner [above](#quick-install) | Windows | run the installer again |
| Homebrew tap | `brew install grok-rs/tap/snp` | macOS (Apple silicon, Intel), Linux glibc (x86_64, arm64) | `brew upgrade snp` |
| crates.io | `cargo install --locked snp` | needs Rust 1.98+ (1.100+ from 2.0.1) | `cargo install --locked snp` again |
| cargo-binstall | `cargo binstall snp` | the 8 [release targets](#release-targets) | `cargo binstall snp` again |
| PyPI (`snp-cli`) | `pipx install snp-cli` or `uv tool install snp-cli` | the 8 release targets | `pipx upgrade snp-cli` / `uv tool upgrade snp-cli` |
| Release archives | download, `sha256sum -c`, unpack | the 8 release targets | download a newer archive |
| From source | `cargo build --profile dist --locked -p snp` | needs the pinned Rust toolchain | build a newer checkout |
| GitHub Actions | `uses: grok-rs/snp-action@v1` | Linux, macOS, Windows runners (x86_64, arm64) | the `version` input (default `latest`) |

**Not sure?** Use the release installer or a release archive. They are the recommended channels when you do not need a source build: you get the release build profile, and the installer verifies the SHA-256 checksum for you. snp has no self-update command, so you update through the channel you installed with.

```mermaid
flowchart TD
    CI{"In GitHub Actions?"} -->|yes| ACT["grok-rs/snp-action"]
    CI -->|no| BREW{"Use Homebrew?"}
    BREW -->|yes| B["brew install grok-rs/tap/snp"]
    BREW -->|no| PY{"Use pipx or uv?"}
    PY -->|yes| P["snp-cli from PyPI"]
    PY -->|no| SRC{"Need a source build?"}
    SRC -->|yes| C["cargo install --locked snp"]
    SRC -->|no| IMG{"Building a container image?"}
    IMG -->|yes| M["static musl archive"]
    IMG -->|no| I["release installer"]
```

## Install by channel

Open the channel you picked. Each section has the exact commands and the caveats worth knowing first.

<details><summary><b>Release installers (shell and PowerShell)</b></summary>

Every [GitHub release](https://github.com/grok-rs/snp/releases) carries a shell installer and a PowerShell installer. They download the archive for your platform, verify its SHA-256 checksum and put `snp` in `$CARGO_HOME/bin` (by default `~/.cargo/bin`), which is usually on your `PATH` already. If `snp` is not found afterwards, add that directory to your `PATH`.

```sh
# Linux and macOS
curl --proto '=https' --tlsv1.2 -LsSf https://github.com/grok-rs/snp/releases/latest/download/snp-installer.sh | sh
```

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy Bypass -c "irm https://github.com/grok-rs/snp/releases/latest/download/snp-installer.ps1 | iex"
```

To pin a version, replace `latest/download` with `download/v2.0.0`:

```sh
curl --proto '=https' --tlsv1.2 -LsSf https://github.com/grok-rs/snp/releases/download/v2.0.0/snp-installer.sh | sh
```

To update, run the installer again.

</details>

<details><summary><b>Homebrew (macOS, Linux)</b></summary>

```sh
brew install grok-rs/tap/snp
brew upgrade snp
```

* The formula lives in the [grok-rs/homebrew-tap](https://github.com/grok-rs/homebrew-tap) tap. The release workflow updates it for every release (pre-releases excluded).
* It installs the release archive for your platform (macOS Apple silicon and Intel, Linux glibc x86_64 and arm64), and only `snp`: no `pre-commit` alias.
* Hook scripts installed by a Homebrew snp embed the stable `$(brew --prefix)/bin/snp` (for example `/opt/homebrew/bin/snp`), never the versioned `Cellar` path, so `brew upgrade` keeps your commits working.

</details>

<details><summary><b>crates.io: cargo install and cargo binstall</b></summary>

```sh
cargo install --locked snp
cargo binstall snp      # cargo-binstall fetches the release archive instead of compiling
```

* `--locked` builds with the dependency versions the release was tested with.
* **Rust version:** v2.0.0 needs Rust 1.98 or newer; from 2.0.1 on, Rust 1.100 or newer.
* `cargo install` compiles with Cargo's default release profile, not the release archives' profile (fat LTO, overflow checks). Prefer the installers or archives unless you want a source build.
* snp is published together with the internal crates it is built from (`snp-core`, `snp-cli`, `snp-run`, …). They exist only to build `snp` and have no stable API: always install `snp`.
* The crate `snp-cli` is one of those internal libraries. Only the PyPI package `snp-cli` is the packaged binary.
* **Old snp 1.x:** the crate name `snp` used to belong to an unrelated snp 1.x. If `~/.cargo/bin/snp --version` prints `1.x`, that is the old crate: `cargo install --locked snp` replaces it with 2.x (or `cargo uninstall snp` removes it). `snp doctor` warns when the first `snp` on your `PATH` is not the one you are running.

</details>

<details><summary><b>PyPI: snp-cli (pipx, uv, uvx)</b></summary>

The `snp-cli` package contains the `snp` binary only (no Python code), built with the same profile as the release archives. It works wherever you install Python tools today:

```sh
pipx install snp-cli
uv tool install snp-cli
uvx --from snp-cli snp run --all-files     # one-off, without installing
```

* **Wrong name trap:** the PyPI name `snp` belongs to an unrelated, empty placeholder. `pip install snp` and `uvx snp` do **not** install this tool.
* Wheels exist for the same eight targets as the release archives (Linux glibc and musl, macOS, Windows; x86_64 and arm64).
* The wheel installs no `pre-commit` command and does not replace the `pre-commit` package.
* In tox, nox or `requirements-dev.txt`, depend on `snp-cli` and call `snp`. Do not install `snp-cli` and `pre-commit` into the same environment if you also create the alias there (see [When to use it](#when-to-use-it)).
* Hook scripts embed the path of the snp that installed them. If that path disappears (say, you delete the virtualenv snp lived in), the script falls back to `snp` on your `PATH`, then to a `pre-commit` on `PATH`; only when neither exists do commits fail with `` `snp` not found.  Did you forget to activate your virtualenv? ``. Reinstall snp and run `snp install` again, or set `SNP_BIN` to the executable ([the full search order](Troubleshooting#the-hook-says-snp-is-not-found)).

</details>

<details><summary><b>Release archives</b></summary>

Every release has one archive per target, named `snp-<target>.tar.xz` (`.zip` on Windows), each with a `.sha256` file, plus `sha256.sum` covering all of them. The targets are listed under [Release targets](#release-targets). Example for Linux x86_64 (glibc):

```sh
curl -LO https://github.com/grok-rs/snp/releases/download/v2.0.0/snp-x86_64-unknown-linux-gnu.tar.xz
curl -LO https://github.com/grok-rs/snp/releases/download/v2.0.0/snp-x86_64-unknown-linux-gnu.tar.xz.sha256
sha256sum -c snp-x86_64-unknown-linux-gnu.tar.xz.sha256
tar xf snp-x86_64-unknown-linux-gnu.tar.xz
install -m 755 snp-x86_64-unknown-linux-gnu/snp ~/.local/bin/snp
```

* The **musl** builds are fully static and run on any Linux distribution: Alpine, distroless containers, old glibc.
* The **Windows** builds link the C runtime statically, so no Visual C++ redistributable is needed.

</details>

<details><summary><b>From source</b></summary>

The repository depends on two sibling checkouts pinned in `deps.lock`: [cfgv-rs](https://github.com/grok-rs/cfgv-rs) and [file-identify](https://github.com/grok-rs/file-identify).

```sh
git clone https://github.com/grok-rs/snp && cd snp
.github/scripts/deps-lock.sh checkout     # clones ../cfgv-rs and ../file-identify at the pinned commits
cargo build --profile dist --locked -p snp
./target/dist/snp --version
```

* `rust-toolchain.toml` pins the toolchain. On `main` that is Rust 1.100.0, which is also the minimum supported version.
* A fresh clone builds `main`, the unreleased next version. To build a release, check out its tag (for example `git checkout v2.0.0`) before the `deps-lock.sh` step, so the siblings match that tag's `deps.lock`.

</details>

<details><summary><b>GitHub Actions: snp-action</b></summary>

`grok-rs/snp-action` replaces `pre-commit/action` with a one-line change:

```yaml
- uses: actions/checkout@v4
- uses: grok-rs/snp-action@v1
```

It needs no Python. It downloads the release archive for the runner (Linux, macOS, Windows; x86_64 and arm64), verifies its SHA-256 checksum, puts `snp` on `PATH`, caches snp's cache directory and runs `snp run --show-diff-on-failure --color=always` with your `extra_args`, which default to `--all-files` as in `pre-commit/action`. The `version` input picks a release (default `latest`). Cache keys and other CI systems are covered in [CI Integration](CI-Integration).

</details>

## Verify a release

The installers and snp-action check the SHA-256 checksum for you. If you download archives by hand, or your organisation asks for provenance, you can check three things yourself:

| Check | What it tells you | Tool |
|---|---|---|
| SHA-256 checksum | the file arrived intact | `sha256sum` |
| Build attestation | the asset was built in grok-rs/snp's GitHub Actions (build provenance) | [GitHub CLI](https://cli.github.com) |
| SBOM and embedded dependency list | exactly which dependencies are inside | a CycloneDX reader, `cargo audit bin` |

### Checksums

Each archive has a `.sha256` file next to it, and `sha256.sum` lists every archive:

```sh
sha256sum -c snp-x86_64-unknown-linux-gnu.tar.xz.sha256
```

### Build attestations

Every release asset has a [GitHub artifact attestation](https://docs.github.com/actions/security-for-github-actions/using-artifact-attestations):

```sh
gh attestation verify snp-x86_64-unknown-linux-gnu.tar.xz --repo grok-rs/snp
```

### SBOM and embedded dependency list

Each release carries a CycloneDX SBOM (`snp.cdx.xml`). The binaries are also built with [cargo-auditable](https://github.com/rust-secure-code/cargo-auditable), so the exact dependency list is embedded in `snp` itself. With [cargo-audit](https://github.com/rustsec/rustsec/tree/main/cargo-audit) installed, check any installed binary against the RustSec advisory database:

```sh
cargo audit bin ~/.local/bin/snp      # or wherever your snp lives, e.g. ~/.cargo/bin/snp
```

### How a release is built

A release is built from a clean checkout of a tagged commit, together with cfgv and file-identify at the commits pinned in `deps.lock`. Release gates run first: the tag must match the workspace version and have a CHANGELOG section, and both user crates must be published on crates.io from exactly the pinned commits. A mismatch stops the release before anything is built.

```mermaid
flowchart LR
    T["push tag vX.Y.Z"] --> G["release gates"]
    G --> B["build archives and wheels"]
    B --> P["publish to PyPI"]
    P --> A["attest every asset"]
    A --> R["create GitHub release"]
    R --> C["publish to crates.io"]
    R --> H["update Homebrew tap"]
```

The build step produces the eight archives with their checksums, the two installers, the SBOM, the Homebrew formula and the `snp-cli` wheels. Pre-releases skip PyPI, crates.io and Homebrew.

## Shell completions

snp prints a completion script for bash, zsh, fish and PowerShell. Write it where your shell looks for completions:

```sh
snp completions bash > ~/.local/share/bash-completion/completions/snp
snp completions zsh  > "${fpath[1]}/_snp"
snp completions fish > ~/.config/fish/completions/snp.fish
snp completions powershell >> $PROFILE
```

`completions` is an snp-only command: run it as `snp`. Through the `pre-commit` alias it is rejected, as Python pre-commit would reject it.

## The `pre-commit` alias

Scripts, IDE plugins and Makefiles that call `pre-commit` keep calling Python pre-commit after you install snp. The alias makes that name run snp instead, but only when you ask for it.

It works because snp looks at the name it was started under (`argv[0]`, without `.exe` on Windows) and picks a *brand*:

```mermaid
flowchart LR
    U1["snp run"] --> BIN["snp executable"]
    U2["pre-commit run"] --> AL["pre-commit alias"]
    AL --> BIN
    BIN --> Q{"Invoked as?"}
    Q -->|snp| SB["snp brand"]
    Q -->|"pre-commit"| CB["compat brand"]
```

| Invoked as | Brand | Behaviour |
|---|---|---|
| `pre-commit` (the alias, a copy or a link) | compat | pre-commit byte for byte: `--version` prints `pre-commit 4.7.0` (`pre-commit 4.6.2` with v2.0.0); pre-commit's help and error texts; snp-only commands and options rejected with pre-commit's `invalid choice` / `unrecognized arguments`; `.pre-commit-config.yaml` wins over `.snp.yaml` |
| anything else (`snp`) | snp | the same behaviour and layout, every snp command and option available, and the tool named `snp` in its own messages |

Brands are explained further in [How It Works](How-It-Works) and [Compatibility](Compatibility).

### Create, check and remove

```sh
snp self alias install
```

```text
Created /home/me/.cargo/bin/pre-commit -> /home/me/.cargo/bin/snp
```

```sh
snp self alias status
```

```text
pre-commit -> /home/me/.cargo/bin/pre-commit (snp alias (this snp))
```

`status` names whatever `pre-commit` resolves to on your `PATH`: the snp alias (this snp or another version), Python pre-commit, or nothing. `snp self alias uninstall` removes the alias (`Removed …/pre-commit`) and restores a backup if there is one.

The alias goes next to snp unless you pass `--dir DIR`. On Unix it is a symbolic link; on Windows it is a hard link `pre-commit.exe`, or a copy when the directory is on another volume.

### Safety rails

* **Never replaced silently.** If a `pre-commit` that is not snp already exists, `snp self alias install` refuses. With `--force` it keeps the old one as `pre-commit.snp-backup`, and `snp self alias uninstall` restores it.
* **Shadowing is reported.** When another `pre-commit` comes earlier on `PATH`, the command warns that typing `pre-commit` will still not run snp.
* **Stale links on Windows.** A hard link goes stale when an updater replaces `snp.exe`. `snp self alias status` and `snp doctor` report it, and `snp self alias install --force` refreshes it.

### When to use it

| Situation | Best option |
|---|---|
| You own the script or CI step | call `snp` directly: `snp run --all-files` accepts exactly the options of `pre-commit run --all-files` |
| Tools you cannot change call `pre-commit` (IDE plugins, shared Makefiles) | `snp self alias install` |
| Python environments (tox, nox, `requirements-dev.txt`) | depend on `snp-cli` instead of `pre-commit` and call `snp` |

`entry: pre-commit hazmat …` hooks work without any `pre-commit` executable, because snp runs `hazmat` natively. Other `entry: pre-commit …` hooks need the alias, exactly as they need Python pre-commit today.

> [!IMPORTANT]
> Never install `snp-cli` and `pre-commit` into one environment and create the alias there: the first `pre-commit` on `PATH` wins, so the result depends on installation order.

## Platform support

### Release targets

| OS | Architecture | C runtime | Target | Support |
|---|---|---|---|---|
| Linux | x86_64 | glibc | `x86_64-unknown-linux-gnu` | tier 1, the reference platform |
| Linux | arm64 | glibc | `aarch64-unknown-linux-gnu` | tier 1, the reference platform |
| Linux | x86_64 | musl, static | `x86_64-unknown-linux-musl` | tier 1 for releases |
| Linux | arm64 | musl, static | `aarch64-unknown-linux-musl` | tier 1 for releases |
| macOS | arm64 (Apple silicon) | — | `aarch64-apple-darwin` | tier 1 |
| macOS | x86_64 (Intel) | — | `x86_64-apple-darwin` | tier 2, built and tested while GitHub offers Intel runners |
| Windows | x86_64 | MSVC, static CRT | `x86_64-pc-windows-msvc` | tier 1, with [Git for Windows](https://gitforwindows.org) |
| Windows | arm64 | MSVC, static CRT | `aarch64-pc-windows-msvc` | tier 1, with Git for Windows |

| Other environments | Status |
|---|---|
| WSL 1 and 2 | supported as Linux: use the Linux snp with the Linux git inside WSL |
| Windows with Cygwin or MSYS2 git | unsupported: such a git prints POSIX paths (`/c/…`), and snp stops with `snp does not support cygwin/msys2 git; use Git for Windows` |
| WSL git calling the Windows `snp.exe` | unsupported: hooks installed from WSL must call a Linux snp |

Every pull request runs the test suite on Linux x86_64 and arm64, macOS arm64 and Intel, and Windows x86_64 and arm64.

### git versions

snp works with every git that pre-commit 4.7.0 works with; git 2.31 or newer is recommended.

| git | What you get |
|---|---|
| ≥ 2.54 | everything, including config-based hooks (`snp install --git-config-hooks`) |
| 2.31 – 2.53 | everything except config-based hooks |
| 2.19 – 2.30 | one warning per run on stderr (`SNP_ALLOW_OLD_GIT=1` silences it), and fallbacks where pre-commit crashes, such as `run --all-files` ([D-CRASH-26](https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-crash-26)) |
| < 2.19 | as 2.19 – 2.30, and a commit with unstaged changes is refused before anything is touched ([D-DATA-17](https://github.com/grok-rs/snp/blob/main/docs/user/divergences.md#d-data-17)) |

CI runs the git-dependent tests against git 2.18.5, 2.30, 2.31, 2.34, 2.39, 2.43, 2.54 and the latest release, plus the latest Git for Windows.

### Windows

* Use [Git for Windows](https://gitforwindows.org). A Cygwin or MSYS2 git is rejected with a clear error.
* git runs the hook script with its bundled `sh`, which starts `snp.exe`. snp's POSIX hook script also works under BusyBox `ash`, which some IDEs and GUI clients ship (MinGit-BusyBox); pre-commit's bash script fails there.
* `script` hooks and legacy hooks whose shebang names an absolute interpreter that does not exist, such as `#!/bin/bash`, fall back to the interpreter's basename on `PATH`, as Git for Windows does; pre-commit fails with ``Executable `/bin/bash` not found``.
* File names containing `&`, `^` or `%VAR%` reach `.cmd`/`.bat` hooks intact instead of being re-parsed by `cmd.exe`; an argument containing a line break fails such a hook.
* A hook process that crashes reports its exit code as an unsigned value (`- exit code: 3221225477`), as pre-commit does.
* `snp run` started directly from cmd or PowerShell sees only your `PATH`, without Git's `usr\bin`, so `#!/usr/bin/env bash` may find WSL's `bash`.

<details><summary><b>Where hooks show colour on Windows</b></summary>

| Where the hook runs | Colour with `--color auto` |
|---|---|
| `git commit` from cmd.exe or PowerShell (console or Windows Terminal) | yes |
| Git Bash in mintty (the default Git Bash window) | no, and pre-commit shows none there either |
| Git Bash with ConPTY (`MSYS=enable_pcon`) or inside Windows Terminal | yes |
| IDEs and GUI clients (VS Code, JetBrains, Visual Studio, GitHub Desktop, SourceTree, TortoiseGit, Fork) | no |
| `snp run` directly from cmd or PowerShell | yes |
| GitHub Actions Windows runners | no (stdout and stderr are pipes) |

</details>

### macOS

* GUI git clients start hooks with launchd's minimal `PATH` (`/usr/bin:/bin:/usr/sbin:/sbin`). snp's hook script embeds the absolute path of snp, so commits work. Hooks with `language: system` may still miss their tools there: use an absolute `entry` or the [`env` extension key](Extensions#per-hook-environment).
* `/tmp` is a symbolic link to `/private/tmp`; the paths snp prints match pre-commit's.
* The default file system is case-insensitive, but file patterns (`files:`, `exclude:`) stay case-sensitive regular expressions, as in pre-commit.
* File names are kept as git reports them (NFC with `core.precomposeunicode=true`, git's default on macOS).

The full list, including every Windows difference with its divergence entry, is in [platforms.md](https://github.com/grok-rs/snp/blob/main/docs/user/platforms.md).

## Uninstall

`snp doctor` shows which tool each hook type of a repository runs, which helps you find what to switch back. Then, in this order:

- [ ] **Hand the hooks back** in each repository: `pre-commit install` (with Python pre-commit; add `-t TYPE` for each other hook type) replaces snp's script in place, or `snp uninstall` removes it and restores a foreign `.legacy` script. The [Migration Guide](Migration-Guide) has the full rollback.
- [ ] **Remove the alias** with `snp self alias uninstall`, if you created it.
- [ ] **Remove snp's cache** with `snp clean` (`~/.cache/snp`, or `$SNP_HOME` if you set it).
- [ ] **Remove the binary** with the command for your channel:

| Installed with | Remove with |
|---|---|
| shell or PowerShell installer | delete `snp` (`snp.exe`) from `$CARGO_HOME/bin`, e.g. `rm ~/.cargo/bin/snp` |
| Homebrew | `brew uninstall snp` |
| Cargo | `cargo uninstall snp` |
| pipx | `pipx uninstall snp-cli` |
| uv | `uv tool uninstall snp-cli` |
| release archive | delete the file you installed, e.g. `rm ~/.local/bin/snp` |

snp never touches pre-commit's cache, so Python pre-commit carries on exactly where it was. Configs need nothing either: snp never writes snp-only syntax into `.pre-commit-config.yaml`.

**Read next:** [Migration Guide](Migration-Guide) to switch existing repositories (and back), [CI Integration](CI-Integration) for pipelines, [Troubleshooting](Troubleshooting) if something does not work. The exhaustive reference is [installation.md](https://github.com/grok-rs/snp/blob/main/docs/user/installation.md) in the repository.

---
<p align="center"><a href="Getting-Started">← Getting Started</a> · <a href="Home">Home</a> · <a href="Migration-Guide">Migration Guide →</a></p>
