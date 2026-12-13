import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from textwrap import dedent
import unittest


ROOT = Path(__file__).resolve().parents[1]


def cli(*args, cwd=ROOT):
    return subprocess.run(
        [sys.executable, "-B", "-m", "rpython", *args],
        cwd=cwd, timeout=15, text=True, encoding="utf-8", capture_output=True,
    )


class ProgramCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.program = self.root / "Мой проект" / "тест.rpy"
        self.program.parent.mkdir()

    def write(self, source):
        self.program.write_text(dedent(source).lstrip("\n"), encoding="utf-8")

    def config(self, path, **sections):
        path.write_text(json.dumps(sections, ensure_ascii=False), encoding="utf-8")

    def run_ok(self, source, *args, options=()):
        self.write(source)
        result = cli(*options, self.program, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def isolated_project(self):
        project = self.program.parent
        shutil.copytree(ROOT / "rpython", project / "rpython",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / "rpython.json", project)
        return project
