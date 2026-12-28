"""Build the gallery with Python 3.9+. Only the web directory needs ImageMagick 7."""
import argparse
from base64 import b64encode
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/xg-tech-diagrams"
SOURCE = ROOT / "gallery-src"
OFFLINE = SKILL / "gallery/index.html"
LOGO = "../assets/brand/logo.svg"


def read_source(name):
    path = SOURCE / name
    if path.resolve() != path:
        raise ValueError(f"Unexpected linked source: {name}")
    return path.read_text(encoding="utf-8")


def load_catalog():
    """Resolve stable sample IDs once, so reordering images never changes a topic."""
    data = json.loads(read_source("catalog.json"))
    if "embedded" in data or "libraries" in data:
        raise ValueError("Only the builder may supply embedded files or web libraries")
    index = {}
    for style in data["styles"]:
        for i, image in enumerate(style["images"]):
            sid = image["sampleId"]
            if "original" in image or "thumb" in image:
                raise ValueError(f"Set only src in catalog.json for {sid}")
            if sid in index:
                raise ValueError(f"Duplicate sample ID: {sid}")
            index[sid] = (style["id"], i)
            image["original"] = image["src"]
    for topic in data["topics"]:
        topic["items"] = [index[sid] for sid in topic.pop("samples")]
    return data


OFFLINE_META = """<meta name="description" content="按文章内容筛选技术配图风格，用同一道题对比不同画法，按正文宽度预览效果。">
<title>技术配图风格库 · XG Tech Diagrams</title>"""


def render(data, *, compact=False, meta=OFFLINE_META, heading="全部风格", cards=""):
    template = read_source("index.template.html")
    css = read_source("gallery.css").rstrip()
    js = read_source("gallery.js").rstrip()
    if "libraries" in data:
        css += "\n" + read_source("library.css").rstrip()
        css += "\n" + read_source("svg-styles.css").rstrip()
        js += "\n" + read_source("image-viewer.js").rstrip() + "\n" + read_source("library.js").rstrip()
    if re.search(r"</style\b", css, re.I) or re.search(r"</script\b", js, re.I):
        raise ValueError("Unexpected closing tag in inline CSS or JavaScript")
    formatting = {"separators": (",", ":")} if compact else {"indent": 2}
    catalog = json.dumps(data, ensure_ascii=False, allow_nan=False, **formatting)
    blocks = {"{{GALLERY_META}}": meta, "{{GALLERY_HEADING}}": heading,
              "{{GALLERY_LIST}}": cards, "{{GALLERY_CSS}}": css, "{{GALLERY_JS}}": js,
              "{{GALLERY_CATALOG}}": catalog.replace("<", r"\u003c")}
    for marker in blocks:
        if template.count(marker) != 1:
            raise ValueError(f"Expected exactly one {marker} in index.template.html")
    # Single pass. Never interpret backslashes or template markers in source text.
    return re.sub(r"\{\{GALLERY_\w+\}\}", lambda match: blocks[match[0]], template)


def offline(*, check=False):
    html = render(load_catalog())
    if OFFLINE.resolve() != OFFLINE:
        raise ValueError("Unexpected linked gallery output")
    if OFFLINE.is_file() and OFFLINE.read_text(encoding="utf-8") == html:
        print("Offline gallery is up to date.")
    elif check:
        raise SystemExit("Stale gallery/index.html. Run python3 scripts/build_gallery.py --offline")
    else:
        OFFLINE.parent.mkdir(parents=True, exist_ok=True)
        # Keep the previous page intact if a write is interrupted.
        with tempfile.TemporaryDirectory(dir=OFFLINE.parent) as folder:
            page = Path(folder) / OFFLINE.name
            page.write_bytes(html.encode("utf-8"))
            page.replace(OFFLINE)
        print(f"Generated {OFFLINE.relative_to(ROOT)}")


def documents(data):
    docs = {"LICENSE", "ASSETS-LICENSE.md", "SKILL.md", "references/style-catalog.md"}
    for style in data["styles"]:
        docs.update(style[k].removeprefix("../") for k in ("rule", "example") if style.get(k))
    return sorted(docs)


def check_project():
    subprocess.run([sys.executable, "-B", str(ROOT / "tests/check.py")], check=True)


