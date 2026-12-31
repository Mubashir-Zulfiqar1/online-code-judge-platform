"""FastAPI application: auth, admin, teacher, student, exams, judging.

Run:  uvicorn app.main:app --host 0.0.0.0 --port 8000
Docs: /docs (OpenAPI). Health: /health.
"""
from __future__ import annotations

import csv
import io
import time
import secrets
import string
from collections import Counter
from datetime import datetime, timezone

from fastapi import (BackgroundTasks, Depends, FastAPI, HTTPException,
                     Request)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from . import judge, models, schemas, security, services
from .config import Settings, load_settings
from .db import init_db, make_session_factory

_bearer = HTTPBearer(auto_error=False)
STAFF = ("teacher", "admin")


def create_app(settings: Settings | None = None,
               database_url: str | None = None) -> FastAPI:
    settings = settings or load_settings()
    engine, SessionLocal = make_session_factory(
        database_url or settings.database_url)
    init_db(engine)

    app = FastAPI(title="Online Code Judge v2 API", version="2.0.0")
    app.state.settings = settings
    app.state.engine = engine
    app.state.SessionLocal = SessionLocal
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins),
                       allow_credentials=True,
                       allow_methods=["GET", "POST", "PATCH", "DELETE"],
                       allow_headers=["Authorization", "Content-Type"])

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        response.headers.setdefault("Cache-Control", "no-store")
        return response

    # Simple in-memory login throttle: 10 failed attempts / 5 min per
    # email+IP, then 429. (Single-instance; move to Redis when scaled.)
    _login_failures: dict[str, list[float]] = {}

    def throttle_login(request: Request, email: str) -> str:
        key = f"{request.client.host if request.client else '?'}:{email.lower()}"
        now = time.monotonic()
        hits = [t for t in _login_failures.get(key, []) if now - t < 300]
        _login_failures[key] = hits
        if len(hits) >= 10:
            raise HTTPException(429, "too many login attempts, try again later")
        return key

    if settings.seed_demo:
        from .seed import seed_all
        with SessionLocal() as db:
            seed_all(db, settings)

    # ---- dependencies -------------------------------------------------
    def get_db():
        with SessionLocal() as db:
            yield db

    def current_user(creds: HTTPAuthorizationCredentials | None =
                     Depends(_bearer), db: Session = Depends(get_db)
                     ) -> models.User:
        if creds is None:
            raise HTTPException(401, "missing bearer token")
        payload = security.decode_token(settings.secret_key, creds.credentials)
        if not payload:
            raise HTTPException(401, "invalid or expired token")
        user = db.get(models.User, int(payload["sub"]))
        if user is None or not user.is_active:
            raise HTTPException(401, "account not found or disabled")
        return user

    def require(*roles: str):
        def dep(user: models.User = Depends(current_user)) -> models.User:
            if user.role not in roles:
                raise HTTPException(403, f"requires role: {'/'.join(roles)}")
            return user
        return dep

    admin_only = require("admin")
    staff_only = require(*STAFF)

    def token_for(user: models.User) -> dict:
        return {"access_token": security.create_token(
                    settings.secret_key, user.id, user.role,
                    settings.token_ttl_hours),
                "token_type": "bearer", "user": services.user_view(user)}

    def get_problem(db: Session, pid: int) -> models.Problem:
        problem = db.get(models.Problem, pid)
        if problem is None:
            raise HTTPException(404, "problem not found")
        return problem

    def get_exam(db: Session, eid: int) -> models.Exam:
        exam = db.get(models.Exam, eid)
        if exam is None:
            raise HTTPException(404, "exam not found")
        return exam

    def check_problem_visible(problem: models.Problem, user: models.User):
        if not problem.published and user.role not in STAFF:
            raise HTTPException(404, "problem not found")

    # ---- health -------------------------------------------------------
    @app.get("/health")
    def health(db: Session = Depends(get_db)):
        try:
            db.execute(text("SELECT 1"))
            db_status = "ok"
        except Exception:
            db_status = "error"
        queued = db.scalar(select(func.count(models.Submission.id)).where(
            models.Submission.status == "queued")) or 0
        return {"status": "ok" if db_status == "ok" else "degraded",
                "database": db_status,
                "database_kind": "sqlite (dev/test fallback)"
                if settings.is_sqlite else "postgresql",
                "queued_submissions": queued,
                "dev_defaults": settings.secret_is_default}

    # ---- auth ---------------------------------------------------------
    @app.post("/api/auth/register", status_code=201)
    def register(body: schemas.RegisterIn, db: Session = Depends(get_db)):
        # Self-registration is always a student; teachers/admins are
        # created by an admin (or CSV import).
        if db.scalar(select(models.User).where(
                models.User.email == body.email.lower())):
            raise HTTPException(409, "email already registered")
        user = models.User(email=body.email.lower(), name=body.name,
                           role="student",
                           password_hash=security.hash_password(body.password))
        db.add(user)
        db.flush()
        services.audit(db, user.id, "auth.register", "user", user.id)
        db.commit()
        return token_for(user)

    def _login(body: schemas.LoginIn, db: Session,
               request: Request | None = None) -> models.User:
        key = throttle_login(request, body.email) if request else None
        user = db.scalar(select(models.User).where(
            models.User.email == body.email.lower()))
        if user is None or not security.verify_password(
                body.password, user.password_hash):
            if key:
                _login_failures.setdefault(key, []).append(time.monotonic())
            raise HTTPException(401, "invalid email or password")
        if key:
            _login_failures.pop(key, None)
        if not user.is_active:
            raise HTTPException(403, "account disabled")
        return user

    @app.post("/api/auth/login")
    def login(body: schemas.LoginIn, request: Request,
              db: Session = Depends(get_db)):
        user = _login(body, db, request)
        if user.role == "admin":
            raise HTTPException(403, "admins must use /api/auth/admin/login")
        services.audit(db, user.id, "auth.login", "user", user.id)
        db.commit()
        return token_for(user)

    @app.post("/api/auth/admin/login")
    def admin_login(body: schemas.LoginIn, request: Request,
                    db: Session = Depends(get_db)):
        user = _login(body, db, request)
        if user.role != "admin":
            raise HTTPException(403, "not an admin account")
        services.audit(db, user.id, "auth.admin_login", "user", user.id)
        db.commit()
        return token_for(user)

    @app.get("/api/me")
    def me(user: models.User = Depends(current_user)):
        return services.user_view(user)

    # ---- admin: users -------------------------------------------------
    @app.get("/api/admin/users")
    def admin_list_users(db: Session = Depends(get_db),
                         _: models.User = Depends(admin_only),
                         role: str | None = None):
        q = select(models.User).order_by(models.User.id)
        if role:
            q = q.where(models.User.role == role)
        return [services.user_view(u) for u in db.scalars(q)]

    @app.post("/api/admin/users", status_code=201)
    def admin_create_user(body: schemas.UserCreateIn,
                          db: Session = Depends(get_db),
                          actor: models.User = Depends(admin_only)):
        if db.scalar(select(models.User).where(
                models.User.email == body.email.lower())):
            raise HTTPException(409, "email already registered")
        user = models.User(email=body.email.lower(), name=body.name,
                           role=body.role,
                           password_hash=security.hash_password(body.password))
        db.add(user)
        db.flush()
        services.audit(db, actor.id, "admin.user_create", "user", user.id,
                       body.role)
        db.commit()
        return services.user_view(user)

    @app.patch("/api/admin/users/{user_id}")
    def admin_update_user(user_id: int, body: schemas.UserUpdateIn,
                          db: Session = Depends(get_db),
                          actor: models.User = Depends(admin_only)):
        user = db.get(models.User, user_id)
        if user is None:
            raise HTTPException(404, "user not found")
        if body.name is not None:
            user.name = body.name
        if body.role is not None:
            user.role = body.role
        if body.is_active is not None:
            user.is_active = body.is_active
        if body.password:
            user.password_hash = security.hash_password(body.password)
        services.audit(db, actor.id, "admin.user_update", "user", user.id)
        db.commit()
        return services.user_view(user)

    @app.delete("/api/admin/users/{user_id}", status_code=204)
    def admin_delete_user(user_id: int, db: Session = Depends(get_db),
                          actor: models.User = Depends(admin_only)):
        if user_id == actor.id:
            raise HTTPException(400, "cannot delete your own account")
        user = db.get(models.User, user_id)
        if user is None:
            raise HTTPException(404, "user not found")
        services.audit(db, actor.id, "admin.user_delete", "user", user_id,
                       user.email)
        db.delete(user)
        db.commit()

    @app.post("/api/admin/users/import-csv")
    async def admin_import_csv(request: Request,
                               db: Session = Depends(get_db),
                               actor: models.User = Depends(admin_only)):
        """CSV body (text/csv) with header: email,name,password,role.
        Existing emails are skipped; bad rows are reported, not fatal."""
        raw = (await request.body()).decode("utf-8-sig", errors="replace")
        created, skipped, errors = 0, 0, []
        for i, row in enumerate(csv.DictReader(io.StringIO(raw)), start=2):
            try:
                email = (row.get("email") or "").strip().lower()
                name = (row.get("name") or "").strip()
                password = (row.get("password") or "").strip()
                role = (row.get("role") or "student").strip().lower()
                if not email or "@" not in email or not name \
                        or len(password) < 6 or role not in models.ROLES:
                    raise ValueError("missing/invalid fields")
                if db.scalar(select(models.User).where(
                        models.User.email == email)):
                    skipped += 1
                    continue
                db.add(models.User(
                    email=email, name=name, role=role,
                    password_hash=security.hash_password(password)))
                db.flush()
                created += 1
            except Exception as exc:  # per-row report
                errors.append({"line": i, "error": str(exc)})
        services.audit(db, actor.id, "admin.users_import_csv", "user", "",
                       f"created={created} skipped={skipped}")
        db.commit()
        return {"created": created, "skipped": skipped, "errors": errors}

    # ---- admin: settings / audit / queue ------------------------------
    @app.get("/api/admin/settings")
    def admin_get_settings(db: Session = Depends(get_db),
                           _: models.User = Depends(admin_only)):
        return {s.key: s.value for s in db.scalars(
            select(models.PlatformSetting))}

    @app.put("/api/admin/settings/{key}")
    def admin_put_setting(key: str, body: schemas.SettingIn,
                          db: Session = Depends(get_db),
                          actor: models.User = Depends(admin_only)):
        setting = db.get(models.PlatformSetting, key)
        if setting is None:
            setting = models.PlatformSetting(key=key, value=body.value)
            db.add(setting)
        else:
            setting.value = body.value
        services.audit(db, actor.id, "admin.setting_update", "setting", key)
        db.commit()
        return {"key": key, "value": body.value}

    @app.get("/api/admin/audit")
    def admin_audit(db: Session = Depends(get_db),
                    _: models.User = Depends(admin_only), limit: int = 100):
        rows = db.scalars(select(models.AuditLog)
                          .order_by(models.AuditLog.id.desc())
                          .limit(min(limit, 500)))
        return [{"id": r.id, "actor_id": r.actor_id, "action": r.action,
                 "entity": r.entity, "entity_id": r.entity_id,
                 "detail": r.detail,
                 "created_at": r.created_at.isoformat() if r.created_at else None}
                for r in rows]

    @app.get("/api/admin/queue/stats")
    def admin_queue_stats(db: Session = Depends(get_db),
                          _: models.User = Depends(admin_only)):
        counts = Counter(db.scalars(select(models.Submission.status)))
        return {"queued": counts.get("queued", 0),
                "running": counts.get("running", 0),
                "done": counts.get("done", 0),
                "total": sum(counts.values())}

    # ---- problems -----------------------------------------------------
    @app.get("/api/problems")
    def list_problems(db: Session = Depends(get_db),
                      user: models.User = Depends(current_user)):
        q = select(models.Problem).order_by(models.Problem.id)
        if user.role not in STAFF:
            q = q.where(models.Problem.published.is_(True))
        return [services.problem_view(p, staff=user.role in STAFF)
                for p in db.scalars(q)]

    @app.get("/api/problems/{problem_id}")
    def get_one_problem(problem_id: int, db: Session = Depends(get_db),
                        user: models.User = Depends(current_user)):
        problem = get_problem(db, problem_id)
        check_problem_visible(problem, user)
        return services.problem_view(problem, staff=user.role in STAFF)

    def _apply_problem(problem: models.Problem, body, *, partial: bool):
        import json as _json
        fields = ("title", "statement", "difficulty", "time_limit_s",
                  "memory_mb", "output_limit", "compare_mode", "scoring",
                  "ai_weight", "reference_solution", "reference_language")
        data = body.model_dump(exclude_unset=partial)
        for f in fields:
            if f in data and data[f] is not None:
                setattr(problem, f, data[f])
        if "starter_code" in data and data["starter_code"] is not None:
            problem.starter_code = _json.dumps(data["starter_code"])
        if data.get("test_cases") is not None:
            problem.test_cases = [
                models.TestCase(stdin=tc["stdin"],
                                expected_output=tc["expected_output"],
                                is_public=tc["is_public"], weight=tc["weight"])
                for tc in data["test_cases"]]

    @app.post("/api/problems", status_code=201)
    def create_problem(body: schemas.ProblemIn, db: Session = Depends(get_db),
                       user: models.User = Depends(staff_only)):
        problem = models.Problem(created_by=user.id, published=False)
        _apply_problem(problem, body, partial=False)
        db.add(problem)
        db.flush()
        services.audit(db, user.id, "problem.create", "problem", problem.id,
                       problem.title)
        db.commit()
        return services.problem_view(problem, staff=True)

    @app.put("/api/problems/{problem_id}")
    def update_problem(problem_id: int, body: schemas.ProblemUpdateIn,
                       db: Session = Depends(get_db),
                       user: models.User = Depends(staff_only)):
        problem = get_problem(db, problem_id)
        _apply_problem(problem, body, partial=True)
        services.audit(db, user.id, "problem.update", "problem", problem.id)
        db.commit()
        return services.problem_view(problem, staff=True)

    @app.delete("/api/problems/{problem_id}", status_code=204)
    def delete_problem(problem_id: int, db: Session = Depends(get_db),
                       user: models.User = Depends(staff_only)):
        problem = get_problem(db, problem_id)
        services.audit(db, user.id, "problem.delete", "problem", problem_id)
        db.delete(problem)
        db.commit()

    @app.post("/api/problems/{problem_id}/publish")
    def publish_problem(problem_id: int, db: Session = Depends(get_db),
                        user: models.User = Depends(staff_only)):
        """Publish only after the reference solution passes EVERY test
        case (public + hidden)."""
        problem = get_problem(db, problem_id)
        if not problem.test_cases:
            raise HTTPException(422, "problem has no test cases")
        if not problem.reference_solution.strip():
            raise HTTPException(422, "reference solution is required")
        cases = [judge.TestCase(stdin=tc.stdin, expected=tc.expected_output,
                                is_public=tc.is_public, points=tc.weight,
                                id=tc.id) for tc in problem.test_cases]
        result = judge.judge_submission(
            problem.reference_language, problem.reference_solution, cases,
            scoring="partial", time_limit_s=problem.time_limit_s,
            memory_mb=problem.memory_mb, output_limit=problem.output_limit,
            compare_mode=problem.compare_mode)
        if result.passed != result.total:
            raise HTTPException(422, {
                "error": "reference solution does not pass all test cases",
                "passed": result.passed, "total": result.total,
                "verdict": result.verdict.value})
        problem.published = True
        services.audit(db, user.id, "problem.publish", "problem", problem.id)
        db.commit()
        return services.problem_view(problem, staff=True)

    @app.post("/api/problems/{problem_id}/unpublish")
    def unpublish_problem(problem_id: int, db: Session = Depends(get_db),
                          user: models.User = Depends(staff_only)):
        problem = get_problem(db, problem_id)
        problem.published = False
        services.audit(db, user.id, "problem.unpublish", "problem", problem.id)
        db.commit()
        return services.problem_view(problem, staff=True)

    # ---- exams --------------------------------------------------------
    def _set_exam_problems(db: Session, exam: models.Exam,
                           problem_ids: list[int]):
        exam.exam_problems = []
        db.flush()
        for pos, pid in enumerate(problem_ids):
            if db.get(models.Problem, pid) is None:
                raise HTTPException(422, f"problem {pid} not found")
            exam.exam_problems.append(
                models.ExamProblem(problem_id=pid, position=pos))

    @app.get("/api/exams")
    def list_exams(db: Session = Depends(get_db),
                   user: models.User = Depends(current_user)):
        exams = list(db.scalars(select(models.Exam).order_by(models.Exam.id)))
        if user.role in STAFF:
            return [services.exam_view(e, staff=True) for e in exams]
        enrolled_ids = set(db.scalars(select(models.ExamEnrollment.exam_id)
                                      .where(models.ExamEnrollment.user_id
                                             == user.id)))
        return [services.exam_view(e, staff=False, enrolled=True)
                for e in exams if e.id in enrolled_ids]

    @app.post("/api/exams", status_code=201)
    def create_exam(body: schemas.ExamIn, db: Session = Depends(get_db),
                    user: models.User = Depends(staff_only)):
        code = (body.access_code or "".join(
            secrets.choice(string.ascii_uppercase + string.digits)
            for _ in range(8))).strip().upper()
        if db.scalar(select(models.Exam).where(
                models.Exam.access_code == code)):
            raise HTTPException(409, "access code already in use")
        exam = models.Exam(title=body.title, description=body.description,
                           access_code=code, starts_at=body.starts_at,
                           ends_at=body.ends_at,
                           duration_minutes=body.duration_minutes,
                           created_by=user.id)
        db.add(exam)
        db.flush()
        _set_exam_problems(db, exam, body.problem_ids)
        services.audit(db, user.id, "exam.create", "exam", exam.id, code)
        db.commit()
        return services.exam_view(exam, staff=True)

    @app.get("/api/exams/{exam_id}")
    def get_one_exam(exam_id: int, db: Session = Depends(get_db),
                     user: models.User = Depends(current_user)):
        exam = get_exam(db, exam_id)
        if user.role in STAFF:
            return services.exam_view(exam, staff=True)
        enrolled = db.scalar(select(models.ExamEnrollment).where(
            models.ExamEnrollment.exam_id == exam_id,
            models.ExamEnrollment.user_id == user.id))
        if enrolled is None:
            raise HTTPException(403, "join the exam with its access code first")
        view = services.exam_view(exam, staff=False, enrolled=True)
        view["problems"] = [
            services.problem_view(ep.problem, staff=False)
            for ep in sorted(exam.exam_problems, key=lambda e: e.position)
            if ep.problem.published]
        return view

    @app.put("/api/exams/{exam_id}")
    def update_exam(exam_id: int, body: schemas.ExamUpdateIn,
                    db: Session = Depends(get_db),
                    user: models.User = Depends(staff_only)):
        exam = get_exam(db, exam_id)
        data = body.model_dump(exclude_unset=True)
        for f in ("title", "description", "starts_at", "ends_at",
                  "duration_minutes"):
            if data.get(f) is not None:
                setattr(exam, f, data[f])
        if data.get("access_code"):
            exam.access_code = data["access_code"].strip().upper()
        if data.get("problem_ids") is not None:
            _set_exam_problems(db, exam, data["problem_ids"])
        services.audit(db, user.id, "exam.update", "exam", exam.id)
        db.commit()
        return services.exam_view(exam, staff=True)

    @app.delete("/api/exams/{exam_id}", status_code=204)
    def delete_exam(exam_id: int, db: Session = Depends(get_db),
                    user: models.User = Depends(staff_only)):
        exam = get_exam(db, exam_id)
        services.audit(db, user.id, "exam.delete", "exam", exam_id)
        db.delete(exam)
        db.commit()

    @app.post("/api/exams/{exam_id}/publish")
    def publish_exam(exam_id: int, db: Session = Depends(get_db),
                     user: models.User = Depends(staff_only)):
        exam = get_exam(db, exam_id)
        exam.published = True
        services.audit(db, user.id, "exam.publish", "exam", exam.id)
        db.commit()
        return services.exam_view(exam, staff=True)

    @app.post("/api/exams/join")
    def join_exam(body: schemas.JoinExamIn, db: Session = Depends(get_db),
                  user: models.User = Depends(current_user)):
        exam = db.scalar(select(models.Exam).where(
            models.Exam.access_code == body.access_code.strip().upper()))
        if exam is None or not exam.published:
            raise HTTPException(404, "no published exam with that access code")
        now = datetime.now(timezone.utc)
        for bound, msg in ((exam.starts_at, "exam has not started yet"),
                           (exam.ends_at, "exam has ended")):
            if bound is not None:
                aware = bound if bound.tzinfo else bound.replace(
                    tzinfo=timezone.utc)
                if (bound is exam.starts_at and now < aware) or \
                        (bound is exam.ends_at and now > aware):
                    raise HTTPException(403, msg)
        existing = db.scalar(select(models.ExamEnrollment).where(
            models.ExamEnrollment.exam_id == exam.id,
            models.ExamEnrollment.user_id == user.id))
        if existing is None:
            db.add(models.ExamEnrollment(exam_id=exam.id, user_id=user.id))
            services.audit(db, user.id, "exam.join", "exam", exam.id)
            db.commit()
        return services.exam_view(exam, staff=user.role in STAFF,
                                  enrolled=True)

    @app.post("/api/exams/{exam_id}/release-results")
    def release_exam_results(exam_id: int, db: Session = Depends(get_db),
                             user: models.User = Depends(staff_only)):
        exam = get_exam(db, exam_id)
        exam.results_released = True
        services.audit(db, user.id, "exam.release_results", "exam", exam.id)
        db.commit()
        return services.exam_view(exam, staff=True)

    # ---- run / submit / drafts ---------------------------------------
    @app.post("/api/problems/{problem_id}/run")
    def run_public(problem_id: int, body: schemas.RunIn,
                   db: Session = Depends(get_db),
                   user: models.User = Depends(current_user)):
        """Run against PUBLIC test cases only (or one custom input).
        Hidden cases are never executed or exposed here."""
        problem = get_problem(db, problem_id)
        check_problem_visible(problem, user)
        if body.custom_input is not None:
            cases = [judge.TestCase(stdin=body.custom_input, expected="",
                                    is_public=True)]
            result = judge.judge_submission(
                body.language, body.code, cases,
                time_limit_s=problem.time_limit_s,
                memory_mb=problem.memory_mb,
                output_limit=problem.output_limit,
                compare_mode=problem.compare_mode)
            case = result.cases[0]
            return {"custom": True, "verdict": case.verdict.value
                    if case.verdict.value != "Wrong Answer" else "Ran",
                    "stdout": case.stdout, "stderr": case.stderr,
                    "runtime_ms": case.runtime_ms}
        cases = [judge.TestCase(stdin=tc.stdin, expected=tc.expected_output,
                                is_public=True, points=tc.weight, id=tc.id)
                 for tc in problem.test_cases if tc.is_public]
        if not cases:
            raise HTTPException(422, "problem has no public test cases")
        result = judge.judge_submission(
            body.language, body.code, cases, scoring=problem.scoring,
            time_limit_s=problem.time_limit_s, memory_mb=problem.memory_mb,
            output_limit=problem.output_limit,
            compare_mode=problem.compare_mode)
        view = result.student_view()
        view["public_cases"] = [
            {**c, "stdin": tc.stdin, "expected_output": tc.expected_output}
            for c, tc in zip(view["public_cases"],
                             [t for t in problem.test_cases if t.is_public])]
        return view

    @app.post("/api/problems/{problem_id}/submit", status_code=202)
    def submit(problem_id: int, body: schemas.SubmitIn,
               background: BackgroundTasks, db: Session = Depends(get_db),
               user: models.User = Depends(current_user)):
        problem = get_problem(db, problem_id)
        check_problem_visible(problem, user)
        if body.exam_id is not None:
            exam = get_exam(db, body.exam_id)
            enrolled = db.scalar(select(models.ExamEnrollment).where(
                models.ExamEnrollment.exam_id == exam.id,
                models.ExamEnrollment.user_id == user.id))
            if enrolled is None and user.role not in STAFF:
                raise HTTPException(403, "not enrolled in this exam")
            if problem_id not in [ep.problem_id for ep in exam.exam_problems]:
                raise HTTPException(422, "problem is not part of this exam")
        sub = models.Submission(user_id=user.id, problem_id=problem_id,
                                exam_id=body.exam_id,
                                language=body.language, code=body.code,
                                status="queued",
                                total=len(problem.test_cases))
        db.add(sub)
        db.flush()
        services.audit(db, user.id, "submission.create", "submission", sub.id,
                       f"problem={problem_id} exam={body.exam_id}")
        db.commit()
        # Judged in a background task; app.worker can also drain the
        # same queue from a separate process (see README).
        def _judge(sub_id: int):
            with SessionLocal() as session:
                services.process_submission(session, sub_id)
        background.add_task(_judge, sub.id)
        return services.submission_view(sub, staff=user.role in STAFF)

    @app.get("/api/submissions")
    def my_submissions(db: Session = Depends(get_db),
                       user: models.User = Depends(current_user),
                       problem_id: int | None = None,
                       exam_id: int | None = None):
        q = select(models.Submission).where(
            models.Submission.user_id == user.id) \
            .order_by(models.Submission.id.desc()).limit(200)
        if problem_id:
            q = q.where(models.Submission.problem_id == problem_id)
        if exam_id:
            q = q.where(models.Submission.exam_id == exam_id)
        return [services.submission_view(s, staff=False)
                for s in db.scalars(q)]

    @app.get("/api/submissions/{submission_id}")
    def get_submission(submission_id: int, db: Session = Depends(get_db),
                       user: models.User = Depends(current_user)):
        sub = db.get(models.Submission, submission_id)
        if sub is None:
            raise HTTPException(404, "submission not found")
        if sub.user_id != user.id and user.role not in STAFF:
            raise HTTPException(403, "not your submission")
        return services.submission_view(sub, staff=user.role in STAFF)

    @app.put("/api/drafts/{problem_id}")
    def save_draft(problem_id: int, body: schemas.DraftIn,
                   db: Session = Depends(get_db),
                   user: models.User = Depends(current_user)):
        get_problem(db, problem_id)
        draft = db.scalar(select(models.Draft).where(
            models.Draft.user_id == user.id,
            models.Draft.problem_id == problem_id,
            models.Draft.exam_id == body.exam_id))
        if draft is None:
            draft = models.Draft(user_id=user.id, problem_id=problem_id,
                                 exam_id=body.exam_id)
            db.add(draft)
        draft.language, draft.code = body.language, body.code
        db.commit()
        return {"problem_id": problem_id, "exam_id": body.exam_id,
                "language": draft.language, "code": draft.code,
                "updated_at": draft.updated_at.isoformat()
                if draft.updated_at else None}

    @app.get("/api/drafts/{problem_id}")
    def get_draft(problem_id: int, exam_id: int | None = None,
                  db: Session = Depends(get_db),
                  user: models.User = Depends(current_user)):
        draft = db.scalar(select(models.Draft).where(
            models.Draft.user_id == user.id,
            models.Draft.problem_id == problem_id,
            models.Draft.exam_id == exam_id))
        if draft is None:
            raise HTTPException(404, "no draft saved")
        return {"problem_id": problem_id, "exam_id": exam_id,
                "language": draft.language, "code": draft.code,
                "updated_at": draft.updated_at.isoformat()
                if draft.updated_at else None}

    # ---- teacher: submissions / analytics ----------------------------
    @app.get("/api/teacher/submissions")
    def teacher_submissions(db: Session = Depends(get_db),
                            _: models.User = Depends(staff_only),
                            problem_id: int | None = None,
                            exam_id: int | None = None,
                            user_id: int | None = None):
        q = select(models.Submission) \
            .order_by(models.Submission.id.desc()).limit(500)
        if problem_id:
            q = q.where(models.Submission.problem_id == problem_id)
        if exam_id:
            q = q.where(models.Submission.exam_id == exam_id)
        if user_id:
            q = q.where(models.Submission.user_id == user_id)
        return [services.submission_view(s, staff=True) for s in db.scalars(q)]

    def _staff_submission(db: Session, sid: int) -> models.Submission:
        sub = db.get(models.Submission, sid)
        if sub is None:
            raise HTTPException(404, "submission not found")
        return sub

    @app.post("/api/teacher/submissions/{submission_id}/rejudge")
    def rejudge(submission_id: int, background: BackgroundTasks,
                db: Session = Depends(get_db),
                user: models.User = Depends(staff_only)):
        sub = _staff_submission(db, submission_id)
        sub.status = "queued"
        services.audit(db, user.id, "submission.rejudge", "submission", sub.id)
        db.commit()

        def _judge(sub_id: int):
            with SessionLocal() as session:
                services.process_submission(session, sub_id)
        background.add_task(_judge, sub.id)
        return services.submission_view(sub, staff=True)

    @app.post("/api/teacher/submissions/{submission_id}/override")
    def override_score(submission_id: int, body: schemas.OverrideIn,
                       db: Session = Depends(get_db),
                       user: models.User = Depends(staff_only)):
        sub = _staff_submission(db, submission_id)
        sub.override_score = body.override_score
        services.audit(db, user.id, "submission.override", "submission",
                       sub.id, str(body.override_score))
        db.commit()
        return services.submission_view(sub, staff=True)

    @app.post("/api/teacher/submissions/{submission_id}/release")
    def release_submission(submission_id: int, db: Session = Depends(get_db),
                           user: models.User = Depends(staff_only)):
        sub = _staff_submission(db, submission_id)
        sub.released = True
        services.audit(db, user.id, "submission.release", "submission", sub.id)
        db.commit()
        return services.submission_view(sub, staff=True)

    @app.get("/api/leaderboard")
    def leaderboard(db: Session = Depends(get_db),
                    _: models.User = Depends(current_user),
                    problem_id: int | None = None,
                    exam_id: int | None = None):
        """Best effective score per student (optionally per problem/exam)."""
        q = select(models.Submission).where(
            models.Submission.status == "done")
        if problem_id:
            q = q.where(models.Submission.problem_id == problem_id)
        if exam_id:
            q = q.where(models.Submission.exam_id == exam_id)
        best: dict[int, dict] = {}
        for sub in db.scalars(q):
            score = sub.effective_score
            if score is None:
                continue
            row = best.setdefault(sub.user_id, {
                "user_id": sub.user_id,
                "name": sub.user.name if sub.user else "?",
                "best_score": 0.0, "submissions": 0, "accepted": 0})
            row["submissions"] += 1
            row["best_score"] = max(row["best_score"], score)
            if sub.verdict == "Accepted":
                row["accepted"] += 1
        return sorted(best.values(), key=lambda r: -r["best_score"])

    @app.get("/api/teacher/analytics")
    def analytics(db: Session = Depends(get_db),
                  _: models.User = Depends(staff_only)):
        subs = list(db.scalars(select(models.Submission)))
        verdicts = Counter(s.verdict for s in subs if s.verdict)
        scores = [s.effective_score for s in subs
                  if s.effective_score is not None]
        per_problem = []
        for problem in db.scalars(select(models.Problem)
                                  .order_by(models.Problem.id)):
            psubs = [s for s in subs if s.problem_id == problem.id]
            pscores = [s.effective_score for s in psubs
                       if s.effective_score is not None]
            per_problem.append({
                "problem_id": problem.id, "title": problem.title,
                "submissions": len(psubs),
                "accepted": sum(1 for s in psubs if s.verdict == "Accepted"),
                "average_score": round(sum(pscores) / len(pscores), 2)
                if pscores else None})
        return {
            "users": db.scalar(select(func.count(models.User.id))) or 0,
            "problems": db.scalar(select(func.count(models.Problem.id))) or 0,
            "exams": db.scalar(select(func.count(models.Exam.id))) or 0,
            "submissions": len(subs),
            "verdicts": dict(verdicts),
            "average_score": round(sum(scores) / len(scores), 2)
            if scores else None,
            "suspicious": db.scalar(select(func.count(models.AIAssessment.id))
                                    .where(models.AIAssessment.suspicious
                                           .is_(True))) or 0,
            "per_problem": per_problem,
        }

    return app


app = create_app()
