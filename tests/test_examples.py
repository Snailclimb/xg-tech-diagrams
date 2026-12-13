"""Test the actual example diagrams, including the paths that must not exist."""
from pathlib import Path
import re
import sys
import unittest
import xml.etree.ElementTree as ET

DRAW = Path(__file__).resolve().parents[1] / "skills/xg-drawio"
sys.path.insert(0, str(DRAW / "scripts"))
from check_drawio import check_file


def pages(name):
    return ET.parse(DRAW / "examples" / (name + ".drawio")).findall("diagram")


def transitions(page):
    cells = page.find("mxGraphModel").find("root").findall("mxCell")
    labels = {cell.get("id"): cell.get("value") for cell in cells if cell.get("vertex") == "1"}
    return [(labels[cell.get("source")], cell.get("value"), labels[cell.get("target")])
            for cell in cells if cell.get("edge") == "1"]


def check_sources():
    for path in (DRAW / "examples").glob("*.drawio"):
        check_file(path, strict=True)
        for page in ET.parse(path).findall("diagram"):
            if len(page) != 1 or page[0].tag != "mxGraphModel" or (page.text or "").strip():
                raise ValueError(f"{path.name} should contain only plain XML pages")
            for item in page.iter():
                if item.tag not in {"diagram", "mxGraphModel", "root", "mxCell", "mxGeometry",
                                    "mxPoint", "Array"} or set(item.attrib) & {"href", "link", "src"}:
                    raise ValueError(f"{path.name} unexpected object or link")
                if re.search(r"image=|shape=image|data:|javascript:", str(item.attrib), re.I):
                    raise ValueError(f"{path.name} unexpected external or embedded data")


class ExampleTests(unittest.TestCase):
    def test_originals_are_local_native_models(self):
        check_sources()

    def test_cache_branches(self):
        page, = pages("cache-read")
        self.assertCountEqual(transitions(page), [
            ("客户端发起请求", "", "服务读取缓存"),
            ("服务读取缓存", "", "命中缓存？"),
            ("命中缓存？", "命中", "使用缓存中的值"),
            ("使用缓存中的值", "", "服务返回数据"),
            ("命中缓存？", "未命中", "查询数据库"),
            ("查询数据库", "", "回填缓存"),
            ("回填缓存", "", "服务返回数据"),
        ])

    def test_order_states_and_confirmation(self):
        states, seq = pages("order-lifecycle")
        self.assertCountEqual(transitions(states), [
            ("待支付", "用户取消", "已取消"),
            ("待支付", "支付确认", "已支付"),
            ("已支付", "商家发货", "已发货"),
            ("已发货", "用户签收", "已完成"),
        ])
        cells = seq.find("mxGraphModel").find("root").findall("mxCell")
        vertices = {c.get("id"): c.find("mxGeometry") for c in cells if c.get("vertex")}
        messages = []
        for edge, event in zip((c for c in cells if c.get("edge")), transitions(seq)):
            style = dict(pair.split("=", 1) for pair in edge.get("style").split(";") if "=" in pair)
            def y(side, fraction):
                box = vertices[edge.get(side)]
                return float(box.get("y")) + float(box.get("height")) * float(style[fraction])
            start = y("source", "exitY")
            self.assertAlmostEqual(start, y("target", "entryY"))
            messages.append((start, event, style.get("dashed") == "1"))
        self.assertEqual(len({row[0] for row in messages}), 4)
        self.assertEqual([(event, reply) for _, event, reply in sorted(messages)], [
            (("支付服务", "支付成功通知", "订单服务"), False),
            (("订单服务", "待支付 → 已支付", "订单表"), False),
            (("订单表", "更新 1 行", "订单服务"), True),
            (("订单服务", "确认已处理", "支付服务"), True),
        ])


if __name__ == "__main__":
    unittest.main()
