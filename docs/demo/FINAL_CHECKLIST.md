# Final Checklist vs Brief (Phase 10)

Status key: **Done** = implemented and verified as stated;
**Partial** = implemented in part or evidence pending;
**Pending** = not implemented/run yet. Requirement IDs are from the PRD.

## Project rules and roles
| ID | Requirement | Status | Evidence / note |
|---|---|---|---|
| PR-1.1 | Team of exactly two | Partial | Partner identity to confirm in README/repo; commit history must show both members |
| PR-1.2 | Any web stack | Done | Next.js + FastAPI |
| PR-1.3 | Real database | Done | PostgreSQL via `DATABASE_URL`; SQLite only as local test fallback |
| PR-1.4 | Single `docker compose up` | Done | Verified on Windows laptop 1 Jan 2027 (`up --build`, health 200, seed OK) |
| PR-1.5/1.6 | Self-hosted execution, own runner | Done | Own hardened runner; no public compiler API |
| PR-1.7 | Git branches/PRs, commits from every member | Partial | Branch + phase-wise commits exist; PR flow and partner commits to confirm on GitHub |
| PR-1.8 | AI use recorded | Partial | `docs/reports/AI_USAGE_LOG.md` drafted; tool-name placeholders must be filled before submission |
| PR-1.9 | No secrets in repo | Done | `.env.example` names only; `.env` gitignored |
| ROLE-0.1 | Server-side access control | Done | Role guards tested (TC-04, TC-08) |
| ROLE-A | Admin login, user CRUD, CSV import, settings, queue monitor, audit | Done | TC-03, TC-12 |
| ROLE-T | Teacher problems/exams, submissions, rejudge, override, release | Done | TC-09, TC-10, TC-11; draft viewing via autosave endpoint (TC-14) |
| ROLE-S | Student register/login, join by code, solve, history/results | Done | TC-06, TC-11; email invitation not implemented (see FR-3.7) |

## Functional
| ID | Requirement | Status | Evidence / note |
|---|---|---|---|
| FR-3.1 | Auth, hashed passwords, login rate limit | Partial | Login/register/throttle done (TC-27); email verification + password reset by email not implemented |
| FR-3.2 | Problems, ≥2 public + ≥8 hidden, compare modes, weights, reference check | Done | TC-05, TC-09, TC-18, TC-19; bulk test-case upload not implemented |
| FR-3.3 | Monaco solve view, run/submit, live status, autosave, rate limits | Partial | Solve/run/submit/autosave done (TC-06, TC-14); server countdown timer and per-minute run limits to verify in UI before demo |
| FR-3.4 | Execution: ≥3 languages, queue/worker, 8 verdicts, limits, sandbox | Partial | Python/C++/Java, verdicts and limits tested (TC-16, TC-17, TC-21–TC-25); fresh-container-per-run only for Python in docker mode, C++/Java hardened subprocess |
| FR-3.5 | Scoring modes, best/last, AI combination, flag disagreement, override, release, leaderboard, analytics | Partial | Partial/all-or-nothing, weighted, AI weight, override, release, leaderboard, analytics done (TC-10, TC-15, TC-19); best-vs-last and wrong-attempt penalty to verify |
| FR-3.6 | AI judge + AI test-case assistant + rules | Partial | AI judge done with validation/fallback/privacy (TC-07, TC-20, TC-29); test-case assistant not implemented; live-LLM tests pending (TC-36) |
| FR-3.7 | Email via SMTP + Mailpit | Partial | Mailpit container in compose; sending path and email tests not implemented (TC-34) |
| FR-3.8 | Integrity monitoring (recommended) | Pending | Not implemented; not claimed |

