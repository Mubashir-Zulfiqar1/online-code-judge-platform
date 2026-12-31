"""Phase 7 runner abstraction.

Default mode is the hardened subprocess runner in judge.py (fresh temp
dir, rlimits, process-group kill, capped output, secret-free env) inside
the worker container, which sits on an internal Docker network.

Optional RUNNER_MODE=docker runs each Python case in a fresh disposable
container: no network, read-only root filesystem, tmpfs workspace,
non-root user, dropped capabilities, CPU/memory/pids limits, removed
after the run. This needs Docker access on the worker host only; the
web/API container never gets the Docker socket. C++/Java still use the
subprocess runner until per-language runner images are built.
"""
from __future__ import annotations

import os


def docker_command(image: str, memory_mb: int, time_limit_s: float) -> list[str]:
    return [
        "docker", "run", "--rm", "-i",
        "--network", "none",
        "--read-only",
        "--tmpfs", "/workspace:rw,size=64m",
        "--workdir", "/workspace",
        "--user", "10001:10001",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--memory", f"{memory_mb}m",
        "--cpus", "1",
        "--pids-limit", "64",
        "--stop-timeout", str(max(1, int(time_limit_s) + 1)),
        image, "python", "-",
    ]


def runner_mode() -> str:
    return os.environ.get("RUNNER_MODE", "subprocess").lower()
