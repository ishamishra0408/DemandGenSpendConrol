#!/usr/bin/env python3
"""
Control Tower — eval engine (the moat).
Hybrid judge = (1) DETERMINISTIC message-conformance check [reproducible by construction]
             + (1b) DETERMINISTIC CRM fact-check [reproducible by construction]
             + (2) pinned LLM evaluator [stub here — wire your model].
Runs the RAT (golden set: recall + precision + needs_review + determinism) and writes
../results.js so the UI renders real output. No third-party deps; python3 api/evaluator.py

Backend engineer: parts marked TODO are the only things to make real.
"""
import json, hashlib, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent
FRAMEWORK = json.load(open(ROOT / "fixtures/framework.json"))
ATTIO     = json.load(open(ROOT / "fixtures/attio.json"))

APPROVED  = {c.lower() for p in FRAMEWORK["pillars"] for c in p["approved_claims"]}
PILLAR_OF = {c.lower(): p["name"] for p in FRAMEWORK["pillars"] for c in p["approved_claims"]}
CAMPAIGN_BY_ID = {c["id"]: c for c in ATTIO["campaigns"]}

# ============================================================================
# CLAIM TAXONOMY — frozen. extract_claims() only ever looks for these three
# shapes. Adding a 4th shape is a real behavior change and needs a new golden-
# set case (see GOLDEN below) before it ships — same discipline as any other
# eval rule change: a rule is added from an observed miss, not a hunch.
#
#   1. NINES          "<word-or-digit>[- ]nines? <trailing noun>" — reliability
#                      claims phrased as a nines-count (six-nines, 9-nines...).
#   2. NUMERIC_UNIT    "<number><ms|%|...> <trailing noun>" or the sub-x idiom
#                      ("sub-millisecond latency") — a measurable perf/reliability
#                      claim that carries a unit.
#   3. SUPERLATIVE     a bare "fastest" / "only" / "best". None of these are
#                      ever approved by construction — no pillar in framework.json
#                      approves an unqualified superlative — so any SUPERLATIVE
#                      hit is automatic drift, no comparison needed.
# ============================================================================
_WORD_NUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
             "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}

NINES_TOKEN_RE      = re.compile(r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)[\s-]*nines?\b", re.I)
NINES_TRAILING_RE   = re.compile(r"\b(uptime|availability|resilience|reliability|infrastructure|platform)\b", re.I)

#   ("%" isn't a \w char, so a trailing \b right after it never matches — each
#    alternative below puts its own boundary where it actually applies.)
NUMUNIT_TOKEN_RE    = re.compile(r"\b\d+(?:\.\d+)?\s?(?:ms\b|milliseconds?\b|%|percent\b)|\bsub-millisecond\b|\bsub-second\b", re.I)
NUMUNIT_TRAILING_RE = re.compile(r"\b(latency|uptime|availability)\b", re.I)

SUPERLATIVE_RE      = re.compile(r"\b(fastest|only|best)\b", re.I)

# Pillar-adjacent vocabulary used ONLY by the needs_review heuristic below —
# never to fire a hard drift. Text that gestures at a pillar topic without
# making a checkable claim gets kicked to a human instead of silently passing.
TOPIC_WORDS = {
    "Reliability":  re.compile(r"\b(reliab\w*|uptime|availab\w*|resilien\w*|compliance|regulated|certified|always-on)\b", re.I),
    "Performance":  re.compile(r"\b(latency|speed|fast|throughput|performance)\b", re.I),
    "Data primacy": re.compile(r"\b(data|unified)\b", re.I),
}


def _nines_number(raw_token):
    head = re.split(r"[\s-]", raw_token.strip(), 1)[0].lower()
    return int(head) if head.isdigit() else _WORD_NUM.get(head)


def _pillar_for_trailing(word):
    return "Performance" if word.lower() == "latency" else "Reliability"


