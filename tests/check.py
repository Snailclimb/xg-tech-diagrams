"""Offline structure checks for this package. Run from any directory."""
import argparse
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit, urlunsplit

sys.dont_write_bytecode = True
from sample_files import check_sample
from test_examples import check_sources

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build_gallery import offline
from build_svg_gallery import render as svg_gallery
sys.path.insert(0, str(ROOT / "skills/xg-svg/scripts"))
from check_svg import inspect as inspect_svg
REPO = "xg-tech-diagrams"
REPO_URL = urlunsplit(("https", "github.com", f"/Snailclimb/{REPO}", "", ""))
LATEST_RELEASE = REPO_URL + "/releases/latest"
RELEASE_BADGE = urlunsplit(("https", "img.shields.io", f"/github/v/release/Snailclimb/{REPO}", "", ""))
AUTHOR_URL = urlunsplit(("https", "javaguide.cn", "/", "", ""))
PERSONAL_SITE = urlunsplit(("https", "me.javaguide.cn", "/", "", ""))
AUTHOR_ART = "gallery-src/author-moon.webp"
ONLINE = urlunsplit(("https", "draw.javaguide.cn", "/", "", ""))
ART = "skills/xg-tech-diagrams"
GOPHER_CREDITS = {
    "Go Gopher": urlunsplit(("https", "go.dev", "/blog/gopher", "", "")),
    "CC BY 4.0": urlunsplit(("https", "creativecommons.org", "/licenses/by/4.0/", "", "")),
}
DRAW = "skills/xg-drawio"
SVG = "skills/xg-svg"
SVG_NAMES = """uploaded-parts-gap horizontal-and-vertical-sharding rpc-architecture-detail
late-stock-release merge-idempotency order-lock-callback redis-pub-sub-delivery
pipeline-and-agent-decisions voice-subtitle-submit like-events cart-merge promotion-order
receipt-coverage record-snapshot transfer-timeout refund-eligibility bloom-filter-false-positive
attempt-ownership attempt-ownership-check payment-outbox cache-read
array-slice-assignment slice-growth rwmutex-writer""".split()
SVG_SAMPLES = {f"{SVG}/assets/samples/{name}.svg" for name in SVG_NAMES}
README_IMAGES = {
    urlunsplit(("https", "oss.javaguide.cn", f"/github/javaguide/ai/coding/skills/{REPO}-{image}.webp", "", ""))
    for image in (
        "bookshelf-debate-c0caf88433",
        "bookshelf-design-2b1df5d03b",
        "cache-read-drawio-8fa9597674",
        "cache-read-illustration-049ef29050",
        "gallery-db1968031d",
        "order-diagrams-c8dd718983",
        "order-lifecycle-3a699a1b8c",
        "outbox-event-flow-664c281045",
        "payment-retry-flow-ea76fb747b",
    )
}
DRAW_SVG = ("system-overview", "quote-paths")
README_SVGS = {f"docs/{name}.svg" for name in DRAW_SVG} | {"docs/replication-lag.svg", "docs/circular-queue.svg", "docs/inventory-deduplication.svg"}
SVG_DIAGRAMS = SVG_SAMPLES | README_SVGS
DRAW_EDITOR = urlunsplit(("https", "app.diagrams.net", "/", "", ""))
DRAW_EDITOR_DOCS = {"README.md", f"{DRAW}/references/export-and-files.md"}
GALLERY = f"{ART}/gallery/index.html"
TEMPLATE = "gallery-src/index.template.html"
GALLERY_JS = "gallery-src/gallery.js"
README_PREVIEW = f"{ART}/assets/readme/gallery.png"
LOGOS = {f"{ART}/assets/brand/{name}.svg"
         for name in ("logo", "logo-horizontal", "logo-horizontal-dark")}
