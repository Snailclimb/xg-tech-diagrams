"""用本机 draw.io 导出可信的 .drawio 文件。默认不嵌入源文件，不覆盖已有文件。"""
import argparse
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET


def find_cli(explicit):
    if explicit:
        command = shutil.which(explicit)
    else:
        command = shutil.which("drawio") or shutil.which("draw.io")
        if not command:
            app = Path("Applications/draw.io.app/Contents/MacOS/draw.io")
            command = shutil.which(str(Path("/") / app)) or shutil.which(str(Path.home() / app))
    if not command:
        raise ValueError("找不到 draw.io，请通过 --cli 指定桌面版可执行文件")
    return command


def run(args):
    result = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=120)
    if not result.returncode and "Error: Export failed" in (result.stdout + result.stderr):
        raise ValueError("draw.io 报告导出失败，请检查源文件及节点 ID")
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()[-500:]
        raise ValueError(f"draw.io 退出码 {result.returncode}。{detail}")
    return result.stdout


def page_args(source, fmt, page, all_pages):
    root = ET.parse(source).getroot()
    count = 1 if root.tag == "mxGraphModel" else len(root.findall("diagram"))
    if root.tag not in {"mxfile", "mxGraphModel"} or not count:
        raise ValueError("找不到 draw.io 页面")
    if all_pages:
        if fmt != "pdf":
            raise ValueError("--all-pages 只适用于 PDF，图片请逐页导出")
        return ["--all-pages"]
    if page is None and count > 1:
        raise ValueError(f"输入有 {count} 页，请指定 --page N 或使用 PDF 的 --all-pages")
    if page is not None and not 1 <= page <= count:
        raise ValueError(f"页码应为 1 到 {count} 之间的整数")
    return []


def page_index(cli, page):
    # 按当前可执行文件声明的起始页转换。无法确定时拒绝猜测。
    help_text = run([cli, "--help"])
    match = re.search(r"--page-index\b(?:(?!--)[^;])*?\b([01])-based\b", help_text)
    if not match:
        raise ValueError("无法从 draw.io --help 确认 --page-index 起始页，请手动核对")
    return str(page - 1 + int(match[1]))


def verify(file, fmt, embed=False):
    if not file.is_file():
        raise ValueError("draw.io 未生成文件")
    if fmt == "svg":
        svg = ET.parse(file).getroot()
        ok = svg.tag.split("}")[-1] == "svg" and len(svg) > 0
        embedded = bool(svg.get("content"))
    else:
        data = file.read_bytes()
        if fmt == "png":
            ok = (data.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR") and b"IDAT" in data
                  and data.endswith(b"IEND\xaeB`\x82"))
            embedded = b"mxGraphModel" in data or b"mxfile" in data
            if not ok and embed:
                raise ValueError("嵌入源文件后的 PNG 不完整，请去掉 --embed，单独保留 .drawio")
        else:
            # Desktop 将 URL 编码的模型作为 UTF-16 PDF Subject 保存。
            subject = re.search(rb"/Subject\s*<([0-9A-Fa-f]+)>", data)
            value = bytes.fromhex(subject[1].decode()).decode("utf-16") if subject else ""
            embedded = "%3Cmxfile" in value or "%3CmxGraphModel" in value
            ok = data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF")
    if not ok:
        raise ValueError(f"输出文件不符合 {fmt.upper()} 基本格式")
    if embed != embedded:
        raise ValueError("检测到的图源嵌入情况与请求不符，请核对导出设置并保留原件")


def export(args):
    source = args.input.expanduser().absolute()
    output = args.output.expanduser().absolute()
    fmt = output.suffix.lower()[1:]
    if source.suffix.lower() != ".drawio" or fmt not in {"png", "svg", "pdf"}:
        raise ValueError("输入需为 .drawio，输出需为 .png、.svg 或 .pdf")
    if output.exists() or output.is_symlink():
        raise ValueError("输出路径已存在，请换一个文件名")
    flags = page_args(source, fmt, args.page, args.all_pages)
    if args.scale is not None:
        if fmt != "png" or not math.isfinite(args.scale) or args.scale <= 0:
            raise ValueError("--scale 用于 PNG，请传入正数")
        flags.extend(["--scale", str(args.scale)])
    if args.embed:
        flags.append("--embed-diagram")
    cli = find_cli(args.cli)
    if args.page is not None:
        flags.extend(["--page-index", page_index(cli, args.page)])
    # 同一文件系统中先验收临时文件，再原子创建目标，防止并发覆盖。
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        result = Path(tmp) / ("export." + fmt)
        run([cli, "--export", *flags, "--output", str(result), str(source)])
        verify(result, fmt, args.embed)
        os.link(result, output)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="原生 .drawio 文件")
    parser.add_argument("output", type=Path, help="新的 .png、.svg 或 .pdf 文件")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--page", type=int, help="选一页，从 1 开始")
    selection.add_argument("--all-pages", action="store_true", help="导出整份 PDF")
    parser.add_argument("--embed", action="store_true", help="嵌入可编辑源，可能包含其他页")
    parser.add_argument("--scale", type=float, help="PNG 缩放倍数")
    parser.add_argument("--cli", help="draw.io 可执行文件路径")
    args = parser.parse_args(argv)
    try:
        print(export(args))
    except (OSError, ValueError, ET.ParseError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"导出失败。{exc}\n")


if __name__ == "__main__":
    main()
