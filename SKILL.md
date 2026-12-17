---
name: dry-duplicate-audit
description: >-
  4-level duplicate code detector (Type-1 exact, Type-2 renamed/JetBrains-parity,
  Type-3 gapped/near-miss, and Type-4 semantic/behavioral candidates) plus safe
  DRY refactoring workflow for Rust, PHP/Laravel/Livewire Blade, TypeScript/JS,
  Go, Python, Java, Kotlin, C/C++, C#, Swift, Dart, and Ruby. Use whenever auditing
  a codebase for duplicated code fragments, eliminating RustRover/PhpStorm
  "Duplicated code fragment" warnings, or running a pre-commit / pre-refactor DRY sweep.
---

# DRY & 4-Level Duplicate Code Audit

Detects all **4 clone levels** across 12 languages with zero external dependencies:

| Level | What It Catches | Beats Plain `jscpd`? | Beats JetBrains IDE? |
| :--- | :--- | :---: | :---: |
| **TYPE-1** | Exact copy-paste blocks | Parity | Parity |
| **TYPE-2** | Renamed variables/literals (statement-anchored Baker's positional matching) | Yes | Parity |
| **TYPE-3** | Gapped / near-miss / reordered clones (gap-bridging + function-level canonical statement-shingle LCS) | Yes | **Yes** |
| **TYPE-4** | Semantic / behavioral candidates (different syntax, same domain call-chain & CF skeleton — verified by AI) | Yes | **Yes** |

## Detection Workflow

Run `scripts/clone_audit.py` (or `clone-audit` if installed globally):

```bash
# 1. Pre-commit fast check (only clones touching uncommitted git changes)
python3 scripts/clone_audit.py <repo_or_dir> --prod-only --semantic --diff

# 2. Full production sweep (T1 + T2 + T3 + T4)
python3 scripts/clone_audit.py <target_dir> --prod-only --semantic --min-lines 6 --min-tokens 28 --max-results 40

# 3. Include tests
python3 scripts/clone_audit.py <target_dir> --min-lines 6 --min-tokens 28 --max-results 50

# 4. Machine-readable JSON output
python3 scripts/clone_audit.py <target_dir> --prod-only --semantic --format json
```

## AI Verification Protocol for TYPE-4 (Semantic) Candidates

Because TYPE-4 candidates intentionally have **different syntax**, always read both A and B before deciding:
1. **Confirm true semantic duplication**: Do A and B enforce the same business invariant or workflow?
2. **Reject coincidental overlap**: If A and B merely share generic framework calls for unrelated rules, skip refactoring.

## Safe Refactoring Loop

1. Scan target using `clone_audit.py` (`--prod-only --semantic` or `--diff`).
2. Respect module boundaries: intra-module clones -> private helper; cross-module pure/infra clones -> shared helper/kernel; test clones -> test helper.
3. Name helpers explicitly — never opaque callback wrappers that obscure control flow.
4. Re-run `clone_audit.py` plus formatter, linter, and unit tests to confirm clone count dropped and behavior is preserved.
