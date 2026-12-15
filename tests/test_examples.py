"""Test the actual example diagrams, including the paths that must not exist."""
from pathlib import Path
import re
import sys
import unittest
import xml.etree.ElementTree as ET

DRAW = Path(__file__).resolve().parents[1] / "skills/xg-drawio"
sys.path.insert(0, str(DRAW / "scripts"))
import build_drawio as builder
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

    def test_outbox_event_flow_architecture_and_routing(self):
        page, = pages("outbox-event-flow")
        cells = {c.get("id"): c for c in page.find("mxGraphModel").find("root").findall("mxCell")}
        self.assertIn("同库事务原子提交", cells["subtitle"].get("value"))
        self.assertIn("至少投递一次", cells["subtitle"].get("value"))
        self.assertIn("仅跳过已成功处理的 event_id", cells["subtitle"].get("value"))

        # 验证生产与消费双侧原生嵌套事务容器
        self.assertEqual(cells["g-tx"].get("parent"), "g-producer")
        self.assertIn("dashed=1", cells["g-tx"].get("style"))
        self.assertEqual(cells["n-order-db"].get("parent"), "g-tx")
        self.assertEqual(cells["n-outbox-db"].get("parent"), "g-tx")
        self.assertEqual(cells["g-consumer-tx"].get("parent"), "g-consumer")
        self.assertIn("dashed=1", cells["g-consumer-tx"].get("style"))
        self.assertEqual(cells["n-dedup-db"].get("parent"), "g-consumer-tx")
        self.assertEqual(cells["n-inventory-db"].get("parent"), "g-consumer-tx")

        # 跨区边挂在公共祖先根层，区内边挂在所属容器内
        for cross_id in ("e-publish", "e-ack", "e-consume", "e-dlq"):
            self.assertEqual(cells[cross_id].get("parent"), "1")
        for intra_id in ("e-submit", "e-write-order", "e-write-outbox", "e-poll", "e-mark-sent"):
            self.assertEqual(cells[intra_id].get("parent"), "g-producer")
        for intra_id in ("e-skip", "e-dedup", "e-inventory", "e-ack-done"):
            self.assertEqual(cells[intra_id].get("parent"), "g-consumer")

        # 验证全部技术关系，且无误导性的跨侧 6->7 编号或错误路径
        edges = transitions(page)
        self.assertCountEqual(edges, [
            ("下单请求", "提交", "订单服务"),
            ("订单服务", "写订单", "订单表\n写入订单"),
            ("订单服务", "写待发事件", "发件箱表\n待发送事件"),
            ("发件箱表\n待发送事件", "待发事件", "中继投递任务\n定时拉取待发"),
            ("中继投递任务\n定时拉取待发", "投递事件", "订单事件主题\norder.created"),
            ("订单事件主题\norder.created", "确认入队", "中继投递任务\n定时拉取待发"),
            ("中继投递任务\n定时拉取待发", "标记\n已发送", "发件箱表\n待发送事件"),
            ("订单事件主题\norder.created", "投递", "履约消费服务\n订阅并查重"),
            ("履约消费服务\n订阅并查重", "已处理过", "跳过重复\n直接确认"),
            ("履约消费服务\n订阅并查重", "首次写去重", "已处理事件表\nevent_id 唯一"),
            ("履约消费服务\n订阅并查重", "同事务扣库存", "库存与履约表\n扣减库存"),
            ("库存与履约表\n扣减库存", "提交成功", "事务提交后\n确认消费"),
            ("履约消费服务\n订阅并查重", "重试耗尽\n转入死信", "死信队列 DLQ\n待告警与补偿"),
        ])
        for cid, cell in cells.items():
            if cell.get("edge") == "1":
                style = cell.get("style", "")
                for key in ("exitX=", "exitY=", "entryX=", "entryY="):
                    self.assertIn(key, style, f"{cid} missing {key}")
        self.assertIn("dashed=1", cells["e-poll"].get("style"))
        self.assertIn("dashed=1", cells["e-consume"].get("style"))
        self.assertIn("endArrow=open", cells["e-ack"].get("style"))
        self.assertNotIn("dashed=1", cells["e-publish"].get("style"))
        # 确认无冗余图例条
        self.assertNotIn("legend-bar", cells)

    def test_payment_retry_flow_branches_and_mobile_width(self):
        page, = pages("payment-retry-flow")
        model = page.find("mxGraphModel")
        self.assertLessEqual(float(model.get("pageWidth")), 680.0)
        cells = {c.get("id"): c for c in model.find("root").findall("mxCell")}
        self.assertIn("渠道支持幂等", cells["subtitle"].get("value"))
        self.assertIn("最多重试 2 次", cells["subtitle"].get("value"))
        self.assertIn("处理中", cells["n-scope-note"].get("value"))
        self.assertIn("查单对账", cells["n-scope-note"].get("value"))
        self.assertNotIn("legend-bar", cells)

        edges = transitions(page)
        self.assertCountEqual(edges, [
            ("发起扣款请求", "", "调用渠道扣款\n携带同一幂等键"),
            ("调用渠道扣款\n携带同一幂等键", "", "超时或断网？"),
            ("超时或断网？", "是", "已重试满\n2 次？"),
            ("已重试满\n2 次？", "未满", "指数退避等待\n准备下次重试"),
            ("指数退避等待\n准备下次重试", "同键重试", "调用渠道扣款\n携带同一幂等键"),
            ("已重试满\n2 次？", "已满", "挂起待查单对账\n不直接判失败"),
            ("超时或断网？", "否，终态响应", "渠道返回\n扣款成功？"),
            ("渠道返回\n扣款成功？", "是", "更新订单为已支付"),
            ("渠道返回\n扣款成功？", "明确拒绝", "标记扣款失败\n不再重试"),
        ])
        # 三个终态均无出边；超时分支不直连失败终态；明确拒绝不进入重试回路；不把“处理中”送入重试
        outgoing = {}
        for src, _, dst in edges:
            outgoing.setdefault(src, []).append(dst)
        for terminal in ("更新订单为已支付", "挂起待查单对账\n不直接判失败", "标记扣款失败\n不再重试"):
            self.assertNotIn(terminal, outgoing)
        self.assertNotIn("标记扣款失败\n不再重试", outgoing["超时或断网？"])
        self.assertNotIn("发起扣款请求", outgoing["指数退避等待\n准备下次重试"])

    def test_new_examples_reproducible_and_compact_from_specs(self):
        for name in ("outbox-event-flow", "payment-retry-flow"):
            with self.subTest(example=name):
                spec_path = DRAW / "examples" / f"{name}.spec.json"
                drawio_path = DRAW / "examples" / f"{name}.drawio"
                spec_text = spec_path.read_text(encoding="utf-8")
                xml_text, plans = builder.compile_spec(
                    __import__("json").loads(spec_text), check_layout=True
                )
                self.assertEqual(builder.validate_layout(plans[0]), [])
                self.assertEqual(xml_text, drawio_path.read_text(encoding="utf-8"))
                stats = builder.measure_reduction(spec_text, xml_text)
                self.assertGreaterEqual(stats["expansion_ratio"], 3.0)
                self.assertGreaterEqual(stats["input_saved_pct"], 65.0)


if __name__ == "__main__":
    unittest.main()
