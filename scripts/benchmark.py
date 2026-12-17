#!/usr/bin/env python3
"""
Reproducible multi-language benchmark for clone-audit.

Generates a synthetic Rust + PHP + TypeScript + Python codebase in a temporary
directory (default: 600 files), seeds realistic Type-1/2/3/4 clones, and measures
exact wall-clock scan time with zero external dependencies.

Usage:
    python3 scripts/benchmark.py
    python3 scripts/benchmark.py --files 1000
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "clone_audit.py"


def generate_rust_file(idx: int) -> str:
    extra_guard = (
        f'    if amount_{idx} < 0 {{\n        return Err("negative_amount_{idx}");\n    }}\n'
        if idx % 3 == 0
        else ""
    )
    # Every 20th file shares a realistic Type-2/Type-3 service pattern
    if idx % 20 in (0, 1):
        v = f"v{idx}"
        return f"""pub fn process_record_{idx}(tx: &mut Tx, branch_{v}: i64, code_{v}: &str, amount_{idx}: i64) -> Result<String, &'static str> {{
    if branch_{v} <= 0 {{
        return Err("branch_required");
    }}
    let norm_{v} = code_{v}.trim().to_ascii_uppercase();
    if norm_{v}.is_empty() {{
        return Err("code_required");
    }}
    if tx.exists_by_code(&norm_{v})? {{
        return Err("duplicate_code");
    }}
{extra_guard}    let seq_{v} = tx.next_sequence(branch_{v})?;
    tx.save_entry(branch_{v}, &norm_{v}, seq_{v}, amount_{idx})?;
    tx.record_audit("entity.saved", &norm_{v})?;
    Ok(norm_{v})
}}
"""
    return f"""pub fn compute_metric_{idx}(input: i64, factor: i64) -> Result<i64, &'static str> {{
    let base = input.saturating_mul(factor + {idx});
    if base < {idx % 7} {{
        return Err("invalid_metric_{idx}");
    }}
    let mut acc = base;
    for step in 0..{(idx % 5) + 2} {{
        acc = acc.saturating_add(step * {(idx % 11) + 1});
    }}
    Ok(acc - {(idx % 13)})
}}
"""


def generate_php_file(idx: int) -> str:
    if idx % 25 == 0:
        return f"""<?php
class ServiceA{idx} {{
    public function approveDoc{idx}(int $id, int $branchId): array {{
        $this->authorizeAction('doc.approve');
        if ($id <= 0) {{
            throw new InvalidArgumentException('id');
        }}
        $record = $this->findActiveRecord($id, $branchId);
        if (!$record) {{
            return $this->failResponse('not_found');
        }}
        $this->markStatusPosted($id);
        $this->writeAuditTrail('doc.approved', $id);
        $this->flushSummaryCache($branchId);
        return $this->okResponse($record);
    }}
}}
"""
    if idx % 25 == 1:
        return f"""<?php
class ServiceB{idx} {{
    public function finalizeDoc{idx}(int $docId, int $branchId, array $opts = []): array {{
        $perm = 'doc.finalize';
        $this->authorizeAction($perm);
        $found = $this->findActiveRecord($docId, $branchId);
        $missing = ($docId <= 0) || ($found === null);
        if ($missing) {{
            $err = ['reason' => 'missing', 'id' => $docId];
            return $this->failResponse($err['reason']);
        }}
        $force = $opts['force'] ?? false;
        if ($force) {{
            $this->markStatusPosted($docId);
        }} else {{
            $this->markStatusPosted($docId);
        }}
        $this->writeAuditTrail('doc.finalized', $docId);
        $this->flushSummaryCache($branchId);
        return $this->okResponse($found);
    }}
}}
"""
    return f"""<?php
class Handler{idx} {{
    public function handle{idx}(array $payload): array {{
        $value = (int)($payload['v_{idx}'] ?? {idx});
        $scaled = $value * {(idx % 9) + 2};
        if ($scaled > {100 + idx}) {{
            return ['status' => 'capped_{idx}', 'val' => {100 + idx}];
        }}
        return ['status' => 'ok_{idx}', 'val' => $scaled + {(idx % 4)}];
    }}
}}
"""


def generate_ts_file(idx: int) -> str:
    return f"""export function formatRow{idx}(id: number, label: string): string {{
  const clean = label.trim();
  if (!clean) {{
    return "empty-{idx}";
  }}
  const score = id * {(idx % 7) + 2} + {idx};
  return `${{clean}}:${{score}}`;
}}
"""


def generate_py_file(idx: int) -> str:
    return f"""def evaluate_rule_{idx}(items, threshold={idx % 10}):
    total = 0
    for item in items:
        if item > threshold:
            total += item * {(idx % 5) + 1}
    return total + {idx}
"""


def run_case(label: str, target: Path) -> dict:
    t0 = time.perf_counter()
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            str(target),
            "--prod-only",
            "--semantic",
            "--format",
            "json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    elapsed = time.perf_counter() - t0
    data = json.loads(proc.stdout)
    return {"label": label, "elapsed": elapsed, **data}


def main() -> int:
    parser = argparse.ArgumentParser(description="Reproducible benchmark for clone-audit")
    parser.add_argument("--files", type=int, default=600, help="Total synthetic files to generate (default: 600)")
    args = parser.parse_args()

    n_rs = args.files // 3
    n_php = args.files // 3
    n_ts = args.files // 6
    n_py = args.files - n_rs - n_php - n_ts

    with tempfile.TemporaryDirectory(prefix="clone-audit-bench-") as tmp:
        root = Path(tmp)
        total_lines = 0

        for i in range(n_rs):
            p = root / "rust" / f"mod_{i:04d}.rs"
            p.parent.mkdir(parents=True, exist_ok=True)
            txt = generate_rust_file(i)
            p.write_text(txt, encoding="utf-8")
            total_lines += txt.count("\n")

        for i in range(n_php):
            p = root / "php" / f"Handler{i:04d}.php"
            p.parent.mkdir(parents=True, exist_ok=True)
            txt = generate_php_file(i)
            p.write_text(txt, encoding="utf-8")
            total_lines += txt.count("\n")

        for i in range(n_ts):
            p = root / "ts" / f"util_{i:04d}.ts"
            p.parent.mkdir(parents=True, exist_ok=True)
            txt = generate_ts_file(i)
            p.write_text(txt, encoding="utf-8")
            total_lines += txt.count("\n")

        for i in range(n_py):
            p = root / "py" / f"rule_{i:04d}.py"
            p.parent.mkdir(parents=True, exist_ok=True)
            txt = generate_py_file(i)
            p.write_text(txt, encoding="utf-8")
            total_lines += txt.count("\n")

        print(
            f"clone-audit benchmark | Python {platform.python_version()} | "
            f"{platform.system()} ({os.cpu_count()} CPUs)"
        )
        print(f"Generated {args.files} files ({total_lines:,} LOC) across Rust/PHP/TS/Python\n")

        cases = [
            ("Rust subset (--prod-only --semantic)", root / "rust"),
            ("PHP subset (--prod-only --semantic)", root / "php"),
            ("Full multi-language corpus (--prod-only --semantic)", root),
        ]
        for label, path in cases:
            res = run_case(label, path)
            c = res["counts"]
            print(
                f"- {res['label']}\n"
                f"  files={res['files_scanned']} | time={res['elapsed']:.2f}s | "
                f"clones={res['total_clones']} "
                f"(T1={c['TYPE-1']}, T2={c['TYPE-2']}, T3={c['TYPE-3']}, T4={c['TYPE-4']})"
            )

    return 0


if __name__ == "__main__":
    sys.exit(main())