DIAGRAMS = ("cache-read", "order-lifecycle", "order-diagrams", "outbox-event-flow", "payment-retry-flow")
PREVIEWS = {f"docs/{name}.png" for name in DIAGRAMS}
SPEC_DIAGRAMS = ("outbox-event-flow", "payment-retry-flow")
IDS = """whiteboard engineering editorial duotone-swimlane highlighter-notes flat-cartoon
warm-paper-knowledge pixel-art isometric editorial-collage cream-pixel-comic
technical-cutaway paper-cut-theater data-tickets metro-wayfinding chalkboard
engineering-sketch illustrated-encyclopedia concept-handdrawn scene-handdrawn bookshelf-handdrawn""".split()
EXAMPLES = frozenset(("engineering", "flat-cartoon", "isometric", "editorial-collage",
                      "chalkboard", "engineering-sketch"))
STYLE_SHEETS = {
    "bookshelf-handdrawn": (3200, 3264),
    "concept-handdrawn": (4800, 3264),
    "scene-handdrawn": (3200, 3264),
}
CORE = {"scripts/gallery_search.py", "scripts/build_style_references.sh", "scripts/build_gallery.py", "AGENTS.md", "README.md", "CHANGELOG.md", ".gitignore", "LICENSE",
        TEMPLATE, GALLERY_JS, "gallery-src/gallery.css", "gallery-src/catalog.json", "tests/test_gallery_build.py",
        "tests/sample_files.py", "tests/check.py",
        "tests/cases.md", "tests/invocations.mjs", "tests/test_drawio.py", "tests/test_export.py",
        "tests/test_examples.py", "tests/test_edit_page.py", "tests/test_build_drawio.py"}
for skill in (ART, DRAW, SVG):
    CORE.update(f"{skill}/{file}" for file in ("LICENSE", "SKILL.md", "agents/openai.yaml"))
CORE.update(f"{ART}/{file}" for file in (
    "ASSETS-LICENSE.md", "gallery/index.html", "references/style-catalog.md",
    "references/defaults.md", "references/prompt-contract.md",
    "references/delivery.md", "references/sample-index.md"))
CORE.update(f"{ART}/references/styles/{style}.md" for style in IDS)
CORE.update(f"{ART}/examples/{style}.txt" for style in EXAMPLES)
CORE.update(f"{DRAW}/{file}" for file in (
    "references/export-and-files.md", "references/spec-and-routing.md", "references/style-spec.md",
    "references/use-cases.md", "references/xml-and-layout.md", "scripts/build_drawio.py",
    "scripts/check_drawio.py", "scripts/export_drawio.py", "scripts/edit_page.py"))
CORE.update(f"{DRAW}/examples/{name}.drawio" for name in DIAGRAMS + DRAW_SVG)
CORE.update(f"{DRAW}/examples/{name}.spec.json" for name in SPEC_DIAGRAMS)
CORE.update(LOGOS)
CORE.update(SVG_DIAGRAMS)
CORE.update(("tests/test_svg.py", "tests/test_svg_geometry.py", "scripts/build_svg_gallery.py",
             "gallery-src/svg.template.html", "gallery-src/svg-styles.css"))
CORE.update(f"gallery-src/{name}" for name in ("image-viewer.js", "drawio.json", "library.css", "library.js"))
CORE.update(f"{SVG}/{path}" for path in (
    "ASSETS-LICENSE.md", "DIAGRAM-DESIGN-LICENSE.txt", "gallery/index.html", "references/sample-index.md",
    "references/drawing.md", "references/composition.md", "references/review.md",
    "scripts/check_svg.py", "scripts/geometry.py", "scripts/preview.html",
    "assets/primitives.svg", "references/styles.md"))
TAGS = set("架构设计 执行流程 方案对比 原理讲解 算法推演 数据变化 并发时序 文章封面".split())
LOOKS = set("简洁专业 手绘插画 卡通趣味 立体空间".split())
# Retired sample IDs must never resolve to different pictures.
BOOKSHELF_NUMBERS = (4, 17, 18, 19, 20, 21, 22)
IMAGE_COUNTS = {"whiteboard": 7, "concept-handdrawn": 7, "scene-handdrawn": 6, "bookshelf-handdrawn": len(BOOKSHELF_NUMBERS), "illustrated-encyclopedia": 4,
                "isometric": 3, "flat-cartoon": 2, "engineering": 2,
                "warm-paper-knowledge": 3, "pixel-art": 2}


