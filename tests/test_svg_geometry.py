"""Exercise geometric advisories and standalone CLI behavior without a browser."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

SKILL = Path(__file__).resolve().parents[1] / "skills/xg-svg"
sys.path.insert(0, str(SKILL / "scripts"))
try:
    from check_svg import NS
    from geometry import check_geometry
finally:
    sys.path.pop(0)


def document(content):
    return f"""<svg xmlns="{NS}" viewBox="0 0 1040 556" role="img" aria-labelledby="t d">
    <title id="t">主从复制</title><desc id="d">写入和读取</desc>
    <defs><marker id="arrow"><path d="M0 0L8 4L0 8Z"/></marker></defs>
    <text x="5" y="22">读到 80 元</text>{content}</svg>"""


def check(content):
    issues, notes, _ = check_geometry(ET.fromstring(document(content)))
    return issues, notes


class GeometryTests(unittest.TestCase):
    def test_crossings_and_disjoint_subpaths(self):
        paths = """
        <g marker-end="url(#arrow)">
          <path id="copy" d="M557 212 828 398"/>
          <path id="read" d="m170,318h598"/>
          <line id="reply" x1="770" y1="358" x2="172" y2="358"/>
        </g>
        <path d="M200 0v400"/>
        <path d="M600 0v400" data-connector="false" marker-end="url(#arrow)"/>
        <path d="M300 0v20M300 380v20" data-connector="true"/>"""
        findings, notes = check(paths)
        self.assertFalse(notes)
        self.assertEqual(len(findings), 2)
        self.assertIn("copy 与 read 在 (711.4, 318.0) 相交", findings[0])
        self.assertIn("copy 与 reply 在 (769.7, 358.0) 相交", findings[1])

    def test_shared_run_and_node(self):
        paths = """
        <rect x="90" y="170" width="390" height="32" stroke="#ccc" id="replica"/>
        <polyline points="221 132,221 152 479 152 479 163" style="marker-end:url(#arrow)"/>
        <path id="write" d="M220 222V136" marker-start="url(#arrow)"/>"""
        findings, _ = check(paths)
        self.assertEqual(len(findings), 2)
        self.assertIn("write 穿过矩形 replica", findings[0])
        self.assertIn("重合约 16.0", findings[1])
        self.assertFalse(check(paths.replace("M220 222V136", "M200 120V60"))[0])

    def test_nested_transforms_and_ports(self):
        # The source maps to [0,20] × [0,20] and target to [80,100] × [0,20].
        content = """
        <g transform="translate(10 10) scale(2)">
          <rect id="src" x="-5" y="-5" width="10" height="10"/>
          <rect id="dst" transform="matrix(1 0 0 1 35 -5)" width="10" height="10"/>
          <rect data-node="true" id="block" x="15" y="-4" width="6" height="8"/>
          <path data-from="src" data-to="dst" transform="rotate(-90 5 0)" d="M5 0v30"/>
        </g>"""
        issues, _ = check(content)
        self.assertEqual(len(issues), 1)
        self.assertIn("穿过矩形 block", issues[0])
        hidden = content.replace('data-node="true"', 'data-node="false"')
        self.assertEqual(check(hidden), ([], []))
        self.assertIn("终点偏离 dst 边界 12.0", check(hidden.replace("v30", "v24"))[0][0])
        self.assertIn("未找到矩形 other", check(hidden.replace('data-from="src"', 'data-from="other"'))[0][0])

    def test_ignore_joins_tiny_overlaps_and_nonconnectors(self):
        content = """
        <g marker-end="url(#arrow)">
          <path d="M0 80 H90"/>
          <path d="M88 80 H120 V90"/>
          <path d="M0 10 V80"/>
          <path d="M45 0 V130" display="none"/>
        </g>
        <rect width="500" height="400" stroke="#abc"/>
        <rect data-node="false" x="20" y="4" width="60" height="100" stroke="#abc"/>
        <line x1="20" y1="40" x2="20" y2="140"/>
        <defs><path d="M12 0V160" marker-end="url(#arrow)"/></defs>"""
        self.assertEqual(check(content), ([], []))

    def test_curves_do_not_invent_intersections(self):
        findings, notes = check("""
        <g marker-end="url(#arrow)">
          <path d="M10 50q40 -80 80 0h100"/>
          <path d="M50 40V60"/>
          <path d="M115 40V60"/>
          <path d="M4 4L-" />
        </g>""")
        self.assertEqual(len(findings), 1)
        self.assertIn("(115.0, 50.0)", findings[0])
        self.assertIn("曲线段仅跟踪端点", notes)
        self.assertTrue(any("跳过" in message for message in notes))

    def test_hand_drawn_arrow_is_measured_at_its_tip(self):
        content = """
        <rect id="dest" x="90" y="0" width="20" height="50"/>
        <path data-connector="true" data-to="dest" d="M10 20H90m-7-5 7 5-7 5"/>
        <path data-connector="true" d="M85 12V18"/>
        <path data-connector="true" d="M1 60H20M25 55L30 60L35 55"/>
        <path data-connector="true" d="M70 50V60M65 60H70H75"/>"""
        # The vertical line meets only one wing. Keep the separate V and T junction.
        self.assertEqual(check_geometry(ET.fromstring(document(content))), ([], [], 8))

    def test_strict_is_opt_in_and_still_writes_proof(self):
        with tempfile.TemporaryDirectory() as folder:
            directory = Path(folder)
            shutil.copytree(SKILL / "scripts", directory / "scripts")
            (directory / "试画.svg").write_text(document("""
            <path id="write" data-connector="true" d="M0 0L100 100"/>
            <path data-connector="true" d="M100 0L0 100"/>"""), encoding="utf-8")
            cmd = [sys.executable, "-B", "scripts/check_svg.py", "试画.svg"]
            for strict in (False, True):
                extra = ["--strict-geometry", "--preview", "proof.html"] if strict else []
                result = subprocess.run(cmd + extra, cwd=directory, capture_output=True, text=True)
                self.assertEqual(result.returncode, int(strict), result.stderr)
                self.assertIn("通过结构检查", result.stdout)
                self.assertIn("识别 2 段", result.stdout)
                self.assertIn("相交", result.stderr)
            self.assertTrue((directory / "proof.html").is_file())


if __name__ == "__main__":
    unittest.main()