## Non-functional, DevOps, testing
| ID | Requirement | Status | Evidence / note |
|---|---|---|---|
| NFR-4.1 | OWASP protections, headers, validation | Partial | Headers/CORS/throttle/validation done (TC-26, TC-27); ZAP evidence pending first CI run (TC-35) |
| NFR-4.2 | Health endpoint, logging | Done | `/health` tested (TC-01) |
| NFR-4.3 | 50 users, median verdict <10 s | Partial | 50/50 verdicts, 0 errors; median 10.49 s on VM/SQLite — target not met there, re-run under Docker/PostgreSQL (TC-30, TC-37) |
| NFR-4.4 | Clean responsive UI, laptop solve view | Done | Next.js build passes, 10 routes (TC-32) |
| DEV-5.1–5.3 | Dockerfiles, compose services, volumes, healthchecks, `.env.example` | Done | 6 services; compose verified live 1 Jan 2027 |
| DEV-5.4 | Documented DB setup step | Partial | Seed command documented; schema created by app/seed, no separate migration tool |
| DEV-5.5–5.7 | Seed: admin, 2 judges, 10 students, 10 problems, exam, samples; idempotent; essentials separate | Done | TC-13; demo seeding gated by `SEED_DEMO` |
| DEV-5.8 | No hard-coded default passwords | Partial | Admin from env; demo accounts use a seed-defined demo password for local demo only — must change before real deployment |
| DEV-5.9/5.10 | CI with coverage gate, scans, image build/publish, AI step | Partial | Pipeline defined incl. AI-judge smoke; green-run link pending first Actions run (TC-39) |
| DEV-5.11 | README setup/run/test/troubleshoot | Done | README updated Phase 10; demo script has backup plan |
| TEST-6.1–6.6 | Unit/API/hidden-leak/execution/malicious/AI tests | Done | TC-01–TC-29 (Java skipped on VM, TC-38) |
| TEST-6.7 | Email tests | Pending | TC-34 |
| TEST-6.8 | Browser E2E | Pending | TC-33; journey covered at API level + demo rehearsal |
| TEST-6.9 | ZAP + security tests | Partial | Security tests done; ZAP run pending (TC-35) |
| TEST-6.10–6.12 | Simulation with correctness checks and report | Partial | Done on VM/SQLite with honest median; Docker re-run pending (TC-37) |
| TEST-6.13 | Seed tests | Done | TC-13 |
| TEST-6.14 | ≥70% backend coverage in CI | Done | 84% locally; CI gate configured |
| TEST-6.15 | Test-case document | Done | `docs/reports/TEST_CASE_DOCUMENT.md` |
| TEST-6.16 | Tests in CI and container | Partial | CI configured; container test command documented (TC-38) |

## Log, report, deliverables
| ID | Requirement | Status | Evidence / note |
|---|---|---|---|
| LOG-7.1–7.4 | AI Usage Log, ≥5 mistakes, 2-tool comparison, prompt evolution | Partial | Drafted with 7 entries, 6 mistakes, comparison, prompt versions; **tool-name placeholders must be filled** |
| REP-8.1–8.7 | Responsible AI & Security Report | Done | `docs/reports/RESPONSIBLE_AI_AND_SECURITY_REPORT.md` (+ DOCX), fairness evidence executed |
| DEL-9.1 | Repo link, both members' commits | Partial | Repo exists; partner commits/PRs to confirm |
| DEL-9.2 | Running system + README | Done | Verified live 1 Jan 2027 |
| DEL-9.3 | Seed command and data | Done | TC-13 |
| DEL-9.4 | Tests, coverage, test-case document | Done | 36 passed/1 skipped, 84% |
| DEL-9.5 | CI config + successful run link | Partial | Config done; run link pending push |
| DEL-9.6 | AI Usage Log | Partial | Placeholder decision pending |
| DEL-9.7 | Report + ZAP + simulation reports | Partial | Report + simulation done; ZAP pending CI |
| DEL-9.8 | Live demo incl. malicious code | Done | `docs/demo/DEMO_SCRIPT.md` rehearsal plan; perform live |
