"""Idempotent seed data.

Admin comes from ADMIN_EMAIL / ADMIN_PASSWORD env vars. Demo teachers,
students, problems, exam and sample submissions are created ONLY when
SEED_DEMO=true (or seed_all(..., demo=True) is called explicitly, as
the tests do). Re-running never duplicates rows: users match on email,
problems on title, the exam on access code.
"""
from __future__ import annotations

import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models, security, services
from .config import Settings, load_settings

# (title, statement, difficulty, reference, starter, [(stdin, expected)])
# First 2 cases are public, remaining 8 hidden.
PROBLEMS = [
    ("Sum of Two Numbers", "Read two integers a and b on one line. Print a+b.",
     "easy",
     "a,b=map(int,input().split())\nprint(a+b)\n",
     "a, b = map(int, input().split())\n# print the sum\n",
     [("2 3\n", "5"), ("10 20\n", "30"), ("-5 5\n", "0"), ("0 0\n", "0"),
      ("100 250\n", "350"), ("-10 -20\n", "-30"), ("7 8\n", "15"),
      ("999 1\n", "1000"), ("-1 1\n", "0"), ("45 55\n", "100")]),
    ("Maximum of Three", "Read three integers. Print the largest.",
     "easy",
     "print(max(map(int,input().split())))\n",
     "nums = list(map(int, input().split()))\n# print the maximum\n",
     [("1 2 3\n", "3"), ("9 4 7\n", "9"), ("-1 -2 -3\n", "-1"),
      ("5 5 5\n", "5"), ("0 0 1\n", "1"), ("100 99 98\n", "100"),
      ("3 3 2\n", "3"), ("-5 0 -9\n", "0"), ("12 11 13\n", "13"),
      ("7 7 8\n", "8")]),
    ("Factorial", "Read n. Print n! (0 <= n <= 12).",
     "easy",
     "import math\nprint(math.factorial(int(input())))\n",
     "n = int(input())\n# print n!\n",
     [("5\n", "120"), ("0\n", "1"), ("1\n", "1"), ("3\n", "6"),
      ("6\n", "720"), ("10\n", "3628800"), ("4\n", "24"), ("7\n", "5040"),
      ("2\n", "2"), ("12\n", "479001600")]),
    ("Reverse a String", "Read one line of text. Print it reversed.",
     "easy",
     "print(input()[::-1])\n",
     "s = input()\n# print s reversed\n",
     [("hello\n", "olleh"), ("abc\n", "cba"), ("a\n", "a"),
      ("racecar\n", "racecar"), ("Python\n", "nohtyP"), ("12345\n", "54321"),
      ("hello world\n", "dlrow olleh"), ("xyz\n", "zyx"), ("aaab\n", "baaa"),
      ("Judge\n", "egduJ")]),
    ("Count Vowels", "Read one line. Print how many vowels (a e i o u, any case) it contains.",
     "easy",
     "s=input().lower()\nprint(sum(1 for c in s if c in 'aeiou'))\n",
     "s = input()\n# count vowels\n",
     [("hello\n", "2"), ("aeiou\n", "5"), ("xyz\n", "0"), ("AEIOU\n", "5"),
      ("Programming\n", "3"), ("banana\n", "3"), ("rhythm\n", "0"),
      ("Education\n", "5"), ("queue\n", "4"), ("sky\n", "0")]),
    ("Even or Odd", "Read n. Print Even if n is even, otherwise Odd.",
     "easy",
     "print('Even' if int(input())%2==0 else 'Odd')\n",
     "n = int(input())\n# print Even or Odd\n",
     [("4\n", "Even"), ("7\n", "Odd"), ("0\n", "Even"), ("-3\n", "Odd"),
      ("-8\n", "Even"), ("101\n", "Odd"), ("1000\n", "Even"), ("1\n", "Odd"),
      ("2\n", "Even"), ("999\n", "Odd")]),
    ("Sum of a List", "First line: n. Second line: n integers. Print their sum.",
     "medium",
     "n=int(input())\nprint(sum(map(int,input().split())))\n",
     "n = int(input())\nnums = list(map(int, input().split()))\n",
     [("3\n1 2 3\n", "6"), ("5\n10 20 30 40 50\n", "150"),
      ("1\n42\n", "42"), ("4\n-1 -2 -3 -4\n", "-10"),
      ("2\n100 200\n", "300"), ("6\n1 1 1 1 1 1\n", "6"),
      ("3\n0 0 0\n", "0"), ("4\n5 -5 5 -5\n", "0"),
      ("7\n1 2 3 4 5 6 7\n", "28"), ("2\n999 1\n", "1000")]),
    ("Fibonacci Number", "Read n. Print the n-th Fibonacci number (fib(0)=0, fib(1)=1).",
     "medium",
     "n=int(input())\na,b=0,1\nfor _ in range(n): a,b=b,a+b\nprint(a)\n",
     "n = int(input())\n# print fib(n)\n",
     [("6\n", "8"), ("0\n", "0"), ("1\n", "1"), ("2\n", "1"), ("10\n", "55"),
      ("7\n", "13"), ("15\n", "610"), ("3\n", "2"), ("20\n", "6765"),
      ("5\n", "5")]),
    ("Palindrome Check", "Read one line. Print Yes if it is a palindrome (ignore case), else No.",
     "medium",
     "s=input().lower()\nprint('Yes' if s==s[::-1] else 'No')\n",
     "s = input()\n# print Yes or No\n",
     [("madam\n", "Yes"), ("hello\n", "No"), ("Racecar\n", "Yes"),
      ("abc\n", "No"), ("a\n", "Yes"), ("abba\n", "Yes"), ("abca\n", "No"),
      ("Level\n", "Yes"), ("python\n", "No"), ("noon\n", "Yes")]),
    ("Sort Numbers", "First line: n. Second line: n integers. "
      "Print them sorted ascending, space-separated.",
     "medium",
     "n=int(input())\nprint(' '.join(map(str,sorted(map(int,input().split())))))\n",
     "n = int(input())\nnums = list(map(int, input().split()))\n",
     [("3\n3 1 2\n", "1 2 3"), ("5\n5 4 3 2 1\n", "1 2 3 4 5"),
      ("1\n9\n", "9"), ("4\n-1 5 0 -10\n", "-10 -1 0 5"),
      ("2\n2 1\n", "1 2"), ("6\n6 6 6 1 1 1\n", "1 1 1 6 6 6"),
      ("3\n10 9 100\n", "9 10 100"), ("4\n0 0 0 0\n", "0 0 0 0"),
      ("5\n8 3 7 3 8\n", "3 3 7 8 8"), ("2\n-5 -9\n", "-9 -5")]),
]