def sample_names():
    names = set()
    for number, key in enumerate(IDS):
        prefix = "BK" if key == "bookshelf-handdrawn" else chr(65 + number)
        ext = "png" if prefix == "BK" else "webp"
        numbers = BOOKSHELF_NUMBERS if prefix == "BK" else range(1, IMAGE_COUNTS.get(key, 1) + 1)
        for i in numbers:
            names.add(f"{ART}/assets/samples/{prefix}{i:02}.{ext}")
    return names


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def check_content(name):
    body = read(name)
    if name == f"{ART}/ASSETS-LICENSE.md":
        require("Renee French" in body, "Check Go Gopher attribution")
        for title, url in GOPHER_CREDITS.items():
            link = f"[{title}]({url})"
            require(body.count(link) == 1 and "!" + link not in body, f"Check {title} credit link")
            body = body.replace(link, "")
    if name in DRAW_EDITOR_DOCS:
        link = f"[draw.io 在线编辑器]({DRAW_EDITOR})"
        require(body.count(link) == 1 and "!" + link not in body, f"Check editor link in {name}")
        body = body.replace(link, "")
    if name in SVG_DIAGRAMS or name in (f"{SVG}/assets/primitives.svg", f"{SVG}/scripts/check_svg.py"):
        namespace = urlunsplit(("http", "www" + ".w3.org", "/2000/svg", "", ""))
        field = f'xmlns="{namespace}"' if name.endswith(".svg") else f'NS = "{namespace}"'
        require(body.count(field) == 1, f"Check SVG namespace in {name}")
        body = body.replace(field, "")
    if name in LOGOS:
        # The SVG namespace identifies the format. Keep external resources disallowed.
        namespace = urlunsplit(("http", "www" + ".w3.org", "/2000/svg", "", ""))
        svg = ET.fromstring(body)
        require(svg.tag == f"{{{namespace}}}svg" and svg.get("viewBox"), f"Invalid logo: {name}")
        shapes = {f"{{{namespace}}}{tag}" for tag in ("svg", "title", "g", "path", "rect", "circle")}
        require(all(node.tag in shapes and not any(
            key.lower().startswith("on") or key.endswith("href") or "url(" in value.lower()
            for key, value in node.attrib.items()) for node in svg.iter()), f"Check SVG content: {name}")
        body = body.replace(f'xmlns="{namespace}"', "", 1)
    if name == "README.md":
        badge = f'<a href="{LATEST_RELEASE}"><img src="{RELEASE_BADGE}" alt="GitHub 最新正式版"></a>'
        download = f"[下载最新正式版]({LATEST_RELEASE})"
        require(body.count(badge) == 1, "Check latest release badge")
        require(body.count(download) == 1 and "!" + download not in body, "Check latest release link")
        body = body.replace(badge, "").replace(download, "")
        for url in README_IMAGES:
            preview = f'<a href="{url}"><img src="{url}"'
            require(body.count(preview) == 1, f"Check README image: {url}")
            body = body.replace(preview, "").replace(f"]({url})", "]()")
        # Match whole URLs before normalization, including a bare URL at end of line.
        body, count = re.subn(rf"(?<!\S){re.escape(REPO_URL)}(?!\S)", "", body)
        require(count == 1, "Check installation URL")
        body = re.sub(rf"(?<!!)\[JavaGuide\]\({re.escape(AUTHOR_URL)}\)", "JavaGuide", body)
        body = body.replace(f'href="{ONLINE}"', '').replace(f']({ONLINE})', ']()')
        body = re.sub(rf"\]\({re.escape(ONLINE)}#topic-[a-z]+\)", "]()", body)
    if name in (GALLERY, GALLERY_JS):
        public_base = f"const publicGallery='{ONLINE}';"
        require(body.count(public_base) == 1, "Check offline sample share base")
        body = body.replace(public_base, "")
    if name in (GALLERY, TEMPLATE):
        link = f'href="{REPO_URL}" target="_blank" rel="noopener noreferrer"'
        require(body.count(link) == 1, "Check gallery repository link")
        body = body.replace(link, "")
    if name == "gallery-src/library.js":
        link = f'href="{PERSONAL_SITE}" target="_blank" rel="noopener noreferrer"'
        require(body.count(link) == 1, "Check gallery author link")
        body = body.replace(link, "")
    text = unicodedata.normalize("NFKC", unquote(unescape(body)))
    for pattern in (
        r"(?:https?|ftp|oss|s3|gs|file):/{2}|www\.|/(?:Users|home|private|tmp|root)/|~[\\/]|[a-z]:[\\/]",
        r"[\w.+-]+@[\w-]+(?:\.[a-z]{2,})+|(?<!\d)1[3-9]\d{9}(?!\d)",
        r"-{5}BEGIN [A-Z ]*PRIVATE KEY-{5}|(?:sk-|ghp_|github_pat_)[\w-]{20,}|AKIA[A-Z0-9]{16}",
        r"(?:password|api[_-]?key|access[_-]?token|secret)\s*[:=]\s*\S+",
        r"[\x00\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff]",
    ):
        require(not re.search(pattern, text, re.I), f"Check non-portable or private data in {name}")


