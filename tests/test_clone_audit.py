import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "clone_audit.py"
sys.path.insert(0, str(ROOT / "scripts"))

import clone_audit  # noqa: E402


class CloneAuditTest(unittest.TestCase):
    def _scan(self, files: dict[str, str], *extra_args: str) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for rel, content in files.items():
                p = base / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(content, encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(SCRIPT), str(base), "--format", "json", *extra_args],
                capture_output=True,
                text=True,
                check=True,
            )
            return json.loads(proc.stdout)

    def test_detects_type1_exact_and_type2_renamed_rust(self) -> None:
        rs_code = """
pub fn save_customer(branch_id: i64, code: &str) -> Result<String, &'static str> {
    if branch_id <= 0 {
        return Err("branch_required");
    }
    let normalized = code.trim().to_ascii_uppercase();
    if normalized.is_empty() {
        return Err("code_required");
    }
    if normalized.len() > 32 {
        return Err("code_too_long");
    }
    Ok(normalized)
}

pub fn save_supplier(warehouse_id: i64, sku: &str) -> Result<String, &'static str> {
    if warehouse_id <= 0 {
        return Err("warehouse_required");
    }
    let cleaned = sku.trim().to_ascii_uppercase();
    if cleaned.is_empty() {
        return Err("sku_required");
    }
    if cleaned.len() > 32 {
        return Err("sku_too_long");
    }
    Ok(cleaned)
}
"""
        res = self._scan({"service.rs": rs_code}, "--min-lines", "6", "--min-tokens", "24")
        self.assertGreaterEqual(res["total_clones"], 1)
        types = {c["type"] for c in res["clones"]}
        self.assertTrue(types & {"TYPE-2", "TYPE-3"}, f"Expected TYPE-2/3, got {types}")

    def test_detects_type3_gapped_near_miss_clone(self) -> None:
        rs_code = """
pub fn create_order(tx: &mut Tx, branch_id: i64, code: &str, total: i64) -> Result<(), &'static str> {
    let bid = validate_branch(tx, branch_id)?;
    let currency = tx.get_default_currency()?;
    let norm = normalize_code(code, &currency)?;
    if tx.exists_by_code(&norm)? {
        return Err("duplicate_code");
    }
    if total == 0 {
        return Err("zero_total");
    }
    let next_seq = tx.next_sequence(bid)?;
    tx.insert_order(bid, &norm, next_seq, total)?;
    tx.record_audit("order.created", &norm)?;
    Ok(())
}

pub fn update_order(tx: &mut Tx, id: i64, branch_id: i64, code: &str, total: i64) -> Result<(), &'static str> {
    let bid = validate_branch(tx, branch_id)?;
    let currency = tx.get_default_currency()?;
    let norm = normalize_code(code, &currency)?;
    if tx.exists_by_code(&norm)? {
        return Err("duplicate_code");
    }
    // Extra guard inserted only in update path
    if total < 0 {
        return Err("negative_total");
    }
    if total == 0 {
        return Err("zero_total");
    }
    let next_seq = tx.next_sequence(bid)?;
    tx.insert_order(bid, &norm, next_seq, total)?;
    tx.record_audit("order.updated", &norm)?;
    Ok(())
}
"""
        res = self._scan({"orders.rs": rs_code}, "--min-lines", "6", "--min-tokens", "20")
        t3 = [c for c in res["clones"] if c["type"] == "TYPE-3"]
        self.assertTrue(t3, f"Expected TYPE-3 gapped clone, got {res['clones']}")

    def test_detects_type4_semantic_candidates_php(self) -> None:
        php_a = """<?php
class InvoiceService {
    public function approveInvoice(int $id, int $branchId): array {
        $this->authorizeAction('invoice.approve');
        if ($id <= 0) {
            throw new InvalidArgumentException('id');
        }
        $record = $this->findActiveRecord($id, $branchId);
        if (!$record) {
            return $this->failResponse('not_found');
        }
        $this->markStatusPosted($id);
        $this->writeAuditTrail('invoice.approved', $id);
        $this->flushSummaryCache($branchId);
        return $this->okResponse($record);
    }
}
"""
        php_b = """<?php
class PurchaseService {
    public function finalizeBill(int $billId, int $branchId, array $opts = []): array {
        $perm = 'bill.approve';
        $this->authorizeAction($perm);
        $found = $this->findActiveRecord($billId, $branchId);
        $isMissing = ($billId <= 0) || ($found === null);
        if ($isMissing) {
            $err = ['reason' => 'missing_bill', 'id' => $billId];
            return $this->failResponse($err['reason']);
        }
        $status = $opts['force'] ?? false;
        if ($status) {
            $this->markStatusPosted($billId);
        } else {
            $this->markStatusPosted($billId);
        }
        $meta = ['bill_id' => $billId, 'branch' => $branchId];
        $this->writeAuditTrail('bill.approved', $meta['bill_id']);
        $this->flushSummaryCache($meta['branch']);
        $payload = ['ok' => true, 'data' => $found];
        return $this->okResponse($payload['data']);
    }
}
"""
        res = self._scan(
            {"InvoiceService.php": php_a, "PurchaseService.php": php_b},
            "--semantic",
            "--min-lines",
            "6",
        )
        t4 = [c for c in res["clones"] if c["type"] == "TYPE-4"]
        self.assertTrue(t4, f"Expected TYPE-4 semantic candidate, got {res['clones']}")
        self.assertIn("markStatusPosted", t4[0]["detail"])

    def test_blade_php_extraction_preserves_line_numbers(self) -> None:
        blade = """<div>
    <h1>Header</h1>
</div>
<?php
$a = 1;
$b = 2;
?>
<div>Footer</div>
"""
        extracted = clone_audit.extract_blade_php(blade)
        lines = extracted.splitlines()
        self.assertEqual(lines[4].strip(), "$a = 1;")
        self.assertEqual(lines[5].strip(), "$b = 2;")

    def test_prod_only_excludes_rust_mod_tests_and_php_tests(self) -> None:
        rs_code = """
pub fn prod_fn() -> i32 { 42 }

#[cfg(test)]
mod tests {
    #[test]
    fn t1() {
        let a = 1; let b = 2; let c = 3; let d = 4; let e = 5; let f = 6;
        assert_eq!(a + b + c + d + e + f, 21);
    }
    #[test]
    fn t2() {
        let a = 1; let b = 2; let c = 3; let d = 4; let e = 5; let f = 6;
        assert_eq!(a + b + c + d + e + f, 21);
    }
}
"""
        res = self._scan(
            {"lib.rs": rs_code, "OrderTest.php": "<?php\nfunction test_x() { return 1; }\n"},
            "--prod-only",
            "--min-lines",
            "3",
            "--min-tokens",
            "12",
        )
        self.assertEqual(res["files_scanned"], 1)
        self.assertEqual(res["total_clones"], 0)

    def test_multi_language_python_type2(self) -> None:
        py_code = """
def calc_tax(items, rate):
    total = 0
    for item in items:
        if item.active and item.amount > 0:
            total += item.amount * rate
    if total < 0:
        raise ValueError("invalid")
    return round(total, 2)

def calc_fee(orders, pct):
    acc = 0
    for order in orders:
        if order.active and order.amount > 0:
            acc += order.amount * pct
    if acc < 0:
        raise ValueError("bad_fee")
    return round(acc, 2)
"""
        res = self._scan({"calc.py": py_code}, "--min-lines", "6", "--min-tokens", "20")
        self.assertGreaterEqual(res["total_clones"], 1)


if __name__ == "__main__":
    unittest.main()
