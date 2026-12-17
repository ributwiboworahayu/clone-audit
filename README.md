<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.png">
    <img src="assets/banner-light.png" alt="clone-audit" width="100%" />
  </picture>
</p>

<div align="center">

# 4-Level Duplicate Code Detector for CLI & AI Agents

<code>npx skills add ributwiboworahayu/clone-audit</code>

[Demo](#demo) · [Why](#why-clone-audit) · [Install](#install) · [Benchmarks](#benchmarks) · [CLI Reference](#cli-reference) · [FAQ](#faq)

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-2ea44f?style=flat-square)](scripts/clone_audit.py)
[![12 Languages](https://img.shields.io/badge/languages-12-7952b3?style=flat-square)](#supported-languages)
[![skills.sh](https://img.shields.io/badge/skills.sh-compatible-0f172a?style=flat-square)](#install)
[![MIT License](https://img.shields.io/badge/license-MIT-f4c430?style=flat-square)](LICENSE)

</div>

---

**clone-audit** is a zero-dependency static analyzer and AI coding agent skill that catches duplicate code across **all four clone levels** — from exact copy-paste blocks to renamed variables, gapped near-misses, and semantically identical workflows written with different syntax. Pure Python 3 stdlib, no Node, no Tree-sitter binary, no database; scans hundreds of files in ~2 seconds and integrates cleanly with `git diff` pre-commit checks or AI refactoring loops.

## Demo

<p align="center">
  <img src="assets/demo.png" alt="clone-audit running on BurntSushi/ripgrep and synthetic 600-file multi-language benchmark" width="100%" />
</p>

## Why `clone-audit`?

Plain token tools like `jscpd` only catch exact copy-paste. Rename a variable or insert two guard lines in the middle and they go blind — while JetBrains IDEs (`DuplicatesFinder`) still flag the fragment. `clone-audit` matches JetBrains on **Type-1/Type-2** and extends detection to **Type-3** and **Type-4**:

| Level | What It Catches | Plain `jscpd` | JetBrains IDE | `clone-audit` |
| :--- | :--- | :---: | :---: | :---: |
| **TYPE-1** | Exact copy-paste blocks | Yes | Yes | Yes |
| **TYPE-2** | Renamed variables & literals (statement-anchored Baker's matching) | No | Yes | Yes |
| **TYPE-3** | Gapped, near-miss, or reordered clones (gap-bridging + statement-shingle LCS) | No | Partial | **Yes** |
| **TYPE-4** | Semantic / behavioral candidates (different syntax, shared call-chain & control-flow) | No | No | **Yes** |

<details>
<summary>See concrete examples of Type-2, Type-3, and Type-4 clones caught</summary>

- **TYPE-2 (Renamed)**: `save_customer(branch_id, code)` vs `save_supplier(warehouse_id, sku)` — different variable names and error strings, identical structure.
- **TYPE-3 (Gapped / Near-Miss)**: `create_order` vs `update_order` — same validation + audit pipeline, except `update_order` inserts an extra `if total < 0` guard in the middle.
- **TYPE-4 (Semantic Candidate)**: `approveInvoice` (linear early returns) vs `finalizeBill` (intermediate `$meta`/`$payload` arrays + `if/else` branch) — low token similarity, yet both execute `authorizeAction -> findActiveRecord -> markStatusPosted -> writeAuditTrail -> flushSummaryCache -> okResponse`.

</details>

## Supported Languages

Works out of the box on **12 languages** and automatically skips `vendor/`, `node_modules/`, `target/`, `Stubs/`, and test suites when `--prod-only` is set:

`Rust (.rs)` · `PHP & Livewire Blade (.php, .blade.php)` · `TypeScript / JavaScript (.ts, .tsx, .js, .jsx, .mjs, .cjs)` · `Go (.go)` · `Python (.py)` · `Java (.java)` · `Kotlin (.kt, .kts)` · `C / C++ (.c, .h, .cc, .cpp, .hpp)` · `C# (.cs)` · `Swift (.swift)` · `Dart (.dart)` · `Ruby (.rb)`

## Install

Use `clone-audit` either as an **AI coding agent skill** (`SKILL.md` + `scripts/`) or as a **standalone CLI**.

### AI Coding Agents (`skills.sh` — recommended)

```bash
npx skills add ributwiboworahayu/clone-audit
```

Select your agent(s) when prompted, then restart your session.

<details>
<summary>Manual install per agent (Antigravity, Claude Code, Codex, Cursor)</summary>

Clone once:
```bash
git clone --depth 1 https://github.com/ributwiboworahayu/clone-audit.git /tmp/clone-audit
```

**Antigravity / Gemini CLI (global):**
```bash
mkdir -p ~/.gemini/config/skills/clone-audit
cp /tmp/clone-audit/SKILL.md ~/.gemini/config/skills/clone-audit/
cp -r /tmp/clone-audit/scripts ~/.gemini/config/skills/clone-audit/
```

**Claude Code (global or project `.claude/skills/clone-audit`):**
```bash
mkdir -p ~/.claude/skills/clone-audit
cp /tmp/clone-audit/SKILL.md ~/.claude/skills/clone-audit/
cp -r /tmp/clone-audit/scripts ~/.claude/skills/clone-audit/
```

**Codex / Cursor / `.agents` (project-local):**
```bash
mkdir -p .agents/skills/clone-audit
cp /tmp/clone-audit/SKILL.md .agents/skills/clone-audit/
cp -r /tmp/clone-audit/scripts .agents/skills/clone-audit/
```

Remove `/tmp/clone-audit` and restart your agent session.

</details>

### Standalone CLI (`pipx` / `uvx` / zero-install)

```bash
# Install globally with pipx
pipx install git+https://github.com/ributwiboworahayu/clone-audit.git

# Or run one-off via uvx (no install)
uvx --from git+https://github.com/ributwiboworahayu/clone-audit.git \
  clone-audit src/ --prod-only --semantic --diff

# Or run the single script directly with Python 3
python3 scripts/clone_audit.py src/ --prod-only --semantic
```

### Triggering in Agent Chat

- *"Run `clone-audit` on `src/` (`--prod-only --semantic`) and list the highest-value DRY refactors."*
- *"Audit my uncommitted git changes with `clone-audit --diff` before I commit."*
- *"Check the TYPE-4 semantic candidates in `modules/billing` and confirm which ones are true logic duplicates."*

## Benchmarks

### 1. Public Open-Source Repository (`BurntSushi/ripgrep` @ `3e85c6c`)

Reproduce directly on a real Rust codebase:

```bash
git clone --depth 1 https://github.com/BurntSushi/ripgrep.git /tmp/bench-ripgrep
time python3 scripts/clone_audit.py /tmp/bench-ripgrep/crates --prod-only --semantic --max-results 6
```

Measured on Linux (`Python 3.10.12`, 8 CPUs):
- **86 Rust files** -> **`2.18s`** (`2,498` clones: `T1=84`, `T2=1,893`, `T3=457`, `T4=64`)

### 2. Built-In Synthetic Multi-Language Benchmark

Verify on your own hardware in one command (generates 600 Rust/PHP/TS/Python files with seeded T1–T4 clones in a temp directory):

```bash
python3 scripts/benchmark.py
# Stress-test with more files:
python3 scripts/benchmark.py --files 1500
```

### 3. Production Monorepo Reference

Measured on a 717-file production Rust + Laravel/Livewire monorepo:
- **155 Rust files** (`--prod-only --semantic`): **~2.7s**
- **562 PHP + Livewire Blade files** (`--prod-only --semantic`): **~2.4s**
- **717 files monorepo (`--diff --semantic`)**: **~5.8s**

## CLI Reference

```bash
# Fast pre-commit check (only clones touching uncommitted git changes)
clone-audit src/ app/ --prod-only --semantic --diff

# Compare current branch against main
clone-audit src/ --prod-only --semantic --diff main

# Machine-readable JSON for CI pipelines
clone-audit src/ --prod-only --semantic --format json
```

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--min-lines` | `6` | Minimum cloned lines per match |
| `--min-tokens` | `28` | Minimum cloned tokens for Type-1/2 seed windows |
| `--min-similarity` | `0.68` | Minimum LCS similarity (`0.0`–`1.0`) for Type-3 function near-miss |
| `--prod-only` | `false` | Exclude test directories, `*Test.php`, `*_test.go`, `*.test.ts`, and Rust `#[cfg(test)] mod tests` |
| `--no-type3` | `false` | Disable Type-3 gapped/near-miss detection |
| `--semantic` | `false` | Enable Type-4 semantic/behavioral candidate extraction |
| `--diff [REF]` | `None` | Report only clones touching changed git files (default: worktree + staged + untracked) |
| `--format` | `text` | Output format: `text` or `json` |
| `--max-results` | `50` | Maximum clones printed |

## FAQ

**Does `clone-audit` require Node.js, Rust, or Tree-sitter?**  
No. The entire detector is a single pure Python 3 stdlib script ([scripts/clone_audit.py](scripts/clone_audit.py)).

**Why are TYPE-4 matches labeled "semantic candidates"?**  
Two functions can legitimately share framework calls (like `begin_tx` or `toastSuccess`) for unrelated business rules. `clone-audit` narrows thousands of functions down to high-signal pairs so a human or AI agent can inspect both sides before refactoring.

**How do I run the test suite?**  
```bash
python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