def check_examples():
    for key in EXAMPLES:
        rule = f"{ART}/references/styles/{key}.md"
        example = f"{ART}/examples/{key}.txt"
        page, prompt = read(rule), read(example)
        require(all(h in page for h in ("## 布局与画法", "## 例题", "## 自检")),
                f"Incomplete style: {key}")
        require("“" in prompt and "”" in prompt and re.search(r"不[^。]*署名", prompt), f"Check example: {key}")
        require(not re.search(r"参考|借鉴|改编自|致谢|灵感|出处|来源|作者|母版|样图|"
                              r"assets/|references/|\.prompt\.|\$xg-tech-diagrams|\]\(|--ar\b",
                              page + prompt, re.I), f"Check self-contained text: {key}")


def check_licenses():
    license_text = read("LICENSE")
    notice = re.search(r"^Copyright \(c\) \d{4} .+$", license_text, re.M)
    require(license_text.startswith("MIT License\n") and notice
            and "Permission is hereby granted" in license_text
            and "THE SOFTWARE IS PROVIDED" in license_text, "Check MIT license and copyright")
    for skill in (ART, DRAW, SVG):
        require(read(f"{skill}/LICENSE") == license_text, f"Inconsistent license in {skill}")
    terms = read(f"{ART}/ASSETS-LICENSE.md")
    require(notice[0] in terms.splitlines() and "assets/samples/" in terms
            and f"{len(sample_names())} 张" in terms and "(references/sample-index.md)" in terms,
            "Check sample license, attribution and covered images")
    require("(LICENSE)" in read("README.md") and f"({ART}/ASSETS-LICENSE.md)" in read("README.md")
            and 'href="../ASSETS-LICENSE.md"' in read(GALLERY),
            "Missing license links")
    svg_terms = read(f"{SVG}/ASSETS-LICENSE.md")
    require(f"{len(SVG_SAMPLES)} 张" in svg_terms and "(DIAGRAM-DESIGN-LICENSE.txt)" in svg_terms
            and f"({SVG}/ASSETS-LICENSE.md)" in read("README.md"), "Check SVG sample credits")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []
        self.in_catalog = False
        self.catalog = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.in_catalog = (tag == "script" and attrs.get("id") == "catalog"
                           and attrs.get("type") == "application/json")
        if "id" in attrs:
            require(attrs["id"] not in self.ids, f"Duplicate id {attrs['id']}")
            self.ids.add(attrs["id"])
        for field in ("src", "href"):
            if field in attrs:
                self.links.append(attrs[field])
        if "srcset" in attrs:
            for candidate in attrs["srcset"].split(","):
                require(candidate.strip(), "Empty image candidate")
                self.links.append(candidate.split()[0])

    def handle_data(self, data):
        if self.in_catalog:
            self.catalog = json.loads(data)
            self.in_catalog = False


def has_preview(entry):
    lines = entry.get("preview")
    return isinstance(lines, list) and len(lines) == 2 and all(isinstance(s, str) and s.strip() for s in lines)


