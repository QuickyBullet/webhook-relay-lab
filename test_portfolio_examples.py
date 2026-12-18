"""Exercise the client examples through the repository's existing unittest job."""
import subprocess
import sys
import unittest
from pathlib import Path

PROJECTS = Path(__file__).resolve().parent / "projects"


class PortfolioExamples(unittest.TestCase):
    def test_schedule(self):
        subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", "test_schedule.py"],
                       cwd=PROJECTS / "schedule-join", check=True, timeout=45)

    def test_survey(self):
        subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", "test_survey.py"],
                       cwd=PROJECTS / "survey-audit", check=True, timeout=45)

    def test_cart(self):
        subprocess.run(["node", "--test", "cart.test.js"],
                       cwd=PROJECTS / "cart-variant-check", check=True, timeout=45)
