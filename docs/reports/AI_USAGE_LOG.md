# AI Usage Log

> **ACTION REQUIRED BEFORE SUBMISSION:** every `{{TOOL_NAME}}` and
> `{{SECOND_TOOL_NAME}}` placeholder in this log must be replaced with
> the actual tool names, as required by the brief (LOG-7.1, LOG-7.3).
> The log was drafted with placeholders pending the team's decision on
> naming tools; it is not submission-ready until they are filled in.

**Project:** Online Code Judge Platform (PBL)
**Group:** Mubashir Zulfiqar (SAP 60966) and partner

One entry per significant AI interaction: date (phase-level where the
exact day was not recorded), tool, task, prompt summary, output summary,
what was wrong or missing, and what we changed. Nothing in this log is
backdated or invented; where a result was not verified, it says so.

## Entries

### Entry 1 — Project planning and requirements (Phase 0)
- **Tool:** {{TOOL_NAME}}
- **Task:** Turn the PBL brief into a requirements document and roadmap.
- **Prompt summary:** Extract every requirement from the brief, number
  them, and map what already existed from Assignment 2 against the gaps.
- **Output summary:** PRD with numbered requirements (PR/ROLE/FR/NFR/
  DEV/TEST/LOG/REP/DEL), a phased roadmap, and a decisions log.
- **What was wrong/missing:** The first gap analysis was optimistic
  about how much of the Assignment 2 base could be reused; the frontend
  in particular had to be replaced completely (see Entry 3).
- **What we changed:** Kept the PRD as the checklist for every later
  phase and re-checked each phase against it instead of trusting the
  initial estimate.

### Entry 2 — Backend core, judge engine, AI judge (Phases 2–3)
- **Tool:** {{TOOL_NAME}}
- **Task:** Build FastAPI backend with JWT auth, role checks, hidden-test
  protection, judge pipeline with 8 verdicts, scoring modes, and the AI
  judge with structured JSON and heuristic fallback.
- **Prompt summary:** Implement the API and judging pipeline to the PRD,
  with student serializers that exclude hidden data by construction.
- **Output summary:** Working backend (`backend/app/`), judge with
  comparison modes and weighted scoring, AI assessor with strict
  response validation.
- **What was wrong/missing:** See Mistakes 2 and 4 below (timeout kill
  and AI response handling needed correction).
- **What we changed:** Added tests for hidden-data leakage, wrong-role
  access, verdicts and AI validation before accepting the code.

### Entry 3 — Professional frontend (Phase 4)
- **Tool:** {{TOOL_NAME}}
- **Task:** Replace the plain HTML/CSS frontend with Next.js +
  TypeScript + Tailwind + Monaco, after the instructor rejected the
  HTML/CSS version as unprofessional and required Next.js.
- **Prompt summary:** Build landing, auth, dashboard, problems, solve
  view with Monaco, teacher and admin pages against the existing API.
- **Output summary:** Next.js app (10 routes), production build passing.
- **What was wrong/missing:** Demo/fallback data in the frontend
  (`frontend/src/lib/demo.ts`) can mask a broken backend connection,
  because pages fall back to demo content on API errors. This is useful
  for a demo but dangerous if mistaken for live data.
- **What we changed:** Kept the fallback only as a labelled demo mode,
  verified the real API path separately (health, seed, submit flow),
  and documented demo accounts from the actual seed.

### Entry 4 — CI/CD pipeline (Phase 6)
- **Tool:** {{TOOL_NAME}}
- **Task:** GitHub Actions pipeline: lint, tests with 70% coverage gate,
  dependency and image scans, AI-judge smoke step, ZAP baseline, image
  publish from main only.
- **Prompt summary:** Create `.github/workflows/ci.yml` covering
  DEV-5.9 and DEV-5.10.
- **Output summary:** Five jobs (backend, ai-judge-smoke, frontend,
  docker, zap-baseline).
- **What was wrong/missing:** The pipeline was initially described as
  verified before it had ever run; ZAP, Trivy and image builds cannot
  run on the development VM (no Docker there).
- **What we changed:** Documentation now states plainly that the first
  GitHub Actions run is the evidence for those jobs; local evidence is
  limited to tests, coverage, type-check and build.

### Entry 5 — Sandbox hardening and security (Phase 7)
- **Tool:** {{TOOL_NAME}}
- **Task:** Harden the runner (rlimits, capped output, process-group
  kill, secret-free child environment), security headers, CORS limits,
  login throttling, optional fresh-container runner mode.
- **Prompt summary:** Close the sandbox escape and abuse paths listed in
  the brief's threat model, with a test per control.
- **Output summary:** Hardened subprocess runner, optional
  `RUNNER_MODE=docker` for Python, 8 security tests.
- **What was wrong/missing:** See Mistakes 1, 2 and 3.
- **What we changed:** Fixed each issue and locked the behaviour in with
  tests (`backend/tests/test_security.py`).

### Entry 6 — 50-user simulation and performance (Phase 8)
- **Tool:** {{TOOL_NAME}}
- **Task:** Simulate 50 concurrent students, check verdict correctness,
  report submit-to-verdict median/p95.
- **Prompt summary:** Write `simulation/simulate.py` (stdlib only) and
  run it against a seeded backend.
- **Output summary:** 50/50 completed, 0 errors, 50/50 verdicts correct;
  median 10.49 s, p95 18.58 s on the VM with SQLite.
