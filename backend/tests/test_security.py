"""Phase 7 malicious-submission and header tests."""

from app.judge import TestCase, Verdict, judge_submission
from app.runner import docker_command


def run(code, expected="", **kw):
    return judge_submission("python", code,
                            [TestCase("", expected, is_public=True)], **kw)


def test_secret_env_not_visible(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "should-not-leak")
    r = run("import os; print(os.environ.get('JWT_SECRET', 'absent'))", "absent")
    assert r.verdict is Verdict.ACCEPTED


def test_output_flood_capped():
    r = run("print('x' * 5_000_000)", "", output_limit=10_000)
    assert r.verdict is Verdict.OUTPUT_LIMIT


def test_infinite_loop_times_out():
    r = run("while True: pass", "", time_limit_s=1.0)
    assert r.verdict is Verdict.TIME_LIMIT


def test_child_processes_killed_on_timeout():
    code = ("import subprocess, sys, time\n"
            "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'])\n"
            "time.sleep(30)\n")
    r = run(code, "", time_limit_s=1.0)
    assert r.verdict is Verdict.TIME_LIMIT


def test_memory_bomb_contained():
    r = run("x = bytearray(2_000_000_000); print(len(x))", "",
            memory_mb=128, time_limit_s=5.0)
    assert r.verdict in (Verdict.MEMORY_LIMIT, Verdict.RUNTIME_ERROR)


def test_docker_runner_command_is_locked_down():
    cmd = docker_command("judge-runner:latest", 256, 2.0)
    joined = " ".join(cmd)
    for flag in ("--network none", "--read-only", "--cap-drop ALL",
                 "no-new-privileges", "--pids-limit 64", "--user 10001:10001"):
        assert flag in joined


def test_security_headers_present(client):
    r = client.get("/health")
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]


def test_login_throttle(client):
    for _ in range(10):
        r = client.post("/api/auth/login",
                        json={"email": "nobody@example.com", "password": "wrong-password-123"})
        assert r.status_code == 401
    r = client.post("/api/auth/login",
                    json={"email": "nobody@example.com", "password": "wrong-password-123"})
    assert r.status_code == 429
