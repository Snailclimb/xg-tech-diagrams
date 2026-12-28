"""验证独立的离线构建与网站图集集成，不依赖 ImageMagick 或其他第三方库。"""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET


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


class WebGalleryTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.pop, 0)
        import build_gallery
        self.builder = build_gallery

    def test_web_assets_preserve_original_files_and_search_labels(self):
        emitted = {}
        libraries = self.builder.web_libraries(emitted.__setitem__)
        svg = {item["id"]: item for item in libraries["svg"]}
        drawio = {item["id"]: item for item in libraries["drawio"]}
        self.assertEqual((len(svg), len(drawio)), (24, 7))
        self.assertNotIn("system-overview", svg)
        self.assertEqual(drawio["system-overview"]["groups"], ["架构图"])
        self.assertIn("SSE 推送进度", drawio["system-overview"]["search"])
        self.assertEqual(drawio["quote-paths"]["groups"], ["流程图"])
        self.assertIn("MarketDataService.getQuote", drawio["quote-paths"]["search"])
        self.assertIn("布隆过滤器", svg["bloom-filter-false-positive"]["search"])
        self.assertIn("PUBLISH", svg["redis-pub-sub-delivery"]["search"])
        self.assertIn("event_id", drawio["outbox-event-flow"]["search"])
        self.assertEqual(drawio["order-lifecycle"]["pages"], ["订单状态", "支付确认时序"])
        self.assertEqual(len(drawio["order-diagrams"]["pages"]), 7)
        self.assertIn("ER 图", drawio["order-diagrams"]["groups"])
        for name, item in svg.items():
            self.assertEqual(item["src"], item["download"])
            self.assertEqual(emitted[item["src"]], (ROOT / f"skills/xg-svg/assets/samples/{name}.svg").read_bytes())
        vector_previews = {"system-overview", "quote-paths"}
        for name, item in drawio.items():
            suffix = "svg" if name in vector_previews else "png"
            self.assertEqual(emitted[item["src"]], (ROOT / f"docs/{name}.{suffix}").read_bytes())
            self.assertEqual(emitted[item["download"]], (ROOT / f"skills/xg-drawio/examples/{name}.drawio").read_bytes())
            if name in vector_previews:
                preview = ET.fromstring(emitted[item["src"]])
                source = ET.fromstring(emitted[item["download"]])
                self.assertEqual({c.get("id") for c in source.iter("mxCell")},
                                 {g.get("data-cell-id") for g in preview.iter() if "data-cell-id" in g.attrib})
                self.assertEqual(list(map(int, preview.get("viewBox").split()[2:])),
                                 [item["width"], item["height"]])
        for item in (*svg.values(), *drawio.values()):
            self.assertGreater(min(item["width"], item["height"]), 0)
            for key in ("src", "download"):
                path = item[key]
                digest = hashlib.sha256(emitted[path]).hexdigest()[:16]
                if key == "download" and "pages" in item:
                    self.assertEqual(path, f"examples/{item['id']}-{digest}.drawio.txt")
                else:
                    extension = "png" if "pages" in item and item["id"] not in vector_previews else "svg"
                    self.assertEqual(path, f"images/{item['id']}-{digest}.{extension}")
        for key, name in (("svgLicense", "ASSETS-LICENSE.md"), ("upstreamLicense", "DIAGRAM-DESIGN-LICENSE.txt")):
            self.assertEqual(emitted[libraries[key]], (ROOT / "skills/xg-svg" / name).read_bytes())

    def test_svg_style_choices_match_offline_gallery(self):
        markup = self.builder.web_libraries(lambda *_: None)["stylePicker"]
        skill = ROOT / "skills/xg-svg"
        offline = (skill / "gallery/index.html").read_text(encoding="utf-8")
        self.assertEqual(offline.count(markup), 1)
        self.assertIn(self.builder.read_source("svg-styles.css").rstrip(), offline)
        source = ET.parse(skill / "assets/primitives.svg")
        picker = ET.fromstring(markup)
        self.assertEqual((picker.tag, picker.get("id")), ("details", "svg-styles"))
        self.assertNotIn("open", picker.attrib)
        self.assertEqual(picker.findtext("summary"), "四种画法")
        choices = [("bookshelf", "书架浅色"), ("engineering", "极简工程"),
                   ("structure", "数据结构图解"), ("timeline", "时间轴图解")]
        figures = picker.findall(".//figure")
        self.assertEqual(len(figures), len(choices))
        for figure, (part, name) in zip(figures, choices):
            group = source.find(f'{{*}}g[@id="xg-{part}"]')
            self.assertEqual(figure.find("svg").get("viewBox"), group.get("data-view-box"))
            self.assertEqual(figure.find("svg/g").get("id"), group.get("id"))
            self.assertEqual(figure.findtext("figcaption/strong"), name)
            button = figure.find('figcaption/button[@data-lib="style-copy"]')
            self.assertEqual(button.get("data-call"), f"$xg-svg 用{name}为这段内容配图。")

    def test_drawio_catalog_rejects_unlisted_or_duplicate_ids(self):
        data = json.loads(self.builder.read_source("drawio.json"))
        for bad in (data[:-1], data + [data[0]], [dict(data[0], id="../other"), *data[1:]],
                    [dict(data[0], groups=[]), *data[1:]], [dict(data[0], src="internal"), *data[1:]]):
            with patch.object(self.builder, "read_source", return_value=json.dumps(bad)):
                with self.assertRaises(ValueError):
                    self.builder.web_libraries(lambda name, content: None)

    def test_web_search_pages_and_verification_are_isolated(self):
        import gallery_search as search
        builder = self.builder
        data = builder.load_catalog()
        data["libraries"] = builder.web_libraries(lambda *_: None)
        first = data["styles"][0]["images"][0]
        first["title"] = 'A < B </script> & "C"'
        for style in data["styles"]:
            for pic in style["images"]:
                pic["src"] = pic["original"] = "images/" + Path(pic["src"]).name
        files = {}
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "ownership.json"
            proof = dict(google="g"*43, bing="a"*32, indexnow="d"*48)
            config.write_text(json.dumps(proof))
            pages = dict(search.web_pages(data, files.__setitem__, config))
            self.assertEqual(files[proof["indexnow"] + ".txt"], proof["indexnow"].encode())
            self.assertIn(search.SITE + "sitemap.xml", files["robots.txt"].decode())
            nodes = ET.fromstring(files["sitemap.xml"])
            self.assertEqual(len(nodes), 3)
            for node, (file, page), count in zip(nodes, pages.items(), (54, 24, 7)):
                url = search.SITE + (file if file != "index.html" else "")
                self.assertEqual(node.findtext("{*}loc"), url)
                self.assertIn(f'rel="canonical" href="{url}"', page["meta"])
                for name in ("google-site-verification", "msvalidate.01"):
                    self.assertEqual(name in page["meta"], file == "index.html")
                markup = re.search(r'<script type="application/ld\+json">(.*?)</script>', page["meta"])[1]
                images = json.loads(markup)["@graph"][0]["image"]
                self.assertEqual(len(images), count)
                self.assertEqual(page["cards"].count("<img "), count)
                self.assertEqual([x["contentUrl"] for x in images],
                                 [i.findtext("{*}loc") for i in node.findall("{*}image")])
                self.assertNotIn("</script>", page["cards"])
                self.assertNotIn(proof["indexnow"], page["meta"])
            config.write_text(json.dumps(dict(proof, indexnow="../other")))
            with self.assertRaises(ValueError):
                list(search.web_pages(data, files.__setitem__, config))
            self.assertNotIn("google-site-verification", builder.render(builder.load_catalog()))

    def test_web_only_libraries_are_verified_without_modifying_output(self):
        # Leave out the raster styles here so this exercises the site builder without a codec.
        builder = self.builder
        data = {"styles": [], "topics": []}

        def catalog(html):
            return json.loads(re.search(r'<script[^>]*id="catalog"[^>]*>(.*?)</script>', html, re.S)[1])

        offline = builder.render(data)
        self.assertNotIn("libraries", catalog(offline))
        with tempfile.TemporaryDirectory() as temp, patch("builtins.print"), patch.object(builder, "check_project"), \
                patch.object(builder.shutil, "which", return_value="unused"), \
                patch.object(builder, "load_catalog", side_effect=data.copy):
            site = Path(temp) / "site"
            builder.build(site)
            builder.build(site, verify=True)
            web = (site / "index.html").read_text(encoding="utf-8")
            for name in ("library.css", "svg-styles.css", "image-viewer.js", "library.js"):
                source = builder.read_source(name).rstrip()
                self.assertIn(source, web)
                self.assertNotIn(source, offline)
            payload = catalog(web)
            art = payload["libraries"]["authorArt"]
            original = (ROOT / "gallery-src/author-moon.webp").read_bytes()
            self.assertEqual(art, f"images/author-moon-{hashlib.sha256(original).hexdigest()[:16]}.webp")
            self.assertEqual((site / art).read_bytes(), original)
            self.assertNotIn("me.javaguide.cn", offline)
            self.assertNotIn(art, offline)
            for section in ("svg", "drawio"):
                item = payload["libraries"][section][0]
                path = site / item["download"]
                original = path.read_bytes()
                path.write_bytes(b"changed")
                with self.assertRaises(SystemExit):
                    builder.build(site, verify=True)
                self.assertEqual(path.read_bytes(), b"changed")
                path.write_bytes(original)


if __name__ == "__main__":
    unittest.main()