- **What was wrong/missing:** The first run exhausted the default
  database connection pool, and the median missed the brief's <10 s
  target on that setup. The result was nearly reported without the
  setup caveat.
- **What we changed:** Enlarged the pool, parallelised judge test cases,
  and documented that the target was **not met** on VM/SQLite and must
  be re-measured under Docker Compose with PostgreSQL.

### Entry 7 — Reports, test-case document, demo polish (Phases 9–10)
- **Tool:** {{TOOL_NAME}}
- **Task:** Responsible AI & Security Report, test-case document, this
  log, demo script and final verification.
- **Prompt summary:** Write the Phase 9/10 documents using only executed
  results; mark anything not run as pending with the exact command.
- **Output summary:** `docs/reports/` and `docs/demo/` documents.
- **What was wrong/missing:** A fairness audit run during this phase
  found the heuristic AI assessor penalised compact correct code
  (60 vs 85 for verbose code) — see Mistake 5.
- **What we changed:** Removed the line-count cap, added a regression
  test, and recorded the finding in the report instead of hiding it.

## Five real AI mistakes (LOG-7.2)

1. **Worker could not reach the database.** The generated
   `docker-compose.yml` put the worker only on the internal network
   while PostgreSQL/Redis were not reachable from it as configured, so
   the worker would have crash-looped on first Docker run while the
   frontend and backend looked healthy. Detected by reviewing the
   compose networks before the first run; fixed by putting the worker
   on both networks (Phase 7 commit) and later verified by a real
   `docker compose up --build` run.
2. **Timeout killed only the parent process.** The first runner killed
   the submitted program on timeout but left its child processes
   running, so a fork-style submission could keep consuming CPU after
   its verdict. Detected by a malicious-submission test; fixed with
   process-group kill (`test_child_processes_killed_on_timeout`).
3. **Output flooding could exhaust worker memory.** Capturing stdout
   directly meant a program printing unbounded output could fill memory
   before any limit applied. Fixed by writing output to capped files
   and returning Output Limit Exceeded (`test_output_flood_capped`).
4. **AI judge output trusted too easily.** Early handling did not
   strictly validate the model's JSON, so malformed or out-of-range
   responses could have been stored as assessments. Fixed with strict
   schema validation and heuristic fallback on any invalid response
   (`test_ai_validation_rejects_bad_json`); judging never blocks on the
   AI service.
5. **Heuristic assessor biased against compact code.** A correct
   one-line solution scored 60 while the same logic written verbosely
   scored 85, purely from a line-count cap. Detected by the Phase 9
   fairness audit (style variants executed against the assessor);
   fixed by removing the cap and adding a regression test asserting
   equal scores for compact and verbose correct solutions.

A sixth, process-level mistake is also recorded honestly: progress was
at one point reported as pushed/verified before the remote and CI had
actually been checked. The team rule since then is to verify on the
platform itself (remote branch, Actions run, running containers) before
claiming anything is done.

## Two-tool comparison (LOG-7.3)

Same task given to both tools: **propose the architecture/stack for the
professional redo of the platform.**

- **{{TOOL_NAME}}** proposed keeping the verified Python judge logic,
  wrapping it in FastAPI, PostgreSQL via `DATABASE_URL`, Redis/worker,
  Mailpit, and a Next.js + Monaco frontend — i.e. reusing what already
  worked and replacing only what the instructor rejected. This matched
  the actual state of the codebase.
- **{{SECOND_TOOL_NAME}}** proposed a generic React/FastAPI/PostgreSQL/
  Judge0/Redis stack. Parts of it were sound, but it described the
  existing project inaccurately (the Assignment 2 base was Python with
  server-rendered pages and SQLite, not that stack), and adopting
  Judge0 would have replaced our own runner, which the brief prefers
  teams to build and harden themselves.

**Conclusion:** {{TOOL_NAME}} was used for implementation because its
output was grounded in the inspected codebase and preserved verified
logic; {{SECOND_TOOL_NAME}}'s suggestion was useful as a sanity check on
stack choices but could not be trusted for statements about our own
project. General lesson recorded by the team: whichever tool is used,
claims about the existing code must be verified against the repository,
and generated code must pass tests before it is accepted.

## AI judge prompt evolution (LOG-7.4)

- **Version 1 (Assignment 2 base):** free-text assessment request. The
  reply format varied, which made storing and scoring unreliable.
- **Version 2 (Phases 2–3):** JSON-only prompt with exactly four keys
  (`score`, `hard_coded`, `suspicious`, `feedback`), explicit instruction
  to judge whether code genuinely computes the answer or hard-codes
  outputs, temperature 0, statement/code truncated, and strict
  server-side validation with heuristic fallback. This is the version in
  `backend/app/ai_judge.py` today.
- **Results on sample submissions (heuristic assessor, executed
  1 January 2027):** hard-coded `print(5)` → score 10, flagged;
  correct verbose/function-style solutions → 85, not flagged; correct
  compact solution → 60 before the Phase 10 fairness fix, 85 after;
  correct code with a prompt-injection comment → 85, unchanged; wrong
  logic reading input → 60 with edge-case feedback. The seeded sample
  submissions include one hard-coded attempt so the teacher view shows
  a flagged case on first run.
- **Not yet done:** prompt testing against a live LLM endpoint
  (injection, timeout, rate-limit behaviour) — pending configuration of
  `LLM_API_URL`/`LLM_API_KEY`; the mocked/validator tests cover the
  failure shapes in the meantime.
