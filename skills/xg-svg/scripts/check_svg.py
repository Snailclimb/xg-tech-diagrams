"""Inspect standalone static diagrams and optionally write an offline layout proof."""
import argparse
from copy import deepcopy
import html
import math
from pathlib import Path
import re
import sys
from urllib.parse import urljoin
import xml.etree.ElementTree as ET

if __package__:
    from .geometry import check_geometry
else:
    from geometry import check_geometry

NS = "http://www.w3.org/2000/svg"
TAGS = set(("svg g title desc style defs symbol use path rect ellipse circle line polygon "
            "polyline text tspan textPath marker pattern clipPath mask linearGradient "
            "radialGradient stop").split())
ET.register_namespace("", NS)
# HTML's inline SVG parser recognizes xlink:href, not ElementTree's ns1:href.
ET.register_namespace("xlink", urljoin(NS, "/1999/xlink"))


def inspect(path):
    raw = path.read_text(encoding="utf-8-sig")
    if re.search(r"<!DOCTYPE|<!ENTITY|<\?(?!xml\s)", raw, re.I):
        raise ValueError("不支持 DTD、实体声明或处理指令")
    root = ET.fromstring(raw)
    if root.tag != f"{{{NS}}}svg":
        raise ValueError("请检查根节点和 SVG 命名空间")
    view = [float(x) for x in root.get("viewBox", "").replace(",", " ").split()]
    if len(view) != 4 or not all(map(math.isfinite, view)) or min(view[2:]) <= 0:
        raise ValueError("viewBox 需要四个有限数值且宽高为正")
    ids, refs = set(), set()
    for node in root.iter():
        tag = node.tag.removeprefix(f"{{{NS}}}")
        if tag not in TAGS:
            raise ValueError(f"静态图不支持元素 {tag}")
        if "id" in node.attrib:
            key = node.get("id")
            if key in ids or not key or re.search(r"\s", key):
                raise ValueError(f"重复或无效的 ID {key!r}")
            ids.add(key)
        styles = [node.text] if tag == "style" else []
        for attr, value in node.attrib.items():
            local = attr.split("}")[-1].lower()
            if local.startswith("on") or local in ("src", "base"):
                raise ValueError(f"不支持属性 {attr}")
            if local == "href":
                if not value.startswith("#"):
                    raise ValueError(f"外部引用 {value[:50]}")
                refs.add(value[1:])
            elif not local.startswith(("aria-", "data-")) and local not in ("id", "class", "lang", "role"):
                styles.append(value)
        for value in styles:
            css = re.sub(r"/\*.*?\*/", "", value or "", flags=re.S)
            if re.search(r"@import|@font-face|\\|(?:image-set|expression)\s*\(", css, re.I):
                raise ValueError("不支持导入字体、外部样式或 CSS 转义")
            for target in re.findall(r"url\s*\(([^)]*)\)", css, re.I):
                link = target.strip().strip("'\"")
                if not link.startswith("#"):
                    raise ValueError(f"非本地资源 {link[:50]}")
                refs.add(link[1:])
    if refs - ids:
        raise ValueError(f"引用缺少目标 {sorted(refs - ids)}")
    labels = set(root.get("aria-labelledby", "").split())
    if root.get("role") != "img" or labels - ids:
        raise ValueError("请检查 role 和 aria-labelledby")
    for tag in ("title", "desc"):
        node = root.find(f"{{{NS}}}{tag}")
        if node is None or not "".join(node.itertext()).strip() or node.get("id") not in labels:
            raise ValueError(f"请填写 {tag} 并用 aria-labelledby 引用")
    if not any("".join(n.itertext()).strip() for n in root.iter(f"{{{NS}}}text")):
        raise ValueError("没有可编辑文字")
    return root, view[2], view[3]


def preview_svg(root):
    # Size only the proof copy. Keep the diagram's own typography and colors.
    svg = deepcopy(root)
    svg.set("style", root.get("style", "") +
            ";display:block!important;width:100%!important;height:100%!important;"
            "min-width:0!important;min-height:0!important;max-width:none!important;max-height:none!important")
    return ET.tostring(svg, encoding="unicode")


def preview(files, widths):
    rows = []
    for width in widths:
        cards = []
        for name, (root, w, h) in files:
            height = round(width * h / w, 3)
            src = ('<!doctype html><meta charset="utf-8">'
                   '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">'
                   '<style>html,body{margin:0;height:100%}</style>' + preview_svg(root))
            cards.append(f'<article style="width:{width}px"><h3>{html.escape(name)}</h3>'
                         f'<iframe sandbox="allow-same-origin" title="{html.escape(name)}" '
                         f'width="{width}" style="height:{height}px" srcdoc="{html.escape(src)}"></iframe>'
                         '<p>正在测量文字…</p></article>')
        rows.append(f'<h2>{width} px</h2><section>{"".join(cards)}</section>')
    return Path(__file__).with_name("preview.html").read_text(encoding="utf-8").replace(
        "<!--PROOFS-->", "\n".join(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument("--preview", type=Path, help="Write a new offline HTML file")
    parser.add_argument("--width", type=int, nargs="+", default=[480, 320])
    parser.add_argument("--strict-geometry", action="store_true",
                        help="发现连线几何问题时仍生成预览，并返回非零状态")
    args = parser.parse_args()
    if min(args.width) < 1:
        parser.error("图宽应为正整数")
    good, warnings, segments = [], 0, 0
    for path in args.files:
        try:
            diagram = inspect(path)
            good.append((path.name, diagram))
            findings, notes, count = check_geometry(diagram[0])
            warnings += len(findings)
            segments += count
            for message in findings:
                print(f"{path}: 几何提示 · {message}", file=sys.stderr)
            for message in notes:
                print(f"{path}: 检查范围 · {message}", file=sys.stderr)
        except (OSError, ValueError, ET.ParseError) as error:
            print(f"{path}: {error}", file=sys.stderr)
    if len(good) != len(args.files):
        return 1
    if args.preview:
        if args.preview.suffix.lower() != ".html":
            parser.error("预览文件请使用 .html 扩展名")
        try:
            page = preview(good, args.width)
            with args.preview.open("x", encoding="utf-8") as out:
                out.write(page)
        except OSError as error:
            parser.error(str(error))
        print(f"打开 {args.preview} 查看布局测量")
        # Show a scale reference for the narrowest preview, not a minimum font size.
        narrow = min(args.width)
        for name, (_, width, _) in good:
            target = math.ceil(12 * width / narrow)
            print(f"{name} · 最窄预览宽 {narrow} px，若要显示 12 px 的关键读数，"
                  f"未缩放时约需 {target} 个画布单位。仅供试读，字号请按主要阅读宽度在浏览器中复核。")
    print(f"{len(good)} 张 SVG 通过结构检查")
    print(f"识别 {segments} 段带箭头或显式标记的直线段，{warnings} 处几何提示。未声明端点的落点需目测。")
    return int(args.strict_geometry and warnings > 0)


if __name__ == "__main__":
    sys.exit(main())