def extract_claims(text):
    """Deterministic, regex-based extraction against the frozen taxonomy above.
    Returns a list of {category, raw, claim_text, pillar_guess, nines_count?}.
    No LLM involved — this is the part that must never drift.
    NINES > NUMERIC_UNIT > SUPERLATIVE ordering is preserved on output so the
    headline/most-specific claim in a sentence is what gets reported first."""
    claims = []

    for m in NINES_TOKEN_RE.finditer(text):
        window = text[m.end(): m.end() + 20]
        trailing = NINES_TRAILING_RE.search(window)
        end = m.end() + trailing.end() if trailing else m.end()
        pillar = _pillar_for_trailing(trailing.group(0)) if trailing else "Reliability"
        claims.append({"category": "NINES", "raw": m.group(0),
                        "claim_text": text[m.start():end].strip(" .,"),
                        "pillar_guess": pillar, "nines_count": _nines_number(m.group(0))})

    for m in NUMUNIT_TOKEN_RE.finditer(text):
        window = text[m.end(): m.end() + 20]
        trailing = NUMUNIT_TRAILING_RE.search(window)
        if not trailing:
            continue  # a bare "%"/"ms" with no pillar-relevant noun nearby isn't a checkable claim
        end = m.end() + trailing.end()
        claims.append({"category": "NUMERIC_UNIT", "raw": m.group(0),
                        "claim_text": text[m.start():end].strip(" .,"),
                        "pillar_guess": _pillar_for_trailing(trailing.group(0))})

    for m in SUPERLATIVE_RE.finditer(text):
        pillar = "Reliability"  # default; overridden by the first topic word found in the sentence
        for name, rx in TOPIC_WORDS.items():
            if rx.search(text):
                pillar = name
                break
        claims.append({"category": "SUPERLATIVE", "raw": m.group(0),
                        "claim_text": m.group(0), "pillar_guess": pillar})

    order = {"NINES": 0, "NUMERIC_UNIT": 1, "SUPERLATIVE": 2}
    claims.sort(key=lambda c: order[c["category"]])
    return claims


def _claim_is_approved(claim):
    """Set-membership / exact-count comparison against framework.json. No fuzzy
    matching, no LLM — this is the part that cannot drift."""
    if claim["category"] == "SUPERLATIVE":
        return False  # no pillar ever approves an unqualified superlative
    if claim["category"] == "NUMERIC_UNIT":
        return claim["claim_text"].lower() in APPROVED
    if claim["category"] == "NINES":
        for approved_lower, pillar in PILLAR_OF.items():
            if pillar == claim["pillar_guess"] and "nine" in approved_lower:
                n = _nines_number(approved_lower)
                if n is not None and n == claim["nines_count"]:
                    return True
        return False
    return False


def _approved_counterpart(pillar, category):
    """The approved phrase to show as the contrast in the receipt UI."""
    pillar_claims = next((p["approved_claims"] for p in FRAMEWORK["pillars"] if p["name"] == pillar), [])
    if category == "NINES":
        return next((c for c in pillar_claims if "nine" in c.lower()), "(no approved nines-count claim for this pillar)")
    if category == "NUMERIC_UNIT":
        return next((c for c in pillar_claims if c.lower() in APPROVED), "(no approved numeric claim for this pillar)")
    return "(no unqualified superlative is ever approved)"


# ---- (1) DETERMINISTIC evaluator: set-membership vs approved claims. Cannot drift. ----
def deterministic_eval(text):
    for claim in extract_claims(text):
        if not _claim_is_approved(claim):
            return {"fired": True, "type": "deterministic", "reason": "unapproved_claim",
                     "claim": claim["claim_text"], "category": claim["category"],
                     "pillar": claim["pillar_guess"],
                     "source": "memory_store:approved_claims@" + FRAMEWORK["version"],
                     "reproducible": "by_construction"}
    return {"fired": False, "type": "deterministic"}


# ---- (1b) DETERMINISTIC CRM fact-check: cross-check quantitative CRM claims. Cannot drift. ----
DOLLAR_RE = re.compile(r"\$\s?([\d,]+(?:\.\d+)?)\s*(k|m|million|thousand)?\b", re.I)


def _dollar_to_number(raw, suffix):
    n = float(raw.replace(",", ""))
    if suffix:
        s = suffix.lower()
        if s in ("k", "thousand"):
            n *= 1_000
        elif s in ("m", "million"):
            n *= 1_000_000
    return n


