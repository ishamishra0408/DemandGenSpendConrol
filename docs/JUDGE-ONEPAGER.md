# Pinned Attribution — the problem, formally

**Track:** AI as Agency · **One line:** we turn a marketing number that *drifts silently* into a **pure, auditable, fail-loud function** — and the harness that does it is the moat.

---

## The bug (it's the RAGAS `seed=42` bug, in marketing)

RAGAS's `RunConfig(seed=42)` seeds numpy — it **never reaches the judge LLM**, so eval scores drift run-to-run and nothing tells you. Marketing has the identical bug: the **definition of "marketing-influenced"** never reaches the number, so ROI drifts and nobody notices — they just argue about it.

> *"'Marketing-influenced' means three things depending who you ask."* — Head of Marketing, enterprise storage (discovery)

| Analytics says | Salesforce says | The agency says |
|---|---|---|
| any **touch** = influenced | **sourced** only = influenced | **impressions + MQLs** = impact |

Three definitions → three numbers → every figure arrives **pre-litigated.**

---

## The formal problem

**Input** — a snapshot of the marketing stack:
`S = (A, C, M)` — analytics DB `A` (touchpoints), CRM `C` (opportunities `O`, amounts `$(o)`), CMS `M` (content engagement).

**Retrieve** — for each opportunity `o ∈ O`, gather its touchpoints in window `W`:  `Tₒ ⊆ A ∪ M ∪ C`.

**Judge (pinned)** — an LLM-as-judge scores influence, parameterized by a *pinned* definition and *pinned* sampling:
```
J[D, θ] ( o, Tₒ )  →  ( influenced ∈ {0,1},  share ∈ [0,1],  sources ⊆ Tₒ )
     D = the ONE canonical "influenced" definition   (the eval spec = the real "seed")
     θ = { temperature = 0,  top_p = 1,  seed }
```

**Output** — the decision vector the exec acts on and shouldn't have to hand-derive:
```
Y = F[D, θ] (S) =
    MIP    = Σₒ share(o)·$(o)                 marketing-influenced pipeline  (the review metric)
    MIP_a  = Σ_{o: source = a} share(o)·$(o)  per-agency / per-partner contribution
    ROI_a  = MIP_a / spend_a                  renew / cancel signal
    L(o)   = sources(o)                       receipts, per figure
```

---

## The reliability constraint (the moat, as three properties)

```
1. DETERMINISTIC   F[D,θ](S) is a pure function:   Var[ MIP | D, θ, S ]  ≤  ε   across N reps
2. AUDITABLE       every scalar carries lineage:    ∀ o :  L(o) ≠ ∅
3. FAIL-LOUD       reps disagree (>ε)  → raise ;    any L(o) = ∅  → flag ;   never a silent number
```

**Today (broken):** `D, θ` never reach `J` ⇒ the judge effectively samples `D' ∼ {touch, sourced, impressions+MQL}` and `θ'` freely ⇒ `Var[MIP] > 0`, **undetected.**
**The build:** make `J[D′,θ′]` into a pure, auditable, fail-loud `F[D,θ]: S → Y`.

---

## How we harden it (the eval discipline judges score)

- **Golden set `G`** — attributed opportunities with expected verdicts.
- **CI determinism gate** — assert `F[D,θ](o) = expected  ∀ o ∈ G`; a drift **blocks the release** (rubric "Evaluation" L4).
- **Failures feed the set** — every flagged/unsourced opp becomes a new eval case (rubric "Evaluation" L5).
- **Observability** — diff two runs (two definitions) side by side; click any figure to its receipts; search across runs (rubric "Observability" L5).

## The demo (one gesture proves all three properties)
Drag the definition dial `any touch → sourced only`: the number **recomputes live** ($3.2M → $1.1M), receipts **re-thread**, unsourced opps **flag**, and the agent reports *"re-ran 5× — identical ✓ · 3 unsourced flagged · agency over-claim on 3 opps."* Mock data, end-to-end, minimal hardening — it exists to prove the riskiest assumption: **a pinned, sourced number is defensible.**
