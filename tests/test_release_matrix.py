import copy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "scripts/check_release_matrix.py"
INTEGRITY = ROOT / "scripts/check_release_integrity.sh"
SHA = "a" * 40
CHECKS = ["preview", "codeReview", "defaultBranch", "userVerification", "syntheticProbes",
          "dataAfter", "runtimeLogs", "aliasDrift", "publicEntrypoints", "worktreeSync", "worktreeCleanup"]


def passed():
    return {"status": "passed", "evidence": ["evidence.txt"]}


def release():
    rows = []
    for platform in ["web", "desktop"]:
        rows.append({"id": platform, "decision": "publish", "repository": "repo",
                     "reason": "shared date and storage fixes", "sourceCommit": SHA,
                     "version": "2.4.1", "entrypoint": "https://" + platform + ".example.invalid/",
                     "evidence": ["evidence.txt"], "rollbackEvidence": ["evidence.txt"],
                     "deployment": {"id": "build-42", "sourceCommit": SHA, "version": "2.4.1",
                                    "entrypoint": "https://" + platform + ".example.invalid/",
                                    "environment": "production", "behaviorId": "calendar-range-fix",
                                    "evidence": ["evidence.txt"]},
                     "regression": passed(), "verification": passed()})
    rows.append({"id": "mobile", "decision": "unchanged", "reason": "no mobile entry exists",
                 "evidence": ["evidence.txt"], "verification": passed()})
    return {"schemaVersion": 1, "environment": "production", "status": "complete",
            "candidateCommit": SHA, "userVisibleChange": True, "behaviorId": "calendar-range-fix",
            "inventory": "inventory.json", "impactEvidence": ["evidence.txt"],
            "approval": {"status": "approved", "source": "user", "candidateCommit": SHA,
                         "environment": "production", "evidence": ["evidence.txt"]},
            "systems": rows, "checks": {key: passed() for key in CHECKS}}


def inventory():
    return {"schemaVersion": 1, "systems": [{"id": p, "platform": p, "present": p != "mobile",
             "evidence": ["evidence.txt"]} for p in ["web", "desktop", "mobile"]]}


class MatrixTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "evidence.txt").write_text("Isolated fixture: entry inspection and test evidence.\n")
        self.matrix = release()
        self.inventory = inventory()

    def run_gate(self, ok=False, stage="complete"):
        (self.root / "matrix.json").write_text(json.dumps(self.matrix))
        (self.root / "inventory.json").write_text(json.dumps(self.inventory))
        process = subprocess.run(["python3", str(CHECK), "--matrix", str(self.root / "matrix.json"),
                                  "--repo-root", str(self.root), "--stage", stage,
                                  "--candidate-commit", SHA, "--report", str(self.root / "report.json")],
                                 capture_output=True, text=True)
        self.assertEqual(process.returncode, 0 if ok else 1, process.stdout + process.stderr)
        report = json.loads((self.root / "report.json").read_text())
        self.assertEqual(report["passed"], ok)
        if not ok:
            self.assertFalse(report["completionAllowed"])
        return report

    def test_complete_multi_client_release(self):
        self.assertTrue(self.run_gate(ok=True)["completionAllowed"])

    def test_pc_only_success_cannot_hide_web(self):
        self.matrix["systems"] = [row for row in self.matrix["systems"] if row["id"] != "web"]
        report = self.run_gate()
        self.assertIn("inventory system missing from matrix: web", report["errors"])

    def test_cannot_delete_web_from_inventory_to_avoid_a_lane(self):
        self.inventory["systems"] = self.inventory["systems"][1:]
        self.matrix["systems"] = self.matrix["systems"][1:]
        self.run_gate()

    def test_inventory_catches_omitted_downstream_service_and_website(self):
        for kind in ["website", "other"]:
            with self.subTest(kind=kind):
                self.inventory["systems"].append({"id": "dependency", "platform": kind, "present": True,
                                                   "evidence": ["evidence.txt"]})
                self.run_gate()
                self.inventory["systems"].pop()

    def test_native_reason_is_not_web_exception_approval(self):
        self.matrix["systems"][0]["decision"] = "unchanged"
        self.matrix["systems"][0]["reason"] = "some capabilities require native location APIs"
        self.run_gate()

    def test_released_old_artifact_is_not_current_behavior(self):
        self.matrix["status"] = "candidate-frozen"
        self.matrix["systems"][1]["decision"] = "released"
        self.matrix["systems"][1]["deployment"]["behaviorId"] = "previous-calendar-behavior"
        self.run_gate(stage="preflight")

    def test_publish_requires_artifact_only_at_completion(self):
        self.matrix["status"] = "candidate-frozen"
        for row in self.matrix["systems"][:2]:
            del row["deployment"]
            del row["regression"]
            del row["verification"]
        report = self.run_gate(ok=True, stage="preflight")
        self.assertFalse(report["completionAllowed"])
        self.run_gate(stage="complete")

    def test_preflight_cannot_bypass_a_complete_claim(self):
        del self.matrix["systems"][0]["deployment"]
        self.run_gate(stage="preflight")

    def test_preflight_receipt_never_authorizes_completion(self):
        self.assertFalse(self.run_gate(ok=True, stage="preflight")["completionAllowed"])

    def test_approved_client_exception_is_scoped_and_public(self):
        row = self.matrix["systems"][1]
        row["decision"] = "unchanged"
        row["exception"] = {"status": "approved", "source": "user", "approvedBy": "release owner",
                            "approvedAt": "2026-12-12T06:00:00Z", "differences": "desktop keeps earlier layout",
                            "publicExplanation": "website explicitly describes the earlier desktop behavior",
                            "candidateCommit": SHA, "environment": "production", "systemId": "desktop",
                            "behaviorId": self.matrix["behaviorId"], "evidence": ["evidence.txt"]}
        self.run_gate(ok=True)
        good = copy.deepcopy(row["exception"])
        for key, value in [("source", "agent"), ("status", "pending"), ("candidateCommit", "b" * 40),
                           ("systemId", "web"), ("environment", "preview"), ("behaviorId", "earlier"),
                           ("publicExplanation", ""), ("differences", ""), ("evidence", [])]:
            with self.subTest(key=key):
                row["exception"] = {**good, key: value}
                self.run_gate()

    def test_missing_regression_probe_log_or_cleanup_blocks_completion(self):
        for key in CHECKS:
            with self.subTest(key=key):
                good = self.matrix["checks"].pop(key)
                self.run_gate()
                self.matrix["checks"][key] = good
        del self.matrix["systems"][0]["regression"]
        self.run_gate()

    def test_failed_or_unrun_checks_do_not_pass(self):
        for value in ["passed", {"status": "failed", "evidence": ["evidence.txt"]},
                      {"status": "pending", "evidence": ["evidence.txt"]}]:
            with self.subTest(value=value):
                self.matrix["checks"]["preview"] = value
                self.run_gate()

    def test_explicit_non_applicable_requires_reason_and_evidence(self):
        self.matrix["checks"]["dataAfter"] = {"status": "not-applicable", "reason": "no persistent mutations or migrations",
                                                "evidence": ["evidence.txt"]}
        self.run_gate(ok=True)
        self.matrix["checks"]["dataAfter"]["reason"] = ""
        self.run_gate()

    def test_missing_empty_and_out_of_repo_evidence_do_not_pass(self):
        (self.root / "empty.txt").touch()
        for name in ["missing.txt", "empty.txt", "../outside.txt", "<test-report>"]:
            with self.subTest(name=name):
                self.matrix["impactEvidence"] = [name]
                self.run_gate()

    def test_deployment_commit_version_entry_environment_must_match(self):
        for key, value in [("sourceCommit", "b" * 40), ("version", "2.4.0"),
                           ("entrypoint", "https://other.example.invalid/"), ("environment", "preview")]:
            with self.subTest(key=key):
                row = self.matrix["systems"][0]["deployment"]
                old = row[key]
                row[key] = value
                self.run_gate()
                row[key] = old

    def test_all_blocked_pending_empty_and_duplicate_rows_fail(self):
        original = copy.deepcopy(self.matrix)
        for change in [lambda m: m["systems"][0].update(decision="blocked"),
                       lambda m: m["systems"][0].update(decision="pending"),
                       lambda m: m["systems"][0].update(reason="TODO"),
                       lambda m: m["systems"].append(copy.deepcopy(m["systems"][0])),
                       lambda m: m.update(systems=[]), lambda m: m.update(status="blocked"),
                       lambda m: m.update(schemaVersion=True), lambda m: m.update(candidateCommit="b" * 40)]:
            self.matrix = copy.deepcopy(original)
            change(self.matrix)
            self.run_gate()

    def test_internal_change_can_retain_clients_with_impact_evidence(self):
        self.matrix["userVisibleChange"] = False
        for row in self.matrix["systems"]:
            row["decision"] = "unchanged"
        self.run_gate(ok=True)
        self.matrix["impactEvidence"] = []
        self.run_gate()

    def test_preview_matrix_cannot_satisfy_a_production_gate(self):
        self.matrix["environment"] = "preview"
        self.matrix["approval"]["environment"] = "preview"
        for row in self.matrix["systems"][:2]:
            row["deployment"]["environment"] = "preview"
        self.run_gate()

    def test_invalid_json_and_duplicate_keys_fail_closed(self):
        for value in ['{"status":"blocked","status":"complete"}', '{', '[]']:
            (self.root / "matrix.json").write_text(value)
            proc = subprocess.run(["python3", str(CHECK), "--matrix", str(self.root / "matrix.json"),
                                   "--repo-root", str(self.root)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertNotIn("Traceback", proc.stderr)


class GitIntegrationTests(unittest.TestCase):
    def test_wrapper_requires_matrix_and_invalidates_stale_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, report = Path(tmp) / "repo", Path(tmp) / "receipt.json"
            repo.mkdir()
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()
            git("init", "-b", "main")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            (repo / "code.txt").write_text("committed code\n")
            git("add", ".")
            git("commit", "-m", "fixture code")
            candidate = git("rev-parse", "HEAD")
            manifest = release()
            manifest["candidateCommit"] = candidate
            manifest["approval"]["candidateCommit"] = candidate
            for row in manifest["systems"][:2]:
                row["sourceCommit"] = row["deployment"]["sourceCommit"] = candidate
            (repo / "matrix.json").write_text(json.dumps(manifest))
            (repo / "inventory.json").write_text(json.dumps(inventory()))
            (repo / "evidence.txt").write_text("committed fixture evidence\n")
            git("add", ".")
            git("commit", "-m", "fixture evidence")
            git("update-ref", "refs/remotes/origin/main", "HEAD")
            base = ["bash", str(INTEGRITY), str(repo), candidate, "main", "--report", str(report)]
            process = subprocess.run(base, capture_output=True, text=True)
            self.assertEqual(process.returncode, 1)
            self.assertIn("--release-matrix is required", process.stderr)
            args = base + ["--release-matrix", str(repo / "matrix.json"), "--stage", "complete"]
            process = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
            self.assertTrue(json.loads(report.read_text())["completionAllowed"])
            (repo / "code.txt").write_text("uncommitted change\n")
            process = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(process.returncode, 1)
            self.assertFalse(json.loads(report.read_text())["completionAllowed"])


if __name__ == "__main__":
    unittest.main()
