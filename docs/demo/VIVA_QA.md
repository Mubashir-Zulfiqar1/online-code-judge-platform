# Viva Q&A — Short Answers (Phase 10)

Answers match the actual implementation. If a feature is partial, the
answer says so; do not claim more than the code does.

**What is the project?**
An online code judge: teachers publish problems with public and hidden
test cases, students solve in a Monaco editor, a worker runs the code
against all cases, and an AI judge adds a second assessment. The
teacher always has the final say.

**Why Next.js and FastAPI?**
The instructor required a professional frontend instead of plain
HTML/CSS, so the frontend is Next.js + TypeScript + Tailwind + Monaco.
FastAPI let us keep the already-verified Python judge logic instead of
rewriting it.

**How many containers, and what does each do?**
Six: frontend (Next.js), backend (FastAPI API), worker (judging),
postgres (database), redis (queue/cache), mailpit (mail catcher for
development). One command starts everything: `docker compose up`.

**How are hidden test cases protected?**
They exist only in the database and staff views. Student serializers
include only public cases by construction, hidden inputs reach code
only through stdin, expected outputs never enter the sandbox, and
comparison happens server-side. Automated tests assert no hidden data
appears in student responses, and the AI judge never receives it either.

**How does judging work, step by step?**
Submit saves the submission as queued; the worker picks it up, compiles
if needed, runs once per test case with stdin and limits, compares
stdout outside the sandbox, maps the verdict, applies weighted scoring,
then the AI judge assesses the code and the scores are combined using
the teacher's AI weight.

**Which languages and verdicts?**
Python, C++ and Java. Verdicts: Accepted, Wrong Answer, Compilation
Error, Runtime Error, Time Limit Exceeded, Memory Limit Exceeded,
Output Limit Exceeded, Internal Error.

**What does the AI judge do, and what if it is down?**
It returns structured JSON: score, hard-coded/suspicious flags,
feedback. It looks for hard-coded outputs and cheating patterns. If an
LLM endpoint is configured it is called and strictly validated; on any
failure the local heuristic assessor answers instead, so judging never
blocks. The teacher can override everything and can set the AI weight
to 0.

**How do you stop malicious code?**
Fresh temp directory per submission, CPU/memory/process/file-size
limits, capped output files, timeout kills the whole process group,
child environment has no secrets, worker on an internal network, API
never gets the Docker socket. Optional docker mode runs Python in a
fresh disposable container with no network and dropped capabilities.
Honest limit: C++/Java use the hardened subprocess runner inside the
worker container until per-language runner images exist.

**How is fairness checked?**
We ran correct solutions in different styles through the assessor. It
originally penalised compact code (60 vs 85); we removed that bias and
added a regression test so compact and verbose correct code score the
same.

**What data does the project use?**
Seed demo data written for the project: accounts, 10 problems with
reference solutions and hand-checked cases, one exam, sample
submissions. A code judge needs teacher-controlled hidden tests, not an
external dataset.

**How was it tested?**
36 backend tests passed, 1 skipped (Java, no JDK on the dev VM),
84% coverage against a 70% CI gate; frontend type-check and build pass;
50-user simulation with 50/50 correct verdicts. The simulation median
was 10.49 s on the dev VM with SQLite, above the 10 s target, so it
must be re-run under Docker/PostgreSQL before quoting demo numbers.

**What is not finished?**
Email sending (Mailpit catcher only), the AI test-case assistant,
integrity monitoring, browser E2E tests, and ZAP/CI run evidence, which
comes from the first GitHub Actions run. These are listed honestly in
the test-case document and final checklist.
