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

[Demo](#demo) · [Why](#why-clone-audit) · [Install](#install) · [Benchmarks](#benchmarks) · [CLI reference](#cli-reference) · [FAQ](#faq)

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero-2ea44f?style=flat-square)](scripts/clone_audit.py)
[![12 Languages](https://img.shields.io/badge/languages-12-7952b3?style=flat-square)](#supported-languages)
[![skills.sh](https://img.shields.io/badge/skills.sh-compatible-0f172a?style=flat-square)](#install)
[![MIT License](https://img.shields.io/badge/license-MIT-f4c430?style=flat-square)](LICENSE)

</div>

---

**clone-audit** is a duplicate code detector and AI coding agent skill written in Python 3 with no external dependencies. It catches four clone levels: exact copy-paste, renamed variables and literals, gapped near-misses, and functions that share a call chain and control-flow shape despite different syntax. It runs directly on your repo, filters to changed files with `--diff`, and finishes in a few seconds on hundreds of files.

## Demo

<p align="center">
  <img src="assets/demo.png" alt="clone-audit running on BurntSushi/ripgrep and a synthetic 600-file multi-language benchmark" width="100%" />
</p>

## Why `clone-audit`?

Token tools like `jscpd` only catch exact copy-paste. Rename a variable or insert two guard lines in the middle and they miss it, even when JetBrains IDEs (`DuplicatesFinder`) still warn on the block. `clone-audit` matches JetBrains on **Type-1** and **Type-2**, then adds **Type-3** and **Type-4** detection:

| Level | What it catches | Plain `jscpd` | JetBrains IDE | `clone-audit` |
| :--- | :--- | :---: | :---: | :---: |
| **TYPE-1** | Exact copy-paste blocks | Yes | Yes | Yes |
| **TYPE-2** | Renamed variables and literals (statement-anchored Baker matching) | No | Yes | Yes |
| **TYPE-3** | Gapped, near-miss, or reordered clones (gap bridging + statement-shingle LCS) | No | Partial | **Yes** |
| **TYPE-4** | Semantic candidates (different syntax, shared call chain and control flow) | No | No | **Yes** |

<details>
<summary>Examples of Type-2, Type-3, and Type-4 clones caught</summary>

- **TYPE-2 (renamed):** `save_customer(branch_id, code)` and `save_supplier(warehouse_id, sku)` use different variable names and error strings, with identical structure.
- **TYPE-3 (gapped):** `create_order` and `update_order` run the same validation and audit steps, except `update_order` adds an `if total < 0` check in the middle.
- **TYPE-4 (semantic candidate):** `approveInvoice` uses linear early returns while `finalizeBill` builds `$meta`/`$payload` arrays and an `if/else` branch. Their tokens look different, yet both call `authorizeAction`, `findActiveRecord`, `markStatusPosted`, `writeAuditTrail`, `flushSummaryCache`, and `okResponse` in a similar control-flow shape.

</details>

## Supported languages

Supports **12 languages** and skips `vendor/`, `node_modules/`, `target/`, `Stubs/`, and test suites when `--prod-only` is set:

`Rust (.rs)` · `PHP & Livewire Blade (.php, .blade.php)` · `TypeScript / JavaScript (.ts, .tsx, .js, .jsx, .mjs, .cjs)` · `Go (.go)` · `Python (.py)` · `Java (.java)` · `Kotlin (.kt, .kts)` · `C / C++ (.c, .h, .cc, .cpp, .hpp)` · `C# (.cs)` · `Swift (.swift)` · `Dart (.dart)` · `Ruby (.rb)`

## Install

Use `clone-audit` as an **AI coding agent skill** (`SKILL.md` + `scripts/`) or as a **standalone CLI**.

### AI coding agents (`skills.sh`, recommended)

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

### Standalone CLI (`pipx`, `uvx`, or direct Python)

```bash
# Install globally with pipx
pipx install git+https://github.com/ributwiboworahayu/clone-audit.git

# Run once via uvx without installing
uvx --from git+https://github.com/ributwiboworahayu/clone-audit.git \
  clone-audit src/ --prod-only --semantic --diff

# Run the script directly with Python 3
python3 scripts/clone_audit.py src/ --prod-only --semantic
```

### In agent chat

- "Run `clone-audit` on `src/` (`--prod-only --semantic`) and list real DRY refactors."
- "Audit my uncommitted git changes with `clone-audit --diff` before I commit."
- "Check the TYPE-4 semantic candidates in `modules/billing` and confirm which pairs duplicate business logic."

## Benchmarks

### 1. Public repository (`BurntSushi/ripgrep` @ `3e85c6c`)

Reproduce this run on a real Rust codebase:

```bash
git clone --depth 1 https://github.com/BurntSushi/ripgrep.git /tmp/bench-ripgrep
time python3 scripts/clone_audit.py /tmp/bench-ripgrep/crates --prod-only --semantic --max-results 6
```

Measured on Linux (`Python 3.10.12`, 8 CPUs):
- 86 Rust files scanned in **2.18s** (`2,498` clones: `T1=84`, `T2=1,893`, `T3=457`, `T4=64`).

### 2. Synthetic multi-language benchmark

Run the built-in benchmark on your own machine. It generates 600 Rust, PHP, TypeScript, and Python files with seeded clones in a temp directory and times the scan:

```bash
python3 scripts/benchmark.py
# Or increase file count:
python3 scripts/benchmark.py --files 1500
```

### 3. Production monorepo measurement

Measured on a 717-file Rust + Laravel/Livewire monorepo (Linux, `Python 3.10.12`, 8 CPUs):
- 155 Rust files (`--prod-only --semantic`): **2.7s**
- 562 PHP and Livewire Blade files (`--prod-only --semantic`): **2.4s**
- 717 files across both stacks (`--diff --semantic`): **5.8s**

## CLI reference

```bash
# Pre-commit check (only clones touching uncommitted git changes)
clone-audit src/ app/ --prod-only --semantic --diff

# Compare current branch against main
clone-audit src/ --prod-only --semantic --diff main

# Machine-readable JSON for CI
clone-audit src/ --prod-only --semantic --format json
```

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--min-lines` | `6` | Minimum cloned lines per match |
| `--min-tokens` | `28` | Minimum cloned tokens for Type-1/2 seed windows |
| `--min-similarity` | `0.68` | Minimum LCS similarity (`0.0` to `1.0`) for Type-3 function near-miss |
| `--prod-only` | `false` | Exclude test directories, `*Test.php`, `*_test.go`, `*.test.ts`, and Rust `#[cfg(test)] mod tests` |
| `--no-type3` | `false` | Disable Type-3 gapped/near-miss detection |
| `--semantic` | `false` | Enable Type-4 semantic candidate extraction |
| `--diff [REF]` | `None` | Report only clones touching changed git files (default: worktree + staged + untracked) |
| `--format` | `text` | Output format: `text` or `json` |
| `--max-results` | `50` | Maximum clones printed |

## FAQ

**Does `clone-audit` require Node.js, Rust, or Tree-sitter?**  
No. The detector is a single Python 3 stdlib script ([scripts/clone_audit.py](scripts/clone_audit.py)).

**Why are TYPE-4 matches labeled semantic candidates?**  
Two functions can share framework calls (like `begin_tx` or `toastSuccess`) for unrelated business rules. `clone-audit` narrows thousands of functions down to the few pairs worth reading, so you or an AI agent can verify both sides before refactoring.

**How do I run the test suite?**  
```bash
python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
