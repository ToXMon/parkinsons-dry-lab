# parkinsons-dry-lab

A night of preregistered dry-lab ML experiments, run end-to-end by AI research agents
on Qualia (quadrillion.ai), with every study following the same discipline:
protocol locked before touching results, frozen holdouts with SHA-256 manifests,
keep/discard rules fixed in advance, cost ledgers, and honest negatives published
with their receipts.

Storyline: computational groundwork for Parkinson's drug discovery - blood-brain-barrier
penetration, dopamine-receptor ligand screening, and alpha-synuclein variant effects.

## Studies

| # | Study | Result | Verdict |
|---|-------|--------|---------|
| [01](studies/01-l4-inference-optimization/) | L4 inference optimization (0xSero skill proof) | Baseline retained: 28.45 tok/s decode, 4,101 tok/s cold prefill | 3 levers rejected by the skill's own gates; 3.15 credits |
| [02](studies/02-mbpp-lora-training/) | Preregistered LoRA on a 1.7B coding model (MBPP) | No improvement: base 46%, tuned 44% on frozen test | Adapter discarded per preregistered rule; frontier bar: Claude Opus 5.5 at 96% (48/50, independently rescored) |
| [03](studies/03-bbb-screen/) | BBB penetration model fight + DRD2 ligand screen | Frozen features beat fine-tuned ChemBERTa (-0.0274 AUC on locked holdout) | Simple model kept per rule; screen of 2,566 ligands saturated at top - reported, not sold |
| [04](studies/04-snca-variants/) | SNCA zero-shot ESM-2 variant scoring vs Parkinson's DMS data | Preregistered negative: rho = -0.128 vs locked +0.30 threshold | Numbers independently recomputed (adversarial review) AND reproduced cross-platform on Biomni; A53T ranks 4th pct - zero-shot does not rank pathogenic SNCA variants |
| [05](studies/05-boltz2-affinity/) | Boltz-2 DRD2 affinity screen (40 ligands, preregistered) | CLOSED INCONCLUSIVE - infrastructure, not science: two GPU allocations died to approval-prompt timeouts; zero predictions exist | Protocol + cohort remain SHA-locked for a future retry; 0.968 cr on attempts |
| [06](studies/06-esmfold2-folding/) | ESMFold2 folding confidence: WT vs 5 familial SNCA variants | UNEXPECTED PREREGISTERED POSITIVE: A30P mean pLDDT 7.82 points BELOW WT, past the locked 5-point rule; both controls passed | Adversarial review: every number reproduces; publishable as "locally registered unexpected positive, honestly reported"; 0.802 cr - [case study](case-studies/esmfold2-a30p.md) |
| [07](studies/07-starling-ensemble/) | STARLING conformational ensembles (8 sequences, 400 conformers) | PRIMARY SUCCESS on Biomni: WT mean Rg 37.98 A inside the locked 30-45 A band; all 5 variants shift Rg down (descriptive); scramble ~= WT exposes the weak evidence; lysozyme fails OOD control as expected | Qualia run killed by monthly usage quota, zero forward passes; identical locked protocol completed verbatim on Biomni (cross-platform completion) |

## Layout

- `posts/` - ready-to-review LinkedIn posts per study (01-04 final, 06 review-qualified draft, 07 draft)
- `studies/<n>-<name>/` - protocol, receipts, ledgers, manifests per study
- `screenshots/` - key moments from the live runs
- `rsi-loop.md` - the campaign's recursive self-improvement loop: how each study's findings changed the next study's design, plus the rigor/credits/post-value scoreboard
- `model-survey.md` - exhaustive frontier bio/protein model survey with honest coverage ledger (deep-read vs title-triage)
- `case-studies/` - employer-readable deep dives, one per headline study
- `tests/verify_manifests.py` + `tests/manifest-lock.json` - the publication integrity lock (below)
- `LICENSE` - MIT

## How to verify

Every protocol, receipt, ledger, manifest and adversarial review under `studies/`
is SHA-256-locked at publication in `tests/manifest-lock.json`. To confirm the
copy you are reading is byte-identical to what was published:

```
python3 tests/verify_manifests.py
```

A GitHub Action runs the same check on every push (`.github/workflows/verify.yml`).
The original preregistration locks - computed on the runner BEFORE results existed -
are recorded inside each study's receipts (e.g. study 06's protocol lock
`a9d96e59b429e4295cbf68da80c33cce1b24030083c21cf0535d28d41120db6b`); the manifest
lock pins the published copies of those records.

This is a research bundle, not a hosted app, so there is no live demo link. The
"demo" is the receipts: run the verifier, then read each locked protocol against
the outcome it produced.

## From the runs

Study 02's frontier-bar rescore in progress - Claude Opus 5.5 submissions rescored
against the locked MBPP holdout with the protocol-matched checker:

![Study 02 frontier rescore on Qualia](screenshots/cloud-browser-20261202-040310.png)

Study 01 close-out - L4 inference summary, rejected levers, and the credit meter
(3.15 credits all-in):

![Study 01 inference wrap-up on Qualia](screenshots/cloud-browser-20261202-053131.png)

## What's next

- Study 05 (Boltz-2 DRD2 affinity) retry when Qualia's monthly usage quota resets -
  the protocol and 40-ligand cohort remain SHA-locked for exactly that window.
- Study 06 follow-up: repeat A30P across seeds and a second structure predictor;
  only a shift that survives both graduates from flag to finding.
- Study 07 follow-up: larger STARLING ensembles to tighten the variant confidence
  intervals (4/5 currently include zero).
- The LinkedIn series per study is drafted in `posts/` (01-04 final; 06 and 07 are
  review-qualified drafts).

Platform note: Qualia's monthly usage quota (not the credit balance) ended on-platform
compute with 44.41 credits frozen, 40.41 of them expiring 2026-12-02. Study 07's locked
protocol moved to Biomni unchanged and COMPLETED there; study 05's survives locked for a future window.

## The pattern

Every study: (1) write and lock the protocol BEFORE results exist, (2) hash the
splits, (3) fix the decision rule in advance, (4) publish the outcome whatever it is,
with one honest limitation named. Adversarial second-agent review (Biomni pattern)
runs on each completed study's receipts.
