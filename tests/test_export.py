"""离线模拟 draw.io CLI，检查选页、产物验证与文件保护。"""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import os
from pathlib import Path
import sys
import tempfile
import time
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
        runner = patch.object(tool, "run", side_effect=self.fake_cli)
        self.which = which.start()
        self.runner = runner.start()
        self.addCleanup(which.stop)
        self.addCleanup(runner.stop)

    def fake_cli(self, cmd, **kwargs):
        if "--help" in cmd:
            return self.help
        self.assertFalse(kwargs.get("shell"))
        self.assertEqual(cmd[-1], str(self.source.absolute()))
        target = Path(cmd[cmd.index("--output") + 1])
        if self.artifacts.get(target.suffix):
            target.write_bytes(self.artifacts[target.suffix])
        return ""

    def invoke(self, name, *options, fail=False, existing=False):
        target = self.folder / name
        argv = [str(self.source), str(target), *options]
        with redirect_stderr(StringIO()) as error, redirect_stdout(StringIO()):
            if fail:
                with self.assertRaises(SystemExit) as exc:
                    tool.main(argv)
                self.assertNotEqual(exc.exception.code, 0)
                self.assertEqual(target.exists(), existing)
            else:
                tool.main(argv)
                self.assertEqual(target.read_bytes(), self.artifacts[target.suffix])
        self.assertEqual(self.source.read_bytes(), self.original)
        return error.getvalue()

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
        self.runner.reset_mock()
        self.invoke("单页.svg", "--page", "1")
        self.runner.assert_called_once()
        self.assertNotIn("--page-index", self.runner.call_args.args[0])

    def test_deadline_shared_with_page_lookup(self):
        with patch.object(tool.time, "monotonic", side_effect=[10, 11]):
            self.invoke("短.svg", "--page", "2", "--timeout", "3")
        probe, render = self.runner.call_args_list
        self.assertEqual(probe.kwargs["deadline"], 13)
        self.assertEqual(render.kwargs["deadline"], 13)
        self.runner.reset_mock()
        with patch.object(tool.time, "monotonic", return_value=10):
            self.invoke("默认.svg", "--page", "2")
        probe, render = self.runner.call_args_list
        self.assertEqual(probe.kwargs["deadline"], 15)
        self.assertEqual(render.kwargs["deadline"], 25)

    def test_reject_before_running(self):
        for invalid in ("0", "-1", "nan", "inf"):
            self.invoke("time.pdf", "--all-pages", "--timeout", invalid, fail=True)
        for options in ((), ("--page", "0"), ("--page", "3"), ("--all-pages",),
                        ("--page", "1", "--all-pages"), ("--page", "1", "--scale", "nan")):
            self.invoke("test.png", *options, fail=True)
        self.runner.assert_not_called()

    def test_no_desktop_preserves_source_and_gives_manual_steps(self):
        self.which.side_effect = None
        self.which.return_value = None
        for fmt in ("png", "svg", "pdf"):
            options = ("--all-pages",) if fmt == "pdf" else ("--page", "2")
            message = self.invoke(f"missing.{fmt}", *options, fail=True)
            self.assertIn("未检测到 draw.io 桌面版", message)
            self.assertIn(f"未生成 {fmt.upper()}", message)
            self.assertIn("原 .drawio 文件已保留", message)
            self.assertIn("app.diagrams.net", message)
            self.assertIn(f"文件 → 导出为 → {fmt.upper()}", message)
            self.assertNotIn(str(self.source), message)
        self.runner.assert_not_called()
        self.assertEqual(list(self.folder.iterdir()), [self.source])

    def test_invalid_custom_cli_does_not_fall_back_to_another_application(self):
        self.which.side_effect = None
        self.which.return_value = None
        message = self.invoke("invalid.pdf", "--all-pages", "--cli", "bad-path", fail=True)
        self.assertIn("指定的 --cli 路径不可用", message)
        self.which.assert_called_once_with("bad-path")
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
        self.runner.side_effect = ValueError("failed")
        self.invoke("error.pdf", "--all-pages", fail=True)
        self.runner.side_effect = ValueError("超时")
        self.invoke("timeout.pdf", "--all-pages", fail=True)
        self.assertEqual(list(self.folder.iterdir()), [self.source])


class ProcessTests(unittest.TestCase):
    def execute(self, code, timeout=5):
        return tool.run([sys.executable, "-c", code], deadline=time.monotonic() + timeout)

    def test_status_and_diagnostics(self):
        self.assertIn("done", self.execute("print('done')"))
        with self.assertRaisesRegex(ValueError, "退出码 7"):
            self.execute("raise SystemExit(7)")
        with self.assertRaisesRegex(ValueError, "报告导出失败"):
            self.execute("print('Error: Export failed')")
        with self.assertRaisesRegex(ValueError, "沙箱初始化失败"):
            self.execute("print('sandbox initialization failed: Operation not permitted')")

    @unittest.skipUnless(os.name == "posix", "POSIX 支持读取超时前的部分输出")
    def test_fatal_startup_error_while_process_hangs(self):
        with self.assertRaisesRegex(ValueError, "沙箱初始化失败"):
            self.execute("import sys,time; print('sandbox initialization failed: Operation not permitted', "
                         "file=sys.stderr, flush=True); time.sleep(10)")

    def test_silent_timeout(self):
        with self.assertRaisesRegex(ValueError, "导出超时"):
            self.execute("import time; time.sleep(10)", timeout=0.15)

    def test_hung_export_removes_partial_file_and_keeps_source(self):
        popen = tool.subprocess.Popen

        def stalled(cmd, **kwargs):
            output = cmd[cmd.index("--output") + 1]
            Path(output).write_bytes(b"partial")
            return popen([sys.executable, "-c", "import time; time.sleep(10)"], **kwargs)

        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source.drawio"
            original = b"<mxGraphModel><root/></mxGraphModel>"
            source.write_bytes(original)
            with patch.object(tool.subprocess, "Popen", side_effect=stalled) as calls, \
                    redirect_stderr(StringIO()) as error, self.assertRaises(SystemExit):
                tool.main([str(source), str(source.with_suffix(".png")), "--cli", sys.executable,
                           "--timeout", "0.2"])
            calls.assert_called_once()
            self.assertIn("导出超时", error.getvalue())
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(list(Path(folder).iterdir()), [source])


if __name__ == "__main__":
    unittest.main()
