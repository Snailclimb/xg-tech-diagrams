"""离线结构回归测试，所有输入都在临时目录生成。"""
import base64
from html import escape
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import quote
import zlib

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/xg-drawio/scripts"))
import check_drawio as checker


MODEL = """<mxGraphModel><root>
<mxCell id="0"/><mxCell id="1" parent="0"/>
<object id="a" label="用户 &amp; 订单"><mxCell vertex="1" parent="1">
  <mxGeometry x="-12" width="100" height="40" as="geometry"/>
</mxCell></object>
<mxCell id="b" vertex="1" parent="1" style="html=0;" value="List&lt;T&gt;&#xa;100%">
  <mxGeometry width="90" height="30" as="geometry"/>
</mxCell>
<mxCell id="e" edge="1" parent="1" source="a" target="b">
  <mxGeometry relative="1" as="geometry"/>
</mxCell></root></mxGraphModel>"""


def compressed(text):
    codec = zlib.compressobj(wbits=-15)
    return base64.b64encode(codec.compress(text.encode()) + codec.flush()).decode()


def document(*pages):
    tags = [f'<diagram id="{i}" name="第 {i} 页">{body}</diagram>'
            for i, body in enumerate(pages, 1)]
    return "<mxfile>" + "".join(tags) + "</mxfile>"


class TestDrawio(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "测试 文件.drawio"

    def check(self, xml, strict=False):
        self.path.write_text(xml, encoding="utf-8-sig")
        return checker.check_file(self.path, strict=strict)

    def test_native_and_mixed_pages(self):
        self.assertEqual(self.check(MODEL, True), 1)
        mixed = document(MODEL, compressed(quote(MODEL)), compressed(MODEL), escape(MODEL))
        self.assertEqual(self.check(mixed, True), 4)
        for pad in (65534, 65535, 65536):
            prefix = b"a" * pad
            self.assertEqual(checker.decode_uri(prefix + b"%E5%9B%BE"), prefix + "图".encode())

    def test_reference_and_geometry_errors(self):
        for old, new in (
            ('id="b"', 'id="a"'), ('id="b"', ''), ('id="a"', 'id="missing"'),
            ('parent="1"', 'parent="other"'), ('target="b"', 'target="1"'),
            ('target="b"', ''), ('target="b"', 'target="e"'), ('width="90"', 'width="-1"'),
            ('height="40"', 'height="NaN"'), ('x="-12"', 'x="bad"'),
            ('x="-12"', 'x="1e999"'), ('<mxGeometry relative="1" as="geometry"/>', ''),
        ):
            with self.subTest(new=new), self.assertRaisesRegex(ValueError, "第 2 页"):
                self.check(document(MODEL, MODEL.replace(old, new, 1)))
        cycle = MODEL.replace('parent="1"', 'parent="b"', 1)
        cycle = cycle.replace('parent="1"', 'parent="a"', 1)
        with self.assertRaisesRegex(ValueError, "成环"):
            self.check(cycle)
        with self.assertRaisesRegex(ValueError, "页面 ID"):
            self.check(document(MODEL, MODEL).replace('id="2"', 'id="1"'))

    def test_legacy_documents_and_new_diagram_rules(self):
        free = MODEL.replace('target="b"', '').replace('relative="1" as="geometry"/>',
            'relative="1" as="geometry"><mxPoint x="30" y="80" as="targetPoint"/></mxGeometry>')
        for xml in (
            free, MODEL.replace("html=0", "html=1"), MODEL.replace("用户", "&lt;br&gt;"),
            MODEL.replace('width="90"', 'width="0"'),
            MODEL.replace('vertex="1"', 'vertex="1" style="shape=image;"', 1)
                 .replace("html=0", "locked=1"),
            document(MODEL, MODEL).replace("第 2 页", "第 1 页"),
        ):
            with self.subTest(xml=xml):
                self.check(xml)
                with self.assertRaises(ValueError):
                    self.check(xml, True)

    def test_javascript_id_collisions(self):
        for key in ("fill", "map", "filter", "keys", "entries", "values", "push", "length",
                    "__proto__", "constructor", "toString", "hasOwnProperty"):
            with self.subTest(key=key):
                xml = MODEL.replace('"b"', f'"{key}"')  # 节点及对应 target 一并改名
                self.assertEqual(self.check(xml), 1)
                with self.assertRaisesRegex(ValueError, "原型属性冲突"):
                    self.check(xml, True)
                self.assertEqual(self.check(xml.replace(f'"{key}"', f'"cache-{key}"'), True), 1)

    def test_bad_documents_and_bounds(self):
        dtd = "<!DOCTYPE mxGraphModel>" + MODEL
        for bad in ("<bad", "<mxfile/>", dtd, document(compressed(quote(dtd))),
                    document(""), document("%%%"), document(compressed(quote(MODEL))[:-4]),
                    document(MODEL + MODEL), document(compressed("not XML"))):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.check(bad)
        with patch.object(checker, "FILE_LIMIT", 10), self.assertRaises(ValueError):
            self.check(MODEL)
        page = compressed(quote(MODEL))
        with patch.object(checker, "INFLATE_LIMIT", len(quote(MODEL))):
            self.assertEqual(self.check(document(page)), 1)
            with self.assertRaisesRegex(ValueError, "解压"):
                self.check(document(page, page))

    def test_cli_is_read_only_and_processes_every_file(self):
        self.check(MODEL)
        before = self.path.read_bytes()
        cmd = [sys.executable, checker.__file__, "--strict"]
        self.assertEqual(subprocess.run(cmd + [self.path], capture_output=True).returncode, 0)
        result = subprocess.run(cmd + [self.path.with_suffix(".missing"), self.path],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn(self.path.name, result.stdout)
        self.assertIn(".missing", result.stderr)
        self.assertEqual(self.path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
