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
| 01 | L4 inference optimization (0xSero skill proof) | Baseline retained: 28.45 tok/s decode, 4,101 tok/s cold prefill | 3 levers rejected by the skill's own gates; 3.15 credits |
| 02 | Preregistered LoRA on a 1.7B coding model (MBPP) | No improvement: base 46%, tuned 44% on frozen test | Adapter discarded per preregistered rule; frontier bar: Claude Opus 5.5 at 96% (48/50, independently rescored) |
| 03 | BBB penetration model fight + DRD2 ligand screen | Frozen features beat fine-tuned ChemBERTa (-0.0274 AUC on locked holdout) | Simple model kept per rule; screen of 2,566 ligands saturated at top - reported, not sold |
| 04 | SNCA zero-shot ESM-2 variant scoring vs Parkinson's DMS data | Preregistered negative: rho = -0.128 vs locked +0.30 threshold | Numbers independently recomputed (adversarial review) AND reproduced cross-platform on Biomni; A53T ranks 4th pct - zero-shot does not rank pathogenic SNCA variants |
| 05 | Boltz-2 DRD2 affinity screen (40 ligands, preregistered) | CLOSED INCONCLUSIVE - infrastructure, not science: two GPU allocations died to approval-prompt timeouts; zero predictions exist | Protocol + cohort remain SHA-locked for a future retry; 0.968 cr on attempts |
| 06 | ESMFold2 folding confidence: WT vs 5 familial SNCA variants | UNEXPECTED PREREGISTERED POSITIVE: A30P mean pLDDT 7.82 points BELOW WT, past the locked 5-point rule; both controls passed | Adversarial review: every number reproduces; publishable as "locally registered unexpected positive, honestly reported"; 0.802 cr |
| 07 | STARLING conformational ensembles (8 sequences, 400 conformers) | PRIMARY SUCCESS on Biomni: WT mean Rg 37.98 A inside the locked 30-45 A band; all 5 variants shift Rg down (descriptive); scramble ~= WT exposes the weak evidence; lysozyme fails OOD control as expected | Qualia run killed by monthly usage quota, zero forward passes; identical locked protocol completed verbatim on Biomni (cross-platform completion) |

## Layout

- `posts/` - ready-to-review LinkedIn posts per study (01-04 final, 06 review-qualified draft, 07 draft)
- `studies/<n>-<name>/` - protocol, receipts, ledgers, manifests per study
- `screenshots/` - key moments from the live runs
- `rsi-loop.md` - the campaign's recursive self-improvement loop: how each study's findings changed the next study's design, plus the rigor/credits/post-value scoreboard
- `model-survey.md` - exhaustive frontier bio/protein model survey with honest coverage ledger (deep-read vs title-triage)

Platform note: Qualia's monthly usage quota (not the credit balance) ended on-platform
compute with 44.41 credits frozen, 40.41 of them expiring 2026-12-02. Study 07's locked
protocol moved to Biomni unchanged and COMPLETED there; study 05's survives locked for a future window.

## The pattern

Every study: (1) write and lock the protocol BEFORE results exist, (2) hash the
splits, (3) fix the decision rule in advance, (4) publish the outcome whatever it is,
with one honest limitation named. Adversarial second-agent review (Biomni pattern)
runs on each completed study's receipts.
