#!/usr/bin/env python3
"""50-user simulation for the Online Code Judge (Phase 8).

Stdlib only. Each simulated student registers, lists problems, runs the
public tests, submits a solution, and polls until the verdict arrives.
Most submit a correct solution; every 5th submits a wrong one, so the
report also checks verdict correctness (Accepted vs Wrong Answer).

Usage:
    python simulation/simulate.py --base-url http://localhost:8000 \
        --users 50 --out simulation/report.json

The backend must be running and seeded (problems published).
Exit code 0 when every user finishes and verdicts are correct.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import statistics
import sys
import time
import urllib.error
import urllib.request
import uuid

CORRECT = "a,b=map(int,input().split())\nprint(a+b)\n"
WRONG = "a,b=map(int,input().split())\nprint(a-b)\n"


def call(base: str, method: str, path: str, body=None, token=None):
    req = urllib.request.Request(
        base + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json",
                 **({"Authorization": f"Bearer {token}"} if token else {})})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = json.loads(resp.read() or b"{}")
            return resp.status, payload, time.perf_counter() - started
    except urllib.error.HTTPError as exc:
        return exc.code, {}, time.perf_counter() - started
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return 0, {}, time.perf_counter() - started


def one_student(base: str, index: int, problem_id: int, run_id: str) -> dict:
    wrong = index % 5 == 4
    email = f"sim-{run_id}-{index}@example.com"
    result = {"user": index, "expected": "Wrong Answer" if wrong
              else "Accepted", "error": None}
    status, payload, _ = call(base, "POST", "/api/auth/register", {
        "email": email, "name": f"Sim Student {index}",
        "password": "sim-password-123"})
    if status not in (200, 201):
        result["error"] = f"register HTTP {status}"
        return result
    token = payload["access_token"]

    status, _, result["list_s"] = call(base, "GET", "/api/problems",
                                       token=token)
    if status != 200:
        result["error"] = f"list HTTP {status}"
        return result

    code = WRONG if wrong else CORRECT
    status, _, result["run_s"] = call(
        base, "POST", f"/api/problems/{problem_id}/run",
        {"language": "python", "code": code}, token)
    if status != 200:
        result["error"] = f"run HTTP {status}"
        return result

    submitted = time.perf_counter()
    status, payload, _ = call(
        base, "POST", f"/api/problems/{problem_id}/submit",
        {"language": "python", "code": code}, token)
    if status not in (200, 201, 202):
        result["error"] = f"submit HTTP {status}"
        return result
    sub_id = payload["id"]

    deadline = submitted + 120
    while time.perf_counter() < deadline:
        status, payload, _ = call(base, "GET", f"/api/submissions/{sub_id}",
                                  token=token)
        if status == 200 and payload.get("status") == "done":
            result["verdict"] = payload.get("verdict")
            result["submit_to_verdict_s"] = round(
                time.perf_counter() - submitted, 3)
            result["correct"] = result["verdict"] == result["expected"]
            return result
        time.sleep(0.2)
    result["error"] = "verdict timeout after 120s"
    return result


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = min(len(ordered) - 1,
               max(0, round(pct / 100 * len(ordered)) - 1))
    return round(ordered[rank], 3)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--users", type=int, default=50)
    parser.add_argument("--out", default="simulation/report.json")
    args = parser.parse_args()
    base = args.base_url.rstrip("/")

    status, health, _ = call(base, "GET", "/health")
    if status != 200:
        print(f"backend not healthy: HTTP {status}", file=sys.stderr)
        return 1

    # Find the seeded "Sum of Two Numbers" problem as a probe user.
    run_id = uuid.uuid4().hex[:8]
    _, payload, _ = call(base, "POST", "/api/auth/register", {
        "email": f"sim-{run_id}-probe@example.com", "name": "Sim Probe",
        "password": "sim-password-123"})
    _, problems, _ = call(base, "GET", "/api/problems",
                          token=payload["access_token"])
    match = [p for p in problems if p["title"] == "Sum of Two Numbers"]
    if not match:
        print("seeded problem not found; seed the backend first",
              file=sys.stderr)
        return 1
    problem_id = match[0]["id"]

    started = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(
            max_workers=args.users) as pool:
        results = list(pool.map(
            lambda i: one_student(base, i, problem_id, run_id),
            range(args.users)))
    wall = time.perf_counter() - started

    done = [r for r in results if not r["error"]]
    latencies = [r["submit_to_verdict_s"] for r in done]
    report = {
        "users": args.users,
        "completed": len(done),
        "errors": [r for r in results if r["error"]],
        "verdicts_correct": sum(1 for r in done if r.get("correct")),
        "wall_time_s": round(wall, 3),
        "submit_to_verdict_s": {
            "median": round(statistics.median(latencies), 3)
            if latencies else None,
            "p95": percentile(latencies, 95),
            "max": max(latencies) if latencies else None,
            "target_median_under_10s": bool(
                latencies and statistics.median(latencies) < 10),
        },
        "results": results,
    }
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    print(json.dumps({k: v for k, v in report.items()
                      if k != "results"}, indent=2))
    ok = (len(done) == args.users
          and report["verdicts_correct"] == args.users)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
