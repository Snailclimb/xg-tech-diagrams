"""Offline structure checks for this package. Run from any directory."""
import argparse
import json
import re
import sys
import unicodedata
import zipfile
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit, urlunsplit

sys.dont_write_bytecode = True
from sample_files import check_sample

ROOT = Path(__file__).resolve().parents[1]
SKILL_NAME = "xg-tech-diagrams"
REPO_URL = urlunsplit(("https", "github.com", f"/Snailclimb/{SKILL_NAME}", "", ""))
README_PREVIEW = "assets/readme/gallery.png"
IDS = """whiteboard engineering editorial duotone-swimlane highlighter-notes flat-cartoon
warm-paper-knowledge pixel-art isometric editorial-collage cream-pixel-comic
technical-cutaway paper-cut-theater data-tickets metro-wayfinding chalkboard
engineering-sketch illustrated-encyclopedia bookshelf-handdrawn""".split()
CORE = {"README.md", ".gitignore", "LICENSE", "ASSETS-LICENSE.md",
        "gallery/index.html", "tests/sample_files.py",
        "SKILL.md", "agents/openai.yaml", "references/style-catalog.md",
        "references/defaults.md", "references/prompt-contract.md",
        "references/delivery.md", "references/sample-index.md",
        "tests/check.py", "tests/cases.md", "tests/invocations.mjs"}
CORE.update(f"references/styles/{style}.md" for style in IDS)
EXAMPLES = frozenset(("engineering", "flat-cartoon", "isometric", "editorial-collage",
                      "chalkboard", "engineering-sketch"))
CORE.update(f"examples/{style}.txt" for style in EXAMPLES)
TAGS = set("架构设计 执行流程 方案对比 原理讲解 算法推演 数据变化 并发时序 文章封面".split())
LOOKS = set("简洁专业 手绘插画 卡通趣味 立体空间".split())
IMAGE_COUNTS = {"whiteboard": 7, "bookshelf-handdrawn": 4, "illustrated-encyclopedia": 2}


def sample_names():
    names = set()
    for number, key in enumerate(IDS):
        prefix = "BK" if key == "bookshelf-handdrawn" else chr(65 + number)
        ext = "png" if prefix == "BK" else "webp"
        for i in range(1, IMAGE_COUNTS.get(key, 1) + 1):
            names.add(f"assets/samples/{prefix}{i:02}.{ext}")
    return names


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def check_content(name):
    body = read(name)
    text = unicodedata.normalize("NFKC", unquote(unescape(body)))
    if name == "README.md":
        # The install request may contain this project's exact URL only.
        require(body.count(f" {REPO_URL} ") == 1, "Check installation URL")
        text = text.replace(f" {REPO_URL} ", " ")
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
        rule = f"references/styles/{key}.md"
        example = f"examples/{key}.txt"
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
    terms = read("ASSETS-LICENSE.md")
    require(notice[0] in terms.splitlines() and "assets/samples/" in terms
            and f"{len(sample_names())} 张" in terms and "(references/sample-index.md)" in terms,
            "Check sample license, attribution and covered images")
    require("(LICENSE)" in read("README.md") and "(ASSETS-LICENSE.md)" in read("README.md")
            and 'href="../ASSETS-LICENSE.md"' in read("gallery/index.html"),
            "Missing license links")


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

    def handle_data(self, data):
        if self.in_catalog:
            self.catalog = json.loads(data)
            self.in_catalog = False


