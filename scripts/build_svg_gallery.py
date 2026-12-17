"""Build portable markup from the SVG skill's annotated sample index."""
from html import escape
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/xg-svg"
OUTPUT = SKILL / "gallery/index.html"
SOURCE = ROOT / "gallery-src"


def brand_mark():
    # Inline the project logo at build time so xg-svg can be installed alone.
    logo = ET.parse(ROOT / "skills/xg-tech-diagrams/assets/brand/logo.svg").getroot()
    for node in logo.iter():
        node.tag = node.tag.rsplit("}", 1)[-1]
    logo.attrib = {"viewBox": logo.attrib["viewBox"], "width": "26", "height": "26", "aria-hidden": "true"}
    return ET.tostring(logo, encoding="unicode")


def svg_text(root):
    """Keep adjacent tspan runs together without indexing paths or styles."""
    labels = ("".join(node.itertext()).strip() for node in root.iter()
              if node.tag.rsplit("}", 1)[-1] in ("title", "text"))
    return " ".join(dict.fromkeys(label for label in labels if label))


def style_picker():
    """Use the same four illustrations and short calls on the website and in the Skill."""
    source = SKILL / "assets/primitives.svg"
    if source.resolve() != source:
        raise ValueError("Unexpected linked primitives.svg")
    root = ET.parse(source).getroot()
    choices = (
        ("bookshelf", "书架浅色", "用物件讲清业务"),
        ("engineering", "极简工程", "区分请求与返回"),
        ("structure", "数据结构图解", "看清下标和指针"),
        ("timeline", "时间轴图解", "对齐状态变化的时刻"),
    )
    entries = []
    for part, name, hint in choices:
        group = root.find(f'{{*}}g[@id="xg-{part}"]')
        if group is None or not group.get("data-view-box"):
            raise ValueError(f"Missing view for xg-{part}")
        # The four groups are independent. Keep their own offsets, IDs, and view boxes.
        for node in group.iter():
            node.tag = node.tag.rsplit("}", 1)[-1]
        image = ET.Element("svg", {"viewBox": group.attrib.pop("data-view-box"),
                                   "role": "img", "aria-label": f"{name}示例"})
        image.append(group)
        entries.append(f'''<figure>
{ET.tostring(image, encoding="unicode")}
<figcaption><strong>{name}</strong><span>{hint}</span>
<button data-lib="style-copy" data-call="$xg-svg 用{name}为这段内容配图。" aria-label="复制{name}调用语句">复制调用</button></figcaption>
</figure>''')
    return f'''<details id="svg-styles">
<summary>四种画法<span>{"、".join(name for _, name, _ in choices)}</span></summary>
<div class="svg-choices">{"".join(entries)}</div>
</details>'''


def samples():
    """Read each indexed diagram once for either the offline page or the website."""
    index = (SKILL / "references/sample-index.md").read_text(encoding="utf-8")
    seen = set()
    for block in index.split("\n## ")[1:]:
        category, *entries = block.strip().splitlines()
        for item in filter(str.strip, entries):
            match = re.fullmatch(r"- \[([^\]]+)\]\((\.\./assets/samples/([a-z0-9-]+)\.svg)\) (.+)", item)
            if not match or match[3] in seen:
                raise ValueError(item)
            title, path, name, caption = match.groups()
            seen.add(name)
            source = SKILL / "assets/samples" / f"{name}.svg"
            if source.resolve() != source:
                raise ValueError(f"Unexpected linked sample: {source.name}")
            root = ET.parse(source).getroot()
            width, height = root.attrib["viewBox"].replace(",", " ").split()[2:]
            yield {
                "id": name, "title": title, "groups": [category], "caption": caption,
                "alt": "".join(root.find("{*}desc").itertext()).strip(),
                "search": svg_text(root), "src": path,
                "width": round(float(width)), "height": round(float(height)),
            }
    if seen != {p.stem for p in (SKILL / "assets/samples").glob("*.svg")}:
        raise ValueError("Check SVG sample inventory")


def render():
    categories, cards = {}, []
    for sample in samples():
        name, title, path = sample["id"], sample["title"], sample["src"]
        category = sample["groups"][0]
        categories[category] = f'<button class="filter" aria-pressed="false">{escape(category)}</button>'
        caption = re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(sample["caption"]))
        cards.append(f'''<article id="{name}" data-group="{escape(category)}" data-search="{escape(sample["search"])}">
<div class="meta">
<small><span>{len(cards)+1:02}</span>{escape(category)}</small>
<a href="{path}" target="_blank" rel="noopener" aria-label="打开 SVG · {escape(title)}">打开 SVG <span aria-hidden="true">↗</span></a>
</div>
<h2>{escape(title)}</h2>
<button class="zoom" aria-label="放大预览 · {escape(title)}"><img src="{path}" alt="{escape(sample["alt"])}"></button>
<p>{caption}</p>
</article>''')
    template = (SOURCE / "svg.template.html").read_text(encoding="utf-8")
    viewer = (SOURCE / "image-viewer.js").read_text(encoding="utf-8").rstrip()
    css = (SOURCE / "svg-styles.css").read_text(encoding="utf-8").rstrip()
    marker = "/*{{IMAGE_VIEWER}}*/"
    if template.count(marker) != 1 or re.search(r"</script\b", viewer, re.I):
        raise ValueError("Check inline SVG image viewer")
    if template.count("/*{{STYLE_CSS}}*/") != 1 or template.count("<!--STYLES-->") != 1 or re.search(r"</style\b", css, re.I):
        raise ValueError("Check SVG style picker")
    return (template.replace(marker, viewer)
            .replace("/*{{STYLE_CSS}}*/", css)
            .replace("<!--STYLES-->", style_picker())
            .replace("<!--LOGO-->", brand_mark())
            .replace("<!--FILTERS-->", "\n".join(categories.values()))
            .replace("<!--CARDS-->", "\n".join(cards)))


if __name__ == "__main__":
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(render(), encoding="utf-8")
