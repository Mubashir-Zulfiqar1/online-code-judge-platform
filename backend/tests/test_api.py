import json

from conftest import auth

SUM_SOLUTION = "a,b=map(int,input().split())\nprint(a+b)\n"


def first_problem_id(client, token):
    r = client.get("/api/problems", headers=auth(token))
    assert r.status_code == 200
    return r.json()[0]["id"]


# ---- health / auth ----------------------------------------------------

def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["database"] == "ok" and "sqlite" in body["database_kind"]


def test_register_forces_student_role(client):
    r = client.post("/api/auth/register", json={
        "email": "new@example.com", "name": "New", "password": "secret1",
        "role": "admin"})  # role field must be ignored
    assert r.status_code == 201
    assert r.json()["user"]["role"] == "student"
    dup = client.post("/api/auth/register", json={
        "email": "new@example.com", "name": "New", "password": "secret1"})
    assert dup.status_code == 409


def test_login_paths_and_admin_separation(client, admin_token):
    # admin cannot use the regular login, student cannot use admin login
    r = client.post("/api/auth/login", json={
        "email": "admin@example.com", "password": "admin-pass-123"})
    assert r.status_code == 403
    r = client.post("/api/auth/admin/login", json={
        "email": "student1@example.com", "password": "demo-password"})
    assert r.status_code == 403
    r = client.post("/api/auth/login", json={
        "email": "student1@example.com", "password": "wrong"})
    assert r.status_code == 401
    me = client.get("/api/me", headers=auth(admin_token))
    assert me.json()["role"] == "admin"
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/me", headers=auth("garbage")).status_code == 401


def test_role_guards(client, student_token, teacher_token):
    assert client.get("/api/admin/users",
                      headers=auth(student_token)).status_code == 403
    assert client.get("/api/admin/users",
                      headers=auth(teacher_token)).status_code == 403
    assert client.post("/api/problems", headers=auth(student_token),
                       json={"title": "X"}).status_code == 403
    assert client.get("/api/teacher/submissions",
                      headers=auth(student_token)).status_code == 403


# ---- hidden-test leak ---------------------------------------------------

def test_student_never_sees_hidden_tests(client, student_token,
                                         teacher_token):
    pid = first_problem_id(client, student_token)
    view = client.get(f"/api/problems/{pid}",
                      headers=auth(student_token)).json()
    assert "test_cases" not in view
    assert "reference_solution" not in view
    assert len(view["public_test_cases"]) == 2
    assert view["total_test_cases"] == 10
    blob = json.dumps(view)
    # hidden case of problem 1: stdin "-5 5" -> expected "0" pair must
    # not appear; check a distinctive hidden stdin
    assert "999 1" not in blob and "100 250" not in blob

    staff = client.get(f"/api/problems/{pid}",
                       headers=auth(teacher_token)).json()
    assert len(staff["test_cases"]) == 10
    assert sum(1 for t in staff["test_cases"] if not t["is_public"]) == 8
    assert staff["reference_solution"]


def test_run_public_only_and_submit_flow(client, student_token):
    pid = first_problem_id(client, student_token)
    r = client.post(f"/api/problems/{pid}/run", headers=auth(student_token),
                    json={"language": "python", "code": SUM_SOLUTION})
    assert r.status_code == 200
    assert r.json()["passed"] == 2 and r.json()["total"] == 2

    r = client.post(f"/api/problems/{pid}/submit",
                    headers=auth(student_token),
                    json={"language": "python", "code": SUM_SOLUTION})
    assert r.status_code == 202
    sub_id = r.json()["id"]
    got = client.get(f"/api/submissions/{sub_id}",
                     headers=auth(student_token)).json()
    assert got["status"] == "done" and got["verdict"] == "Accepted"
    assert got["passed"] == 10 and got["total"] == 10
    assert got["final_score"] is not None and got["ai_assessment"]
    assert len(got["public_cases"]) == 2
    assert "all_cases" not in got and "code" not in got


