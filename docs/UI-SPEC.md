# UI Spec — Devika's Control Tower (Superhuman-style)  · *running doc*

**Principle:** review-and-decide at the speed of thought. **Keyboard-first, zero mouse required**, every drift flag triaged in ~2 seconds. Inspired by Superhuman (command palette, single-key actions, blazing triage). **The UI is a fast, lightweight shell over REAL eval output** — verdicts/receipts/determinism come from the hybrid judge; the interactions are mocked. Engineering goes to the evals, not the chrome.

---

## Layout — two panes + command bar
```
┌───────────────────────────────┬─────────────────────────────────────┐
│  QUEUE (left)                 │  RECEIPT (right — opens on select)  │
│  ▸ NEEDS YOUR CALL  (pinned)  │  Deliverable: "Q3 webinar abstract" │
│    ● Acme case study   ✨0.58 │  ┌─ flagged sentence ─────────────┐ │
│  ▸ FLAGS                      │  │ "…delivers 9-nines uptime…"     │ │
│    ● Q3 webinar abstract 🔒   │  └─────────────────────────────────┘ │
│    ● LinkedIn ad v2     ✨0.91│  Claim  : "9-nines uptime"           │
│  ▸ RESOLVED                   │  Pillar : Reliability                │
│    ✓ Nurture email 4          │  Approved: "six-nines availability"  │
│                               │  Fired  : 🔒 Deterministic (unapproved claim) │
│                               │  Source : Memory Store · claims v4   │
└───────────────────────────────┴─────────────────────────────────────┘
  ⌘K command bar            a approve · x reject · g good-drift · ? help
```

## Queue (left)
- Row = severity dot · deliverable · violated pillar · **which evaluator** (🔒 deterministic / ✨ LLM) · confidence · state.
- **Groups, in order:** `NEEDS YOUR CALL` (fail-loud, pinned top) → `FLAGS` → `RESOLVED`.
- Newest / highest-severity first.

## Receipt (right) — the "woah", opens instantly
- Deliverable + **the flagged sentence highlighted**.
- `Claim → violated approved claim` (from Memory Store) **or** CRM mismatch (Attio: *claimed 120 MQLs · actual 98*).
- **Which evaluator fired** + a **determinism badge**: 🔒 *Deterministic — reproducible by construction* / ✨ *LLM — pinned, 5× identical*.
- Verdict + confidence; if `needs-your-call`, the reason (low confidence / evaluators disagree).

## Keyboard shortcuts (the Superhuman core)
**Navigate**
- `j` / `k` — next / previous flag
- `Enter` / `o` — open flag
- `g` then `n` — jump to *Needs your call*
- `/` — search flags

**Decide (single key, instant toast confirm)**
- `a` — **Approve** (on-message → dismiss flag)
- `x` / `r` — **Reject** (off-message → return to contractor / pause spend)
- `g` — **Good drift** → queue a `D` update to edit
- `e` — **Edit** the framework `D` (open the candidate diff)
- `u` — **Undo** last decision
- `s` — **Snooze / defer**

**Meta**
- `⌘K` — command palette (jump to any deliverable / pillar / action)
- `?` — shortcuts cheat-sheet
- `⌘Enter` — commit a batch of decisions

## The "needs your call" state (fail-loud, the control tower)
Ambiguous items are **pinned, badged amber, and REQUIRE a keystroke** — they cannot be silently cleared or auto-resolved. *Nothing leaves the queue without Devika's key.* This is the visible proof the agent defers instead of bluffing.

## Approval → `D`-update loop (LIGHTWEIGHT, screen-only)
`g` on a good-drift flag opens a diff: `current pillar/claim → proposed addition` **pre-filled from the deliverable's wording (NOT auto-LLM-written — she edits)**. `⌘Enter` commits → `D` versions (`v4 → v5`), logged to the audit trail. **No mutation of `D` without this action.**

## Speed targets (the demo flavor)
- Flag → decision in **< 2s**, no mouse.
- Triage **20 flags in < 60s**.
- Every action → instant Superhuman-style toast ("Approved · undo ⌘Z").

## Mocked vs real (per the engineering-effort rule)
- **Mocked (cheap):** queue data feed, the `D`-diff editor, toasts, batch commit, snooze.
- **Real (the engineering):** verdicts + receipts + which-evaluator-fired + determinism come from the **actual hybrid judge + eval harness**. The screen just renders real eval output fast.

## Rubric fit
- **Management UI (1×):** a non-engineer decides fast, unassisted.
- **Observability (7×):** per-flag receipt + evaluator + determinism badge is visible; two runs diffable.
- The keyboard-speed *is* the "magical, mentor-can't-tell-it-was-8-hours" delighter — but it's chrome, so it stays mocked.

---
*Running doc — append shortcuts / states as the workflow evolves.*