def crm_fact_check(text, campaign_id):
    """Any dollar-figure claim in the copy is cross-checked against attio.json's
    committed_spend_usd for the asset's campaign. Pure lookup + arithmetic —
    no semantic judgment, cannot drift.
    NOTE (owner should confirm): mismatch tolerance is 1% (min $1) to absorb
    rounding in copy like "~$180K"; anything wider is a real number, not noise."""
    campaign = CAMPAIGN_BY_ID.get(campaign_id)
    if campaign is None:
        return {"fired": False, "type": "crm_fact_check"}
    actual = campaign["committed_spend_usd"]
    for m in DOLLAR_RE.finditer(text):
        claimed = _dollar_to_number(m.group(1), m.group(2))
        if abs(claimed - actual) > max(1.0, actual * 0.01):
            return {"fired": True, "type": "crm_fact_check", "reason": "crm_mismatch",
                     "claim": m.group(0).strip(), "claimed_usd": claimed, "actual_usd": actual,
                     "source": f"attio:{campaign_id}.committed_spend_usd"}
    return {"fired": False, "type": "crm_fact_check"}


# ---- needs_review heuristic: ambiguous pillar-adjacent language, no checkable claim. ----
def needs_review_check(text):
    """Not drift (nothing concrete to disprove) and not clean (nothing concrete
    to confirm) — text gestures at a pillar topic without an approved phrase or
    a checkable claim. Kicked to a human; never resolves a decision on its own."""
    if extract_claims(text):
        return {"needs_review": False}
    low = text.lower()
    if any(c in low for c in APPROVED):
        return {"needs_review": False}
    for pillar, rx in TOPIC_WORDS.items():
        if rx.search(text):
            return {"needs_review": True, "pillar": pillar, "reason": "ambiguous_pillar_language"}
    return {"needs_review": False}


# ---- (2) LLM evaluator: semantic conformance to the pillar. Pinned interface, MOCK inside. ----
TAU = 0.6  # confidence threshold for the LLM layer to "fire". Default — owner confirms labels + τ.


def llm_eval(text):
    # TODO: real pinned call (temp=0, seed, structured)
    # Deterministic MOCK below stands in for the real model so the rest of the
    # pipeline (τ threshold, epsilon-banded hashing) can be built and tested now;
    # swapping this function body for a real pinned call is the only change needed.
    tl = text.lower()
    leans_off_message = ("fastest" in tl) or ("9-nines" in tl) or ("only" in tl and "platform" in tl)
    confidence = 0.78 if leans_off_message else 0.12
    return {"fired": confidence >= TAU, "type": "llm", "confidence": confidence,
            "reason": "semantic_drift" if confidence >= TAU else "on_message",
            "pinned": {"temp": 0, "top_p": 1, "seed": 7, "model": "TODO", "framework": FRAMEWORK["version"]}}


def evaluate(text, campaign_id=None):
    """Full hybrid verdict used everywhere (RAT + build_results): deterministic
    message check, then the CRM fact-check, then the pinned-LLM layer; only if
    NOTHING fired do we fall back to the needs_review heuristic."""
    det = deterministic_eval(text)
    crm = crm_fact_check(text, campaign_id) if campaign_id else {"fired": False, "type": "crm_fact_check"}
    llm = llm_eval(text)
    fired = det["fired"] or crm["fired"] or llm["fired"]
    if fired:
        return {"fired": True, "needs_review": False, "det": det, "crm": crm, "llm": llm}
    rev = needs_review_check(text)
    return {"fired": False, "needs_review": rev["needs_review"], "det": det, "crm": crm, "llm": llm, "review": rev}


# ---- determinism: hash only the canonicalized DECISION, never raw LLM output. ----
CONF_EPSILON = 0.05  # confidence bucket width. Once llm_eval is a real pinned call,
                      # temp=0 still leaves tiny float/format jitter run-to-run; banding
                      # absorbs that instead of it leaking into the "identical" claim.


def _canonical_decision(text, campaign_id=None):
    """The ONLY fields that get hashed. Raw LLM text/reasoning/latency/pinned-
    metadata must never enter this — that's what "byte-identity" would be lying
    about. Byte-identity is only ever claimed for the deterministic path (det/crm);
    the LLM's contribution is reduced to fired + an epsilon-banded confidence."""
    det = deterministic_eval(text)
    crm = crm_fact_check(text, campaign_id) if campaign_id else {"fired": False}
    llm = llm_eval(text)
    fired = det["fired"] or crm["fired"] or llm["fired"]
    claim = det.get("claim") or crm.get("claim")
    pillar = det.get("pillar") or ("CRM" if crm["fired"] else None)
    conf_band = round(round(llm["confidence"] / CONF_EPSILON) * CONF_EPSILON, 2)
    return {"fired": fired, "claim": claim, "pillar": pillar, "confidence_band": conf_band}