def check_gallery(catalog, rows):
    """Validate the same inline data that drives the offline gallery."""
    require(catalog, "Missing gallery catalog")
    styles = {s["id"]: s for s in catalog["styles"]}
    require(set(styles) == set(IDS) and len(catalog["styles"]) == len(IDS), "Gallery IDs")
    priority = catalog["searchPriority"]
    require(len(priority) == len(set(priority)) and set(priority) <= set(styles), "Search priority")
    common = catalog["common"]
    require(len(common) == len(set(common)) == 8 and set(common) <= set(styles), "Common styles")
    require(common[:3] == ["bookshelf-handdrawn", "concept-handdrawn", "scene-handdrawn"],
            "Keep the three hand-drawn styles together at the top of the gallery")
    topic_samples = set()
    index = re.findall(
        r"^\| (\w+) \| \[([^]]+)\]\(styles/([^)]*)\) \| \[([^]]+)\]\(([^)]+)\) \|$",
        read(f"{ART}/references/sample-index.md"), re.M)
    samples_by_id = {sid: (style, rule, title, path) for sid, style, rule, title, path in index}
    require(len(index) == len(samples_by_id), "Duplicate sample ID in index")
    seen = set()
    urls = []
    for code, key, label, dest in rows:
        style = styles[key]
        title = label.split(" `")[0]
        require(style["code"] == code and style["name"] == title, f"Gallery label: {key}")
        require(style["rule"] == "../references/styles/" + dest, f"Gallery rule: {key}")
        urls.append(style["rule"])
        if key in STYLE_SHEETS:
            sheet = f"../assets/style-references/{key}.png"
            require(style.get("styleSheet") == sheet, f"Missing style sheet: {key}")
            require(f"({sheet.replace('../', '../../')})" in read(f"{ART}/references/styles/{key}.md"),
                    f"Style page does not link to its default sheet: {key}")
            urls.append(sheet)
        else:
            require("styleSheet" not in style, f"Unexpected style sheet: {key}")
        require(style["tags"] and set(style["tags"]) <= TAGS
                and style["looks"] and set(style["looks"]) <= LOOKS, f"Filters: {key}")
        require(all(style.get(k) for k in ("brief", "limit", "keywords", "density", "fit")),
                f"Missing search or comparison data: {key}")
        require(re.fullmatch(r"#[a-fA-F0-9]{6}", style.get("paper", "#f3f4f1")), f"Paper color: {key}")
        images = style["images"]
        if key in EXAMPLES:
            require(style.get("example") == f"../examples/{key}.txt", f"Check example: {key}")
            urls.append(style["example"])
        else:
            require("example" not in style, f"Unexpected example: {key}")
        require(len(images) == len({i["src"] for i in images}) == IMAGE_COUNTS.get(key, 1),
                f"Missing or duplicate gallery images: {key}")
        for image in images:
            src = image["src"]
            sid = image.get("sampleId", "")
            prefix = "BK" if code == "独立" else code
            require(re.fullmatch(prefix + r"[0-9]{2}", sid) and sid not in seen,
                    f"Missing, invalid or duplicate sample ID: {sid} ({src})")
            seen.add(sid)
            require(isinstance(image.get("scenes"), list) and set(image["scenes"]) <= set(style["tags"]),
                    f"Check sample scenes: {sid}")
            require(samples_by_id.get(sid) == (style["name"], dest, image["title"], src),
                    f"Sample ID does not resolve to the gallery reference: {sid}")
            require(src == f"../assets/samples/{sid}" + (".png" if prefix == "BK" else ".webp"),
                    f"Unexpected sample path: {sid}")
            require(image["original"] == src and "prompt" not in image, f"Extra assets: {sid}")
            require(all(isinstance(image.get(k), str) and image[k].strip()
                        for k in ("focus", "caution")), f"Missing reading notes: {src}")
            require(image.get("referenceOnly", False) is (sid in {"R02", "R03", "R04"}),
                    f"Check secondary example status: {src}")
            require(all(type(image[k]) is int and image[k] > 0 for k in ("width", "height"))
                    and image["alt"].strip() and image["title"].strip(), f"Image metadata: {src}")
            check_sample(ROOT / ART / src[3:], image["width"], image["height"])
            urls.append(src)

    scene_style = styles["scene-handdrawn"]
    require([im["sampleId"] for im in scene_style["images"]] == [f"T{i:02}" for i in range(1, 7)]
            and all(has_preview(image) and image.get("fit") for image in scene_style["images"]),
            "Review scene sample order, reading previews and sample guidance")
    require(seen == set(samples_by_id), "Orphaned sample IDs in index")
    for path in ("README.md", f"{ART}/references/style-catalog.md"):
        require(f"{len(seen)} 张样图" in read(path), f"Stale gallery count: {path}")
    rankings = catalog["recommended"]
    require(set(rankings) == TAGS, "Missing content recommendations")
    for tag, keys in rankings.items():
        require(keys and len(set(keys)) == len(keys)
                and all(k in styles and tag in styles[k]["tags"] for k in keys),
                f"Unrelated recommendation: {tag}")

    groups = []
    for topic in catalog["topics"]:
        require(has_preview(topic), f"Missing topic preview: {topic['id']}")
        require(all(topic.get(field, "").strip() for field in ("title", "note", "keywords")),
                f"Missing topic guidance: {topic['id']}")
        samples = {}
        for key, index in topic["items"]:
            require(key in styles and key not in samples and type(index) is int
                    and 0 <= index < len(styles[key]["images"]), f"Topic item: {key} {index}")
            sample = styles[key]["images"][index]
            samples[key] = sample["sampleId"]
            require(sample.get("fit") and samples[key] not in topic_samples, f"Check topic sample {samples[key]}")
            topic_samples.add(samples[key])
        groups.append(samples)
    for style in styles.values():
        for sample in style["images"]:
            require(has_preview(sample) if sample["sampleId"] not in topic_samples else "preview" not in sample,
                    f"Check body preview for {sample['sampleId']}")
    expected = [
        {"engineering": "B01", "flat-cartoon": "F01", "warm-paper-knowledge": "G01",
         "pixel-art": "H01", "isometric": "I01",
         "illustrated-encyclopedia": "R03"},
        {"technical-cutaway": "L01", "paper-cut-theater": "M01",
         "isometric": "I02",
         "illustrated-encyclopedia": "R04", "pixel-art": "H02", "warm-paper-knowledge": "G02"},
        {"cream-pixel-comic": "K01", "illustrated-encyclopedia": "R02",
         "flat-cartoon": "F02", "isometric": "I03",
         "warm-paper-knowledge": "G03", "engineering": "B02"},
    ]
    rows_by_topic = {key: int(n) for key, n in re.findall(
        r"#topic-([a-z]+)\).*?对比 (\d+) 种画法", read("README.md"))}
    for topic, group in zip(catalog["topics"], groups):
        require(rows_by_topic.get(topic["id"]) == len(group), f"Stale topic count: {topic['id']}")
    topic_ids = [t["id"] for t in catalog["topics"]]
    require(topic_ids == ["workflow", "cache", "tools"] and groups == expected,
            "Topic examples do not match")
    require(Path(styles["illustrated-encyclopedia"]["images"][0]["src"]).stem == "R01",
            "Lost the default encyclopedia master")
    return urls


