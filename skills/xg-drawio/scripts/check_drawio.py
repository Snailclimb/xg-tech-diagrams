"""只读检查 draw.io XML 的结构和引用。不能验证实际渲染或业务语义。"""
import argparse
import base64
import math
from pathlib import Path
import re
import sys
from urllib.parse import unquote_to_bytes
import xml.etree.ElementTree as ET
import zlib


FILE_LIMIT = 16 * 1024 * 1024
INFLATE_LIMIT = 32 * 1024 * 1024  # 全文档所有压缩页，按 URL 解码前的字节数计
# 某些 draw.io 版本导出时用 JavaScript 数组按 ID 索引单元格，原型属性可能被当成节点。
JS_PROTOTYPE_KEYS = frozenset("""
length constructor at concat copyWithin fill find findIndex findLast findLastIndex
lastIndexOf pop push reverse shift unshift slice sort splice includes indexOf join
keys entries values forEach filter flat flatMap map every some reduce reduceRight
toReversed toSorted toSpliced with toLocaleString toString __defineGetter__ __defineSetter__
hasOwnProperty __lookupGetter__ __lookupSetter__ isPrototypeOf propertyIsEnumerable valueOf __proto__
""".split())
MARKUP = re.compile(r"</?(?:br|div|p|span|font|b|i|u|strong|em|img|table|a)(?:\s|/?>)", re.I)


class LimitedTree(ET.TreeBuilder):
    count = 0

    def doctype(self, *args):
        raise ValueError("不支持含 DTD 的 XML")

    def start(self, tag, attrs):
        self.count += 1
        if self.count > 200_000:
            raise ValueError("XML 元素过多")
        return super().start(tag, attrs)


def parse(text):
    try:
        return ET.fromstring(text, parser=ET.XMLParser(target=LimitedTree()))
    except ET.ParseError as exc:
        raise ValueError(f"XML 解析失败 ({exc})") from exc


def decode_uri(raw):
    # 旧版 Python 按 '%' 分割整个输入，密集转义的页面需分段解码以限制临时内存。
    xml = bytearray()
    start = 0
    while start < len(raw):
        end = min(start + 65536, len(raw))
        if end < len(raw):
            tail = raw.rfind(b"%", end - 2, end)
            if tail >= 0:
                end = tail
        xml.extend(unquote_to_bytes(raw[start:end]))
        start = end
    return xml


def page_model(page, budget):
    if len(page) == 1 and not (page.text or "").strip():
        return page[0], budget
    text = (page.text or "").strip()
    if len(page) or not text:
        raise ValueError("页面为空或含多个模型")
    if text.startswith("<"):  # 转义成文本的 XML
        return parse(text), budget
    try:
        data = base64.b64decode(text.translate(str.maketrans("", "", " \t\n\r")), validate=True)
        stream = zlib.decompressobj(-zlib.MAX_WBITS)
        raw = stream.decompress(data, budget + 1)
    except (ValueError, zlib.error) as exc:
        raise ValueError("无效的 Base64 或 DEFLATE 压缩页") from exc
    if len(raw) > budget:
        raise ValueError("解压数据超过上限")
    if not stream.eof or stream.unused_data:
        raise ValueError("压缩页被截断或有多余数据")
    raw_xml = raw if raw.lstrip().startswith(b"<") else decode_uri(raw)
    return parse(raw_xml.decode("utf-8")), budget - len(raw)


def check_geometry(geo, ident):
    for part in geo.iter():
        for key in ("x", "y", "width", "height"):
            if key not in part.attrib:
                continue
            try:
                value = float(part.get(key))
            except ValueError:
                value = math.nan
            if not math.isfinite(value) or (key in ("width", "height") and value < 0):
                raise ValueError(f"{ident} 的 {part.tag}.{key} 非法")