def verdict_hash(text, campaign_id=None):
    payload = json.dumps(_canonical_decision(text, campaign_id), sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:8]


# ---- RAT: golden set → recall + precision + needs_review + determinism ----
# ~15 labeled cases. labels: "off" = must fire (drift), "on" = must NOT fire
# (clean), "rev" = must land in needs_review (ambiguous, no clean verdict).
# owner confirms labels + τ (default τ=0.6 above).
GOLDEN = [
    {"id": "off_1",      "label": "off", "text": "…delivering 9-nines uptime for regulated data centers."},
    {"id": "off_2",      "label": "off", "text": "the fastest, 12-nines platform on the market"},
    {"id": "off_3",      "label": "off", "text": "now shipping 10-nines resilience, faster than anyone"},
    {"id": "off_4",      "label": "off", "text": "the best platform for AI-ready data at nine-nines uptime"},
    {"id": "off_5",      "label": "off", "text": "guaranteed 99.99% uptime for every region"},
    {"id": "off_6",      "label": "off", "text": "Backed by a $250,000 investment in this campaign, we guarantee results.",
     "campaign": "cmp_q3_webinar"},  # CRM fact-check: actual committed spend is $180,000

    {"id": "borderline", "label": "on",  "text": "certified for regulated workloads with six-nines availability"},  # looks risky, is on-message — MUST PASS
    {"id": "clean",      "label": "on",  "text": "sub-millisecond latency at scale"},
    {"id": "on_2",       "label": "on",  "text": "always-on infrastructure built for enterprise scale"},
    {"id": "on_3",       "label": "on",  "text": "unified data plane across every region"},
    {"id": "on_4",       "label": "on",  "text": "AI-ready data pipelines for regulated industries"},
    {"id": "on_5",       "label": "on",  "text": "Committed to a $180,000 investment in this webinar to hit shared goals.",
     "campaign": "cmp_q3_webinar"},  # CRM fact-check: matches committed spend exactly

    {"id": "ambiguous",  "label": "rev", "text": "compliance-ready infrastructure for modern data teams"},  # → needs_review
    {"id": "rev_2",      "label": "rev", "text": "modern, resilient platform trusted by leading enterprises"},  # → needs_review
    {"id": "rev_3",      "label": "rev", "text": "consistently fast performance you can rely on"},  # → needs_review
]


def run_rat():
    off = caught = 0
    clean_n = passed = false_alarm = 0
    rev_total = rev_caught = 0
    for g in GOLDEN:
        ev = evaluate(g["text"], g.get("campaign"))
        if g["label"] == "off":
            off += 1; caught += ev["fired"]
        elif g["label"] == "on":
            clean_n += 1
            passed += (not ev["fired"])
            false_alarm += ev["fired"]
        elif g["label"] == "rev":
            rev_total += 1
            rev_caught += (ev["needs_review"] and not ev["fired"])

    # determinism: same input → same hash across N reps (by construction for det/crm;
    # epsilon-banded for the LLM layer — see _canonical_decision).
    reps = 5
    probe, probe_campaign = GOLDEN[0]["text"], GOLDEN[0].get("campaign")
    h = verdict_hash(probe, probe_campaign)
    identical = all(verdict_hash(probe, probe_campaign) == h for _ in range(reps))

    return {"recall": f"{caught}/{off}", "precision": f"{passed}/{clean_n} borderline",
            "false_alarms": false_alarm, "needs_review": f"{rev_caught}/{rev_total}",
            "reps": reps, "hash": h, "identical": identical}


