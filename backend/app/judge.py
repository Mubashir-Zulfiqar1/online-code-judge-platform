"""Core judging logic — adapted from the v1 judge
(online-code-judge/app/judge.py), same verdicts and hidden-data rules,
with two additions: a ``trailing`` comparison mode and compile-once
execution for a whole submission.

Each run gets a fresh temp directory, a hard time limit, an output cap
and (on POSIX) CPU/memory rlimits. This is the runner abstraction: in
docker-compose the worker runs in its own container; per-run sandbox
containers can be layered behind this same interface. Student code is
never given the hidden expected output — comparison happens here.
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
import time
from dataclasses import dataclass, field
from enum import Enum


class Verdict(str, Enum):
    ACCEPTED = "Accepted"
    WRONG_ANSWER = "Wrong Answer"
    COMPILATION_ERROR = "Compilation Error"
    RUNTIME_ERROR = "Runtime Error"
    TIME_LIMIT = "Time Limit Exceeded"
    MEMORY_LIMIT = "Memory Limit Exceeded"
    OUTPUT_LIMIT = "Output Limit Exceeded"
    INTERNAL_ERROR = "Internal Error"


COMPARE_MODES = ("exact", "trailing", "token", "float")
SCORING_MODES = ("partial", "all_or_nothing")


@dataclass
class TestCase:
    stdin: str
    expected: str
    is_public: bool = False
    points: float = 1.0
    id: int | None = None


@dataclass
class CaseResult:
    verdict: Verdict
    is_public: bool
    points_earned: float = 0.0
    # Only ever filled for public cases; hidden data must never leak.
    stdout: str | None = None
    stderr: str | None = None
    runtime_ms: int | None = None
    test_case_id: int | None = None


@dataclass
class SubmissionResult:
    verdict: Verdict
    passed: int
    total: int
    score: float  # 0..100, test-case part only
    cases: list[CaseResult] = field(default_factory=list)

    def student_view(self) -> dict:
        """What a student may see: verdict + counts, public output only."""
        return {
            "verdict": self.verdict.value,
            "passed": self.passed,
            "total": self.total,
            "score": self.score,
            "public_cases": [
                {"verdict": c.verdict.value, "stdout": c.stdout,
                 "stderr": c.stderr, "runtime_ms": c.runtime_ms}
                for c in self.cases if c.is_public
            ],
        }


def normalize(text: str, mode: str = "token") -> str:
    text = text.replace("\r\n", "\n")
    if mode == "exact":
        return text.rstrip("\n")
    if mode == "trailing":  # ignore trailing spaces per line + blank tail
        lines = [ln.rstrip() for ln in text.split("\n")]
        while lines and lines[-1] == "":
            lines.pop()
        return "\n".join(lines)
    if mode == "token":  # whitespace-insensitive token comparison
        return " ".join(text.split())
    if mode == "float":  # handled in outputs_match
        return text.strip()
    raise ValueError(f"unknown compare mode: {mode}")


def outputs_match(actual: str, expected: str, mode: str = "token",
                  eps: float = 1e-6) -> bool:
    if mode == "float":
        a, e = actual.split(), expected.split()
        if len(a) != len(e):
            return False
        for x, y in zip(a, e):
            try:
                if abs(float(x) - float(y)) > eps:
                    return False
            except ValueError:
                if x != y:
                    return False
        return True
    return normalize(actual, mode) == normalize(expected, mode)


LANGUAGES = {
    "python": {"file": "solution.py", "compile": None,
               "run": [sys.executable, "solution.py"]},
    "cpp": {"file": "solution.cpp",
            "compile": ["g++", "-O2", "-std=c++17", "-o", "solution",
                        "solution.cpp"],
            "run": ["./solution"]},
    "java": {"file": "Main.java", "compile": ["javac", "Main.java"],
             "run": ["java", "Main"]},
}


def _limits(memory_mb: int, cpu_s: int):
    def apply():  # POSIX only; called in the child before exec
        import resource
        resource.setrlimit(resource.RLIMIT_AS,
                           (memory_mb * 1024 * 1024,) * 2)
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_s, cpu_s + 1))
        resource.setrlimit(resource.RLIMIT_NPROC, (64, 64))
        resource.setrlimit(resource.RLIMIT_FSIZE, (10 * 1024 * 1024,) * 2)
        resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    return apply if os.name == "posix" else None


def _run_case(lang: dict, tmp: str, case: TestCase, time_limit_s: float,
              memory_mb: int, output_limit: int,
              compare_mode: str) -> CaseResult:
    """Run one case in its own process group with capped output files.

    Phase 7 hardening: stdout/stderr go to files bounded by RLIMIT_FSIZE
    so a flooding program cannot exhaust worker memory; on timeout the
    whole process group is killed (children/forks included); the child
    environment carries no secrets, only PATH and a temp HOME.
    """
    started = time.monotonic()
    tag = f"{os.getpid()}-{threading.get_ident()}"
    out_path = os.path.join(tmp, f".stdout-{tag}")
    err_path = os.path.join(tmp, f".stderr-{tag}")
    timed_out = False
    returncode = 0
    try:
        with open(out_path, "wb") as out_f, open(err_path, "wb") as err_f:
            proc = subprocess.Popen(
                lang["run"], cwd=tmp, stdin=subprocess.PIPE,
                stdout=out_f, stderr=err_f, text=True,
                start_new_session=True,
                preexec_fn=_limits(memory_mb, max(1, int(time_limit_s) + 1)),
                env={"PATH": os.environ.get("PATH", ""), "HOME": tmp,
                     "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"})
            try:
                proc.communicate(input=case.stdin, timeout=time_limit_s)
            except subprocess.TimeoutExpired:
                timed_out = True
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    proc.kill()
                proc.wait()
            returncode = proc.returncode or 0
    except Exception:
        return CaseResult(Verdict.INTERNAL_ERROR, case.is_public,
                          test_case_id=case.id)
    runtime_ms = int((time.monotonic() - started) * 1000)
    if timed_out:
        return CaseResult(Verdict.TIME_LIMIT, case.is_public,
                          runtime_ms=int(time_limit_s * 1000),
                          test_case_id=case.id)
    def _read(path: str, cap: int) -> str:
        try:
            with open(path, "rb") as f:
                return f.read(cap).decode("utf-8", "replace")
        except OSError:
            return ""
    stdout = _read(out_path, output_limit + 1)
    stderr = _read(err_path, 65536)
    if len(stdout) > output_limit:
        return CaseResult(Verdict.OUTPUT_LIMIT, case.is_public,
                          runtime_ms=runtime_ms, test_case_id=case.id)
    if returncode != 0:
        verdict = (Verdict.MEMORY_LIMIT
                   if "MemoryError" in stderr or "bad_alloc" in stderr
                   or "OutOfMemoryError" in stderr
                   else Verdict.RUNTIME_ERROR)
        return CaseResult(
            verdict, case.is_public, runtime_ms=runtime_ms,
            stderr=stderr[:4000] if case.is_public else None,
            test_case_id=case.id)
    ok = outputs_match(stdout, case.expected, compare_mode)
    return CaseResult(
        Verdict.ACCEPTED if ok else Verdict.WRONG_ANSWER,
        case.is_public,
        points_earned=case.points if ok else 0.0,
        stdout=stdout[:4000] if case.is_public else None,
        runtime_ms=runtime_ms, test_case_id=case.id)


def judge_submission(language: str, code: str, cases: list[TestCase],
                     scoring: str = "partial", time_limit_s: float = 2.0,
                     memory_mb: int = 256, output_limit: int = 1_000_000,
                     compare_mode: str = "token") -> SubmissionResult:
    """Compile once, then run every case. Unknown language / missing
    toolchain / unexpected failure -> Internal Error (never a crash)."""
    lang = LANGUAGES.get(language)
    if lang is None or not cases:
        verdict = Verdict.INTERNAL_ERROR
        return SubmissionResult(verdict, 0, len(cases), 0.0,
                                [CaseResult(verdict, c.is_public,
                                            test_case_id=c.id)
                                 for c in cases])
    try:
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, lang["file"]), "w") as f:
                f.write(code)
            if lang["compile"]:
                try:
                    comp = subprocess.run(lang["compile"], cwd=tmp,
                                          capture_output=True, text=True,
                                          timeout=30)
                except FileNotFoundError:
                    return _all(Verdict.INTERNAL_ERROR, cases)
                if comp.returncode != 0:
                    return SubmissionResult(
                        Verdict.COMPILATION_ERROR, 0, len(cases), 0.0,
                        [CaseResult(Verdict.COMPILATION_ERROR, c.is_public,
                                    stderr=(comp.stderr[:4000]
                                            if c.is_public else None),
                                    test_case_id=c.id) for c in cases])
            # Cases run in parallel (Phase 8: keeps median
            # submit-to-verdict under target at 50 concurrent users).
            with ThreadPoolExecutor(max_workers=min(4, len(cases))) as pool:
                results = list(pool.map(
                    lambda c: _run_case(lang, tmp, c, time_limit_s,
                                        memory_mb, output_limit,
                                        compare_mode), cases))
    except Exception:
        return _all(Verdict.INTERNAL_ERROR, cases)

    passed = sum(1 for r in results if r.verdict is Verdict.ACCEPTED)
    total_points = sum(c.points for c in cases) or 1.0
    earned = sum(r.points_earned for r in results)
    if scoring == "all_or_nothing":
        score = 100.0 if passed == len(cases) else 0.0
    else:
        score = round(100.0 * earned / total_points, 2)
    verdict = Verdict.ACCEPTED
    for r in results:  # first non-accepted verdict wins
        if r.verdict is not Verdict.ACCEPTED:
            verdict = r.verdict
            break
    return SubmissionResult(verdict, passed, len(cases), score, results)


def _all(verdict: Verdict, cases: list[TestCase]) -> SubmissionResult:
    return SubmissionResult(verdict, 0, len(cases), 0.0,
                            [CaseResult(verdict, c.is_public,
                                        test_case_id=c.id) for c in cases])


def run_one(language: str, code: str, case: TestCase, **kw) -> CaseResult:
    """Single-case convenience wrapper (v1-compatible signature)."""
    return judge_submission(language, code, [case], **kw).cases[0]


def final_score(test_score: float, ai_score: float | None,
                ai_weight: float) -> float:
    """Combine test-case score with AI-judge score (teacher-set weight).

    If the AI judge is unavailable the test score stands alone, so the
    system always produces a verdict."""
    if ai_score is None:
        return round(test_score, 2)
    w = min(max(ai_weight, 0.0), 1.0)
    return round((1 - w) * test_score + w * ai_score, 2)
