# Study 07 protocol - CellGemma re-rank of the saturated DRD2 screen

Status: LOCKED 2026-12-02 before any CellGemma output is inspected.
Two-stage lock: the baseline cell-state dataset is named and hashed in a
follow-up lock (below) BEFORE scoring, because sourcing it needs verification
time; the candidate set, decision rules and controls are locked now.

## Question

Study 01's DRD2 screen saturated: 19 of its top 20 candidates tied at exactly
1.0, so their order is alphabetical SMILES, not chemistry. Can CellGemma
(Google DeepMind, released 2026-12-01, Apache 2.0) break the tie by predicting
the transcriptional response of a dopaminergic-neuron cell state to each tied
compound - and does that re-ranking validate against known dopamine agonists?

## Locked candidate set (from study 01 receipts, union ranks 1-19, all score 1.0)

CHEMBL4471669, CHEMBL2165677, CHEMBL2165676, CHEMBL2165673, CHEMBL208018,
CHEMBL1257382, CHEMBL1257614, CHEMBL1257492, CHEMBL1257493, CHEMBL1257857,
CHEMBL1257735, CHEMBL1257262, CHEMBL1257613, CHEMBL1257383, CHEMBL1257734,
CHEMBL476394, CHEMBL477646, CHEMBL514382, CHEMBL2165675
(SMILES pinned in study 01's source-manifest.json.)

## Locked controls (from study 01's named controls)

- Positive dopamine agonists: pramipexole, ropinirole, apomorphine.
- Negative: atenolol (beta-blocker, no dopaminergic activity), entacapone
  (peripheral COMT inhibitor, no direct receptor action).
- Levodopa and carbidopa are reported descriptively, not scored (both act
  upstream of the receptor).

## Method (fixed)

1. Baseline cell state: a public human dopaminergic-neuron (or substantia-nigra
   single-nucleus) reference profile. The exact dataset accession and file hash
   will be appended to this protocol as LOCK-2 before any CellGemma run; any
   change after viewing model output invalidates the study.
2. For each candidate and control: predict the post-treatment transcriptional
   shift with pinned CellGemma weights (revision hash recorded at run time),
   default settings, one deterministic pass per compound.
3. Rank candidates by predicted up-regulation of a preregistered dopaminergic
   signaling gene set (LOCK-2 names the exact gene list; candidate: DRD2
   pathway markers and synaptic-dopamine homeostasis genes from the model's own
   vocabulary, fixed before viewing outputs).

## Decision rules (fixed)

1. VALIDATION GATE: if fewer than 2 of the 3 positive agonists rank in the top
   half of the combined candidate+control ranking, the re-rank is reported as
   FAILED VALIDATION - no candidate ordering is published as a finding.
2. Negative controls must not outrank every positive agonist; if they do,
   FAILED VALIDATION as above.
3. If validation passes: publish the re-ranked candidate order with the
   predicted effect sizes, plus Spearman correlation between CellGemma rank and
   ChEMBL pKi where measured affinities exist (descriptive, n is small).

## Preregistered limitations

- CellGemma's benchmark validation is oncology-centric; neuronal contexts are
  out-of-domain. That is exactly what the validation gate tests.
- A transcriptional response is not binding affinity, BBB penetration, or
  clinical effect. The re-rank is a hypothesis generator, not a screen result.
- The baseline profile choice materially shapes outputs; LOCK-2 freezes it.
- Model card restricts use to research; no clinical claims.

## Compute paths (in preference order)

1. Colab free T4 - REQUIRES HIS MANUAL STEPS (see below).
2. Qualia L4 - blocked until the monthly usage quota resets (next month).
3. Biomni - CPU-only is impractical for a 4B model across 26 compounds; only if
   it offers GPU sessions.

## His manual steps (nothing is signed into without his say)

1. Hugging Face: sign in and ACCEPT the CellGemma license on its model page
   (search "CellGemma" on huggingface.co; the Gemma-family repos are gated even
   though the license is Apache 2.0). Then create a read token at
   https://huggingface.co/settings/tokens for the download.
2. Colab: open https://colab.research.google.com signed into HIS Google account
   (free T4: Runtime > Change runtime type > GPU).
3. Paste nothing secret anywhere - the vault will collect the HF token if we
   need it.

## Cost

Colab free tier: $0. Qualia fallback: ~1-2 credits estimated for a 26-compound
pass on an L4.
