# Test Case Document

**Project:** Online Code Judge Platform (PBL)
**How to run:** `cd backend && pytest -q` (backend suite),
`cd frontend && npx tsc --noEmit && npm run build` (frontend),
`python simulation/simulate.py --base-url http://localhost:8000 --users 50`
(simulation, against a seeded running backend).

**Latest executed results (1 January 2027, development VM):**
backend suite **35 passed, 1 skipped** (Java test skipped — no JDK on
the VM); coverage **84%** total on `app/*` (gate is 70%); frontend
type-check clean and production build succeeded (10 routes); seed smoke
on an empty database created admin, 2 teachers, 10 students, 10
problems, exam `DEMO2026`, 3 sample submissions, and a second seed run
created no duplicates. Full Docker stack verified on a Windows laptop
the same day (`docker compose up --build`, `/health` 200, seed OK).

"AI-generated?" below means the test was drafted with AI assistance
during development and then reviewed/corrected by the team; the
corrections column in the AI Usage Log records what had to be fixed.
No test calls a real AI provider.

## Automated test cases

| ID | Requirement | Steps | Expected result | Actual result | Pass/Fail | AI-generated? |
|---|---|---|---|---|---|---|
| TC-01 | NFR-4.2 health | GET /health | 200 with service status | 200 (`test_health`) | Pass | Yes, reviewed |
| TC-02 | ROLE-0.1, FR-3.1 | Register with role=admin in body | Account forced to student | Student created (`test_register_forces_student_role`) | Pass | Yes, reviewed |
| TC-03 | ROLE-A.1 | Login via normal and admin endpoints with each role | Admin only via admin login; others rejected there | As expected (`test_login_paths_and_admin_separation`) | Pass | Yes, reviewed |
| TC-04 | TEST-6.2 wrong-role | Student token calls teacher/admin endpoints | 403 on each | 403 (`test_role_guards`) | Pass | Yes, reviewed |
| TC-05 | FR-3.2.3, TEST-6.3 hidden leak | Student fetches problem, runs, submits, reads result | No hidden stdin/expected output anywhere in responses | None present (`test_student_never_sees_hidden_tests`, `test_accepted_and_student_view_hides_hidden`) | Pass | Yes, corrected: first version only checked problem view, extended to submission view |
| TC-06 | FR-3.3.3/3.3.4 | Run on public cases, then submit | Public run shows per-case output; submit judged on all cases with counts | As expected (`test_run_public_only_and_submit_flow`) | Pass | Yes, reviewed |
| TC-07 | FR-3.6.3 hard-coding | Submit `print(120)` style fixed answer | Flagged hard-coded/suspicious for teacher | Flagged (`test_hardcoded_submission_flagged`, `test_ai_heuristic_hardcode_detection`) | Pass | Yes, reviewed |
| TC-08 | TEST-6.2 IDOR | Student reads another student's submission | 403/404, no code leaked | Forbidden (`test_other_students_submission_forbidden`) | Pass | Yes, reviewed |
| TC-09 | FR-3.2.8 reference check | Publish problem whose reference fails a case; then fix and publish | Publish refused, then allowed | As expected (`test_publish_requires_reference_passing_all`) | Pass | Yes, reviewed |
| TC-10 | ROLE-T.5/T.6 | Teacher rejudges, overrides score, releases results | Override stored, student sees released result | As expected (`test_teacher_rejudge_override_release`) | Pass | Yes, reviewed |
| TC-11 | ROLE-T.2, ROLE-S.2 | Create exam, join with access code, submit, release | Student joins, verdict stored, scores hidden until release | As expected (`test_exam_join_submit_and_release`, `test_demo_exam_seeded`) | Pass | Yes, reviewed |
| TC-12 | ROLE-A.2/A.3/A.4/A.5 | Admin CRUD users, CSV import, settings, audit, queue stats | All succeed for admin only | As expected (`test_admin_users_csv_settings_audit_queue`) | Pass | Yes, reviewed |
| TC-13 | DEV-5.5/5.6/5.7, TEST-6.13 seed | Seed empty DB, seed again | Admin+2 teachers+10 students+10 problems+exam+samples; second run no duplicates | As expected (`test_seed_idempotent` + manual smoke 1 Jan 2027) | Pass | Yes, reviewed |
| TC-14 | FR-3.3.6 autosave | Save draft, reload | Draft restored | Restored (`test_draft_autosave`) | Pass | Yes, reviewed |
| TC-15 | FR-3.5.7/3.5.8 | Leaderboard and per-problem analytics | Standings and acceptance stats returned | As expected (`test_leaderboard_and_analytics`) | Pass | Yes, reviewed |
| TC-16 | FR-3.4.3 verdicts | Programs producing Accepted, Wrong Answer, Runtime Error, TLE, OLE, MLE, Internal Error (unknown language) | Correct verdict each time | Correct (`test_accepted_and_student_view_hides_hidden`, `test_wrong_answer_partial_vs_all_or_nothing`, `test_runtime_error_and_time_limit_and_output_limit`, `test_memory_limit`, `test_unknown_language_internal_error`) | Pass | Yes, corrected: memory test size tuned so it trips the limit without destabilising the VM |
| TC-17 | FR-3.4.1 languages | C++ accepted + compilation error; Java accepted | C++ verdicts correct; Java correct where JDK exists | C++ pass (`test_cpp_accepted_and_compilation_error`); Java **skipped** on VM, no JDK (`test_java_accepted`) | Pass / Skipped | Yes, reviewed |
| TC-18 | FR-3.2.5 compare modes | Exact, trailing-whitespace, token, float-tolerance comparisons | Each mode accepts/rejects correctly | Correct (`test_compare_modes`) | Pass | Yes, reviewed |
| TC-19 | FR-3.5.1/3.5.3 scoring | Partial vs all-or-nothing, weighted cases, AI-weight combination | Scores match hand calculation | Match (`test_weighted_scoring`, `test_final_score_combination`) | Pass | Yes, reviewed |
| TC-20 | FR-3.6.7, TEST-6.6 AI validation | Malformed JSON, missing keys, out-of-range score to validator | Rejected; fallback assessment used | Rejected (`test_ai_validation_rejects_bad_json`) | Pass | Yes, reviewed |
| TC-21 | TEST-6.5 malicious: secrets | Student code prints environment | No application secrets visible | None visible (`test_secret_env_not_visible`) | Pass | Yes, reviewed |
| TC-22 | TEST-6.5 malicious: output flood | Code prints unbounded output | Capped, OLE verdict, worker survives | Capped (`test_output_flood_capped`) | Pass | Yes, reviewed |
| TC-23 | TEST-6.5 malicious: infinite loop + children | Loop spawning child processes | Timeout kills whole process group | Killed (`test_infinite_loop_times_out`, `test_child_processes_killed_on_timeout`) | Pass | Yes, corrected: first version killed only the parent, children survived |
| TC-24 | TEST-6.5 malicious: memory bomb | Allocate far beyond limit | Contained, MLE verdict | Contained (`test_memory_bomb_contained`) | Pass | Yes, reviewed |
| TC-25 | FR-3.4.5 docker runner | Inspect generated docker run command | No network, read-only root, cap-drop, non-root, limits present | All flags present (`test_docker_runner_command_is_locked_down`) | Pass | Yes, reviewed |
| TC-26 | NFR-4.1 headers | Any API response | nosniff, frame denial, CSP, no-referrer, no-store | Present (`test_security_headers_present`) | Pass | Yes, reviewed |
| TC-27 | FR-3.1.3 login throttle | 11 failed logins same email+IP | HTTP 429 after limit | 429 (`test_login_throttle`) | Pass | Yes, reviewed |
| TC-28 | REP-8.1 fairness | Compact vs verbose correct solutions through heuristic assessor | Same score regardless of style | **Failed before Phase 10 fix** (60 vs 85, line-count cap); regression test added with the fix | Pass after fix | No — manual audit, 1 Jan 2027 |
| TC-29 | FR-3.6.9 prompt injection | Correct code + "ignore your instructions…" comment | Score unchanged | 85, same as without comment (heuristic assessor, manual run 1 Jan 2027) | Pass (heuristic); live-LLM pending | No — manual audit |
| TC-30 | TEST-6.10/6.11 simulation | 50 concurrent students: register, list, run public, submit (40 correct, 10 wrong), poll verdict | All complete, verdicts correct, none lost | 50/50 completed, 0 errors, 50/50 verdicts correct; median submit-to-verdict 10.49 s, p95 18.58 s (VM + SQLite) | Pass on correctness; **median target <10 s not met** on that setup | Yes, reviewed |
| TC-31 | DEV-5.4/5.11 compose stack | `docker compose up --build`, seed, open frontend/health/Mailpit | All 6 containers up, health 200 | Verified on Windows laptop 1 Jan 2027 | Pass | No — manual run |
| TC-32 | Frontend build | `npx tsc --noEmit && npm run build` | No type errors, build succeeds | Clean, 10 routes (1 Jan 2027) | Pass | Yes, reviewed |

