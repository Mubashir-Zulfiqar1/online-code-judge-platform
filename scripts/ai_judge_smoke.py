"""CI AI-judge smoke step: hard-coded code must be flagged, clean code scored."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
from app import ai_judge

stmt = "Print the sum of two numbers from stdin."
hardcoded = ai_judge.assess("print(42)", stmt, "Wrong Answer", "passed 1/10")
clean = ai_judge.assess(
    "a, b = map(int, input().split())\nprint(a + b)", stmt,
    "Accepted", "passed 10/10")
print("hardcoded:", hardcoded)
print("clean:", clean)
assert hardcoded["hard_coded"] is True, "AI judge did not flag hard-coded code"
assert clean["score"] > hardcoded["score"]
print("AI judge smoke OK")