CPP_STARTER = ("#include <bits/stdc++.h>\nusing namespace std;\n"
               "int main() {\n    // your code here\n    return 0;\n}\n")
JAVA_STARTER = ("import java.util.*;\npublic class Main {\n"
                "    public static void main(String[] args) {\n"
                "        Scanner sc = new Scanner(System.in);\n"
                "        // your code here\n    }\n}\n")

DEMO_PASSWORD = "demo-password"  # demo accounts only; documented in README


def _ensure_user(db: Session, email: str, name: str, role: str,
                 password: str) -> models.User:
    user = db.scalar(select(models.User).where(models.User.email == email))
    if user is None:
        user = models.User(email=email, name=name, role=role,
                           password_hash=security.hash_password(password))
        db.add(user)
        db.flush()
    return user


def seed_admin(db: Session, settings: Settings) -> models.User:
    admin = _ensure_user(db, settings.admin_email.lower(),
                         settings.admin_name, "admin",
                         settings.admin_password)
    db.commit()
    return admin


def seed_demo(db: Session, settings: Settings) -> dict:
    admin = seed_admin(db, settings)
    teachers = [
        _ensure_user(db, "teacher1@example.com", "Demo Teacher One",
                     "teacher", DEMO_PASSWORD),
        _ensure_user(db, "teacher2@example.com", "Demo Teacher Two",
                     "teacher", DEMO_PASSWORD),
    ]
    students = [
        _ensure_user(db, f"student{i}@example.com", f"Demo Student {i}",
                     "student", DEMO_PASSWORD)
        for i in range(1, 11)
    ]
    problems = []
    for idx, (title, statement, difficulty, reference, starter,
              cases) in enumerate(PROBLEMS):
        problem = db.scalar(select(models.Problem).where(
            models.Problem.title == title))
        if problem is None:
            problem = models.Problem(
                title=title, statement=statement, difficulty=difficulty,
                compare_mode="token", scoring="partial", ai_weight=0.2,
                starter_code=json.dumps({"python": starter,
                                         "cpp": CPP_STARTER,
                                         "java": JAVA_STARTER}),
                reference_solution=reference, reference_language="python",
                published=True, created_by=teachers[idx % 2].id)
            problem.test_cases = [
                models.TestCase(stdin=stdin, expected_output=expected,
                                is_public=(i < 2), weight=1.0)
                for i, (stdin, expected) in enumerate(cases)]
            db.add(problem)
            db.flush()
        problems.append(problem)

    exam = db.scalar(select(models.Exam).where(
        models.Exam.access_code == "DEMO2026"))
    if exam is None:
        exam = models.Exam(title="Demo Midterm", access_code="DEMO2026",
                           description="Seeded demo exam.",
                           duration_minutes=120, published=True,
                           created_by=teachers[0].id)
        db.add(exam)
        db.flush()
        for pos, problem in enumerate(problems[:5]):
            exam.exam_problems.append(models.ExamProblem(
                problem_id=problem.id, position=pos))
        for student in students[:5]:
            exam.enrollments.append(
                models.ExamEnrollment(user_id=student.id))
    db.commit()

    # Sample submissions (judged immediately) — only if none exist yet.
    samples = 0
    if db.scalar(select(models.Submission.id).limit(1)) is None:
        attempts = [
            (students[0], problems[0], PROBLEMS[0][3]),          # correct
            (students[1], problems[0],
             "a,b=map(int,input().split())\nprint(a-b)\n"),      # wrong
            (students[2], problems[2], "print(120)\n"),          # hard-coded
        ]
        for student, problem, code in attempts:
            sub = models.Submission(user_id=student.id,
                                    problem_id=problem.id, language="python",
                                    code=code, status="queued",
                                    total=len(problem.test_cases))
            db.add(sub)
            db.flush()
            services.process_submission(db, sub.id)
            samples += 1
    services.audit(db, admin.id, "seed.demo", "platform", "",
                   f"problems={len(problems)} samples={samples}")
    db.commit()
    return {"admin": admin.email, "teachers": len(teachers),
            "students": len(students), "problems": len(problems),
            "exam_code": exam.access_code, "sample_submissions": samples}


def seed_all(db: Session, settings: Settings | None = None,
             demo: bool | None = None) -> dict:
    settings = settings or load_settings()
    if demo is None:
        demo = settings.seed_demo
    if demo:
        return seed_demo(db, settings)
    admin = seed_admin(db, settings)
    return {"admin": admin.email, "demo": False}


if __name__ == "__main__":
    from .db import init_db, make_session_factory
    _settings = load_settings()
    _engine, _Session = make_session_factory(_settings.database_url)
    init_db(_engine)
    with _Session() as _db:
        print(seed_all(_db, _settings))
