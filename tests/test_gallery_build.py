"""在独立临时目录验证离线图鉴构建，不依赖样图、网站工具或第三方库。"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = Path("scripts/build_gallery.py")
PAGE = Path("skills/xg-tech-diagrams/gallery/index.html")


class OfflineGalleryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "离线 图鉴"
        self.src = self.root / "gallery-src"
        self.page = self.root / PAGE
        names = ("index.template.html", "gallery.css", "gallery.js", "catalog.json")
        for path in [SCRIPT, PAGE, *(Path("gallery-src") / name for name in names)]:
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, self.root / path)

    def cli(self, flag, *, ok=True):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), flag], cwd=self.root,
                                env={**os.environ, "PATH": ""}, capture_output=True, timeout=15)
        self.assertEqual(result.returncode == 0, ok, result.stderr or result.stdout)

    def test_missing_page_and_reproducible_build(self):
        self.page.unlink()
        self.cli("--check-offline", ok=False)
        self.assertFalse(self.page.exists())
        self.cli("--offline")
        self.assertEqual(self.page.read_text(encoding="utf-8"), (ROOT / PAGE).read_text(encoding="utf-8"))
        first = self.page.read_bytes()
        self.cli("--offline")
        self.assertEqual(self.page.read_bytes(), first)
        modified = self.page.stat().st_mtime_ns
        self.cli("--check-offline")
        self.assertEqual(self.page.stat().st_mtime_ns, modified)

    def test_all_sources_and_catalog_escaping(self):
        for name, extra in (("index.template.html", "<!-- template changed -->"),
                            ("gallery.css", "/* css changed */"), ("gallery.js", "// js changed"),
                            ("catalog.json", "</script><script>目录</script>")):
            with self.subTest(source=name):
                path = self.src / name
                source = path.read_text(encoding="utf-8")
                if name == "catalog.json":
                    data = json.loads(source)
                    data["styles"][0]["images"][0]["alt"] = extra
                    source = json.dumps(data, ensure_ascii=False)
                else:
                    source += "\n" + extra + "\n"
                path.write_text(source, encoding="utf-8")
                old = self.page.read_bytes()
                self.cli("--check-offline", ok=False)
                self.assertEqual(self.page.read_bytes(), old)
                self.cli("--offline")
                html = self.page.read_text(encoding="utf-8")
                if name == "catalog.json":
                    self.assertNotIn(extra, html)
                    catalog = re.search(r'<script[^>]*id="catalog"[^>]*>(.*?)</script>', html, re.S)
                    self.assertEqual(json.loads(catalog[1])["styles"][0]["images"][0]["alt"], extra)
                else:
                    self.assertIn(extra, html)
                self.cli("--check-offline")

    def test_invalid_source_preserves_last_good_page(self):
        old = self.page.read_bytes()
        for name, extra in (("index.template.html", "{{GALLERY_CSS}}"),
                            ("gallery.js", "</script>"), ("gallery.css", "</style>"),
                            ("catalog.json", "{")):
            with self.subTest(source=name):
                path = self.src / name
                original = path.read_bytes()
                path.write_bytes(original + extra.encode())
                self.cli("--offline", ok=False)
                self.assertEqual(self.page.read_bytes(), old)
                path.write_bytes(original)

    def test_topic_follows_sample_id_when_pictures_move(self):
        path = self.src / "catalog.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        for style in data["styles"]:
            style["images"].reverse()
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.cli("--offline")
        html = self.page.read_text(encoding="utf-8")
        rendered = json.loads(re.search(r'<script[^>]*id="catalog"[^>]*>(.*?)</script>', html, re.S)[1])
        styles = {s["id"]: s for s in rendered["styles"]}
        for topic, compiled in zip(data["topics"], rendered["topics"]):
            ids = [styles[key]["images"][i]["sampleId"] for key, i in compiled["items"]]
            self.assertEqual(ids, topic["samples"])
        data["topics"][0]["samples"][0] = "missing"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        self.cli("--offline", ok=False)
        self.assertEqual(self.page.read_text(encoding="utf-8"), html)


if __name__ == "__main__":
    unittest.main()
