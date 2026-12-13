"""从可信的 .drawio 文件提取一页，或仅替换该页的模型并另存。"""
import argparse
import os
from pathlib import Path
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from xml.parsers import expat

sys.dont_write_bytecode = True
from check_drawio import FILE_LIMIT, INFLATE_LIMIT, check_file, check_model, page_model, parse


def read(path):
    with path.open("rb") as src:
        data = src.read(FILE_LIMIT + 1)
    if len(data) > FILE_LIMIT:
        raise ValueError(f"{path} 超过大小上限")
    return data


def page_span(data, number):
    """找出指定顶层 diagram 的内容区间，不重写外层 XML 和其他页。"""
    parser = expat.ParserCreate("UTF-8", namespace_separator=" ")
    depth = index = 0
    start = end = None

    def content(_):
        nonlocal start
        if depth == 2 and index == number and start is None:
            start = parser.CurrentByteIndex

    def open_tag(name, attrs):
        nonlocal depth, index
        content(name)
        if depth == 1 and name == "diagram":
            index += 1
        depth += 1

    def close_tag(name):
        nonlocal depth, end
        depth -= 1
        if depth == 1 and name == "diagram" and index == number:
            end = parser.CurrentByteIndex

    parser.StartElementHandler = open_tag
    parser.EndElementHandler = close_tag
    parser.DefaultHandler = content
    parser.Parse(data, True)
    if start is None or end is None or start >= end:
        raise ValueError("无法定位目标页内容")
    return start, end


def edit(args):
    dest = (args.extract or args.output).expanduser()
    if dest.exists() or dest.is_symlink():
        raise ValueError("输出路径已存在，请换一个文件名")
    source = args.input.expanduser()
    count = check_file(source)
    if not 1 <= args.page <= count:
        raise ValueError(f"页码应为 1 到 {count} 之间的整数")
    data = read(source)
    doc = parse(data.decode("utf-8-sig"))
    if doc.tag != "mxfile":
        raise ValueError("需要包含 diagram 页签的 mxfile")
    start, end = page_span(data, args.page)
    if args.extract:
        # 尽量原样提取。压缩页、转义文本或继承父级命名空间时生成独立模型。
        result = data[start:end]
        try:
            parse(result.decode("utf-8"))
        except ValueError:
            page = doc.findall("diagram")[args.page - 1]
            model, _ = page_model(page, INFLATE_LIMIT)
            result = ET.tostring(model, encoding="utf-8")
    else:
        text = read(args.replace.expanduser()).decode("utf-8-sig")
        check_model(parse(text), strict=False)
        body = re.sub(r"^<\?xml\s.*?\?>", "", text, count=1, flags=re.S)
        result = data[:start] + body.encode("utf-8") + data[end:]
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        path = Path(tmp) / "checked.xml"
        path.write_bytes(result)
        if check_file(path) != (1 if args.extract else count):
            raise ValueError("结果页数不符合预期")
        os.link(path, dest)
    return dest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="原生 .drawio 文件")
    parser.add_argument("--page", type=int, required=True, help="页码，从 1 起")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--extract", type=Path, help="提取为独立 mxGraphModel 文件")
    mode.add_argument("--replace", type=Path, help="读入改好的 mxGraphModel，目标页写为未压缩 XML")
    parser.add_argument("--output", type=Path, help="替换后的新 .drawio 文件")
    args = parser.parse_args(argv)
    if bool(args.replace) != bool(args.output):
        parser.error("--output 仅与 --replace 配套使用")
    try:
        print(edit(args))
    except (OSError, ValueError, expat.ExpatError, RecursionError) as exc:
        parser.exit(1, f"处理失败。{exc}\n")


if __name__ == "__main__":
    main()
