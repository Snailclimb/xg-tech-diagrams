"""Build the static gallery in a new directory. Requires Python 3.9+ and ImageMagick 7."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/xg-tech-diagrams"


def build(out):
    # Validate the public file list, licenses, links and catalog before copying anything.
    subprocess.run([sys.executable, "-B", str(ROOT / "tests/check.py")], check=True)
    if not shutil.which("magick"):
        raise SystemExit("Install ImageMagick 7 to build the preview images.")
    out.mkdir()
    html = (SKILL / "gallery/index.html").read_text(encoding="utf-8")
    match = re.search(r'<script type="application/json" id="catalog">(.*?)</script>', html, re.S)
    data = json.loads(match[1])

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
        digest = hashlib.sha256(content).hexdigest()[:16]
        suffix = ".webp" if width else path.suffix
        name = f"images/{path.stem}-{digest}{suffix}"
        (out / name).write_bytes(content)
        return name

    (out / "images").mkdir()
    for style in data["styles"]:
        for image in style["images"]:
            original = image["original"]
            image["thumb"] = asset(original, 640)
            image["src"] = asset(original, 1280)
            image["original"] = asset(original)
    catalog = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    html = html[:match.start(1)] + catalog + html[match.end(1):]
    logo = "../assets/brand/logo.svg"
    html = html.replace(logo, asset(logo))

    # Serve linked documents as plain UTF-8 text without a Markdown runtime or external requests.
    docs = {"LICENSE", "ASSETS-LICENSE.md", "SKILL.md", "references/style-catalog.md"}
    for style in data["styles"]:
        docs.update(style[k].removeprefix("../") for k in ("rule", "example") if style.get(k))
    for name in sorted(docs):
        path = SKILL / name
        if not path.resolve().is_relative_to(SKILL) or ".local" in path.parts or path.is_symlink():
            raise ValueError(name)
        dest = name if name.endswith(".txt") else name + ".txt"
        (out / dest).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, out / dest)
        html = html.replace("../" + name, dest)
    if "../" in html:
        raise ValueError("Unresolved relative URL")
    (out / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory outside the project")
    build(parser.parse_args().output.resolve())