def check_gallery(catalog, rows):
    """Validate the same inline data that drives the offline gallery."""
    require(catalog, "Missing gallery catalog")
    styles = {s["id"]: s for s in catalog["styles"]}
    require(set(styles) == set(IDS) and len(catalog["styles"]) == len(IDS), "Gallery IDs")
    index = re.findall(
        r"^\| (\w+) \| \[([^]]+)\]\(styles/([^)]*)\) \| \[([^]]+)\]\(([^)]+)\) \|$",
        read("references/sample-index.md"), re.M)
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
        require(style["tags"] and set(style["tags"]) <= TAGS
                and style["looks"] and set(style["looks"]) <= LOOKS, f"Filters: {key}")
        require(all(style.get(k) for k in ("brief", "limit", "keywords", "density")),
                f"Missing search or comparison data: {key}")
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
            require(samples_by_id.get(sid) == (style["name"], dest, image["title"], src),
                    f"Sample ID does not resolve to the gallery reference: {sid}")
            require(src == f"../assets/samples/{sid}" + (".png" if prefix == "BK" else ".webp"),
                    f"Unexpected sample path: {sid}")
            require(image["original"] == src and "prompt" not in image, f"Extra assets: {sid}")
            require(all(isinstance(image.get(k), str) and image[k].strip()
                        for k in ("focus", "caution")), f"Missing reading notes: {src}")
            require(image.get("referenceOnly", False) is (Path(src).stem == "R02"),
                    f"Check secondary example status: {src}")
            require(all(type(image[k]) is int and image[k] > 0 for k in ("width", "height"))
                    and image["alt"].strip() and image["title"].strip(), f"Image metadata: {src}")
            check_sample(ROOT / src[3:], image["width"], image["height"])
            urls.append(src)

    require(seen == set(samples_by_id), "Orphaned sample IDs in index")
    rankings = catalog["recommended"]
    require(set(rankings) == TAGS, "Missing content recommendations")
    for tag, keys in rankings.items():
        require(keys and len(set(keys)) == len(keys)
                and all(k in styles and tag in styles[k]["tags"] for k in keys),
                f"Unrelated recommendation: {tag}")

    groups = []
    for topic in catalog["topics"]:
        require(all(topic.get(field, "").strip() for field in ("title", "note", "keywords")),
                f"Missing topic guidance: {topic['id']}")
        samples = {}
        for key, index in topic["items"]:
            require(key in styles and key not in samples and type(index) is int
                    and 0 <= index < len(styles[key]["images"]), f"Topic item: {key} {index}")
            samples[key] = Path(styles[key]["images"][index]["src"]).stem
        groups.append(samples)
    expected = [
        {"engineering": "B01", "flat-cartoon": "F01", "warm-paper-knowledge": "G01",
         "pixel-art": "H01", "isometric": "I01"},
        {"technical-cutaway": "L01", "paper-cut-theater": "M01"},
        {"cream-pixel-comic": "K01", "illustrated-encyclopedia": "R02"},
    ]
    topic_ids = [t["id"] for t in catalog["topics"]]
    require(topic_ids == ["workflow", "cache", "tools"] and groups == expected,
            "Topic examples do not match")
    require(Path(styles["illustrated-encyclopedia"]["images"][0]["src"]).stem == "R01",
            "Lost the default encyclopedia master")
    return urls


def check_links(files, rows):
    anchors, refs = {}, []
    for name in sorted(files):
        if not name.endswith((".md", ".html")):
            continue
        body = read(name)
        parser = Links()
        parser.feed(body)
        anchors[name] = parser.ids
        urls = parser.links
        if name.endswith(".md"):
            urls.extend(re.findall(r'\]\(([^)\s]+)\)', body))
        if name == "gallery/index.html":
            urls.extend(check_gallery(parser.catalog, rows))
            anchors[name].update(IDS)
            anchors[name].update("topic-" + t["id"] for t in parser.catalog["topics"])
        refs.extend((name, url) for url in urls)
    for name, url in refs:
        parts = urlsplit(url)
        require(not parts.scheme and not parts.netloc and not url.startswith("/"),
                f"Non-portable URL in {name}: {url}")
        src = ROOT / name
        path = src.parent / unquote(parts.path) if parts.path else src
        target = path.resolve().relative_to(ROOT).as_posix()
        require(target in files, f"Missing target in {name}: {target}")
        if parts.fragment:
            require(unquote(parts.fragment) in anchors.get(target, set()),
                    f"Missing anchor in {name}: {url}")
    return len(refs)


