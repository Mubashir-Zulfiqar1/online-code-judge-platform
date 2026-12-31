# Security and Sandbox Notes (Phase 7)

## What runs student code
- Default: hardened subprocess runner inside the worker container.
  Fresh temp directory per submission, CPU/memory/process/file-size/
  open-file rlimits, no core dumps, output written to capped files
  (flooding cannot exhaust worker memory), timeout kills the whole
  process group including children, child environment contains no
  secrets (only PATH, temp HOME, locale).
- Worker sits on an internal Docker network with PostgreSQL/Redis;
  the API container never receives the Docker socket.
- Optional RUNNER_MODE=docker: each Python case runs in a fresh
  disposable container (no network, read-only root filesystem, tmpfs
  workspace, non-root, all capabilities dropped, no-new-privileges,
  CPU/memory/pids limits, removed after the run). See
  backend/app/runner.py. C++/Java still use the subprocess runner
  until per-language runner images are built.

## API hardening
- Security headers on every response: nosniff, frame denial,
  no-referrer, restrictive Content-Security-Policy, no-store.
- CORS limited to configured origins, needed methods and headers.
- Login throttle: 10 failed attempts per email+IP in 5 minutes,
  then HTTP 429 (in-memory; move to Redis when scaled out).
- Hidden test inputs/outputs are never sent to students or to the
  AI judge; comparison happens server-side.

## Verified by tests (backend/tests/test_security.py)
Secret environment not visible to student code, output flood capped,
infinite loop timed out, child processes killed on timeout, memory
bomb contained, Docker runner flags locked down, security headers
present, login throttle returns 429.

## CI security checks (Phase 6)
pip-audit, npm audit, Trivy image scan, OWASP ZAP baseline job.
ZAP and Docker image builds run in GitHub Actions; they were not run
on the development VM (no Docker there), so first CI run is the
evidence for those two.
