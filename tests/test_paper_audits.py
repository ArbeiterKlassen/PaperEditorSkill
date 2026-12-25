"""Offline smoke tests against the installed skill's actual CLI scripts."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


class PaperAudits(unittest.TestCase):
    def audit(self, script, tex, status, files=(), parent="work", detail=""):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / parent / "合成 稿"
            root.mkdir(parents=True)
            (root / "main.tex").write_bytes((tex + "\r\n").encode("utf-8-sig"))
            for name in files:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(r"\ref{ignored}\cite{ignored}" if name.endswith(".tex")
                                else "", encoding="utf-8")
            cmd = [sys.executable, str(SCRIPTS / ("check_" + script + ".py")), str(root)]
            if script == "consistency":
                cmd.append("--strict")
            result = subprocess.run(cmd, cwd=tmp, encoding="utf-8", capture_output=True,
                                    env=dict(os.environ, PYTHONIOENCODING="utf-8"))
            self.assertEqual(result.returncode, status, result.stdout + result.stderr)
            self.assertIn("[FAIL]" if status else "[OK]", result.stdout)
            self.assertIn(detail, result.stdout)

    def test_archive_ancestor(self):
        for script, source in [("consistency", r"\ref{lost}"), ("submission", r"\cite{lost}")]:
            with self.subTest(script=script):
                self.audit(script, source, 1, parent="archive", detail="lost")

    def test_archive_descendant(self):
        for script in ("consistency", "submission"):
            self.audit(script, "正文", 0, ["archive/old.tex"])

    def test_cref_list(self):
        self.audit("consistency", r"\label{a}\label{b}\cref{a, b}\Cref{b,a}", 0)

    def test_cref_missing_member(self):
        self.audit("consistency", r"\label{a}\Cref{a,lost}", 1, detail="label: lost")

    def test_plain_ref_with_comma(self):
        self.audit("consistency", r"\label{a,b}\ref{a,b}", 0)

    def test_bibliography(self):
        self.audit("submission", r"\bibliography{references}", 0, ["references.bib"])
        self.audit("submission", r"\bibliography{v.1, 文献/b.bib}", 0,
                   ["v.1.bib", "文献/b.bib"])

    def test_bibliography_wrong_extension(self):
        self.audit("submission", r"\bibliography{references}", 1,
                   ["references.tex"], detail="references")

    def test_bibliography_missing_member(self):
        self.audit("submission", r"\bibliography{a,lost}", 1, ["a.bib"], detail=": lost")

    def test_bibliography_outside_submission(self):
        self.audit("submission", r"\bibliography{../outside}", 1, ["../outside.bib"], detail="outside")

    def test_graphics_comma(self):
        self.audit("submission", r"\includegraphics{a,b.png}", 0, ["a,b.png"])


if __name__ == "__main__":
    unittest.main()