def standalone(output):
    """Optional portable copy. Include each original once, plus the linked text and licenses."""
    if output.is_symlink() or output.suffix.lower() != ".html" or ROOT in output.resolve().parents:
        raise ValueError("Choose a new HTML file outside the project")
    check_project()
    data = load_catalog()
    files = {"../" + name: "text/plain;charset=utf-8" for name in documents(data)}
    for style in data["styles"]:
        if style.get("styleSheet"):
            files[style["styleSheet"]] = "image/png"
        for image in style["images"]:
            src = image["src"]
            files[src] = {".webp": "image/webp", ".png": "image/png"}[Path(src).suffix]
    data["embedded"] = {
        name: [mime, b64encode((SKILL / name.removeprefix("../")).read_bytes()).decode("ascii")]
        for name, mime in files.items()
    }
    logo = b64encode((SKILL / LOGO.removeprefix("../")).read_bytes()).decode("ascii")
    html = render(data, compact=True).replace(LOGO, "data:image/svg+xml;base64," + logo)
    with output.open("xb") as dest:
        dest.write(html.encode("utf-8"))
    print(f"Wrote portable gallery: {output.name}")


def hashed_asset(emit, stem, content, suffix, *, folder="images"):
    digest = hashlib.sha256(content).hexdigest()[:16]
    name = f"{folder}/{stem}-{digest}{suffix}"
    emit(name, content)
    return name


def web_libraries(emit):
    """Publish only indexed examples. The independently installed Skills need none of this."""
    if __package__:
        from .build_svg_gallery import samples, style_picker
    else:
        from build_svg_gallery import samples, style_picker

    def read_file(path):
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Missing or linked web asset: {path.name}")
        return path.read_bytes()

    svg_skill = ROOT / "skills/xg-svg"
    svg = list(samples())
    for item in svg:
        name = item["id"]
        original = read_file(svg_skill / "assets/samples" / f"{name}.svg")
        item["src"] = item["download"] = hashed_asset(emit, name, original, ".svg")
        item["caption"] = item["caption"].replace("`", "")

    examples = ROOT / "skills/xg-drawio/examples"
    drawio = json.loads(read_source("drawio.json"))
    expected = {path.stem for path in examples.glob("*.drawio")}
    fields = {"id", "title", "caption", "alt", "prompt"}
    if not isinstance(drawio, list):
        raise ValueError("Expected a list of examples in drawio.json")
    for item in drawio:
        if not isinstance(item, dict) or set(item) != fields | {"groups"}:
            raise ValueError("Check draw.io metadata fields")
        groups = item["groups"]
        if (not isinstance(groups, list) or not groups
                or not all(isinstance(v, str) and v.strip() for v in groups + [item[k] for k in fields])
                or len(set(groups)) != len(groups)):
            raise ValueError(f"Check draw.io metadata: {item['id']}")
        name = item["id"]
        if not re.fullmatch("[a-z0-9-]+", name) or name not in expected:
            raise ValueError(f"Unknown or duplicate draw.io file: {name}")
        expected.remove(name)
        source = read_file(examples / f"{name}.drawio")
        previews = [ROOT / "docs" / f"{name}.{ext}" for ext in ("png", "svg")]
        available = [path for path in previews if path.is_file()]
        if len(available) != 1:
            raise ValueError(f"Expected one PNG or SVG preview for {name}")
        path = available[0]
        preview = read_file(path)
        root = ET.fromstring(source)
        item["pages"] = [page.attrib["name"] for page in root.findall("diagram")]
        labels = [cell.get("value") for cell in root.iter("mxCell") if cell.get("value")]
        item["search"] = " ".join(dict.fromkeys(item["pages"] + labels))
        if path.suffix == ".svg":
            box = ET.fromstring(preview).attrib["viewBox"].replace(",", " ").split()
            item["width"], item["height"] = (round(float(value)) for value in box[2:])
        else:
            item["width"], item["height"] = struct.unpack_from(">II", preview, 16)
        item["src"] = hashed_asset(emit, name, preview, path.suffix)
        # The static host allows text under examples/, but only images under images/.
        # The download attribute restores the .drawio filename.
        item["download"] = hashed_asset(emit, name, source, ".drawio.txt", folder="examples")
    if expected:
        raise ValueError(f"Missing draw.io files in drawio.json: {sorted(expected)}")

    libraries = {"svg": svg, "drawio": drawio, "stylePicker": style_picker()}
    # Keep the author card on the gallery origin, including its background.
    libraries["authorArt"] = hashed_asset(emit, "author-moon", read_file(SOURCE / "author-moon.webp"), ".webp")
    for key, name in (("svgLicense", "ASSETS-LICENSE.md"), ("upstreamLicense", "DIAGRAM-DESIGN-LICENSE.txt")):
        dest = "svg-" + name + ("" if name.endswith(".txt") else ".txt")
        emit(dest, read_file(svg_skill / name))
        libraries[key] = dest
    return libraries