def check_model(model, strict):
    if model.tag != "mxGraphModel" or len(model.findall("root")) != 1:
        raise ValueError("需要 mxGraphModel 和唯一的 root")
    cells = {}
    parents = {}
    for item in model.find("root"):
        # draw.io 可把 mxCell 放进 object、UserObject 或自定义元数据元素。
        if item.tag != "mxCell" and len(item.findall("mxCell")) != 1:
            raise ValueError(f"{item.tag} 未包装唯一的 mxCell")
        cell = item if item.tag == "mxCell" else item.find("mxCell")
        ident = item.get("id", cell.get("id", ""))
        if not ident.strip() or ident in cells:
            raise ValueError(f"空白或重复的单元格 ID {ident!r}")
        if strict and ident in JS_PROTOTYPE_KEYS:
            raise ValueError(f"单元格 ID {ident!r} 与 JavaScript 原型属性冲突，请改名并更新关联引用")
        cells[ident] = cell
        parents[ident] = cell.get("parent")
        if strict and (MARKUP.search(item.get("label", "")) or MARKUP.search(cell.get("value", ""))):
            raise ValueError(f"{ident} 含 HTML 标签，新图请用纯文本")

    # 每个节点只沿父链访问一次，允许父节点排在子节点之后。
    roots = [ident for ident, parent in parents.items() if parent is None]
    if len(roots) != 1 or len(cells) < 2:
        raise ValueError("需要唯一的根单元格和至少一个图层")
    root = roots[0]
    seen = {root}
    for ident in cells:
        path = set()
        cursor = ident
        while cursor not in seen:
            if cursor not in cells:
                raise ValueError(f"{ident} 的父链引用不存在的 {cursor}")
            if cursor in path:
                raise ValueError(f"{cursor} 的父链成环")
            path.add(cursor)
            cursor = parents[cursor]
        seen.update(path)

    terminals = {key for key, cell in cells.items()
                 if cell.get("vertex") in ("1", "true") or cell.get("edge") in ("1", "true")}
    editable = False
    for ident, cell in cells.items():
        vertex = cell.get("vertex") in ("1", "true")
        edge = cell.get("edge") in ("1", "true")
        if not vertex and not edge:
            continue
        if (vertex and edge) or ident == root or parents[ident] == root:
            raise ValueError(f"{ident} 的节点、边或图层类型冲突")
        geometry = cell.findall("mxGeometry")
        if len(geometry) != 1 or (strict and geometry[0].get("as") != "geometry"):
            raise ValueError(f"{ident} 缺少有效的 mxGeometry")
        geo = geometry[0]
        check_geometry(geo, ident)
        styles = set(cell.get("style", "").split(";"))
        if strict and "html=1" in styles:
            raise ValueError(f"{ident} 启用了 HTML，新图请用 html=0")
        if vertex:
            if strict and geo.get("relative") != "1" and not styles.intersection({"line", "shape=line"}):
                if any(float(geo.get(k, "0")) <= 0 for k in ("width", "height")):
                    raise ValueError(f"{ident} 的节点宽高应大于零")
            if not styles.intersection({"image", "shape=image", "locked=1", "editable=0"}):
                editable = True
        if edge:
            for side in ("source", "target"):
                end = cell.get(side)
                if end is None:
                    if strict or geo.find(f"mxPoint[@as='{side}Point']") is None:
                        raise ValueError(f"{ident} 缺少 {side} 端点")
                elif end not in terminals or end == ident:
                    raise ValueError(f"{ident} 的 {side} 引用了无效端点 {end}")
    if strict and not editable:
        raise ValueError("此页缺少可编辑的原生节点")


def check_file(path, strict=False):
    """返回已检查的页数。结构错误抛出 ValueError，读取错误抛出 OSError。"""
    with Path(path).open("rb") as src:
        data = src.read(FILE_LIMIT + 1)
    if len(data) > FILE_LIMIT:
        raise ValueError("文件超过大小上限")
    doc = parse(data.decode("utf-8-sig"))
    if doc.tag == "mxGraphModel":
        check_model(doc, strict)
        return 1
    pages = doc.findall("diagram")
    if doc.tag != "mxfile" or not pages:
        raise ValueError("需要 mxGraphModel 或包含 diagram 的 mxfile")
    ids, names = set(), set()
    budget = INFLATE_LIMIT
    for index, page in enumerate(pages, 1):
        name = page.get("name", "").strip()
        ident = page.get("id")
        try:
            if ident and ident in ids:
                raise ValueError(f"重复的页面 ID {ident}")
            if strict and len(pages) > 1 and (not name or name in names):
                raise ValueError("多页新图需要非空且唯一的页名")
            ids.add(ident)
            names.add(name)
            model, budget = page_model(page, budget)
            check_model(model, strict)
        except ValueError as exc:
            raise ValueError(f"第 {index} 页 {name!r}，{exc}") from exc
    return len(pages)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--strict", action="store_true", help="新图另查 ID 冲突、纯文本、节点可编辑性、边绑定与页名")
    args = parser.parse_args()
    failed = False
    for path in args.files:
        try:
            pages = check_file(path, args.strict)
        except (OSError, ValueError) as exc:
            print(f"{path} 检查失败，{exc}", file=sys.stderr)
            failed = True
        else:
            print(f"{path} 结构检查通过（{pages} 页）")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
