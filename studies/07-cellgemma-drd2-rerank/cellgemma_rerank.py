#!/usr/bin/env python3
"""Study 07 - CellGemma re-rank of the saturated DRD2 screen.

Runs the LOCKED protocol in protocol.md: one deterministic scoring pass of
google/cellgemma-e4b over the locked candidate/control set, scored against the
preregistered dopaminergic gene panel, with the validation gate applied
mechanically. Refuses to run on tampered inputs.

Discipline (same as study 06):
- locked-inputs.json is hash-verified against the constant below; any mismatch
  refuses with exit code 2.
- lock2.json must exist and be complete (baseline dataset + gene panel +
  concentration). It is the protocol's LOCK-2: filling it in is allowed ONLY
  before any CellGemma output has been viewed.
- ONE scoring pass on the real inputs. --smoke exercises the full pipeline on
  canned model output and writes clearly-marked smoke files; use it to test
  the environment, never to preview the real run.

Usage:
  python3 cellgemma_rerank.py --revision <hf_commit> --out /workspace/out
  python3 cellgemma_rerank.py --smoke --out /tmp/smoke07
"""
import argparse, hashlib, json, os, sys, time

LOCKED_INPUTS_SHA256 = "62a32fd552aa8e71eb5fa0617a64c9f5880ec30527f93fcfe011f4f3c1d1416a"
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_ID = "google/cellgemma-e4b"

PREAMBLE = (
    "Examine how the single-cell sample, captured in 'Source:', responds "
    "transcriptionally to the perturbation under the stated experimental "
    "conditions. You are given the dataset-wide average prediction in 'Mean "
    "Global prediction:' and you need to predict the residual from that mean "
    "to the true final expression."
)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def refuse(msg):
    print(f"REFUSAL: {msg}", file=sys.stderr)
    sys.exit(2)


def load_locked_inputs(path):
    digest = sha256_file(path)
    if digest != LOCKED_INPUTS_SHA256:
        refuse(f"locked-inputs.json hash {digest} != protocol hash "
               f"{LOCKED_INPUTS_SHA256}. Inputs changed after lock; run aborted.")
    with open(path) as f:
        return json.load(f)


def load_lock2(path):
    if not os.path.exists(path):
        refuse(f"{path} missing. LOCK-2 (baseline dataset, gene panel, "
               f"concentration) must be filled and appended to protocol.md "
               f"BEFORE the run. See lock2.json.template.")
    with open(path) as f:
        lock2 = json.load(f)
    missing = [k for k in ("decoder_dataset", "baseline", "gene_panel",
                           "concentration_uM") if k not in lock2]
    if missing:
        refuse(f"lock2.json incomplete, missing: {', '.join(missing)}")
    b = lock2["baseline"]
    for k in ("description", "source_url", "sha256"):
        if not b.get(k):
            refuse(f"lock2.json baseline.{k} is empty")
    if not lock2["gene_panel"]:
        refuse("lock2.json gene_panel is empty")
    lock2["_hash"] = sha256_file(path)
    return lock2


def build_prompt(perturbation_text, source_genes, mean_genes):
    return (f"{PREAMBLE}\n\n{perturbation_text}\n\n"
            f"Source: {' '.join(source_genes)}\n\n"
            f"Mean Global prediction: {' '.join(mean_genes)}\n"
            f"Target: ")


def parse_genes(text, vocab):
    up = [t[1:].upper() for t in text.split() if t.startswith("+")]
    down = [t[1:].upper() for t in text.split() if t.startswith("-")]
    return [g for g in up if g in vocab], [g for g in down if g in vocab]


def score_compound(up, down, panel):
    """Preregistered score: sum of rank weights over panel genes in the up list
    minus the same over the down list, normalized by panel size.
    w(rank) = (M - rank) / M with M = len(up) + len(down). Absent = 0."""
    M = len(up) + len(down)
    if M == 0:
        return 0.0, [], []
    panel_up = [(g, r) for r, g in enumerate(up) if g in panel]
    panel_down = [(g, r) for r, g in enumerate(down) if g in panel]
    s = sum((M - r) / M for _, r in panel_up)
    s -= sum((M - r) / M for _, r in panel_down)
    return s / len(panel), panel_up, panel_down


