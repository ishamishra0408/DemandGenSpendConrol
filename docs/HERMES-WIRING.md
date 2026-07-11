# Hermes Wiring Guide — Mode-02 (cron → generate → evaluate → screen reacts)

Scope: replace the `SIMULATED` `setTimeout` toast in `index.html` (line ~208-209) with a real
loop where **Hermes fires a cron job, generates a marketing asset, writes it where
`api/evaluator.py` can find it, the evaluator rewrites `results.js`, and the browser reacts.**

Hermes stays strictly **upstream of the judge** (generator + cron trigger only), per
`HERMES.md`'s rule: the pinned hybrid judge in `api/evaluator.py` is the moat and Hermes never
touches it.

Every claim below is either (a) quoted/paraphrased from a live, fetched Nous Research doc page
(URL given), (b) read directly out of the real `install.sh` script, or (c) explicitly flagged as
**unconfirmed** in §5. Nothing here is invented API surface.

---

## 0. What "Hermes" actually is (so the rest of this makes sense)

Hermes is a local CLI agent + background **gateway** process (`~/.hermes/hermes-agent`,
installed by the shell script), not a hosted API you call over HTTP. It talks to whatever
OpenAI-compatible LLM you configure. Getting it to "do work" for our product means either:

- typing at it interactively (`hermes` / `hermes --tui`),
- running it non-interactively for one prompt (`hermes chat -q` or `hermes -z`), or
- scheduling it (`cronjob` tool / `/cron` / `hermes cron create`) so the gateway daemon fires a
  **fresh agent session** on a timer.

There is no documented "call Hermes over REST and get JSON back" surface for this use case.
See §5 for what that implies for our architecture.

---

## 1. Install + run Hermes locally (macOS/Linux)

**Confirmed** — from the live install script (fetched directly, HTTP 200,
`raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh`) and the
Quickstart doc (`hermes-agent.nousresearch.com/docs/getting-started/quickstart`, HTTP 200):

```bash
# Linux / macOS / WSL2 / Termux
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
source ~/.bashrc   # or source ~/.zshrc

# start it
hermes            # classic CLI
hermes --tui       # modern TUI (mouse selection, non-blocking input)
```

The installer (verified in the script itself):
- clones to `~/.hermes/hermes-agent` (non-root) or `/usr/local/lib/hermes-agent` (root, FHS
  layout on Linux), or `~/.hermes/hermes-agent` on Termux.
- creates an isolated venv via `uv` (falls back to `python -m venv`), installs Python 3.11,
  Node 22 LTS, and optionally ripgrep/ffmpeg.
- installs Playwright Chromium for browser tools.
- writes the launcher to `/usr/local/bin/hermes`, `~/.local/bin/hermes`, or `$PREFIX/bin/hermes`,
  and patches `.bashrc`/`.zshrc`/fish config to put it on `PATH`.
- creates `~/.hermes/.env` (secrets, `0600` perms), `~/.hermes/config.yaml` (non-secret config),
  `~/.hermes/SOUL.md` (personality), and `~/.hermes/skills/` (bundled skills), then runs the
  setup wizard.
- accepts `--no-skills` if you want a blank slate with no bundled skills seeded (not needed for
  this task).

**Pick a model provider before anything else works.** Fastest path (no API key, free OAuth):

```bash
hermes setup --portal     # OAuth into Nous Portal + Tool Gateway in one shot
```

Or bring your own key/provider interactively: `hermes model`. Minimum context window required
is 64K tokens (enforced at startup).

**Verify it actually works** before adding cron on top (this is the docs' own recommended
order — "if Hermes cannot complete a normal chat, do not add more features yet"):

```bash
hermes -q "Summarize this repo in 5 bullets" ## or just: hermes, then type a prompt
```

Config/secrets live at `~/.hermes/config.yaml` and `~/.hermes/.env` respectively — set values
safely via `hermes config set <key> <value>` rather than hand-editing.

