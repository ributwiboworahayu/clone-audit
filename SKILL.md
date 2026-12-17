---
name: clone-audit
description: >-
  4-level duplicate code detector (Type-1 exact, Type-2 renamed/JetBrains-parity,
  Type-3 gapped/near-miss, and Type-4 semantic/behavioral candidates) plus safe
  DRY refactoring workflow for Rust, PHP/Laravel/Livewire Blade, TypeScript/JS,
  Go, Python, Java, Kotlin, C/C++, C#, Swift, Dart, and Ruby. Use whenever auditing
  a codebase for duplicated code fragments, eliminating RustRover/PhpStorm
  "Duplicated code fragment" warnings, or running a pre-commit / pre-refactor DRY sweep.
---

# DRY & 4-Level Duplicate Code Audit

Detects all **4 clone levels** across 12 languages with no external dependencies:

| Level | What it catches | Plain `jscpd` | JetBrains IDE | `clone-audit` |
| :--- | :--- | :---: | :---: | :---: |
| **TYPE-1** | Exact copy-paste blocks | Yes | Yes | Yes |
| **TYPE-2** | Renamed variables and literals (statement-anchored Baker matching) | No | Yes | Yes |
| **TYPE-3** | Gapped, near-miss, or reordered clones (gap bridging + statement-shingle LCS) | No | Partial | **Yes** |
| **TYPE-4** | Semantic candidates (different syntax, shared domain call chain and control flow; verified by AI) | No | No | **Yes** |

## Detection workflow

Run `scripts/clone_audit.py` (or `clone-audit` if installed globally):

```bash
# 1. Pre-commit check (only clones touching uncommitted git changes)
python3 scripts/clone_audit.py <repo_or_dir> --prod-only --semantic --diff

# 2. Full production sweep (T1 + T2 + T3 + T4)
python3 scripts/clone_audit.py <target_dir> --prod-only --semantic --min-lines 6 --min-tokens 28 --max-results 40

# 3. Include tests
python3 scripts/clone_audit.py <target_dir> --min-lines 6 --min-tokens 28 --max-results 50

# 4. Machine-readable JSON output
python3 scripts/clone_audit.py <target_dir> --prod-only --semantic --format json
```

## AI verification protocol for TYPE-4 candidates

Because TYPE-4 candidates have different syntax, always read both A and B before deciding:
1. Confirm true semantic duplication: do A and B enforce the same business invariant or workflow?
2. Reject coincidental overlap: if A and B only share generic framework calls for unrelated rules, leave them separate.

## Safe refactoring loop

1. Scan the target using `clone_audit.py` (`--prod-only --semantic` or `--diff`).
2. Respect module boundaries: intra-module clones go to a private helper; cross-module pure/infra clones go to a shared helper; test clones go to a test helper.
3. Name helpers explicitly and avoid opaque callback wrappers that hide control flow.
4. Re-run `clone_audit.py` along with formatter, linter, and unit tests to confirm clone count dropped and behavior stayed intact.