def check_links(files, rows):
    anchors, refs = {}, []
    for name in sorted(files):
        # Template links are relative to the rendered Skill page, checked below.
        if name in (TEMPLATE, "gallery-src/svg.template.html") or not name.endswith((".md", ".html")):
            continue
        body = read(name)
        if name.endswith(".md"):
            # XML examples in separate code blocks can legitimately reuse cell IDs.
            body = re.sub(r"^```.*?^```\s*$", "", body, flags=re.M | re.S)
        parser = Links()
        parser.feed(body)
        anchors[name] = parser.ids
        urls = parser.links
        if name.endswith(".md"):
            urls.extend(re.findall(r'\]\(([^)\s]+)\)', body))
        if name == GALLERY:
            urls.extend(check_gallery(parser.catalog, rows))
            anchors[name].update(IDS)
            anchors[name].update("topic-" + t["id"] for t in parser.catalog["topics"])
        refs.extend((name, url) for url in urls)
    for name, url in refs:
        if name == f"{ART}/ASSETS-LICENSE.md" and url in GOPHER_CREDITS.values():
            continue
        if name in DRAW_EDITOR_DOCS and url == DRAW_EDITOR:
            continue
        if name == GALLERY and url == REPO_URL:
            continue
        if name == "README.md" and (url in README_IMAGES or url in (AUTHOR_URL, ONLINE, LATEST_RELEASE, RELEASE_BADGE)):
            continue
        if name == "README.md" and url.startswith(ONLINE + "#"):
            require(urlsplit(url).fragment in anchors[GALLERY], f"Unknown online anchor: {url}")
            continue
        parts = urlsplit(url)
        require(not parts.scheme and not parts.netloc and not url.startswith("/"),
                f"Non-portable URL in {name}: {url}")
        src = ROOT / name
        path = src.parent / unquote(parts.path) if parts.path else src
        target = path.resolve().relative_to(ROOT).as_posix()
        require(target in files, f"Missing target in {name}: {target}")
        if name.startswith("skills/"):
            skill = "/".join(name.split("/")[:2])
            require(target.startswith(skill + "/"), f"Link outside standalone skill in {name}: {url}")
        if parts.fragment:
            require(unquote(parts.fragment) in anchors.get(target, set()),
                    f"Missing anchor in {name}: {url}")
    return len(refs)