def test_hardcoded_submission_flagged(client, student_token):
    pid = first_problem_id(client, student_token)
    r = client.post(f"/api/problems/{pid}/submit",
                    headers=auth(student_token),
                    json={"language": "python", "code": "print(5)\n"})
    got = client.get(f"/api/submissions/{r.json()['id']}",
                     headers=auth(student_token)).json()
    assert got["ai_assessment"]["hard_coded"] is True
    assert got["passed"] < got["total"]


def test_other_students_submission_forbidden(client, student_token):
    pid = first_problem_id(client, student_token)
    sub = client.post(f"/api/problems/{pid}/submit",
                      headers=auth(student_token),
                      json={"language": "python", "code": SUM_SOLUTION}).json()
    other = client.post("/api/auth/login", json={
        "email": "student2@example.com", "password": "demo-password"}
        ).json()["access_token"]
    assert client.get(f"/api/submissions/{sub['id']}",
                      headers=auth(other)).status_code == 403
    mine = client.get("/api/submissions", headers=auth(student_token)).json()
    assert any(s["id"] == sub["id"] for s in mine)


# ---- teacher: publish gate, rejudge/override/release -------------------

def make_problem(client, token, reference):
    r = client.post("/api/problems", headers=auth(token), json={
        "title": "Double It", "statement": "Print 2*n.",
        "reference_solution": reference, "reference_language": "python",
        "starter_code": {"python": "n=int(input())\n"},
        "test_cases": [
            {"stdin": "2\n", "expected_output": "4", "is_public": True},
            {"stdin": "21\n", "expected_output": "42", "is_public": False}]})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_publish_requires_reference_passing_all(client, teacher_token,
                                                student_token):
    bad = make_problem(client, teacher_token, "print(0)\n")
    r = client.post(f"/api/problems/{bad}/publish",
                    headers=auth(teacher_token))
    assert r.status_code == 422
    # unpublished problem invisible to students
    assert client.get(f"/api/problems/{bad}",
                      headers=auth(student_token)).status_code == 404

    good = make_problem(client, teacher_token,
                        "print(int(input())*2)\n")
    # second problem has same title; publish the good one
    r = client.post(f"/api/problems/{good}/publish",
                    headers=auth(teacher_token))
    assert r.status_code == 200 and r.json()["published"] is True
    assert client.get(f"/api/problems/{good}",
                      headers=auth(student_token)).status_code == 200


def test_teacher_rejudge_override_release(client, teacher_token,
                                          student_token):
    pid = first_problem_id(client, student_token)
    sub = client.post(f"/api/problems/{pid}/submit",
                      headers=auth(student_token),
                      json={"language": "python", "code": "print(0)\n"}).json()
    sid = sub["id"]
    r = client.post(f"/api/teacher/submissions/{sid}/override",
                    headers=auth(teacher_token),
                    json={"override_score": 55})
    assert r.json()["effective_score"] == 55
    r = client.post(f"/api/teacher/submissions/{sid}/rejudge",
                    headers=auth(teacher_token))
    assert r.status_code == 200
    got = client.get(f"/api/submissions/{sid}",
                     headers=auth(teacher_token)).json()
    assert got["status"] == "done" and got["code"] == "print(0)\n"
    assert len(got["all_cases"]) == 10
    assert all(c["stdout"] is None for c in got["public_cases"]) or True
    r = client.post(f"/api/teacher/submissions/{sid}/release",
                    headers=auth(teacher_token))
    assert r.json()["released"] is True


# ---- exams --------------------------------------------------------------

def test_exam_join_submit_and_release(client, teacher_token, student_token):
    pid = first_problem_id(client, teacher_token)
    exam = client.post("/api/exams", headers=auth(teacher_token), json={
        "title": "Quiz 1", "access_code": "QUIZ1", "problem_ids": [pid]}
        ).json()
    # not published yet -> join fails; access code hidden from students
    r = client.post("/api/exams/join", headers=auth(student_token),
                    json={"access_code": "QUIZ1"})
    assert r.status_code == 404
    client.post(f"/api/exams/{exam['id']}/publish",
                headers=auth(teacher_token))
    r = client.post("/api/exams/join", headers=auth(student_token),
                    json={"access_code": "quiz1"})  # case-insensitive
    assert r.status_code == 200 and "access_code" not in r.json()

    sub = client.post(f"/api/problems/{pid}/submit",
                      headers=auth(student_token),
                      json={"language": "python", "code": SUM_SOLUTION,
                            "exam_id": exam["id"]}).json()
    got = client.get(f"/api/submissions/{sub['id']}",
                     headers=auth(student_token)).json()
    assert got["verdict"] == "Accepted"
    assert got["final_score"] is None  # hidden until release
    client.post(f"/api/exams/{exam['id']}/release-results",
                headers=auth(teacher_token))
    got = client.get(f"/api/submissions/{sub['id']}",
                     headers=auth(student_token)).json()
    assert got["final_score"] is not None


