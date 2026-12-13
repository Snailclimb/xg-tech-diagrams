"""离线模拟 draw.io CLI，检查选页、产物验证与文件保护。"""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/xg-drawio/scripts"))
import export_drawio as tool


class ExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.source = self.folder / "含 空格.drawio"
        self.original = b"<mxfile><diagram/><diagram/></mxfile>"
        self.source.write_bytes(self.original)
        self.help = "--page-index <pageIndex> selects a specific page (1-based)"
        self.artifacts = {
            ".png": b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR...IDAT...IEND\xaeB`\x82",
            ".svg": b'<svg xmlns="urn:test"><path/></svg>',
            ".pdf": b"%PDF-1.4\n...\n%%EOF\n",
        }
        which = patch.object(tool.shutil, "which", side_effect=lambda name: name)
        runner = patch.object(tool.subprocess, "run", side_effect=self.fake_cli)
        self.which = which.start()
        self.runner = runner.start()
        self.addCleanup(which.stop)
        self.addCleanup(runner.stop)

    def fake_cli(self, cmd, **kwargs):
        if "--help" in cmd:
            return subprocess.CompletedProcess(cmd, 0, self.help, "")
        self.assertFalse(kwargs.get("shell"))
        self.assertEqual(cmd[-1], str(self.source.absolute()))
        target = Path(cmd[cmd.index("--output") + 1])
        if self.artifacts.get(target.suffix):
            target.write_bytes(self.artifacts[target.suffix])
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def invoke(self, name, *options, fail=False, existing=False):
        target = self.folder / name
        argv = [str(self.source), str(target), *options]
        with redirect_stderr(StringIO()), redirect_stdout(StringIO()):
            if fail:
                with self.assertRaises(SystemExit) as exc:
                    tool.main(argv)
                self.assertNotEqual(exc.exception.code, 0)
                self.assertEqual(target.exists(), existing)
            else:
                tool.main(argv)
                self.assertEqual(target.read_bytes(), self.artifacts[target.suffix])
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_page_index_and_embedding(self):
        self.artifacts[".svg"] = b'<svg content="&lt;mxfile/&gt;"><path/></svg>'
        for base in (0, 1):
            self.help = f"--page-index <pageIndex> selects a page ({base}-based)"
            self.invoke(f"{base}.svg", "--page", "2", "--embed")
            cmd = self.runner.call_args.args[0]
            self.assertEqual(cmd[cmd.index("--page-index") + 1], str(1 + base))
            self.assertIn("--embed-diagram", cmd)
        self.help = "--page-index <index>\n --page-range (1-based)"
        self.invoke("unknown.svg", "--page", "1", fail=True)

    def test_all_pages_and_single_page(self):
        self.invoke("合并.pdf", "--all-pages")
        self.assertIn("--all-pages", self.runner.call_args.args[0])
        self.original = b"<mxGraphModel><root/></mxGraphModel>"
        self.source.write_bytes(self.original)
        self.invoke("图片.png", "--scale", "2", "--cli", "custom cli")
        cmd = self.runner.call_args.args[0]
        self.assertEqual(cmd[0], "custom cli")
        self.assertIn("--scale", cmd)
        self.assertNotIn("--embed-diagram", cmd)
        self.assertNotIn("--page-index", cmd)

    def test_reject_before_running(self):
        for options in ((), ("--page", "0"), ("--page", "3"), ("--all-pages",),
                        ("--page", "1", "--all-pages"), ("--page", "1", "--scale", "nan")):
            self.invoke("test.png", *options, fail=True)
        self.which.side_effect = None
        self.which.return_value = None
        self.invoke("missing.pdf", "--all-pages", fail=True)
        self.runner.assert_not_called()

    def test_existing_output_and_concurrent_creation(self):
        dst = self.folder / "keep.pdf"
        dst.write_bytes(b"keep")
        self.invoke("keep.pdf", "--all-pages", fail=True, existing=True)
        self.runner.assert_not_called()
        self.assertEqual(dst.read_bytes(), b"keep")

        def concurrent(cmd, **kwargs):
            (self.folder / "race.pdf").write_bytes(b"other")
            return self.fake_cli(cmd, **kwargs)

        self.runner.side_effect = concurrent
        self.invoke("race.pdf", "--all-pages", fail=True, existing=True)
        self.assertEqual((self.folder / "race.pdf").read_bytes(), b"other")

    def test_unexpected_embedding_and_truncated_png(self):
        self.invoke("missing.svg", "--page", "1", "--embed", fail=True)
        self.artifacts[".png"] = self.artifacts[".png"][:-8] + b"mxGraphModel"
        self.invoke("broken.png", "--page", "1", "--embed", fail=True)
        subject = "%3Cmxfile%3E".encode("utf-16").hex().encode()
        self.artifacts[".pdf"] = b"%PDF-1.7\n/Subject <" + subject + b">\n%%EOF"
        self.invoke("unexpected.pdf", "--all-pages", fail=True)
        self.invoke("copy.pdf", "--all-pages", "--embed")

    def test_no_partial_output(self):
        for ext, data in ((".png", b"broken"), (".svg", b"<svg>"), (".pdf", b"%PDF-"), (".png", None)):
            self.artifacts[ext] = data
            self.invoke("invalid" + ext, "--page", "1", fail=True)
        self.runner.side_effect = None
        self.runner.return_value = subprocess.CompletedProcess([], 1, "", "failed")
        self.invoke("error.pdf", "--all-pages", fail=True)
        self.runner.side_effect = subprocess.TimeoutExpired("drawio", 120)
        self.invoke("timeout.pdf", "--all-pages", fail=True)
        self.assertEqual(list(self.folder.iterdir()), [self.source])


if __name__ == "__main__":
    unittest.main()
