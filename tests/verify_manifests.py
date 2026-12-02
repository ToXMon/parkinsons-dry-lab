#!/usr/bin/env python3
"""Verify the publication integrity lock for the parkinsons-dry-lab bundle.

Every protocol, receipt, ledger, manifest and adversarial review under
studies/ is SHA-256-locked at publication in tests/manifest-lock.json.
This script recomputes the hashes and fails if any locked file changed,
so the receipts a reader downloads are the receipts the campaign published.

Run:    python3 tests/verify_manifests.py
Update: python3 tests/verify_manifests.py --update
        (only when a locked file legitimately changes; the diff is then
        reviewed like any other change)

The original preregistration locks (computed on the runner BEFORE results
existed, e.g. study 06's protocol lock) are recorded inside each study's
receipts; this lock pins the published copies of those records.
Standard library only.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LOCK_PATH = HERE / "manifest-lock.json"
# Files meant to evolve after publication (status notes) stay unlocked.
UNLOCKED = {"STATUS.md"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def locked_candidates():
    return sorted(
        p for p in (ROOT / "studies").rglob("*")
        if p.is_file() and p.name not in UNLOCKED
    )


def update_lock() -> int:
    files = {
        str(p.relative_to(ROOT)): sha256(p) for p in locked_candidates()
    }
    payload = {
        "purpose": "Publication integrity lock: SHA-256 of every locked "
                   "study file. Verified by tests/verify_manifests.py and CI.",
        "unlocked_by_design": sorted(UNLOCKED),
        "files": files,
    }
    LOCK_PATH.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    print(f"lock written: {len(files)} files -> {LOCK_PATH.relative_to(ROOT)}")
    return 0


def verify() -> int:
    if not LOCK_PATH.exists():
        print(f"FAIL: lock file missing: {LOCK_PATH.relative_to(ROOT)}")
        return 1
    lock = json.loads(LOCK_PATH.read_text())
    files = lock["files"]
    failures = 0
    for rel, expected in sorted(files.items()):
        p = ROOT / rel
        if not p.exists():
            print(f"FAIL  missing   {rel}")
            failures += 1
            continue
        actual = sha256(p)
        if actual != expected:
            print(f"FAIL  changed   {rel}")
            print(f"      locked   {expected}")
            print(f"      on disk  {actual}")
            failures += 1
        else:
            print(f"ok    {rel}")
    known = {str(p.relative_to(ROOT)) for p in locked_candidates()}
    new_files = sorted(known - set(files))
    for rel in new_files:
        print(f"warn  unlocked  {rel} (add to the lock with --update)")
    if failures:
        print(f"\n{failures} locked file(s) failed verification.")
        return 1
    print(f"\nAll {len(files)} locked files verified byte-identical to publication.")
    return 0


if __name__ == "__main__":
    if "--update" in sys.argv[1:]:
        sys.exit(update_lock())
    sys.exit(verify())
