#!/usr/bin/env python3
"""Study 06: preregistered Parkinson's voice classifier.

Executes the locked protocol in protocol.md. Refuses to fit any model unless
the data hash and the locked split both verify. Writes results.json and
receipts.md to --out (default: current directory).

Usage:
    python3 voice_study.py --out .
    python3 voice_study.py --csv /path/to/parkinson_001.csv --out .

Requires: numpy, pandas, scikit-learn. No GPU.
"""
import argparse
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

CSV_URL = ("https://raw.githubusercontent.com/lightbluetitan/neurodatasets-py/"
           "288b1d3909a0ba195a0778f359d8995bf3d7bb70/neurodatasets/data/parkinson_001.csv")
LOCK_CSV_SHA = "7a966833b930976f936f152f1de5526475d9f9e789bafa3a0cec923e023d62b0"
LOCK_HOLDOUT_SHA = "0eb307afb6dc066eb42fb98449c6a69bef8a09c9850a2577be797e74963ece8d"
SEED = 20261202
TEST_SIZE = 0.3
DECISION_MARGIN = 0.03


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=None, help="local CSV path (default: download pinned upstream)")
    ap.add_argument("--out", default=".")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    import numpy as np
    import pandas as pd
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import roc_auc_score, accuracy_score
    import sklearn

    # 1. Load data and verify the locked content hash BEFORE anything else.
    if args.csv:
        raw = Path(args.csv).read_bytes()
    else:
        with urllib.request.urlopen(CSV_URL, timeout=60) as r:
            raw = r.read()
    got = sha256_bytes(raw)
    if got != LOCK_CSV_SHA:
        print(f"REFUSED: data hash mismatch.\n locked {LOCK_CSV_SHA}\n got    {got}")
        return 2

    df = pd.read_csv(__import__("io").BytesIO(raw))
    y = df["Type"].to_numpy()
    X = df[[c for c in df.columns if c != "Type"]].to_numpy(dtype=float)
    idx = np.arange(len(df))

    # 2. Recompute the locked split and verify its manifest hash.
    tr, te = train_test_split(idx, test_size=TEST_SIZE, random_state=SEED, stratify=y)
    manifest = json.dumps({"holdout_indices": sorted(int(i) for i in te),
                           "n_rows": int(len(df)), "seed": SEED,
                           "test_size": TEST_SIZE}, sort_keys=True)
    msha = sha256_bytes(manifest.encode())
    if msha != LOCK_HOLDOUT_SHA:
        print(f"REFUSED: split manifest mismatch.\n locked {LOCK_HOLDOUT_SHA}\n got    {msha}")
        return 2
    (out / "split-manifest.json").write_text(manifest + "\n")

    # 3. Fit both candidates on train only.
    lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)).fit(X[tr], y[tr])
    gb = HistGradientBoostingClassifier().fit(X[tr], y[tr])

    # 4. Score exactly once on the locked holdout.
    p_lr = lr.predict_proba(X[te])[:, 1]
    p_gb = gb.predict_proba(X[te])[:, 1]
    auc_lr = float(roc_auc_score(y[te], p_lr))
    auc_gb = float(roc_auc_score(y[te], p_gb))
    acc_lr = float(accuracy_score(y[te], p_lr >= 0.5))
    acc_gb = float(accuracy_score(y[te], p_gb >= 0.5))

    # 5. Controls.
    rng = np.random.RandomState(SEED)
    y_shuf = rng.permutation(y)
    lr_s = make_pipeline(StandardScaler(), LogisticRegression(max_iter=5000)).fit(X[tr], y_shuf[tr])
    auc_shuf = float(roc_auc_score(y_shuf[te], lr_s.predict_proba(X[te])[:, 1]))
    control_shuffle_ok = 0.35 <= auc_shuf <= 0.65
    control_above_chance_ok = auc_lr > 0.5 and auc_gb > 0.5

    # 6. Apply the locked decision rule.
    keep_gb = auc_gb >= auc_lr + DECISION_MARGIN
    selected = "hist_gradient_boosting" if keep_gb else "logistic_regression"
    selected_auc = auc_gb if keep_gb else auc_lr

    if not control_shuffle_ok:
        verdict = "FAILED-CONTROL (label-shuffle AUC outside [0.35, 0.65])"
    elif not control_above_chance_ok:
        verdict = "INCONCLUSIVE (a model scored at/below chance on the locked holdout)"
    else:
        verdict = f"CONTROLS PASSED; selected {selected} per locked rule"

    result = {
        "study": "06-voice-classifier",
        "data_sha256": LOCK_CSV_SHA,
        "holdout_sha256": LOCK_HOLDOUT_SHA,
        "n_train": int(len(tr)), "n_holdout": int(len(te)),
        "class_balance": {"train_pd": int(y[tr].sum()), "train_healthy": int((1 - y[tr]).sum()),
                          "holdout_pd": int(y[te].sum()), "holdout_healthy": int((1 - y[te]).sum())},
        "auc_logistic": auc_lr, "auc_gradient_boosting": auc_gb,
        "accuracy_logistic": acc_lr, "accuracy_gradient_boosting": acc_gb,
        "label_shuffle_auc": auc_shuf,
        "decision_rule": f"keep gradient boosting only if AUC beats logistic by >= {DECISION_MARGIN}",
        "selected_model": selected, "selected_auc": selected_auc,
        "verdict": verdict,
        "versions": {"sklearn": sklearn.__version__, "numpy": np.__version__, "pandas": pd.__version__},
        "wall_seconds": round(time.time() - t0, 1),
    }
    (out / "results.json").write_text(json.dumps(result, indent=2) + "\n")

    r = [
        "# Study 06 receipts - Parkinson's voice classifier", "",
        f"Verdict: {verdict}", "",
        f"- Data: 195 rows, SHA-256 verified ({LOCK_CSV_SHA[:12]}...)",
        f"- Locked holdout: 59 rows, manifest SHA-256 verified ({LOCK_HOLDOUT_SHA[:12]}...)",
        f"- Logistic regression (baseline): holdout AUC {auc_lr:.4f}, accuracy {acc_lr:.4f}",
        f"- HistGradientBoosting (challenger): holdout AUC {auc_gb:.4f}, accuracy {acc_gb:.4f}",
        f"- Decision rule (locked pre-fit): challenger kept only at >= +{DECISION_MARGIN} AUC; "
        f"delta = {auc_gb - auc_lr:+.4f} -> selected {selected}",
        f"- Label-shuffle control: AUC {auc_shuf:.4f} (must be in [0.35, 0.65]): "
        f"{'pass' if control_shuffle_ok else 'FAIL'}",
        "",
        "Preregistered limitations: 195 samples (59-row holdout, wide CI); one dataset, one",
        "recording type, one feature set; no external validation; high published ceiling on this",
        "benchmark is not the goal; class imbalance handled by stratification only.",
    ]
    (out / "receipts.md").write_text("\n".join(r) + "\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
