"""离线测试混合压缩页的提取与替换，逐字节核对未选中部分。"""
import base64
from contextlib import redirect_stderr, redirect_stdout
from html import escape
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest
from urllib.parse import quote
import zlib

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/xg-drawio/scripts"))
import edit_page as tool


MODEL = """<mxGraphModel custom="原始">
  <root><mxCell id="0"/><mxCell id="1" parent="0"/>
    <object id="a" extra="保留我" label="正例 &amp; 扩展">
      <mxCell vertex="1" parent="1" style="html=1;"><mxGeometry as="geometry"/></mxCell>
    </object>
  </root>
</mxGraphModel>"""


def compress(text):
    codec = zlib.compressobj(wbits=-15)
    return base64.b64encode(codec.compress(quote(text).encode()) + codec.flush()).decode()


class EditTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        self.source = folder / "输入 原稿.drawio"
        self.output = folder / "另存.drawio"
        self.model = folder / "单页.xml"
        self.before = (
            '<?xml version="1.0"?>\r\n<mxfile compressed="true" xmlns:m="urn:custom">'
            '<!-- <diagram/> --><meta><diagram/></meta><m:diagram/>'
            f'<diagram id="一">{compress(MODEL)}</diagram>\r\n'
            '<diagram name="A > B" id="二" m:color="紫">'
        ).encode("utf-8-sig")
        self.after = f'</diagram>\r\n<diagram id="三">{MODEL}</diagram></mxfile>'.encode()

    def write(self, page):
        self.original = self.before + page.encode() + self.after
        self.source.write_bytes(self.original)

    def run_tool(self, *options, number=2, error=None):
        argv = [str(self.source), "--page", str(number), *map(str, options)]
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()) as messages:
            if error:
                with self.assertRaises(SystemExit) as exc:
                    tool.main(argv)
                self.assertNotEqual(exc.exception.code, 0)
                self.assertIn(error, messages.getvalue())
            else:
                tool.main(argv)
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_compressed_to_native(self):
        self.write("\n" + compress(MODEL) + "\n")
        self.run_tool("--extract", self.model)
        model = self.model.read_text(encoding="utf-8")
        self.assertIn('extra="保留我"', model)
        self.assertIn('style="html=1;"', model)
        edit = model.replace("正例", "改完")
        self.model.write_text('<?xml version="1.0"?>' + edit, encoding="utf-8-sig")
        self.run_tool("--replace", self.model, "--output", self.output)
        self.assertEqual(self.output.read_bytes(), self.before + edit.encode() + self.after)
        self.assertEqual(tool.check_file(self.output), 3)

    def test_native_and_escaped_xml(self):
        body = "<!-- 保留 -->\r\n" + MODEL + "\r\n"
        self.write(body)
        self.run_tool("--extract", self.model)
        self.assertEqual(self.model.read_bytes(), body.encode())
        self.run_tool("--replace", self.model, "--output", self.output)
        self.assertEqual(self.output.read_bytes(), self.original)
        self.write(escape(MODEL))
        self.run_tool("--extract", self.model.with_name("escaped.xml"))

    def test_inherited_namespace(self):
        self.write(MODEL.replace("extra=", "m:extra="))
        self.run_tool("--extract", self.model)
        root = tool.parse(self.model.read_text(encoding="utf-8"))
        self.assertEqual(root.find("root/object").get("{urn:custom}extra"), "保留我")

    def test_validate_all_pages_and_reject_overwrite(self):
        self.write(MODEL)
        for index in (0, 4):
            self.run_tool("--extract", self.model, number=index, error="页码")
        self.run_tool("--replace", self.model, error="--output")
        self.run_tool("--extract", self.source, error="已存在")
        for invalid in ("<broken", MODEL.replace('parent="1"', 'parent="x"'), "<mxfile/>"):
            self.model.write_text(invalid, encoding="utf-8")
            self.run_tool("--replace", self.model, "--output", self.output, error="失败")
        self.assertFalse(self.output.exists())
        self.run_tool("--replace", self.model, "--output", self.model, error="已存在")
        self.after = b"</diagram><diagram>bad</diagram></mxfile>"
        self.write(MODEL)
        self.run_tool("--extract", self.output, error="第 3 页")
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