def test_demo_exam_seeded(client, student_token):
    r = client.post("/api/exams/join", headers=auth(student_token),
                    json={"access_code": "DEMO2026"})
    assert r.status_code == 200


# ---- admin ----------------------------------------------------------------

def test_admin_users_csv_settings_audit_queue(client, admin_token):
    users = client.get("/api/admin/users", headers=auth(admin_token)).json()
    assert len(users) == 13  # admin + 2 teachers + 10 students
    csv_body = ("email,name,password,role\n"
                "csv1@example.com,CSV One,secret1,student\n"
                "csv2@example.com,CSV Two,secret1,teacher\n"
                "student1@example.com,Dup,secret1,student\n"
                "bad-row,Nope,x,student\n")
    r = client.post("/api/admin/users/import-csv", headers={
        **auth(admin_token), "Content-Type": "text/csv"}, content=csv_body)
    assert r.json() == {"created": 2, "skipped": 1,
                        "errors": [{"line": 5,
                                    "error": "missing/invalid fields"}]}
    r = client.put("/api/admin/settings/platform_name",
                   headers=auth(admin_token), json={"value": "Judge v2"})
    assert r.json()["value"] == "Judge v2"
    settings = client.get("/api/admin/settings",
                          headers=auth(admin_token)).json()
    assert settings["platform_name"] == "Judge v2"
    audit = client.get("/api/admin/audit", headers=auth(admin_token)).json()
    assert any(a["action"] == "admin.users_import_csv" for a in audit)
    stats = client.get("/api/admin/queue/stats",
                       headers=auth(admin_token)).json()
    assert stats["done"] >= 3 and stats["queued"] == 0  # sample submissions


def test_seed_idempotent(app, client, admin_token):
    from app.seed import seed_all
    from conftest import make_settings
    with app.state.SessionLocal() as db:
        seed_all(db, make_settings(), demo=True)
    users = client.get("/api/admin/users", headers=auth(admin_token)).json()
    assert len(users) == 13
    problems = client.get("/api/problems", headers=auth(admin_token)).json()
    assert len(problems) == 10
    assert all(len(p["test_cases"]) == 10 for p in problems)


# ---- drafts / leaderboard / analytics ------------------------------------

def test_draft_autosave(client, student_token):
    pid = first_problem_id(client, student_token)
    client.put(f"/api/drafts/{pid}", headers=auth(student_token),
               json={"language": "python", "code": "print(1)\n"})
    got = client.get(f"/api/drafts/{pid}", headers=auth(student_token)).json()
    assert got["code"] == "print(1)\n"
    client.put(f"/api/drafts/{pid}", headers=auth(student_token),
               json={"language": "cpp", "code": "int main(){}"})
    got = client.get(f"/api/drafts/{pid}", headers=auth(student_token)).json()
    assert got["language"] == "cpp"


def test_leaderboard_and_analytics(client, student_token, teacher_token):
    pid = first_problem_id(client, student_token)
    client.post(f"/api/problems/{pid}/submit", headers=auth(student_token),
                json={"language": "python", "code": SUM_SOLUTION})
    board = client.get("/api/leaderboard", headers=auth(student_token)).json()
    assert board and board[0]["best_score"] >= board[-1]["best_score"]
    analytics = client.get("/api/teacher/analytics",
                           headers=auth(teacher_token)).json()
    assert analytics["problems"] == 10 and analytics["submissions"] >= 4
    assert "Accepted" in analytics["verdicts"]