def inventory(folder):
    # Never descend into developer settings, Git metadata or linked directories.
    for path in folder.iterdir():
        if path == ROOT / ".git":
            continue
        require(not path.is_symlink(), f"Symlink in package: {path.name}")
        if path.is_dir():
            if path.name == ".local" and folder in (ROOT, ROOT / ART, ROOT / DRAW, ROOT / SVG):
                continue
            if path.name != "__pycache__":
                yield from inventory(path)
        elif path.name != ".DS_Store":
            require(path.is_file(), f"Not a regular file: {path.name}")
            yield path.relative_to(ROOT).as_posix()


def check_skills():
    calls = {}
    for skill in (ART, DRAW, SVG):
        header = read(f"{skill}/SKILL.md").split("---\n", 2)
        require(len(header) == 3 and not header[0] and header[2].strip(),
                f"Check entry point in {skill}")
        fields = dict(line.split(": ", 1) for line in header[1].splitlines())
        require(fields["name"] == Path(skill).name and fields["description"].strip(' "'),
                f"Skill name or description in {skill}")
        ui = read(f"{skill}/agents/openai.yaml")
        for key in ("display_name", "short_description", "default_prompt"):
            require(re.search(rf'^  {key}: "[^"\n]+"$', ui, re.M), f"Check {key} in {skill}")
        calls[skill] = "$" + fields["name"]
        prompt = re.search(r'^  default_prompt: "(.+)"$', ui, re.M)
        require(calls[skill] in prompt[1]
                and set(re.findall(r"\$[a-z]+(?:-[a-z]+)+", ui)) == {calls[skill]},
                f"Check invocation in {skill}")
    require('display_name: "中文技术配图"' in read(f"{ART}/agents/openai.yaml"),
            "Unexpected display name")
    for path in ("README.md", GALLERY, "tests/invocations.mjs"):
        expected = set(calls.values()) if path == "README.md" else {calls[ART]}
        require(set(re.findall(r"\$[a-z]+(?:-[a-z]+)+", read(path))) == expected,
                f"Check skill calls in {path}")