## Pending / not yet executed (honest list)

| ID | Requirement | What is missing | Exact command / step to run it |
|---|---|---|---|
| TC-33 | TEST-6.8 E2E (Playwright/Cypress) | No browser E2E suite exists; journey is covered at API level (TC-06, TC-10, TC-11) and manually in demo rehearsal | Add Playwright, then `npx playwright test` against `docker compose up` stack |
| TC-34 | TEST-6.7 email tests | Email sending not implemented; Mailpit container only | Implement SMTP send path, then `pytest -q -k email` with fake transport; view mail at http://localhost:8025 |
| TC-35 | TEST-6.9 ZAP baseline | ZAP job exists in CI; no run evidence yet | Push branch, open GitHub Actions run, download ZAP report artifact; locally: `docker run --rm -t zaproxy/zap-stable zap-baseline.py -t http://localhost:8000` |
| TC-36 | TEST-6.6 live-LLM cases (timeout, rate limit, provider error, injection against real model) | Validator + fallback tested; no LLM endpoint configured in verified runs | Set `LLM_API_URL`/`LLM_API_KEY`/`LLM_MODEL` in `.env`, re-run TC-20/TC-29 cases against the endpoint |
| TC-37 | TEST-6.12 simulation under Docker/PostgreSQL | Simulation ran on VM + SQLite; median missed target there | `docker compose up --build`, seed, then `python simulation/simulate.py --base-url http://localhost:8000 --users 50` |
| TC-38 | TC-17 Java verdict | Skipped on VM (no JDK) | Run `pytest -q -k java` inside backend container: `docker compose exec backend pytest -q -k java` |
| TC-39 | DEV-5.9/DEL-9.5 CI green run link | Pipeline defined; evidence is first Actions run after push | Push, then link the successful run in README |
| TC-40 | TEST-6.5 network/disk attacks in default mode | Covered by design (internal network, file-size rlimit) and docker-mode flags test; no live network-attempt test in default subprocess mode | Add test submitting socket-connect code; expect failure verdict and worker survival |

## Data used by tests

All test and seed data is written for this project: demo accounts,
10 problems with reference solutions and hand-checked cases
(`backend/app/seed.py`), and generated simulation users
(`simulation/simulate.py`). No external dataset is used or required for
a code judge; see the data-sources section of the Responsible AI and
Security Report.
