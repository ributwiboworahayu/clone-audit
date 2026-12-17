# clone-audit

Zero-dependency **4-level duplicate code detector** and **AI coding agent skill** that matches JetBrains `DuplicatesFinder` on Type-1/Type-2 clones and goes further with **Type-3 (gapped/near-miss)** and **Type-4 (semantic/behavioral)** candidate detection.

Written in pure Python 3 stdlib — runs anywhere (Linux, macOS, Windows, CI/CD) in ~2–3 seconds on medium-to-large monorepos.

![clone-audit benchmark demo](assets/demo.png)

## Why `clone-audit`?

| Level | Clone Type | Plain `jscpd` | JetBrains IDE | `clone-audit` |
| :--- | :--- | :---: | :---: | :---: |
| **TYPE-1** | Exact copy-paste blocks | Yes | Yes | Yes |
| **TYPE-2** | Renamed variables & literals (statement-anchored Baker's parameterized matching) | No | Yes | Yes |
| **TYPE-3** | Gapped, near-miss, or reordered clones (gap-bridging + function-level canonical statement-shingle LCS) | No | Partial | **Yes** |
| **TYPE-4** | Semantic / behavioral candidates (different syntax, shared domain call-chain & control-flow skeleton) | No | No | **Yes** |

## Supported Languages (12)

- **Rust** (`.rs`) — including automatic `#[cfg(test)] mod tests` stripping with `--prod-only`
- **PHP & Laravel / Livewire Blade** (`.php`, `.blade.php` PHP blocks)
- **TypeScript / JavaScript** (`.ts`, `.tsx`, `.js`, `.jsx`, `.mjs`, `.cjs`)
- **Go** (`.go`)
- **Python** (`.py`)
- **Java** (`.java`), **Kotlin** (`.kt`, `.kts`)
- **C / C++** (`.c`, `.h`, `.cc`, `.cpp`, `.hpp`)
- **C#** (`.cs`), **Swift** (`.swift`), **Dart** (`.dart`), **Ruby** (`.rb`)

## Performance & Reproducible Benchmark

### 1. Public Open-Source Repo (`BurntSushi/ripgrep` @ `3e85c6c`)

Anyone can reproduce this exact benchmark on a real Rust codebase:

```bash
git clone --depth 1 https://github.com/BurntSushi/ripgrep.git /tmp/bench-ripgrep
time python3 scripts/clone_audit.py /tmp/bench-ripgrep/crates --prod-only --semantic --max-results 6
```

Measured on Linux (`Python 3.10.12`, 8 CPUs):
- **86 Rust files** -> **`2.18s`** (`2,498` clones: `T1=84`, `T2=1,893`, `T3=457`, `T4=64`)

### 2. Private Production Monorepo Reference

Tested on a 717-file production Rust + Laravel/Livewire monorepo:

- **155 Rust files** (`--prod-only --semantic`): **~2.7s**
- **562 PHP + Livewire Blade files** (`--prod-only --semantic`): **~2.4s**
- **717 files monorepo (`--diff --semantic`)**: **~5.8s**

### 3. Built-in Synthetic Multi-Language Benchmark

Run the zero-dependency synthetic benchmark on your own machine (generates 600 Rust/PHP/TS/Python files with seeded T1–T4 clones in a temp dir):

```bash
python3 scripts/benchmark.py
# Or stress-test with more files:
python3 scripts/benchmark.py --files 1500
```

Sample output (`Python 3.10.12`, Linux):

```text
clone-audit benchmark | Python 3.10.12 | Linux (8 CPUs)
Generated 600 files (6,057 LOC) across Rust/PHP/TS/Python

- Rust subset (--prod-only --semantic)
  files=200 | time=0.13s | clones=190 (T1=0, T2=0, T3=190, T4=0)
- PHP subset (--prod-only --semantic)
  files=200 | time=0.11s | clones=120 (T1=0, T2=56, T3=0, T4=64)
- Full multi-language corpus (--prod-only --semantic)
  files=600 | time=0.21s | clones=310 (T1=0, T2=56, T3=190, T4=64)
```

Or time it directly on any local repository:

```bash
time python3 scripts/clone_audit.py /path/to/your-repo --prod-only --semantic
```

## Usage (CLI)

### Run Directly (Zero Install)

```bash
# 1. Fast pre-commit check (only clones touching uncommitted git changes)
python3 scripts/clone_audit.py src/ app/ --prod-only --semantic --diff

# 2. Full production sweep (T1 + T2 + T3 + T4)
python3 scripts/clone_audit.py src/ --prod-only --semantic --min-lines 6 --min-tokens 28

# 3. Full sweep including test suites
python3 scripts/clone_audit.py src/ --min-lines 6 --min-tokens 28 --max-results 50

# 4. Machine-readable JSON output for CI or custom triage
python3 scripts/clone_audit.py src/ --prod-only --semantic --format json
```

### Install as Global CLI (`pipx` / `uvx`)

```bash
# Install permanently from GitHub
pipx install git+https://github.com/ributwiboworahayu/clone-audit.git

# Or run one-off without installing (via uv)
uvx --from git+https://github.com/ributwiboworahayu/clone-audit.git \
  clone-audit src/ --prod-only --semantic --diff
```

### Key Flags

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--min-lines` | `6` | Minimum cloned lines per match |
| `--min-tokens` | `28` | Minimum cloned tokens for Type-1/2 seed windows |
| `--min-similarity` | `0.68` | Minimum LCS similarity (`0.0`–`1.0`) for Type-3 function near-miss |
| `--prod-only` | `false` | Exclude test directories, `*Test.php`, `*_test.go`, `*.test.ts`, and Rust `#[cfg(test)] mod tests` |
| `--no-type3` | `false` | Disable Type-3 gapped/near-miss detection |
| `--semantic` | `false` | Enable Type-4 semantic/behavioral candidate extraction |
| `--diff [REF]` | `None` | Report only clones touching changed git files (default: working tree + staged + untracked, or pass e.g. `--diff main`) |
| `--format` | `text` | Output format: `text` or `json` |
| `--max-results` | `50` | Maximum clones printed |

## Install as an AI Coding Agent Skill

`clone-audit` ships as a standard **`SKILL.md` + `scripts/`** package compatible with **Antigravity, Claude Code, Codex, Cursor, Gemini CLI, Windsurf**, and other Agent Skills-compatible tools.

### 1. One-Command Install via `skills.sh` (Recommended)

```bash
npx skills add ributwiboworahayu/clone-audit
```

Select your coding agent(s) when prompted, then restart your agent session.

### 2. Manual Install (Per Agent)

Clone once and copy into your agent's skill directory:

```bash
git clone --depth 1 https://github.com/ributwiboworahayu/clone-audit.git /tmp/clone-audit
```

Then pick your agent:

**Antigravity / Gemini CLI (global):**
```bash
mkdir -p ~/.gemini/config/skills/clone-audit
cp /tmp/clone-audit/SKILL.md ~/.gemini/config/skills/clone-audit/
cp -r /tmp/clone-audit/scripts ~/.gemini/config/skills/clone-audit/
```

**Claude Code (global or project-local `.claude/skills/clone-audit`):**
```bash
mkdir -p ~/.claude/skills/clone-audit
cp /tmp/clone-audit/SKILL.md ~/.claude/skills/clone-audit/
cp -r /tmp/clone-audit/scripts ~/.claude/skills/clone-audit/
```

**Codex / Cursor / Generic `.agents` (project-local):**
```bash
mkdir -p .agents/skills/clone-audit
cp /tmp/clone-audit/SKILL.md .agents/skills/clone-audit/
cp -r /tmp/clone-audit/scripts .agents/skills/clone-audit/
```

Clean up `/tmp/clone-audit` and restart your agent session so it detects `clone-audit`.

### 3. How to Use in Agent Chat

Once installed, trigger it naturally or by skill name:

- *"Run `clone-audit` on `src/` (`--prod-only --semantic`) and list the top real DRY refactors."*
- *"Check my uncommitted changes for duplicates with `clone-audit --diff` before I commit."*
- *"Verify whether the TYPE-4 semantic candidates in `modules/billing` are true logic duplicates."*

When invoked, the agent runs `scripts/clone_audit.py`, inspects both sides of any **TYPE-4** semantic candidates to filter out coincidental framework overlap, and applies safe DRY refactoring while respecting module boundaries.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