def build(out, *, verify=False, site_config=None):
    if __package__:
        from .gallery_search import web_pages
    else:
        from gallery_search import web_pages
    out = out.resolve()
    if out == ROOT or ROOT in out.parents:
        raise SystemExit("Choose a gallery directory outside the project.")
    if verify and not out.is_dir():
        raise SystemExit("Choose an existing static gallery directory to verify.")
    # Validate the public file list, licenses, links and catalog before copying anything.
    check_project()
    if not shutil.which("magick"):
        raise SystemExit("Install ImageMagick 7 to build the preview images.")
    if not verify:
        out.mkdir()
    expected = set()

    def emit(name, content):
        # Use the same build recipe for both modes. Verification never writes to disk.
        dest = out / name
        expected.add(name)
        if not verify:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(content)
        if dest.resolve() != dest or not dest.is_file() or dest.read_bytes() != content:
            raise SystemExit(f"Missing or outdated gallery file: {name}")

    data = load_catalog()

    def asset(source, width=None):
        path = SKILL / source.removeprefix("../")
        if not path.resolve().is_relative_to(SKILL / "assets") or path.is_symlink():
            raise ValueError(source)
        if width:
            content = subprocess.check_output([
                "magick", str(path), "-resize", f"{width}x{width}>", "-strip",
                "-quality", "85", "webp:-"])
        else:
            content = path.read_bytes()
        return hashed_asset(emit, path.stem, content, ".webp" if width else path.suffix)

    for style in data["styles"]:
        if style.get("styleSheet"):
            style["styleSheet"] = asset(style["styleSheet"])
        for image in style["images"]:
            original = image["original"]
            image["thumb"] = asset(original, 640)
            image["src"] = asset(original, 1280)
            image["original"] = asset(original)
    libraries = data["libraries"] = web_libraries(emit)
    logo = asset(LOGO)
    links = {}

    # Serve linked documents as plain UTF-8 text without a Markdown runtime or external requests.
    for name in documents(data):
        path = SKILL / name
        if not path.resolve().is_relative_to(SKILL) or ".local" in path.parts or path.is_symlink():
            raise ValueError(name)
        dest = name if name.endswith(".txt") else name + ".txt"
        emit(dest, path.read_bytes())
        links["../" + name] = dest

    for filename, fields in web_pages(data, emit, site_config):
        html = render(data, compact=True, **fields).replace(LOGO, logo)
        for source, dest in links.items():
            html = html.replace(source, dest)
        if "../" in html:
            raise ValueError("Unresolved relative URL")
        emit(filename, html.encode("utf-8"))
    for path in out.rglob("*"):
        name = path.relative_to(out).as_posix()
        if path.is_symlink() or (not path.is_dir() and name not in expected):
            raise SystemExit(f"Unexpected gallery file: {name}")
    count = sum(len(style["images"]) for style in data["styles"])
    print(f"Gallery verified: {len(data['styles'])} styles, {count} art + {len(libraries['svg'])} SVG "
          f"+ {len(libraries['drawio'])} draw.io samples, "
          f"{len(data['topics'])} topics, {len(expected)} files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Regenerate the Skill's single HTML entry")
    mode.add_argument("--check-offline", action="store_true", help="Check the Skill HTML without writing")
    mode.add_argument("--standalone", type=Path, metavar="FILE", help="Embed samples and docs in a new HTML file")
    mode.add_argument("--verify", action="store_true", help="Check an existing web directory without writing")
    parser.add_argument("--site-config", type=Path, help="External production verification JSON (web only)")
    parser.add_argument("output", type=Path, nargs="?", help="Web directory outside the project")
    args = parser.parse_args()
    try:
        if args.offline or args.check_offline or args.standalone:
            if args.output or args.site_config:
                parser.error("Offline modes do not accept a web directory")
            if args.standalone:
                standalone(args.standalone)
            else:
                offline(check=args.check_offline)
        elif args.output:
            build(args.output, verify=args.verify, site_config=args.site_config)
        else:
            parser.error("Choose an offline mode or provide a web directory")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f"Gallery build failed: {exc}") from exc
