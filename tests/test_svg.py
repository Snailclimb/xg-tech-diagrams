"""End-to-end checks on an isolated copy of the SVG skill."""
from html import unescape
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urljoin
import xml.etree.ElementTree as ET

SOURCE = Path(__file__).resolve().parents[1] / "skills/xg-svg"


class SVGTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.skill = self.base / "独立 安装"
        shutil.copytree(SOURCE, self.skill)
        self.sample = self.skill / "assets/samples/cart-merge.svg"

    def run_check(self, *args):
        return subprocess.run([sys.executable, self.skill / "scripts/check_svg.py", *args],
                              capture_output=True, text=True, cwd=self.base)

    def test_all_samples(self):
        samples = sorted(self.sample.parent.glob("*.svg"))
        self.assertEqual(25, len(samples))
        result = self.run_check(*samples, "--strict-geometry")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_primitives_match_style_index(self):
        src = self.skill / "assets/primitives.svg"
        result = self.run_check(src)
        self.assertEqual(result.returncode, 0, result.stderr)
        doc = (self.skill / "references/styles.md").read_text(encoding="utf-8")
        groups = ET.parse(src).getroot().findall('./*[@data-view-box]')
        parts = [item.get("id") for group in groups for item in group.findall('./*[@id]')]
        self.assertEqual(len(groups), 4)
        self.assertEqual(len(set(parts)), 23)
        for group in groups:
            self.assertIn(f'`{group.get("id")}`', doc)
        for part in parts:
            self.assertIn(f'`{part.removeprefix("xg-")}`', doc)

    def test_preview_gives_headless_font_target(self):
        src = self.base / "headline.svg"
        tree = ET.parse(self.sample)
        tree.getroot().set("viewBox", "0 0 1020 560")
        tree.write(src, encoding="utf-8")
        result = self.run_check(src, "--preview", "sizes.html", "--width", "680", "320", "480")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("320 px", result.stdout)
        self.assertIn("39 个画布单位", result.stdout)

    def test_gallery_indexes_nested_labels(self):
        sys.path.insert(0, str(SOURCE.parents[1] / "scripts"))
        self.addCleanup(sys.path.pop, 0)
        from build_svg_gallery import svg_text
        root = ET.fromstring('<svg><title>库存</title><style>ignore</style>'
                             '<text>商品<tspan>42</tspan> &amp; 价格</text></svg>')
        self.assertEqual(svg_text(root), '库存 商品42 & 价格')

    def test_cache_read_paths(self):
        root = ET.parse(self.sample.with_name("cache-read.svg")).getroot()
        for branch, expected in (("miss", ["request", "reply", "request", "reply", "request"]),
                                 ("hit", ["request", "reply"])):
            section = root.find(f'.//*[@id="cache-read-{branch}"]')
            arrows = section.findall('.//*[@marker-end]')
            self.assertEqual([a.get("marker-end") for a in arrows],
                             [f"url(#cache-read-{kind})" for kind in expected])
            self.assertIn("89 元", "".join(section.itertext()))

    def test_reject_invalid(self):
        sample = self.sample.read_text(encoding="utf-8")
        bad = self.base / "bad.svg"
        for extra in ('<script/>', '<image/>', '<use href="#missing"/>', '<use href="other"/>',
                      '<g id="cart-merge-title"/>', '<g onclick="test"/>', '<path fill="url(other)"/>',
                      r'<path style="fill:u\72 l(other)"/>', '<style>@import "other";</style>'):
            bad.write_text(sample.replace("</svg>", extra + "</svg>"), encoding="utf-8")
            result = self.run_check(self.sample, bad, "--preview", "out.html")
            self.assertNotEqual(result.returncode, 0, extra)
            self.assertFalse((self.base / "out.html").exists())
        for text in ("<svg>", sample.replace("viewBox", "box"), sample.replace("aria-labelledby", "label"),
                     sample.replace("0 0 520 396", "0 0 NaN 396")):
            bad.write_text(text, encoding="utf-8")
            self.assertNotEqual(self.run_check(bad).returncode, 0)

    def test_label_and_metadata_are_not_styles(self):
        src = self.base / "labels.svg"
        sample = self.sample.read_text(encoding="utf-8")
        extra = r'<g aria-label="dir\name" data-note="url(example)"/>'
        src.write_text(sample.replace("</svg>", extra + "</svg>"), encoding="utf-8")
        result = self.run_check(src)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_proof_size_xlink_and_text_roles(self):
        src = self.base / "size.svg"
        original = self.sample.with_name("payment-outbox.svg").read_text(encoding="utf-8")
        ns = ET.fromstring(original).tag[1:].split("}")[0]
        xlink = urljoin(ns, "/1999/xlink")
        style = "color:#235;width:500px!important;height:533px;max-width:280px"
        sample = original.replace("<svg ", f'<svg xmlns:xlink="{xlink}" style="{style}" ', 1)
        sample = sample.replace("<use href=", "<use xlink:href=")
        extra = ('<text id="test-condition" data-text-role="key" transform="scale(0.75)">条件'
                 '<tspan data-text-role="aux" font-size="9">注</tspan></text>')
        sample = sample.replace("</svg>", extra + "</svg>")
        src.write_text(sample, encoding="utf-8")
        path = self.base / "proof.html"
        result = self.run_check(src, "--preview", path, "--width", "480", "320")
        self.assertEqual(result.returncode, 0, result.stderr)
        page = path.read_text(encoding="utf-8")
        proofs = re.findall(r'srcdoc="([^"]+)"', page)
        self.assertEqual(len(proofs), 2)
        for frame in proofs:
            markup = unescape(frame)
            self.assertIn('xlink:href="#d-09-event-envelope"', markup)
            svg = ET.fromstring(markup[markup.index("<svg "):])
            sizing = svg.get("style")
            self.assertTrue(sizing.startswith(style + ";"))
            for rule in ("width:100%!important", "height:100%!important", "max-width:none!important"):
                self.assertEqual(sizing.split(";").count(rule), 1)
            self.assertEqual(svg.find('.//*[@id="test-condition"][@data-text-role="key"]').get("transform"), "scale(0.75)")
            self.assertEqual(svg.find('.//*[@data-text-role="aux"]').get("font-size"), "9")
        self.assertEqual(src.read_text(encoding="utf-8"), sample)

    def test_preview_no_clobber(self):
        path = self.base / "预览.html"
        src = self.base / "A & B.svg"
        shutil.copy(self.sample, src)
        result = self.run_check(src, "--preview", path, "--width", "600", "360")
        self.assertEqual(result.returncode, 0, result.stderr)
        page = path.read_text(encoding="utf-8")
        self.assertIn("A &amp; B.svg", page)
        self.assertEqual(page.count("<iframe "), 2)
        self.assertIn('width="600"', page)
        self.assertIn('width="360"', page)
        self.assertNotEqual(self.run_check(src, "--preview", path).returncode, 0)
        self.assertEqual(page, path.read_text(encoding="utf-8"))
        self.assertEqual(src.read_bytes(), self.sample.read_bytes())