def check():
    # A checkout can contain a .git directory or a file pointing to one.
    # Neither Git internals nor private preferences belong to the distribution.
    paths = []
    for child in ROOT.iterdir():
        if child.name == ".git" or (child.name == ".local" and child.is_dir()):
            continue
        paths.append(child)
        if child.is_dir() and not child.is_symlink():
            paths.extend(child.rglob("*"))
    require(not any(p.is_symlink() for p in paths), "Symlink in package")
    files = {p.relative_to(ROOT).as_posix() for p in paths if p.is_file()
             and p.name != ".DS_Store" and "__pycache__" not in p.parts}
    expected = CORE | sample_names() | {README_PREVIEW}
    require(files == expected, f"Review package file list: {expected ^ files}")
    check_sample(ROOT / README_PREVIEW, 3262, 1436)
    for name in CORE:
        check_content(name)
    defaults = read("references/defaults.md")
    require("默认使用 `engineering`" in defaults and "不开启署名" in defaults,
            "Review packaged defaults")
    require("/.local/" in read(".gitignore").splitlines(), "Missing private directory exclusion")
    check_licenses()
    check_examples()
    header = read("SKILL.md").split("---\n", 2)
    require(len(header) == 3 and not header[0], "Invalid frontmatter delimiters")
    fields = dict(line.split(": ", 1) for line in header[1].splitlines())
    require(fields["name"] == SKILL_NAME
            and fields["description"].strip(), "Skill name or description")
    if ROOT.name != SKILL_NAME:
        print(f"Source folder name is fine for preview. Install as {SKILL_NAME}/.")
    ui = read("agents/openai.yaml")
    prompt = re.search(r'^  default_prompt: "(.+)"$', ui, re.M)
    invocation = "$" + fields["name"]
    require(prompt and invocation in prompt[1], "Check invocation name")
    for path in ("README.md", "gallery/index.html", "agents/openai.yaml", "tests/invocations.mjs"):
        calls = set(re.findall(r"\$[a-z]+(?:-[a-z]+)+", read(path)))
        require(calls == {invocation}, f"Check skill calls in {path}")
    require('display_name: "中文技术配图"' in ui, "Unexpected display name")
    for path in ("SKILL.md", "agents/openai.yaml", "references/delivery.md",
                 "references/defaults.md", "references/prompt-contract.md",
                 "gallery/index.html"):
        require(not re.search(r"gpt[ -]img2", read(path), re.I), f"Old model binding in {path}")
    gallery = read("gallery/index.html")
    require(invocation in gallery and 'id="targetModel"' in gallery and 'id="promptOnly"' in gallery
            and all(f'id="{control}"' in gallery for control in
                    ("master", "signature", "signText", "signForm", "markButton")),
            "Check gallery invocation and model controls")
    examples = [line for line in read("references/prompt-contract.md").splitlines() if line.startswith("> ")]
    require(len(examples) >= 2 and not any(re.search(
        r"\$[a-z-]+|assets/|references/|参考附图|--ar\b", line) for line in examples),
        "Drawing prompts should be self-contained")
    rows = re.findall(r'^\| (\S+) \| <a id="([^"]+)"></a>\[([^\]]+)\]\(styles/([^)]+)\)',
                      read("references/style-catalog.md"), re.M)
    require([r[1] for r in rows] == IDS, "Unexpected style list or order")
    for index, (code, style, title, dest) in enumerate(rows):
        require(code == (chr(65 + index) if index < 18 else "独立"),
                f"Changed shortcut for {style}")
        require(dest == style + ".md" and title.endswith(f"`{style}`"),
                f"Misrouted {style}")
        page = read("references/styles/" + dest).splitlines()
        require(page[0] == "# " + title.replace(" `", " · ").rstrip("`")
                and any(line.strip() for line in page[1:]), f"Check style page {dest}")
    print(f"{len(files)} files, {len(IDS)} styles, {len(sample_names())} samples, "
          f"{check_links(files, rows)} links OK")
    return expected


def package(output, files):
    output = output.expanduser().resolve()
    require(ROOT not in output.parents and output.suffix == ".zip", "Choose a ZIP outside the skill")
    with zipfile.ZipFile(output, "x") as archive:
        for name in sorted(files):
            info = zipfile.ZipInfo(f"{SKILL_NAME}/{name}")
            info.create_system = 0
            info.external_attr = 0x20
            archive.writestr(info, (ROOT / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    print(f"Wrote {output.name} from checked files only")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", type=Path, metavar="ZIP", help="write a new archive outside the skill")
    args = parser.parse_args()
    checked = check()
    if args.pack:
        package(args.pack, checked)