Source: [Quickstart](https://hermes-agent.nousresearch.com/docs/getting-started/quickstart),
[install.sh](https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh)

---

## 2. Defining the cron/scheduled trigger

**Confirmed** — from `hermes-agent.nousresearch.com/docs/user-guide/features/cron` (HTTP 200,
statically-rendered Docusaurus page, quoted verbatim below).

The mechanism is a single agent-facing tool called **`cronjob`**, exposed through three
surfaces that all write to the same store:

| Surface | Example |
|---|---|
| Chat slash command | `/cron add "every 2h" "Check server status"` |
| Standalone CLI | `hermes cron create "every 2h" "Check server status"` |
| Natural language (agent calls the tool itself) | "Every morning at 9am, check Hacker News..." |
| Programmatic (the tool itself) | `cronjob(action="create", schedule="0 9 * * *", prompt="...")` |

**Concrete command for our case** — run one asset-generation job every hour, scoped to our
repo, with only the tools it needs:

```bash
hermes cron create "every 1h" \
  "Write one new marketing asset (a LinkedIn ad, 2-3 sentences) for the GrowthX positioning \
   framework in fixtures/framework.json. Save the raw asset text to \
   api/fixtures/incoming/asset-$(date +%s).txt via write_file, then run \
   'python3 api/evaluator.py' with the terminal tool and report the printed scorecard." \
  --workdir /absolute/path/to/control-tower-repo \
  --name "asset-gen"
```

Key mechanics (all quoted from the doc):

- **`--workdir` is required** to touch our repo. By default "Cron jobs default to running
  detached from any repo — no AGENTS.md, CLAUDE.md, or .cursorrules is loaded, and the
  terminal/file/code-exec tools run from whatever working directory the gateway started in."
  Passing `--workdir /abs/path` makes `AGENTS.md`/`CLAUDE.md`/`.cursorrules` load and makes
  `terminal`, `read_file`, `write_file`, `patch`, `search_files`, `execute_code` all use that
  directory as cwd. Path must be absolute and must already exist.
- **Prompts must be fully self-contained.** "Cron jobs run in a completely fresh agent session.
  The prompt must contain everything the agent needs that is not already provided by attached
  skills." There is no memory of prior runs unless you use `context_from`.
- **Execution requires the gateway daemon running.** "Cron execution is handled by the gateway
  daemon. The gateway ticks the scheduler every 60 seconds, running any due jobs in isolated
  agent sessions." Start it with `hermes gateway run` (foreground — good for a demo laptop) or
  `hermes gateway install` (background systemd/launchd service).
- **Toolset scoping** — restrict the job to just what it needs (file + terminal, no browser) via
  `enabled_toolsets`, either on the job (`cronjob(..., enabled_toolsets=["file","terminal"])`) or
  globally for the `cron` platform via `hermes tools`.
- **Job storage**: `~/.hermes/cron/jobs.json`; run output saved to
  `~/.hermes/cron/output/{job_id}/{timestamp}.md`.
- **Lifecycle commands**: `hermes cron list`, `hermes cron pause/resume/run/remove <job_id>`,
  `hermes cron edit <job_id> --schedule "every 4h"`. **`hermes cron run <job_id>` fires a job
  immediately on the next tick** — this is the button-press primitive for a live demo (see §6).
- **Schedule formats**: relative one-shot (`30m`, `2h`, `1d`), recurring (`every 30m`, `every
  2h`), cron expressions (`0 9 * * *`), or ISO timestamps.
- One-shot script-only jobs (`--no-agent --script foo.sh`) skip the LLM entirely and just run a
  script — not what we want here since we want Hermes to *generate* the copy, but useful to know
  it exists (e.g. for a cheap pre-check gate).

Source: [Scheduled Tasks (Cron)](https://hermes-agent.nousresearch.com/docs/user-guide/features/cron)

---

## 3. Having Hermes generate text and write it to a file

**Confirmed.** Inside a normal (LLM-driven) agent session — which is what a cron job without
`--no-agent` runs — the agent has these tools available (named exactly this in the docs):
`terminal`, `write_file`, `patch`, `read_file`, `search_files`, `execute_code`. The generation
step is just: the prompt asks for marketing copy, the agent's own reply is that copy, and the
same turn calls `write_file` to persist it to a path under the job's `--workdir`.

Two ways to trigger a single generation manually (useful to test the prompt before scheduling
it, and for the "live encore" fallback in §6):

```bash
# Full agent turn, tool use visible in output
hermes chat --workdir /abs/path/to/control-tower-repo -q \
  "Write one new marketing asset... then write_file it to api/fixtures/incoming/asset.txt"

# Pure one-shot: prompt in, final text out, nothing else on stdout/stderr
hermes -z "Write one LinkedIn ad (2-3 sentences) for a B2B security product, no more than 40 words."
```

`hermes -z` is described as "the purest one-shot entry point... single prompt in, final response
text out, nothing else on stdout or stderr... same agent, same tools, same skills — just strips
every interactive/cosmetic layer." Good for scripting; note `hermes chat -q` is the version that
keeps tool-call output in the transcript, which is more visible on stage.

Source: [CLI Commands Reference](https://hermes-agent.nousresearch.com/docs/reference/cli-commands),
[Scheduled Tasks (Cron)](https://hermes-agent.nousresearch.com/docs/user-guide/features/cron) (tool list)

---

## 4. The glue: cron → generate → `python3 api/evaluator.py` → browser reacts

This is where Hermes' documented surface ends and **our own integration work** begins — nothing
below this line is a Hermes feature, it's how we wire our repo.

### 4a. Schema gap to close first (do this before wiring cron)

`api/evaluator.py` currently hardcodes a single asset:

```python
def build_results():
    asset = ATTIO["assets"][0]
    ...
```

It only ever evaluates `ATTIO["assets"][0]` from `api/fixtures/attio.json`. For the cron loop to
have any visible effect, `evaluator.py` needs a small, real change (not a Hermes concern):
either (a) make it read the *newest* file dropped in `api/fixtures/incoming/`, appending it as
`assets[0]` before evaluating, or (b) have the cron prompt itself append a new entry to
`attio.json` (matching the existing `{id, campaign, text}` shape) instead of writing a loose
`.txt` file. Option (b) is simpler to prompt for since the agent can just `read_file` +
`patch`/`write_file` the JSON directly.

### 4b. One cron job prompt that does the whole loop

```bash
hermes cron create "every 1h" \
  "1. Write one new marketing asset (2-3 sentences, LinkedIn ad style) that a demand-gen \
      contractor might ship for the campaign in api/fixtures/attio.json. \
   2. Read api/fixtures/attio.json with read_file, then patch it to prepend a new object to \
      the 'assets' array with a fresh id, the same 'campaign' id as the existing entries, and \
      your generated text as 'text'. \
   3. Run 'python3 api/evaluator.py' with the terminal tool from the repo root. \
   4. Report only the printed 'RAT:' scorecard line, nothing else." \
  --workdir /absolute/path/to/control-tower-repo \
  --name "asset-gen" \
  --deliver local
```

Running `python3 api/evaluator.py` (confirmed by reading the script) does exactly what we need:
it recomputes `deterministic_eval`/`llm_eval`/the RAT, and its last two lines write
`api/results.json` **and overwrite `results.js`** (`window.RESULTS = {...}`) at the repo root —
which is the existing, already-working seam `index.html` reads from.

### 4c. Browser side — this also needs real work, not just Hermes

Today `index.html` loads `results.js` with a plain, one-time tag:

```html
<script src="results.js" onerror="void 0"></script>
```

and reads `window.RESULTS || DATA` **once**, at initial page parse (line 160: `const d =
window.RESULTS || DATA;`). There is currently **no polling or re-fetch** — a cron job rewriting
`results.js` on disk will not update an already-open tab by itself. This must be added; it's a
few lines, and the existing `render(d)` function (line ~165) is already reusable for it:

```html
<script>
setInterval(async () => {
  try {
    const res = await fetch('results.js?t=' + Date.now());     // cache-bust
    const text = await res.text();
    const prevHash = window.__resultsHash;
    if (text !== prevHash) {
      window.__resultsHash = text;
      if (prevHash) {                       // skip the very first load (already rendered)
        (0, eval)(text);                    // re-sets window.RESULTS
        render(window.RESULTS);
        toast('<span class="cron">◷ cron</span> new asset arrived — evaluated <b>Hermes</b>');
      }
    }
  } catch (e) { /* results.js not present yet, ignore */ }
}, 5000);
</script>
```

(`eval` on our own same-origin generated file is fine here; swap for a `fetch`+`JSON.parse` of
`api/results.json` instead of `results.js` if that feels cleaner — the evaluator already writes
both.) This replaces the need for a manual page reload and is what makes "the browser reacts on
its own" literally true, independent of anything Hermes does.

### 4d. Delete/replace the simulated block

Once 4a–4c are wired and tested once end-to-end, remove:

```js
// index.html, line 208-209
// ---- Hermes cron (Mode 02). SIMULATED — replace with real Hermes cron webhook that rewrites results.js ----
setTimeout(()=>{toast(...); $('hermes').innerHTML='<span class="live"></span> Hermes · cron fired · +1';},5600);
```

and let the real poll loop in 4c fire the "Hermes · cron fired" badge update and toast instead,
driven by an actual `results.js` diff rather than a timer.

---

## 5. Verified vs. unknown — read this before you trust anything above

**Verified directly** (fetched live, HTTP 200, Docusaurus static HTML — not LLM paraphrase of a
missing page):
- Install flow, install.sh contents, directory layout, `hermes`/`hermes --tui`/`hermes setup
  --portal`/`hermes model`.
- `cronjob` tool + `/cron` + `hermes cron create/list/pause/resume/run/remove/edit`, schedule
  formats, `--workdir` semantics, self-contained-prompt requirement, gateway-tick model, job
  storage paths, `no_agent`/`wakeAgent` script gating, `context_from` chaining.
- Tool names available inside an agent session: `terminal`, `write_file`, `patch`, `read_file`,
  `search_files`, `execute_code`, `skill_manage`.
- `hermes chat -q` and `hermes -z` one-shot invocation, their exact difference.
- `.hermes.md` → `AGENTS.md` → `CLAUDE.md` → `.cursorrules` context-file discovery and priority
  order (first match wins), progressive subdirectory discovery, size limits.
- MCP server config shape (`~/.hermes/config.yaml` → `mcp_servers:`), stdio vs HTTP servers,
  tool filtering, `/reload-mcp`.

**Explicitly NOT verified — do not build on these without testing on a live install:**
- **There is no documented cron `deliver:` target that writes to an arbitrary file path in our
  repo.** `deliver: "local"` saves the agent's *final chat response* as a markdown file under
  `~/.hermes/cron/output/{job_id}/{timestamp}.md` — it is not a mechanism for writing into
  `api/fixtures/attio.json` or any path we choose. The only documented way to land content at a
  specific path is the agent's own `write_file`/`patch`/`terminal` tool calls *inside* the
  prompt, which is what §4b relies on. I could not find any "cron webhook" that calls an
  arbitrary HTTP endpoint or writes to an arbitrary file outside the agent's own tool calls.
- **No hosted/HTTP API for Hermes** beyond `hermes mcp serve` (Hermes acting as an MCP server for
  its own *messaging* conversations — not a "generate + return JSON" endpoint) and `hermes proxy`
  (an OpenAI-compatible proxy for auth passthrough, not a generation-trigger API). Neither fits
  "our web UI calls Hermes directly."
- **Whether `hermes cron create` succeeds/persists without the gateway already running** — the
  docs describe the gateway daemon as what *ticks* the scheduler, but I did not find (or run)
  a test confirming job creation itself requires the gateway to be up first. Treat "start
  `hermes gateway run` before creating/relying on the job" as the safe assumption.
- **Nothing in this session was run against a live Hermes install** — no sandbox here has
  Hermes installed, so every command above is transcribed from docs/source, not empirically
  re-verified by executing it. Test the exact `hermes cron create ...` command from §2 on your
  machine before the demo.
- The evaluator's single-asset assumption (§4a) and the polling loop (§4c) are our own gaps, not
  Hermes gaps — flagged so nobody assumes Hermes "just handles" wiring into `results.js`.

I did not invent any flag, tool name, or file path above; anything not directly quotable from a
fetched page or the install script is called out in this section.

---

## 6. 30-minute fallback if the live wiring is thin or flaky

If §4 isn't rock-solid an hour before the demo, don't gamble the whole beat on it:

1. **Keep the simulated block** (`index.html` line 208-209, `setTimeout` → toast + `#hermes`
   badge update) as the default, deterministic version of "cron fires." It costs nothing and
   never lags on stage.
2. **Pre-generate 2-3 assets** ahead of time, by hand or via one manual `hermes -z "<same
   generation prompt from §4b>"` call per asset. For each one, drop it into
   `api/fixtures/attio.json` as a new `assets[]` entry and run `python3 api/evaluator.py` once to
   produce a snapshot; save each resulting `results.js` as `results-1.js`, `results-2.js`, etc.
   On cue, `cp results-2.js results.js` and let the (already-working, no-Hermes-needed) polling
   loop in §4c or a manual refresh pick it up. This reproduces "the screen reacts" beat with zero
   live-generation risk.
3. **Run one real Hermes generation live, once, as the encore** — after the scripted beats land.
   Two ways to make the timing a button-press instead of a countdown:
   - Pre-create the cron job **paused** (`hermes cron create ... ` then `hermes cron pause
     asset-gen`), and on cue in a second terminal run `hermes cron resume asset-gen && hermes
     cron run asset-gen` — this fires it immediately rather than waiting for the next 60-second
     tick.
   - Or just run `hermes chat --workdir /abs/path -q "<the §4b prompt>"` directly in a visible
     terminal pane — slower to set up as "cron," but simplest to guarantee fires exactly when you
     want it to, and the tool calls (write_file, terminal) are visible as they happen, which
     reads well live.
4. The point you make to judges is unchanged either way: **Hermes did real generative + cron
   work live, the judge (`evaluator.py`) stayed pinned and untouched, and the screen reacted on
   its own** — the fallback only changes whether the *triggering* is scripted or genuinely live;
   the judge path and the "screen reacts" mechanism are real in both versions.

---

## Sources

- [Quickstart](https://hermes-agent.nousresearch.com/docs/getting-started/quickstart)
- [Scheduled Tasks (Cron)](https://hermes-agent.nousresearch.com/docs/user-guide/features/cron)
- [Skills System](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills)
- [MCP (Model Context Protocol)](https://hermes-agent.nousresearch.com/docs/user-guide/features/mcp)
- [Context Files](https://hermes-agent.nousresearch.com/docs/user-guide/features/context-files)
- [CLI Commands Reference](https://hermes-agent.nousresearch.com/docs/reference/cli-commands)
- [install.sh (raw source)](https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh)
- Repo files referenced: `HERMES.md`, `README.md`, `index.html`, `api/evaluator.py`,
  `api/fixtures/attio.json`, `results.js`