def check():
    offline(check=True)
    require(read(f"{SVG}/gallery/index.html") == svg_gallery(), "Run scripts/build_svg_gallery.py")
    files = set(inventory(ROOT))
    sheets = {f"{ART}/assets/style-references/{key}.png": dims for key, dims in STYLE_SHEETS.items()}
    expected = CORE | sample_names() | {README_PREVIEW, AUTHOR_ART} | PREVIEWS | set(sheets)
    require(files == expected, f"Review package file list: {expected ^ files}")
    inspect_svg(ROOT / SVG / "assets/primitives.svg")
    for name in SVG_DIAGRAMS:
        root, _, _ = inspect_svg(ROOT / name)
        require(root.find('.//*[@data-text-role="key"]') is not None, f"Mark a key reading in {name}")
    for name, dimensions in sheets.items():
        check_sample(ROOT / name, *dimensions)
    check_sample(ROOT / README_PREVIEW, 3262, 1436)
    check_sample(ROOT / AUTHOR_ART, 1585, 992)
    for name in PREVIEWS:
        check_sample(ROOT / name, drawio_preview=True)
    for name in CORE:
        check_content(name)
    latest = re.search(r"^## (v\d+\.\d+\.\d+ · \d{4}-\d{2}-\d{2})$", read("CHANGELOG.md"), re.M)
    readme = read("README.md")
    for name in README_SVGS:
        require(f'src="{name}"' in readme and f'href="{name}"' in readme,
                f"Check README preview and link: {name}")
    require(latest and f"### {latest[1]}" in readme.splitlines()
            and "](CHANGELOG.md)" in readme, "Check latest version and changelog link")
    defaults = read(f"{ART}/references/defaults.md")
    require("默认使用 `engineering`" in defaults and "不开启署名" in defaults,
            "Review packaged defaults")
    ignore = set(read(".gitignore").splitlines())
    require(".local/" in ignore or {"/.local/", "/skills/*/.local/"} <= ignore,
            "Missing private directory exclusion")
    check_licenses()
    check_examples()
    check_sources()
    check_skills()
    for path in ("SKILL.md", "agents/openai.yaml", "references/delivery.md",
                 "references/defaults.md", "references/prompt-contract.md",
                 "gallery/index.html"):
        require(not re.search(r"gpt[ -]img2", read(f"{ART}/{path}"), re.I), f"Old model binding in {path}")
    gallery = read(GALLERY)
    require('id="targetModel"' in gallery and 'id="promptOnly"' in gallery
            and all(f'id="{control}"' in gallery for control in
                    ("master", "signature", "signText", "signForm", "markButton")),
            "Check gallery invocation and model controls")
    examples = [line for line in read(f"{ART}/references/prompt-contract.md").splitlines()
                if line.startswith("> ")]
    require(len(examples) >= 2 and not any(re.search(
        r"\$[a-z-]+|assets/|references/|参考附图|--ar\b", line) for line in examples),
        "Drawing prompts should be self-contained")
    rows = re.findall(r'^\| (\S+) \| <a id="([^"]+)"></a>\[([^\]]+)\]\(styles/([^)]+)\)',
                      read(f"{ART}/references/style-catalog.md"), re.M)
    require([r[1] for r in rows] == IDS, "Unexpected style list or order")
    for index, (code, style, title, dest) in enumerate(rows):
        require(code == ("独立" if style == "bookshelf-handdrawn" else chr(65 + index)),
                f"Changed shortcut for {style}")
        require(dest == style + ".md" and title.endswith(f"`{style}`"),
                f"Misrouted {style}")
        page = read(f"{ART}/references/styles/{dest}").splitlines()
        require(page[0] == "# " + title.replace(" `", " · ").rstrip("`")
                and any(line.strip() for line in page[1:]), f"Check style page {dest}")
    print(f"{len(files)} files, 3 skills, {len(IDS)} styles, {len(sample_names())} art + {len(SVG_SAMPLES)} SVG samples, "
          f"{check_links(files, rows)} links OK")
    return expected


def package(output, files):
    output = output.expanduser().resolve()
    require(ROOT not in output.parents and output.suffix == ".zip", "Choose a ZIP outside the repo")
    with zipfile.ZipFile(output, "x") as archive:
        for name in sorted(files):
            info = zipfile.ZipInfo(f"{REPO}/{name}")
            info.create_system = 0
            info.external_attr = 0x20
            archive.writestr(info, (ROOT / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    print(f"Wrote {output.name} from checked files only")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, metavar="ZIP", help="write a new archive outside the repo")
    args = parser.parse_args()
    checked = check()
    if args.pack:
        package(args.pack, checked)
