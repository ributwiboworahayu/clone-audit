# clone-audit

Zero-dependency **4-level duplicate code detector** and **AI coding agent skill** that matches JetBrains `DuplicatesFinder` on Type-1/Type-2 clones and goes further with **Type-3 (gapped/near-miss)** and **Type-4 (semantic/behavioral)** candidate detection.

Written in pure Python 3 stdlib — runs anywhere (Linux, macOS, Windows, CI/CD) in ~2–3 seconds on medium-to-large monorepos.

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

## Real-World Performance

Tested on a 717-file Rust + Laravel/Livewire monorepo:

- **155 Rust files** (`--prod-only --semantic`): **~2.7s**
- **562 PHP + Livewire Blade files** (`--prod-only --semantic`): **~2.4s**
- **717 files monorepo (`--diff --semantic`)**: **~5.8s**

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

### Install as Global CLI (`pipx` / `pip`)

```bash
pipx install .
# Then run anywhere:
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

## Usage as an AI Coding Agent Skill

This repository is also a ready-to-use **Agent Skill** (`SKILL.md` + `scripts/clone_audit.py`) compatible with Antigravity, Claude Code, Codex, and other `SKILL.md`-based agents:

```bash
# Example: install into Antigravity / Gemini skills directory
mkdir -p ~/.gemini/config/skills/dry-duplicate-audit
cp SKILL.md ~/.gemini/config/skills/dry-duplicate-audit/
cp -r scripts ~/.gemini/config/skills/dry-duplicate-audit/
```

When invoked, the agent runs `clone_audit.py`, reads both sides of any **TYPE-4** semantic candidates to filter out coincidental framework overlap, and applies safe DRY refactoring while respecting module boundaries.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
