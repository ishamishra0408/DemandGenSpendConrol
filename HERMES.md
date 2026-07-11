# Hermes integration — both modes, judge-path kept clean

**Rule of thumb:** Hermes never touches the judge/eval path. That path must stay pinned + reproducible (the moat + the RAT). Hermes goes **upstream** (generation) and **around** (trigger), never in the middle (evaluation).

```
[ Hermes: contractor-agent ]  --generates weekly asset-->  [ PINNED HYBRID JUDGE ]  -->  [ screen reacts ]
   variable, creative (fine)        (off critical path)       deterministic + pinned LLM      Control Tower
   triggered by Hermes cron                                   (the moat — NOT Hermes)
```
This is the RAGAS lesson restated: **generator (Hermes, variable) vs judge (pinned, reliable).** The separation is the thesis.

## Mode 01 — Hermes as coding partner (eligibility)
- Do the build inside a Hermes session. **Keep session receipts** — prompt count, timestamps, mid-session commits. Mentors glance at history to qualify the team.
- Do **not** wipe history. Screenshot the session at the end.

## Mode 02 — Hermes as base harness doing real work, live (eligibility)
**Capability used: cron + generation (with memory optional).**
1. Hermes **cron** fires mid-demo (scheduled trigger = a real capability doing real work).
2. On fire, the Hermes **contractor-agent generates** a new marketing asset (real generative work).
3. The asset is written where the pinned judge picks it up; the judge runs (pinned, reliable).
4. The judge writes `results.js`; **the single screen reacts on its own** — a new flag animates in.

That is a real Hermes capability visibly driving the product live — Mode 02 satisfied, and the judge stayed pinned.

### What's stubbed now (swap when Hermes API docs land)
- `index.html` simulates the cron beat with a `setTimeout` toast (search `SIMULATED`). Replace with the real Hermes cron → generate → rewrite `results.js` loop.
- `api/evaluator.py` `llm_eval()` is a stub. The **judge** LLM should be your pinned model (temp=0, seed, structured) — **not** Hermes. Hermes is the *generator*, upstream.

### Bottleneck de-risk (same as the determinism demo)
- Pre-generate 2–3 assets. Run Hermes live only as the **encore**. If it lags on stage, the demo doesn't stall.
- The proof you point at is the caught drift + the pinned hashes, never a live spinner.

### Do NOT
- Put Hermes on the judge/eval path (breaks determinism = breaks the moat).
- Have Hermes hold the approved-claims/framework — that's Memory Store. Doubling up muddies the story.
- Clean separation: **Hermes = generator + cron · Memory Store = pinned framework · hybrid judge = moat.**
