import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE.parents[1] / "assets/templates"
PAPER = TEMPLATES / "paper-skeleton.tex"
REPORT = TEMPLATES / "report-academic-skeleton.tex"


class EntryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        shutil.copy(HERE / "outline.py", self.root)
        shutil.copytree(HERE / "profiles", self.root / "profiles")

    def cli(self, *args, expected=0):
        proc = subprocess.run([sys.executable, "outline.py", *args], cwd=self.root,
                              encoding="utf-8", capture_output=True)
        self.assertEqual(proc.returncode, expected, proc.stderr + proc.stdout)
        if expected == 2:
            self.assertFalse(proc.stdout)
            return
        result = json.loads(proc.stdout)
        self.assertEqual(result["release"], "NOT_EVALUATED")
        return result

    def test_no_default(self):
        for length in ("short", "full", "unknown"):
            result = self.cli("conference", length)
            self.assertIsNone(result["selected"])
            self.assertEqual([x["matches"] for x in result["candidates"]],
                             [length == "full", length == "short"])

    def test_human_override_and_real_templates(self):
        for kind, variant, path, count in [
            ("report", "documented", REPORT, 5),
            ("conference", "standard", PAPER, 5),
        ]:
            before = path.read_bytes()
            result = self.cli(kind, "short", "--choose", kind + "/" + variant,
                              "--reason", "保留单列章节", "--tex", path)
            self.assertEqual(result["comparison"]["status"], "MATCH")
            self.assertEqual(len(result["comparison"]["headings"]), count)
            self.assertEqual(before, path.read_bytes())

    def test_extra_location(self):
        result = self.cli("conference", "short", "--choose", "conference/compact",
                          "--reason", "试排", "--tex", PAPER, expected=1)
        self.assertEqual(result["comparison"]["extra"], [{"title":"相关工作", "line":27}])

    def test_unsupported_and_order(self):
        path = self.root / "main.tex"
        for text, status in [
            (r"\input{other}", "UNRESOLVED"),
            (r"\chapter*{标题}", "UNRESOLVED"),
            ("\n".join(r"\chapter{" + s + "}" for s in ["分析","引言","现状与数据","结论与建议"]), "DIFF")
        ]:
            path.write_text(text, encoding="utf-8")
            result = self.cli("report", "short", "--choose", "report/brief",
                              "--reason", "试排", "--tex", path, expected=1)
            self.assertEqual(result["comparison"]["status"], status)

    def test_bom_literal_and_escaped_percent(self):
        path = self.root / "main.tex"
        path.write_text("\\chapter{引言} % comment\n\\begin{verbatim}\n\\chapter{example}\n"
                        "\\end{verbatim}\n50\\% \\chapter{embedded}\n", encoding="utf-8-sig")
        result = self.cli("report", "short", "--choose", "report/brief",
                          "--reason", "试排", "--tex", path, expected=1)["comparison"]
        self.assertEqual(result["headings"], [{"title":"引言", "line":1}])
        self.assertEqual(result["unresolved_lines"], [5])
        self.assertEqual(result["status"], "UNRESOLVED")

    def test_invalid_selection(self):
        self.cli("report", "short", "--choose", "conference/compact", "--reason", "x", expected=2)
        self.cli("report", "short", "--choose", "report/brief", expected=2)
        self.cli("conference", "full", "--tex", PAPER, expected=2)

    def test_closed_manifest(self):
        path = self.root / "profiles/report.json"
        raw = path.read_text(encoding="utf-8")
        for bad in [raw.replace("outline/1","outline/2"), raw.replace('"brief"', '"documented"'),
                    raw.replace('"report",','"conference",',1), '{"id":"x",' + raw[1:],
                    '{"skipChecks":true,' + raw[1:], '{"command":"run",' + raw[1:]]:
            path.write_text(bad, encoding="utf-8")
            self.cli("report", "full", expected=2)

    def test_add_profile_without_host_change(self):
        path = self.root / "profiles/report.json"
        copy = json.loads(path.read_text(encoding="utf-8"))
        copy["id"] = "lab"
        path.with_name("lab.json").write_text(json.dumps(copy))
        result = self.cli("report", "full")
        self.assertEqual(sum(v["matches"] for v in result["candidates"]), 2)
        self.assertIsNone(result["selected"])


if __name__ == "__main__":
    unittest.main()
