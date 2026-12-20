"""Serializers (student views exclude hidden data by construction),
audit helper, and the submission judging pipeline shared by the API
background task and the polling worker."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from . import ai_judge, judge, models


def audit(db: Session, actor_id: int | None, action: str,
          entity: str = "", entity_id="", detail: str = "") -> None:
    db.add(models.AuditLog(actor_id=actor_id, action=action, entity=entity,
                           entity_id=str(entity_id), detail=detail[:1000]))


def user_view(u: models.User) -> dict:
    return {"id": u.id, "email": u.email, "name": u.name, "role": u.role,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat() if u.created_at else None}


def _starter(problem: models.Problem) -> dict:
    try:
        data = json.loads(problem.starter_code or "{}")
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def problem_view(problem: models.Problem, *, staff: bool) -> dict:
    """staff=True (teacher/admin) includes hidden tests + reference.
    Student view contains ONLY public test cases."""
    view = {
        "id": problem.id, "title": problem.title,
        "statement": problem.statement, "difficulty": problem.difficulty,
        "time_limit_s": problem.time_limit_s,
        "memory_mb": problem.memory_mb,
        "compare_mode": problem.compare_mode, "scoring": problem.scoring,
        "ai_weight": problem.ai_weight, "published": problem.published,
        "starter_code": _starter(problem),
        "created_by": problem.created_by,
        "public_test_cases": [
            {"id": tc.id, "stdin": tc.stdin,
             "expected_output": tc.expected_output, "weight": tc.weight}
            for tc in problem.test_cases if tc.is_public],
        "total_test_cases": len(problem.test_cases),
    }
    if staff:
        view["reference_solution"] = problem.reference_solution
        view["reference_language"] = problem.reference_language
        view["test_cases"] = [
            {"id": tc.id, "stdin": tc.stdin,
             "expected_output": tc.expected_output,
             "is_public": tc.is_public, "weight": tc.weight}
            for tc in problem.test_cases]
    return view


def exam_view(exam: models.Exam, *, staff: bool,
              enrolled: bool | None = None) -> dict:
    view = {
        "id": exam.id, "title": exam.title,
        "description": exam.description,
        "starts_at": exam.starts_at.isoformat() if exam.starts_at else None,
        "ends_at": exam.ends_at.isoformat() if exam.ends_at else None,
        "duration_minutes": exam.duration_minutes,
        "published": exam.published,
        "results_released": exam.results_released,
        "problem_ids": [ep.problem_id for ep in
                        sorted(exam.exam_problems, key=lambda e: e.position)],
    }
    if staff:
        view["access_code"] = exam.access_code
        view["participant_count"] = len(exam.enrollments)
    if enrolled is not None:
        view["enrolled"] = enrolled
    return view


def submission_view(sub: models.Submission, *, staff: bool) -> dict:
    """Student view: own verdict/counts + public case output only.
    Exam submissions hide scores/AI feedback until released."""
    released = sub.released or (sub.exam is not None
                                and sub.exam.results_released)
    hide_scores = bool(sub.exam_id) and not released and not staff
    view = {
        "id": sub.id, "user_id": sub.user_id, "problem_id": sub.problem_id,
        "problem_title": sub.problem.title if sub.problem else None,
        "exam_id": sub.exam_id, "language": sub.language,
        "status": sub.status, "verdict": sub.verdict,
        "passed": sub.passed, "total": sub.total,
        "released": released,
        "created_at": sub.created_at.isoformat() if sub.created_at else None,
        "judged_at": sub.judged_at.isoformat() if sub.judged_at else None,
        "public_cases": [
            {"verdict": r.verdict, "stdout": r.stdout, "stderr": r.stderr,
             "runtime_ms": r.runtime_ms}
            for r in sub.results if r.is_public],
    }
    if staff:
        view["code"] = sub.code
        view["user"] = user_view(sub.user) if sub.user else None
        view["all_cases"] = [
            {"verdict": r.verdict, "is_public": r.is_public,
             "points_earned": r.points_earned, "runtime_ms": r.runtime_ms}
            for r in sub.results]
    if not hide_scores:
        view.update({
            "test_score": sub.test_score, "ai_score": sub.ai_score,
            "final_score": sub.final_score,
            "override_score": sub.override_score,
            "effective_score": sub.effective_score,
            "ai_assessment": (
                {"score": sub.ai_assessment.score,
                 "hard_coded": sub.ai_assessment.hard_coded,
                 "suspicious": sub.ai_assessment.suspicious,
                 "feedback": sub.ai_assessment.feedback,
                 "source": sub.ai_assessment.source}
                if sub.ai_assessment else None),
        })
    else:
        view.update({"test_score": None, "ai_score": None,
                     "final_score": None, "override_score": None,
                     "effective_score": None, "ai_assessment": None})
    return view


def process_submission(db: Session, submission_id: int) -> bool:
    """Judge one queued submission: run all cases, AI-assess (public
    summary only), combine scores. Returns False if not found/done."""
    sub = db.get(models.Submission, submission_id)
    if sub is None or sub.status == "running":
        return False
    problem = sub.problem
    sub.status = "running"
    db.commit()
    try:
        cases = [judge.TestCase(stdin=tc.stdin, expected=tc.expected_output,
                                is_public=tc.is_public, points=tc.weight,
                                id=tc.id)
                 for tc in problem.test_cases]
        result = judge.judge_submission(
            sub.language, sub.code, cases, scoring=problem.scoring,
            time_limit_s=problem.time_limit_s, memory_mb=problem.memory_mb,
            output_limit=problem.output_limit,
            compare_mode=problem.compare_mode)
        public_summary = (
            f"verdict={result.verdict.value}, passed "
            f"{result.passed}/{result.total} test cases")
        assessment = ai_judge.assess(sub.code, problem.statement,
                                     result.verdict.value, public_summary)

        for old in list(sub.results):
            db.delete(old)
        if sub.ai_assessment:
            db.delete(sub.ai_assessment)
        db.flush()
        for case in result.cases:
            db.add(models.SubmissionResult(
                submission_id=sub.id, test_case_id=case.test_case_id,
                is_public=case.is_public, verdict=case.verdict.value,
                points_earned=case.points_earned,
                # Hidden stdout/stderr are already None from the judge.
                stdout=case.stdout, stderr=case.stderr,
                runtime_ms=case.runtime_ms))
        db.add(models.AIAssessment(
            submission_id=sub.id, score=assessment["score"],
            hard_coded=assessment["hard_coded"],
            suspicious=assessment["suspicious"],
            feedback=assessment["feedback"],
            source=assessment.get("source", "heuristic")))
        sub.verdict = result.verdict.value
        sub.passed, sub.total = result.passed, result.total
        sub.test_score = result.score
        sub.ai_score = assessment["score"]
        sub.final_score = judge.final_score(result.score, assessment["score"],
                                            problem.ai_weight)
        sub.status = "done"
        sub.judged_at = datetime.now(timezone.utc)
        db.commit()
        return True
    except Exception:
        db.rollback()
        sub = db.get(models.Submission, submission_id)
        if sub is not None:
            sub.status = "done"
            sub.verdict = judge.Verdict.INTERNAL_ERROR.value
            sub.judged_at = datetime.now(timezone.utc)
            db.commit()
        return False