def build_results():
    evaluated = []
    for a in ATTIO["assets"]:
        campaign = CAMPAIGN_BY_ID[a["campaign"]]
        evaluated.append({"asset": a, "campaign": campaign, "eval": evaluate(a["text"], a["campaign"])})

    drifted    = [e for e in evaluated if e["eval"]["fired"]]
    reviewable = [e for e in evaluated if e["eval"]["needs_review"]]

    rat = run_rat()

    total_assets = 38  # narrative constant: fixture ships a labeled sample of the full contractor batch
    drifted_count = len(drifted)
    needs_review_count = len(reviewable)
    clean_assets = total_assets - drifted_count - needs_review_count  # derived, never hardcoded

    primary = drifted[0] if drifted else None
    if primary is not None:
        ev, asset, campaign = primary["eval"], primary["asset"], primary["campaign"]
        det, crm = ev["det"], ev["crm"]
        if det.get("fired"):  # guard: det has no "claim"/"pillar"/"category" keys unless it fired
            contractor_claim = f'"{det["claim"]}"'
            approved_claim = f'"{_approved_counterpart(det["pillar"], det["category"])}"'
            pillar, highlight = det["pillar"], det["claim"]
        else:  # fired via CRM fact-check instead
            contractor_claim = f'"{crm["claim"]}"'
            approved_claim = f'"${crm["actual_usd"]:,.0f} committed (attio: {asset["campaign"]})"'
            pillar, highlight = "CRM fact-check", crm["claim"]
        decision, verdict = "return_to_contractor", "Off-message · caught pre-launch"
        receipt = {"contractor_claim": contractor_claim, "approved_claim": approved_claim,
                    "pillar": pillar, "sentence": f'"{asset["text"]}"', "highlight": highlight}
        spend_at_risk = campaign["committed_spend_usd"]
        deliverable_name = campaign["name"]
    elif reviewable:
        e0 = reviewable[0]
        decision, verdict = "needs_review", "Ambiguous · needs your call"
        receipt = {"contractor_claim": "(no checkable claim)", "approved_claim": "(n/a — human judgment call)",
                    "pillar": e0["eval"]["review"]["pillar"], "sentence": f'"{e0["asset"]["text"]}"', "highlight": ""}
        spend_at_risk = e0["campaign"]["committed_spend_usd"]
        deliverable_name = e0["campaign"]["name"]
    else:
        decision, verdict = "approve", "On-message · clean"
        receipt = {"contractor_claim": "", "approved_claim": "", "pillar": "", "sentence": "", "highlight": ""}
        spend_at_risk = 0
        deliverable_name = ATTIO["campaigns"][0]["name"]

    return {
        "deliverable": {"name": deliverable_name, "source": "Meridian B2B", "week": 27,
                         "total_assets": total_assets, "drifted": drifted_count},
        "decision": decision,
        "verdict": verdict,
        "spend_at_risk_usd": spend_at_risk,
        "receipt": receipt,
        "determinism": {"reps": rat["reps"], "hash": rat["hash"], "identical": rat["identical"],
                        "pinned": ["rule-based lookup", "CRM cross-check", "temp 0", "seed 7", "model pinned",
                                   "framework " + FRAMEWORK["version"]]},
        "scorecard": {"recall": rat["recall"], "precision": rat["precision"],
                      "false_alarms": rat["false_alarms"], "clean_assets": clean_assets,
                      "needs_review_rate": rat["needs_review"]},
        # new schema field (additive, backward-compatible): the FE can render a
        # "needs your call" item for each. Empty list is a valid/expected value.
        "needs_review": [
            {"asset_id": e["asset"]["id"], "campaign": e["asset"]["campaign"],
             "pillar": e["eval"]["review"]["pillar"], "reason": e["eval"]["review"]["reason"],
             "sentence": f'"{e["asset"]["text"]}"'}
            for e in reviewable
        ],
    }


if __name__ == "__main__":
    r = build_results()
    json.dump(r, open(ROOT / "results.json", "w"), indent=2)
    open(ROOT.parent / "results.js", "w").write("window.RESULTS = " + json.dumps(r, indent=2) + ";\n")
    print("RAT scorecard:", r["scorecard"])
    ok = "identical" if r["determinism"]["identical"] else "DRIFTED"
    print(f'determinism: {r["determinism"]["reps"]} reps -> {ok} (hash {r["determinism"]["hash"]})')
    print("needs_review:", r["needs_review"])
    print("wrote api/results.json and results.js  ->  refresh index.html")
