# Build Plan — Demand-Gen Control Tower

**Owner:** Isha · **For:** Devika Garg (Head of Marketing, Everpure) · **Track:** AI as Agency
**Format:** 8-hour on-site sprint · live demo · fresh code · must use Hermes · **mock data, minimal hardening**
**Moat = RAT = rubric:** the eval-reliability harness (pin the judge → golden-set pass/fail → determinism → fail-loud). Keep the LLM-judge **basic** — just enough to prove pass/fail and harden the skill.
*(Supersedes the earlier agency-attribution JTBD after Devika's demand-gen feedback.)*

---

## 0. Thesis (one line)
> A **control tower** that keeps an outsourced demand-gen contractor **pinned to Devika's positioning/messaging** — catching **silent drift** before it costs her, with **every verdict carrying its receipt**, and **nothing changing without her approval.**

Her fired-risk in her words: *"a quarter of off-message assets I never saw, and the CFO asking why $1M sourced leads for a message we retired in March."*

---

## 1. Validated problem (Devika — audited, verbatim signal)
- **Ownership split (hard line):** Devika owns positioning/messaging (**one global framework = the pinned `D`**). The contractor owns **top-of-funnel MQL sourcing + the inbound content** they build.
- **The trust shape:** the **approval gate** is the only reason she'd let it near her framework. She trusts the **gate**, not yet the **flag** — *"the flag earns trust the first time it catches something real I'd have missed."*
- **Distrust killers (existential):** ① false alarms (*"two wrong flags and it's dead in a fortnight"*), ② a verdict with **no receipt** (*"off-message 0.73 — whose 0.73?"*), ③ **flag volume** (signal only — applies to drift too).
- **Weighting:** drift-control is the **product** (the rescue); MQL/ROI is **hygiene** (a readout). **~70/30.**
- **The two "woah"s:** ① **the receipt** — *this asset → this sentence → claims X → pillar says Y → contradicts approved claim Z*; ② **the "needs your call" state** — an agent that admits uncertainty instead of bluffing (*"nobody builds that"*).

## 1.5 The problem, formally (build spec)
**Input:** `D` = pinned global messaging framework (pillars + approved claims + ICP). `w` = a weekly deliverable from the contractor (inbound asset / copy).
**Judge = a HYBRID of two evaluators** (combined verdict = flag if either fails; needs_review if the LLM one is low-confidence):

**① Deterministic evaluator (rule-based — no LLM, reproducible BY CONSTRUCTION):** the strongest RAT de-risk.
- Pulls the **approved-claims registry** from **Memory Store** (the shared source of truth Devika and the judge both read/write).
- **Set-membership check:** every factual/quantitative claim in `w` must be an approved claim → a claim not in the registry is a deterministic **flag** (unapproved messaging).
- **CRM cross-check (Attio):** quantitative claims (e.g. "sourced 120 MQLs for Acme") are verified against Attio records — account exists? count consistent? → deterministic pass/fail.
- Same input → same output, *guaranteed* (a lookup + comparison, not a sample). This is the evaluator that literally cannot drift.

**② LLM evaluator (basic, pinned):** the fuzzy half — does the framing/emphasis conform to the pillars?
```
J_llm[D,θ](w) → { verdict, violated_claim, receipt:(asset,sentence,claim,pillar), confidence }
     θ = { temperature:0, top_p:1, seed },  D pinned & versioned
```
**Properties (the harness):**
1. **Deterministic** — same `w` → same verdict: `Var[verdict | D,θ,w] ≤ ε` across N reps. *(Un-pinned = "a coin toss with a UI.")*
2. **Auditable** — every verdict carries its **receipt** into `D` and `w`.
3. **Fail-loud** — low confidence → `needs_review` ("needs your call"), never a silent pass.

## 2. The RAT — Riskiest Assumption Test (center of the demo)
**RAT:** *"Will Devika trust a basic LLM-judge's drift verdict enough to act on it — AND will it stay quiet on on-message deliverables instead of crying wolf?"*
**Two-sided, shown pass/fail:**
- **Recall** — catches the planted off-message deliverable → **must FLAG**.
- **Precision** — passes the on-message **control** deliverable → **must NOT flag** (the false-alarm guard).
- **Determinism** — same deliverable → same verdict **5×** (the "not a coin toss" proof).
**Golden set `G`** = ~15 mock deliverables labeled on/off-message, **including ≥1 clean control that must PASS** and ≥1 borderline that triggers **needs_review**.

**Determinism, proven two ways:** the **deterministic evaluator** is reproducible *by construction* (a lookup, not a sample — it cannot drift); the **LLM evaluator** is *pinned + golden-set-tested*. The demo shows both hold across 5 reps — the "not a coin toss with a UI" trust close.

## 3. Scope (ruthless — the drift detector's cut)
**Engineering-effort rule (non-negotiable):** everything **on-screen** — control-tower UI, the Superhuman-style review workflow, the approval gate, the byproduct panel — is **lightweight / mocked interactions**. The engineering hours go into **de-risking the RAT / the evals**: the hybrid judge, the deterministic evaluator + Memory Store/Attio integration, the golden set, precision/recall, determinism, fail-loud.

**HERO — build this well (the eval engine):**
1. Pinned `D` — global framework (3–4 pillars + **approved-claims registry**) stored in **Memory Store**.
2. **Deterministic evaluator** (rule-based, reproducible by construction): approved-claim set-membership + **Attio CRM** fact-check. ← *the strongest RAT de-risk — build this rock-solid.*
3. Basic **LLM evaluator** `J_llm[D,θ]` — pass / flag / needs_review + violated claim + **receipt** + confidence (temp=0, seed, structured output).
4. Fail-loud — low LLM confidence → **needs your call**.
5. **Golden-set eval = the RAT scorecard** (precision + recall + determinism), CI-style pass/fail that blocks.
6. **HITL approval gate (LIGHTWEIGHT / screen-only):** Devika approves/rejects each flag via the Superhuman-style workflow (see `UI-SPEC.md`). Approve-as-good-drift → queues a candidate `D` update she edits. **No second-LLM auto-rewrite** (cut — judge stays basic).
**BYPROUCT — one screen, ~60s, from the SAME audit log (no new pipeline):**
- Quarterly **MQL/ROI** spend-justification. *"The same log gives you your economic-buyer evidence for free."*
**CUT for 8h (protect the moat):**
- Background UTM/ROI/A-B agents (BI work — dilutes the eval moat; show one surfaced-insight stub only if time).
- A **second-LLM that auto-rewrites `D`** (judge-basicness creep) — approval queues a candidate she edits, not an auto-generated rewrite.
- Real integrations, auth, scale.

## 4. Why this wins the rubric (AI-as-Agency)
- **Observability (7×/28):** every verdict → its receipt; diff two runs; the audit log = L4–L5.
- **Evaluation (5×/20):** golden-set pass/fail (precision + recall) + determinism gate that **blocks** = L4; **Devika's thumbs-down → new golden case** = L5.
- **Working real output (20×/80):** catches real drift on mock data, consistent across reps.
- **The RAT and the moat are the same test** — lead with it; don't bury it.
- Power-ups: **Convex** (audit-log/state, +25), **Cloudflare** (live host so a judge opens it, +25).

## 5. Architecture (thin)
```
Devika's messaging framework D  ──pinned──┐
Contractor's weekly deliverable w ─────────┤
                                           ▼
                              [ basic LLM-judge  J[D,θ] ]   ← temp=0, seed, structured, pinned D
                                           │  verdict + receipt + confidence
                     ┌─────────────────────┼──────────────────────┐
                     ▼                     ▼                      ▼
            [ fail-loud gate ]     [ audit / lineage log ]   [ golden-set eval ]
             needs_review          (Convex / Memory Store)    precision+recall+determinism
                     │                     │                      │  = the RAT scorecard
                     └─────────┬───────────┘                      │
                               ▼                                  │
                   [ Control-tower screen ]  ◀── HITL approve/reject (Devika)
                     receipt · needs-your-call · approve→queue D update
                               │
                               └── 60s byproduct: quarterly MQL/ROI (same log)
```
Hermes = thin runtime + coding partner (satisfies eligibility both ways).

## 6. Demo (4 min · ~70/30 · RAT-centered)
1. **20s** — "for Devika: keeps her demand-gen contractor on-message, catches the $1M silent drift."
2. **Value beat (the catch + receipt):** a weekly deliverable lands → judge **flags** it → the **receipt**: *this webinar abstract → this sentence → claims X → pillar says Y → contradicts approved claim Z.* She decides in 10s.
3. **RAT beat (pass/fail — the trust argument):** run `G` → scorecard: **flagged** the off-message (recall), **PASSED** the on-message control (precision, no false alarm), **same verdict 5×** (determinism). One borderline → **"needs your call"** — the woah.
4. **Control-tower beat:** Devika **approves/rejects**; approve-as-good-drift **queues a `D` update for her to edit.** Nothing changes without her.
5. **Byproduct (60s, end):** "and the same audit log is your quarterly MQL/ROI justification — for free."
**Build rule:** the receipt + the "needs your call" state must be **visible and legible**; the precision+determinism proof is the trust **close**, not a footnote. *"How you recover from a wobble says more than a run that never wobbles."*

## 7. Task board (8-hour sprint · code on the floor)
> PREP (allowed): `D` framework draft, the ~15-item golden set with labels, demo script, learn Hermes. No shippable code.

**Track A — the judge + eval (the moat, do first)**
- **A1** Pinned `D` as versioned config (pillars + approved claims). *acc:* two runs same `D` → identical verdicts.
- **A2** **Deterministic evaluator** (rule-based): pull approved-claims registry from **Memory Store**; set-membership check + **Attio CRM** fact-check → pass/fail. *acc:* byte-identical across 5 reps by construction; one unapproved claim → deterministic flag.
- **A2b** Basic **LLM evaluator** `J_llm[D,θ]`: temp=0, seed, structured output; verdict + violated_claim + receipt + confidence. *acc:* identical output hash across 5 reps on same `w`.
- **A3** Golden set `G` (~15 mock deliverables, on/off + 1 control + 1 borderline) + eval runner → precision/recall/determinism scorecard; **CI blocks on regression.** *acc:* control PASSes, off-message FLAGs, borderline → needs_review.
- **A4** Fail-loud gate: confidence < τ → needs_review. *acc:* the borderline routes to needs_review, not a silent pass.

**Track B — control tower + screen**
- **B1** Audit/lineage log (Convex) — every verdict + receipt persisted. *acc:* click any verdict → its receipt.
- **B2** Control-tower screen: flagged deliverable + receipt + confidence + **needs-your-call** state.
- **B3** HITL approve/reject; approve-as-good-drift → queues a candidate `D` edit (human edits). *acc:* nothing mutates `D` without an approve action.
- **B4** Byproduct panel: quarterly MQL/ROI from the same log (one screen).

**Track C — package**
- **C1** Thin Hermes wiring end-to-end. **C2** Cloudflare host (judge-usable). **C3** Demo script + the two "woah" beats rehearsed.

**Priority:** A1→A2→A3→A4 (moat + RAT) → B1→B2→B3 (tower + aha) → C (package) → B4 (byproduct, last).

## 8. Open items / decisions
- **[RESOLVED ✓] HITL:** approval gate is **lightweight/screen-only** (Superhuman-style, see `UI-SPEC.md`); the second-LLM auto-rewrite is **cut**. Approval queues a candidate `D` update Devika edits. HITL preserved, judge stays basic, engineering goes to the evals.
- "Interesting insight" threshold for any surfaced insight = drift beyond `τ` or a clean precision/recall win; let Devika **thumbs-down** → new golden case (the learning signal, cheap).
- Real Convex / Memory Store access vs stub.
