# Control Tower — demand-gen drift review

A single-screen agent product for a **Head of Marketing** who outsources demand-gen to a contractor.
She owns the **positioning/messaging** (a pinned framework). The contractor ships assets weekly.
The Control Tower **catches messaging drift before it costs her** — with a receipt she can act on in 10 seconds,
and a determinism proof that the flag isn't a coin toss.

**Track:** AI as Agency (Hermes Buildathon). **Moat = RAT:** a pinned, reproducible hybrid judge (see `docs/BUILD-PLAN.md`).

---

## The aha (what the demo lands)
The contractor slipped **"9-nines uptime"** into a live landing page. Your approved claim is **"six-nines availability."**
A **rule-based check that can't drift** caught it, pointed at the exact sentence, against **$180K of committed spend it was about to ride** — and the same verdict came back **5× identical under pinned settings**.
> *value = the catch + receipt · trust = the pinned hashes · stakes = spend-at-risk (not a made-up "saving")*

## Run it
```bash
# simplest — just open it
open index.html            # macOS   (or double-click)
# or serve locally
python3 -m http.server     # then visit http://localhost:8000
```
Regenerate the data from the eval engine:
```bash
python3 api/evaluator.py   # runs the RAT, writes api/results.json + results.js, then refresh
```

## Repo layout
```
index.html            the single-screen UI (design-token system, GSAP, keyboard-first)
results.js            BACKEND OUTPUT — window.RESULTS. The evaluator writes this. The seam.
api/
  evaluator.py        hybrid judge (deterministic + pinned-LLM stub) + RAT runner; writes results.js
  results.json        same contract, as JSON
  fixtures/
    framework.json    Devika's pinned messaging framework D (Memory Store in prod)
    attio.json        CRM fixture — committed spend (powers spend-at-risk)
docs/
  BUILD-PLAN.md       the full plan: JTBD, formal spec F[D,θ]:S→Y, RAT, scope, rubric
  UI-SPEC.md          Superhuman-style keyboard workflow spec
  JUDGE-ONEPAGER.md   the math model / pitch handout
  DEVIKA-PERSONA.md   the user we're building for (audited)
HERMES.md             Hermes Mode 01/02 wiring — Hermes as generator, never the judge
```

## The FE/BE seam (build in parallel)
The UI renders `window.RESULTS || DATA`. The backend writes `results.js`. That's the only contract.
- **Frontend (you):** iterate `index.html` against the inline `DATA` / `results.js`. No backend needed.
- **Backend:** make `api/evaluator.py` real; it emits `results.js`; the UI renders it. No coordination beyond the schema.

### Contract (`results.js` = `window.RESULTS`)
```js
{ deliverable:{name,source,week,total_assets,drifted},
  decision, verdict, spend_at_risk_usd,
  receipt:{contractor_claim, approved_claim, pillar, sentence, highlight},
  determinism:{reps, hash, identical, pinned:[...]},
  scorecard:{recall, precision, false_alarms, clean_assets} }
```

## Backend parallel task list (the moat — do first)
1. **Fixtures** — `framework.json` (pillars + approved claims), `attio.json` (committed spend). ✅ present.
2. **Deterministic evaluator** — approved-claim set-membership + Attio fact-check. Reproducible by construction. *Strongest RAT de-risk.*
3. **Pinned LLM evaluator** — temp=0, seed, structured output → semantic conformance. (`llm_eval()` is a stub.)
4. **Golden set (~6)** — 3 off-message, 1 borderline-clean (must PASS), 1 ambiguous (→ needs_review), 1 clean. ✅ in `evaluator.py`.
5. **RAT runner** — recall + precision + 5-rep determinism (hash compare) → scorecard. ✅ stubbed, make real.
6. **Emit `results.js`** — done by `evaluator.py`.
7. **Hermes cron (Mode 02)** — see `HERMES.md`.

## Design system (anti-slop)
- **Tokens** (`:root`): GrowthX **`#3096FF` / `#060606`**, type scale, spacing, motion 120–180ms. Build from tokens, not one-offs.
- **Type:** Space Grotesk (display) · Inter (body) · Geist Mono (data). Free.
- **Answer-first (McKinsey):** the decision/receipt is the hero; evidence + hashes are progressive disclosure (`P`).
- **Motion:** GSAP assemble — the argument builds, the answer resolves last.
- **Keyboard-first:** `E` return · `X` approve · `P` proof · `⌘K` palette · `?` help.

## Demo (4 min, ~70/30 catch/justify)
1. **20s** — "keeps your contractor on-message; catches the $1M silent drift."
2. **Catch + receipt (value):** "9-nines" vs your "six-nines," on $180K of committed spend, caught pre-launch.
3. **RAT (trust):** flagged the off-message, stayed quiet on a **borderline-clean** asset, **5× identical** — show the pinned settings *next to* the hashes.
4. **Restraint:** one item → **"needs your call"** (genuinely ambiguous), never a silent guess.
5. **Live beat:** Hermes cron fires → a new asset arrives → the screen reacts.

## Open items
- Confirm GrowthX hex is *your* GrowthX (`#3096FF/#060606`, per Brandfetch).
- Hermes API docs → replace the simulated cron in `index.html` + wire the generator.
- Good-drift path (adopt-into-framework, approval-gated) is a **second state**, post-catch — not on the first screen.
