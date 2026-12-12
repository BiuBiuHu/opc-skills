#!/usr/bin/env python3
"""Validate declared release coverage against a separate project entry inventory.

This is an offline evidence gate, not a replacement for inspecting live deployments.
Only the Python standard library is required (Python 3.9+).
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys


CLIENTS = {"web", "desktop", "mobile"}
DECISIONS = {"publish", "unchanged", "released", "blocked"}
COMPLETION_CHECKS = {
    "preview", "codeReview", "defaultBranch", "userVerification",
    "syntheticProbes", "dataAfter", "runtimeLogs", "aliasDrift",
    "publicEntrypoints", "worktreeSync", "worktreeCleanup",
}
PLACEHOLDERS = {"tbd", "todo", "pending", "unknown", "n/a", "待定", "待填", "待执行"}
COMMIT = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})\Z")


def text(value):
    return (isinstance(value, str) and bool(value.strip())
            and value.strip().lower() not in PLACEHOLDERS
            and "{{" not in value and not re.search(r"<[^>]+>", value))


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key: " + key)
        result[key] = value
    return result


def read_json(path):
    result = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    if not isinstance(result, dict):
        raise ValueError("JSON root must be an object")
    return result


class Gate:
    def __init__(self, root):
        self.root = root.resolve()
        self.errors = []

    def require(self, condition, message):
        if not condition:
            self.errors.append(message)
        return bool(condition)

    def evidence(self, value, label):
        if not self.require(isinstance(value, list) and bool(value), label + ": evidence files required"):
            return
        for name in value:
            if not self.require(text(name), label + ": empty/placeholder evidence path"):
                continue
            path = (self.root / name).resolve()
            if not self.require(self.root in path.parents, label + ": evidence must be inside repo-root"):
                continue
            try:
                valid = path.is_file() and bool(path.read_bytes().strip())
            except OSError:
                valid = False
            self.require(valid, label + ": missing/empty evidence file: " + name)

    def passed(self, value, label, allow_na=False):
        if not self.require(isinstance(value, dict), label + ": result object required"):
            return
        status = value.get("status")
        valid = status == "passed" or (allow_na and status == "not-applicable" and text(value.get("reason")))
        self.require(valid, label + ": must pass (or document an allowed non-applicable check)")
        self.evidence(value.get("evidence"), label)

    def artifact(self, row, matrix, label):
        deployment = row.get("deployment")
        if not self.require(isinstance(deployment, dict), label + ": actual deployment/artifact required"):
            return
        for key in ("id", "version", "entrypoint", "environment", "sourceCommit"):
            self.require(text(deployment.get(key)), label + ": deployment." + key + " required")
        for key in ("sourceCommit", "version", "entrypoint"):
            self.require(deployment.get(key) == row.get(key), label + ": actual/planned " + key + " mismatch")
        self.require(deployment.get("environment") == matrix.get("environment"), label + ": deployment environment mismatch")
        if matrix.get("userVisibleChange"):
            self.require(deployment.get("behaviorId") == matrix.get("behaviorId"),
                         label + ": artifact does not contain this release's user-visible behavior")
        self.evidence(deployment.get("evidence"), label + ".deployment")
        self.passed(row.get("regression"), label + ".regression")

    def exception(self, row, matrix, label):
        approval = row.get("exception")
        if not self.require(isinstance(approval, dict), label + ": keeping an active client old requires explicit multi-client approval"):
            return
        self.require(approval.get("status") == "approved", label + ": exception not approved")
        self.require(approval.get("source") in {"user", "designated-reviewer"}, label + ": exception cannot be self-approved by agent")
        for key in ("approvedBy", "approvedAt", "differences", "publicExplanation"):
            self.require(text(approval.get(key)), label + ": exception." + key + " required")
        for key in ("candidateCommit", "behaviorId", "environment"):
            self.require(approval.get(key) == matrix.get(key), label + ": exception not bound to current " + key)
        self.require(approval.get("systemId") == row.get("id"), label + ": exception not bound to this client")
        self.evidence(approval.get("evidence"), label + ".exception")

    def validate(self, matrix, stage, candidate, environment):
        self.require(type(matrix.get("schemaVersion")) is int and matrix.get("schemaVersion") == 1, "matrix.schemaVersion must be 1")
        self.require(matrix.get("environment") == environment, "matrix.environment does not match explicitly checked target: " + environment)
        self.require(type(matrix.get("userVisibleChange")) is bool, "matrix.userVisibleChange must be boolean")
        self.require(text(matrix.get("behaviorId")), "matrix.behaviorId required")
        self.require(isinstance(matrix.get("candidateCommit"), str) and bool(COMMIT.fullmatch(matrix["candidateCommit"])),
                     "matrix.candidateCommit must be a full Git SHA")
        if candidate:
            self.require(matrix.get("candidateCommit") == candidate, "matrix candidate does not match checked Git candidate")
        self.require(matrix.get("status") in {"candidate-frozen", "preview-verified", "production-deployed",
                     "post-release-reconciled", "worktrees-synchronized", "worktrees-cleaned", "partially-released", "blocked", "complete"},
                     "matrix.status is missing/unknown")
        # A completion claim cannot bypass the completion checks by choosing preflight.
        complete = stage == "complete" or matrix.get("status") == "complete"
        self.require(matrix.get("status") != "blocked", "matrix is blocked")
        self.evidence(matrix.get("impactEvidence"), "impact mapping / shared-code analysis")
        approval = matrix.get("approval")
        if self.require(isinstance(approval, dict), "matrix.approval required"):
            self.require(approval.get("status") == "approved", "release plan not approved")
            self.require(approval.get("source") in {"user", "designated-reviewer"}, "release cannot be self-approved by agent")
            for key in ("candidateCommit", "environment"):
                self.require(approval.get(key) == matrix.get(key), "release approval is stale: " + key)
            self.evidence(approval.get("evidence"), "release approval")
        inventory_name = matrix.get("inventory")
        self.evidence([inventory_name], "independent runtime entry inventory")
        try:
            inventory_path = (self.root / inventory_name).resolve() if text(inventory_name) else None
            inventory = read_json(inventory_path) if inventory_path and self.root in inventory_path.parents else {}
        except (ValueError, OSError, TypeError) as exc:
            self.errors.append("cannot read entry inventory: " + str(exc))
            inventory = {}
        self.require(type(inventory.get("schemaVersion")) is int and inventory.get("schemaVersion") == 1, "inventory.schemaVersion must be 1")
        registry = inventory.get("systems")
        if not self.require(isinstance(registry, list) and bool(registry), "inventory.systems must be non-empty"):
            registry = []
        entries = {}
        for item in registry:
            if not self.require(isinstance(item, dict) and text(item.get("id")), "inventory entry id required"):
                continue
            name = item["id"]
            self.require(name not in entries, "duplicate inventory system: " + name)
            self.require(item.get("platform") in CLIENTS | {"website", "other"}, name + ": inventory platform required")
            self.require(type(item.get("present")) is bool, name + ": inventory present must be boolean")
            self.evidence(item.get("evidence"), name + ".inventory")
            entries[name] = item
        if matrix.get("environment") == "production":
            platforms = {item.get("platform") for item in entries.values()}
            for platform in sorted(CLIENTS - platforms):
                self.errors.append("missing inventory client lane: " + platform + " (record absent clients explicitly)")
        systems = matrix.get("systems")
        if not self.require(isinstance(systems, list) and bool(systems), "matrix.systems must be non-empty"):
            systems = []
        seen = set()
        for row in systems:
            if not self.require(isinstance(row, dict) and text(row.get("id")), "matrix system id required"):
                continue
            name = row["id"]
            label = "system " + name
            self.require(name not in seen, "duplicate matrix system: " + name)
            seen.add(name)
            self.require(name in entries, label + ": not in independently inspected inventory")
            entry = entries.get(name, {})
            decision = row.get("decision")
            self.require(decision in DECISIONS, label + ": decision must be publish/unchanged/released/blocked")
            self.require(decision != "blocked", label + ": blocked")
            self.require(text(row.get("reason")), label + ": reason required")
            self.evidence(row.get("evidence"), label)
            present = entry.get("present")
            client = entry.get("platform") in CLIENTS
            if present is False:
                self.require(decision == "unchanged", label + ": absent entry must be unchanged with evidence")
            if present and (client or decision in {"publish", "released"}):
                for key in ("version", "entrypoint"):
                    self.require(text(row.get(key)), label + ": planned/current " + key + " required")
            if decision in {"publish", "released"}:
                self.require(text(row.get("repository")), label + ": repository required")
                self.require(isinstance(row.get("sourceCommit"), str) and bool(COMMIT.fullmatch(row["sourceCommit"])),
                             label + ": full sourceCommit required")
                self.evidence(row.get("rollbackEvidence"), label + ".rollback")
                if complete or decision == "released":
                    self.artifact(row, matrix, label)
            if (present and client and matrix.get("environment") == "production"
                    and matrix.get("userVisibleChange") and decision == "unchanged"):
                self.exception(row, matrix, label)
            if complete:
                self.passed(row.get("verification"), label + ".verification")
        for missing in sorted(set(entries) - seen):
            self.errors.append("inventory system missing from matrix: " + missing)
        checks = matrix.get("checks")
        if not isinstance(checks, dict):
            checks = {}
        required = COMPLETION_CHECKS if complete else ({"preview", "codeReview", "defaultBranch"} if matrix.get("environment") == "production" else {"codeReview"})
        for key in sorted(required):
            self.passed(checks.get(key), "checks." + key, allow_na=key in {"dataAfter", "worktreeCleanup"})
        return complete


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matrix", required=True, type=Path)
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--stage", choices=("preflight", "complete"), default="preflight")
    parser.add_argument("--environment", choices=("production", "preview"), default="production")
    parser.add_argument("--candidate-commit")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    gate = Gate(args.repo_root)
    complete = args.stage == "complete"
    digest = None
    try:
        digest = hashlib.sha256(args.matrix.read_bytes()).hexdigest()
        complete = gate.validate(read_json(args.matrix), args.stage, args.candidate_commit, args.environment)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        gate.errors.append("invalid release matrix: " + str(exc))
    result = {"passed": not gate.errors, "stage": "complete" if complete else "preflight",
              "requestedStage": args.stage, "completionAllowed": args.stage == "complete" and not gate.errors, "matrixSha256": digest, "errors": gate.errors}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if gate.errors:
        for error in gate.errors:
            print("FAIL: " + error, file=sys.stderr)
        return 1
    print("PASS: multi-client matrix " + result["stage"] +
          ("; completion allowed by evidence gate" if result["completionAllowed"] else "; preflight only, NOT permission to mark complete"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