def apply_gate(scored):
    """Protocol decision rules. scored: list of dicts sorted by score desc."""
    n = len(scored)
    positives = [r for r in scored if r["role"] == "positive"]
    negatives = [r for r in scored if r["role"] == "negative"]
    top_half = {r["id"] for r in scored[: (n + 1) // 2]}
    pos_in_top = sum(1 for p in positives if p["id"] in top_half)
    gate_ok = pos_in_top >= 2
    if negatives and positives:
        worst_pos = min(p["_rank"] for p in positives)
        if any(neg["_rank"] < worst_pos for neg in negatives) and \
           all(neg["_rank"] < worst_pos for neg in negatives):
            gate_ok = False
    return {"positive_in_top_half": pos_in_top, "of": len(positives),
            "passed": gate_ok}


def run_pipeline(outputs, inputs, lock2, out_prefix):
    """Shared parse/score/rank/gate path for real and smoke runs.
    outputs: {compound_id: raw_model_text}."""
    panel = {g.upper() for g in lock2["gene_panel"]}
    vocab = set()
    rows = []
    for c in inputs["compounds"]:
        text = outputs[c["id"]]
        if not vocab:
            # vocabulary = any gene the model can emit; approximate with the
            # union of emitted genes plus the panel (parse filter needs it)
            vocab = {t.lstrip("+-").upper() for t in text.split()} | panel
        up, down = parse_genes(text, vocab)
        score, hits_up, hits_down = score_compound(up, down, panel)
        rows.append({"id": c["id"], "name": c.get("name"), "role": c["role"],
                     "smiles": c["smiles"], "n_up": len(up), "n_down": len(down),
                     "panel_hits_up": hits_up, "panel_hits_down": hits_down,
                     "score": round(score, 6),
                     "output_sha256": hashlib.sha256(text.encode()).hexdigest()})
    scored = sorted((r for r in rows if r["role"] != "descriptive"),
                    key=lambda r: -r["score"])
    for i, r in enumerate(scored):
        r["_rank"] = i
    gate = apply_gate(scored)
    descriptive = [r for r in rows if r["role"] == "descriptive"]
    results = {"gate": gate, "ranking": [
        {k: v for k, v in r.items() if not k.startswith("_")}
        for r in scored], "descriptive": descriptive}
    with open(out_prefix + ".json", "w") as f:
        json.dump(results, f, indent=1)
    return results


def smoke(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    inputs = load_locked_inputs(os.path.join(HERE, "locked-inputs.json"))
    lock2 = load_lock2(os.path.join(HERE, "lock2.json"))
    panel = list(lock2["gene_panel"])
    # canned outputs: positives get panel genes up front, negatives get none
    outputs = {}
    for c in inputs["compounds"]:
        if c["role"] == "positive":
            outputs[c["id"]] = " ".join(f"+{g}" for g in panel[:10])
        elif c["role"] == "negative":
            outputs[c["id"]] = "+GAPDH -MALAT1"
        else:
            outputs[c["id"]] = "+GAPDH " + " ".join(f"+{g}" for g in panel[:3])
    res = run_pipeline(outputs, inputs, lock2,
                       os.path.join(out_dir, "results-smoke"))
    print("SMOKE OK. gate:", json.dumps(res["gate"]))
    print("top3:", [(r["id"], r["score"]) for r in res["ranking"][:3]])


def real_run(revision, out_dir):
    import torch  # heavy imports only on the real path
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from huggingface_hub import hf_hub_download

    os.makedirs(out_dir, exist_ok=True)
    inputs = load_locked_inputs(os.path.join(HERE, "locked-inputs.json"))
    lock2 = load_lock2(os.path.join(HERE, "lock2.json"))

    def hf_json(name):
        with open(hf_hub_download(MODEL_ID, name, revision=revision)) as f:
            return json.load(f)

    mean_deltas = {k.upper(): float(v) for k, v in
                   hf_json(f"decoders/{lock2['decoder_dataset']}/mean_delta_global.json").items()}

    # baseline: external profile pinned by LOCK-2 (path + sha256)
    bpath = lock2["baseline"]["path"]
    digest = sha256_file(bpath)
    if digest != lock2["baseline"]["sha256"]:
        refuse(f"baseline file hash {digest} != LOCK-2 hash "
               f"{lock2['baseline']['sha256']}")
    with open(bpath) as f:
        baseline = json.load(f)  # {"genes": [...], "expression": [...]}
    genes = [g.upper() for g in baseline["genes"]]
    expr = {g: float(v) for g, v in zip(genes, baseline["expression"])}
    import numpy as np
    ctrl = np.array([expr[g] for g in genes], dtype=np.float32)
    mean_vec = np.array([mean_deltas.get(g, 0.0) for g in genes], dtype=np.float32)
    base_vec = np.maximum(0.0, ctrl + mean_vec)

    def top_genes(v, k=1000):
        ranked = [genes[i] for i in np.argsort(v)[::-1] if v[i] > 0]
        return ranked[:k]

    source_genes, mean_genes = top_genes(ctrl), top_genes(base_vec)

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, revision=revision)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID, revision=revision, device_map="auto",
        dtype=torch.bfloat16).eval()

    def generate(prompt):
        # ONE deterministic pass (protocol lock). Deviation from the model
        # card's sampling recommendation (temp 0.7) is deliberate: the
        # protocol froze determinism before the card was read. Receipts note it.
        enc = tokenizer(f"<bos><|turn>user\n{prompt}<turn|>\n<|turn>model\n",
                        return_tensors="pt", add_special_tokens=False).to(model.device)
        eot = tokenizer.convert_tokens_to_ids("<turn|>")
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=8192, do_sample=False,
                                 pad_token_id=tokenizer.pad_token_id,
                                 eos_token_id=[tokenizer.eos_token_id, eot])
        return tokenizer.decode(out[0, enc["input_ids"].shape[1]:],
                                skip_special_tokens=True).strip()

    outputs, t0 = {}, time.time()
    for i, c in enumerate(inputs["compounds"], 1):
        name = c.get("name") or c["id"]
        pert = (f"Drug name: {name}\nDrug SMILES: {c['smiles']}\n"
                f"Concentration: {lock2['concentration_uM']} uM")
        outputs[c["id"]] = generate(build_prompt(pert, source_genes, mean_genes))
        print(f"[{i}/{len(inputs['compounds'])}] {c['id']} done", flush=True)

    res = run_pipeline(outputs, inputs, lock2,
                       os.path.join(out_dir, "results"))
    receipts = {
        "study": "07-cellgemma-drd2-rerank",
        "model": MODEL_ID, "revision": revision,
        "locked_inputs_sha256": LOCKED_INPUTS_SHA256,
        "lock2_sha256": lock2["_hash"],
        "decoding": "greedy, one pass (protocol-locked; card suggests t=0.7 sampling)",
        "concentration_uM": lock2["concentration_uM"],
        "wall_time_s": round(time.time() - t0, 1),
        "lease": {k: os.environ.get(k) for k in
                  ("AKASH_DSEQ", "AKASH_PROVIDER", "HOSTNAME")},
        "gate": res["gate"],
    }
    with open(os.path.join(out_dir, "receipts.json"), "w") as f:
        json.dump(receipts, f, indent=1)
    print("RUN COMPLETE. gate:", json.dumps(res["gate"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--revision", help="HF commit hash of the model (required for real run)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    if a.smoke:
        smoke(a.out)
    else:
        if not a.revision:
            refuse("--revision <hf commit> is required so receipts pin the weights")
        real_run(a.revision, a.out)


if __name__ == "__main__":
    main()
