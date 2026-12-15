"""离线测试精简生成器：防覆盖、非法输入、可编辑性、复杂布线、布局校验与复现性。"""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parents[1] / "skills/xg-drawio/scripts"
sys.path.insert(0, str(SCRIPTS))
import build_drawio as builder
import check_drawio as checker


SIMPLE_SPEC = {
    "id": "demo-flow",
    "name": "最小流程",
    "preset": "compact",
    "title": "最小流程示例",
    "nodes": [
        {"id": "n-a", "label": "入口节点", "role": "terminal", "cx": 150, "y": 110},
        {"id": "n-b", "label": "处理节点", "role": "action", "cx": 150, "y": 230},
    ],
    "edges": [
        {"from": "n-a", "to": "n-b", "label": "同步调用", "kind": "trunk"},
    ],
}


def parse_style(style):
    return dict(part.split("=", 1) for part in style.split(";") if "=" in part)


class BuildDrawioTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def run_cli(self, *argv, stdin_text=None):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "build_drawio.py"), *map(str, argv)],
            input=stdin_text, capture_output=True, text=True,
        )

    def test_no_overwrite_and_atomic_output_protection(self):
        spec_path = self.folder / "demo.spec.json"
        spec_path.write_text(json.dumps(SIMPLE_SPEC, ensure_ascii=False), encoding="utf-8")
        out_path = self.folder / "existing.drawio"
        out_path.write_bytes(b"keep-original")

        res = self.run_cli(spec_path, out_path)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("已存在", res.stderr)
        self.assertEqual(out_path.read_bytes(), b"keep-original")

        # 拒绝软链接目标，拒绝错误扩展名，拒绝不存在的输出目录
        link_path = self.folder / "link.drawio"
        link_path.symlink_to(out_path)
        self.assertNotEqual(self.run_cli(spec_path, link_path).returncode, 0)
        self.assertEqual(out_path.read_bytes(), b"keep-original")

        for bad_out in (self.folder / "bad.xml", self.folder / "no-such-dir" / "a.drawio"):
            res = self.run_cli(spec_path, bad_out)
            self.assertNotEqual(res.returncode, 0)
            self.assertFalse(bad_out.exists())

        # 失败时不遗留临时文件或半成品
        bad_spec = self.folder / "bad.spec.json"
        bad_spec.write_text("{broken json", encoding="utf-8")
        target = self.folder / "should-not-exist.drawio"
        self.assertNotEqual(self.run_cli(bad_spec, target).returncode, 0)
        self.assertFalse(target.exists())
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()),
                         ["bad.spec.json", "demo.spec.json", "existing.drawio", "link.drawio"])

    def test_invalid_inputs_rejected(self):
        bad_cases = [
            ("non_dict", []),
            ("empty_pages", {"pages": []}),
            ("extra_root_with_pages", {"pages": [SIMPLE_SPEC], "extra": 1}),
            ("unknown_page_key", {**SIMPLE_SPEC, "bogus": 1}),
            ("bad_preset", {**SIMPLE_SPEC, "preset": "unknown"}),
            ("unhashable_preset", {**SIMPLE_SPEC, "preset": []}),
            ("float_grid", {**SIMPLE_SPEC, "grid": 0.5}),
            ("bool_grid", {**SIMPLE_SPEC, "grid": True}),
            ("zero_grid", {**SIMPLE_SPEC, "grid": 0}),
            ("bad_bg", {**SIMPLE_SPEC, "background": "white"}),
            ("empty_nodes", {**SIMPLE_SPEC, "nodes": []}),
            ("dup_node_id", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "A", "x": 40, "y": 110},
                {"id": "n-a", "label": "B", "x": 40, "y": 230},
            ], "edges": []}),
            ("js_proto_id", {**SIMPLE_SPEC, "nodes": [
                {"id": "fill", "label": "A", "x": 40, "y": 110},
            ], "edges": []}),
            ("reserved_id", {**SIMPLE_SPEC, "nodes": [
                {"id": "legend-bar", "label": "A", "x": 40, "y": 110},
            ], "edges": []}),
            ("html_label", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "<b>粗体</b>", "x": 40, "y": 110},
            ], "edges": []}),
            ("bad_role", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "A", "role": "rainbow", "x": 40, "y": 110},
            ], "edges": []}),
            ("unhashable_role", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "A", "role": [], "x": 40, "y": 110},
            ], "edges": []}),
            ("unhashable_shape", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "A", "shape": [], "x": 40, "y": 110},
            ], "edges": []}),
            ("unhashable_group_ref", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "A", "group": [], "x": 40, "y": 110},
            ], "edges": []}),
            ("float_font_size", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "A", "font_size": 0.1, "x": 40, "y": 110},
            ], "edges": []}),
            ("tiny_font_size", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "A", "font_size": 4, "x": 40, "y": 110},
            ], "edges": []}),
            ("bad_shape", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "A", "shape": "star", "x": 40, "y": 110},
            ], "edges": []}),
            ("both_x_and_cx", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "A", "x": 40, "cx": 100, "y": 110},
            ], "edges": []}),
            ("negative_width", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "A", "x": 40, "y": 110, "w": -10},
            ], "edges": []}),
            ("nan_coord", {**SIMPLE_SPEC, "nodes": [
                {"id": "n-a", "label": "A", "x": float("nan"), "y": 110},
            ], "edges": []}),
            ("missing_edge_target", {**SIMPLE_SPEC, "edges": [
                {"from": "n-a", "to": "n-missing"},
            ]}),
            ("unhashable_edge_refs_and_enums", {**SIMPLE_SPEC, "edges": [
                {"from": [], "to": "n-b"},
            ]}),
            ("unhashable_edge_kind", {**SIMPLE_SPEC, "edges": [
                {"from": "n-a", "to": "n-b", "kind": []},
            ]}),
            ("unhashable_edge_route", {**SIMPLE_SPEC, "edges": [
                {"from": "n-a", "to": "n-b", "route": []},
            ]}),
            ("float_lane", {**SIMPLE_SPEC, "edges": [
                {"from": "n-a", "to": "n-b", "lane": 0.5},
            ]}),
            ("float_label_seg", {**SIMPLE_SPEC, "edges": [
                {"from": "n-a", "to": "n-b", "label_seg": 0.5},
            ]}),
            ("self_loop_edge", {**SIMPLE_SPEC, "edges": [
                {"from": "n-a", "to": "n-a", "label": "自环"},
            ]}),
            ("self_loop_sequence", {
                "id": "seq-self", "name": "自发", "preset": "sequence",
                "nodes": [{"id": "p-a", "label": "服务", "x": 60, "y": 80, "w": 140, "h": 300}],
                "messages": [{"from": "p-a", "to": "p-a", "label": "自调用", "y": 180}],
            }),
            ("bad_port", {**SIMPLE_SPEC, "edges": [
                {"from": "n-a", "to": "n-b", "from_port": "left:1.5"},
            ]}),
            ("via_x_missing_value", {**SIMPLE_SPEC, "edges": [
                {"from": "n-a", "to": "n-b", "route": "via_x"},
            ]}),
            ("points_empty", {**SIMPLE_SPEC, "edges": [
                {"from": "n-a", "to": "n-b", "route": "points", "points": []},
            ]}),
            ("group_cycle", {**SIMPLE_SPEC, "groups": [
                {"id": "g1", "label": "G1", "parent": "g2", "x": 20, "y": 100, "w": 300, "h": 200},
                {"id": "g2", "label": "G2", "parent": "g1", "x": 30, "y": 140, "w": 260, "h": 140},
            ]}),
            ("unhashable_group_tone", {**SIMPLE_SPEC, "groups": [
                {"id": "g1", "label": "G1", "tone": [], "x": 20, "y": 100, "w": 300, "h": 200},
            ]}),
            ("empty_auto_group", {**SIMPLE_SPEC, "groups": [
                {"id": "g1", "label": "空分区"},
            ]}),
            ("dup_multipage_names", {"pages": [
                {**SIMPLE_SPEC, "id": "p1", "name": "同名页"},
                {**SIMPLE_SPEC, "id": "p2", "name": "同名页"},
            ]}),
        ]
        for label, payload in bad_cases:
            with self.subTest(case=label), self.assertRaises(ValueError):
                builder.compile_spec(payload, check_layout=True)

        # CLI 遇到非法输入应清晰报错且不输出 Python traceback
        for bad_payload in (
            {**SIMPLE_SPEC, "grid": 0.5},
            {**SIMPLE_SPEC, "preset": []},
            {**SIMPLE_SPEC, "nodes": [{"id": "n-a", "label": "A", "role": [], "font_size": 0.1, "x": 40, "y": 110}], "edges": []},
            {**SIMPLE_SPEC, "edges": [{"from": "n-a", "to": "n-a"}]},
        ):
            res = self.run_cli("-", self.folder / "never.drawio", stdin_text=json.dumps(bad_payload, ensure_ascii=False))
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("生成失败", res.stderr)
            self.assertNotIn("Traceback", res.stderr)

        # 超大输入限制检查
        big = self.folder / "big.json"
        big.write_bytes(b" " * 32)
        with patch.object(builder, "SPEC_LIMIT", 16), self.assertRaisesRegex(ValueError, "大小上限"):
            builder.read_spec_text(str(big))

    def test_native_editability_containers_lca_and_sequence(self):
        spec = {
            "pages": [
                {
                    "id": "arch",
                    "name": "分区架构",
                    "preset": "wide",
                    "groups": [
                        {"id": "g-left", "label": "左侧区", "tone": "blue"},
                        {"id": "g-sub", "label": "内部子区", "parent": "g-left", "dashed": True},
                        {"id": "g-right", "label": "右侧区", "tone": "green"},
                    ],
                    "nodes": [
                        {"id": "n-1", "label": "服务 A", "group": "g-sub", "x": 80, "y": 180, "w": 160, "h": 56},
                        {"id": "n-2", "label": "服务 B", "group": "g-left", "x": 80, "y": 320, "w": 160, "h": 56},
                        {"id": "n-3", "label": "服务 C", "group": "g-right", "x": 420, "y": 180, "w": 160, "h": 56},
                    ],
                    "edges": [
                        {"id": "e-intra", "from": "n-1", "to": "n-2", "label": "区内调用"},
                        {"id": "e-cross", "from": "n-1", "to": "n-3", "label": "跨区投递", "kind": "async"},
                    ],
                },
                {
                    "id": "seq",
                    "name": "异步时序",
                    "preset": "sequence",
                    "nodes": [
                        {"id": "p-a", "label": "发送方", "role": "terminal", "x": 60, "y": 80, "w": 140, "h": 340},
                        {"id": "p-b", "label": "接收方", "role": "action", "x": 340, "y": 100, "w": 140, "h": 300},
                    ],
                    "messages": [
                        {"id": "m-1", "from": "p-a", "to": "p-b", "label": "投递消息", "kind": "async", "y": 200},
                        {"id": "m-2", "from": "p-b", "to": "p-a", "label": "确认回执", "kind": "reply", "y": 290},
                    ],
                },
            ]
        }
        out = self.folder / "multi.drawio"
        dest, plans, stats = builder.write_drawio(json.dumps(spec, ensure_ascii=False), out)
        self.assertEqual(dest, out)
        self.assertEqual(len(plans), 2)
        self.assertEqual(checker.check_file(out, strict=True), 2)
        self.assertGreater(stats["xml_chars"], stats["spec_chars"])

        doc = ET.parse(out).getroot()
        arch_cells = {c.get("id"): c for c in doc.findall("diagram")[0].findall(".//mxCell")}
        # 容器原生嵌套，节点相对父容器坐标，跨区边挂在 LCA
        self.assertEqual(arch_cells["g-sub"].get("parent"), "g-left")
        self.assertEqual(arch_cells["n-1"].get("parent"), "g-sub")
        self.assertEqual(arch_cells["e-intra"].get("parent"), "g-left")
        self.assertEqual(arch_cells["e-cross"].get("parent"), "1")
        for eid in ("e-intra", "e-cross"):
            st = parse_style(arch_cells[eid].get("style"))
            self.assertEqual(st["html"], "0")
            for key in ("exitX", "exitY", "entryX", "entryY"):
                self.assertIn(key, st)

        # 不等高生命线也能精确水平对齐
        seq_cells = {c.get("id"): c for c in doc.findall("diagram")[1].findall(".//mxCell")}
        for mid, expected_y in (("m-1", 200.0), ("m-2", 290.0)):
            edge = seq_cells[mid]
            st = parse_style(edge.get("style"))
            src_geo = seq_cells[edge.get("source")].find("mxGeometry")
            dst_geo = seq_cells[edge.get("target")].find("mxGeometry")
            sy = float(src_geo.get("y")) + float(src_geo.get("height")) * float(st["exitY"])
            ty = float(dst_geo.get("y")) + float(dst_geo.get("height")) * float(st["entryY"])
            self.assertAlmostEqual(sy, expected_y, places=2)
            self.assertAlmostEqual(ty, expected_y, places=2)

    def test_complex_routing_port_spread_and_parallel_loop_lanes(self):
        spec = {
            "id": "routing-test",
            "name": "布线范式",
            "preset": "wide",
            "width": 820,
            "height": 460,
            "nodes": [
                {"id": "n-hub", "label": "调度中心", "x": 160, "y": 170, "w": 180, "h": 110},
                {"id": "n-top", "label": "上游任务", "x": 480, "y": 70, "w": 160, "h": 56},
                {"id": "n-mid", "label": "主任务", "x": 480, "y": 197, "w": 160, "h": 56},
                {"id": "n-bot", "label": "兜底任务", "x": 480, "y": 324, "w": 160, "h": 56},
            ],
            "edges": [
                {"id": "e-1", "from": "n-hub", "to": "n-top", "from_port": "right", "to_port": "left", "route": "via_x", "via_x": 390},
                {"id": "e-2", "from": "n-hub", "to": "n-mid", "from_port": "right", "to_port": "left"},
                {"id": "e-3", "from": "n-hub", "to": "n-bot", "from_port": "right", "to_port": "left", "route": "via_x", "via_x": 430},
                {"id": "e-loop-0", "from": "n-bot", "to": "n-top", "label": "外环 0", "kind": "loop", "route": "loop-right", "lane": 0},
                {"id": "e-loop-1", "from": "n-mid", "to": "n-top", "label": "外环 1", "kind": "loop", "route": "loop-right", "lane": 1},
            ],
        }
        xml_text, plans = builder.compile_spec(spec, check_layout=True)
        self.assertEqual(builder.validate_layout(plans[0]), [])
        edges = {e["id"]: e for e in plans[0]["edges"]}
        # 同侧 3 条出边自动按目标纵坐标递增分槽，无重叠
        ys = [edges["e-1"]["from_port"][1], edges["e-2"]["from_port"][1], edges["e-3"]["from_port"][1]]
        self.assertEqual(ys, sorted(ys))
        self.assertEqual(len(set(ys)), 3)
        # 两条同侧外回路按 lane 错开
        x0 = edges["e-loop-0"]["waypoints"][0][0]
        x1 = edges["e-loop-1"]["waypoints"][0][0]
        self.assertGreaterEqual(x1 - x0, builder.LANE_STEP)
        self.assertIn("mxGraphModel", xml_text)

    def test_layout_validator_catches_overlaps_crossings_and_bounds(self):
        # 1. 节点重叠
        overlap = {
            "id": "bad1", "name": "重叠", "width": 500, "height": 300,
            "nodes": [
                {"id": "n-1", "label": "A", "x": 60, "y": 80, "w": 160, "h": 60},
                {"id": "n-2", "label": "B", "x": 160, "y": 100, "w": 160, "h": 60},
            ],
        }
        with self.assertRaisesRegex(ValueError, "重叠"):
            builder.compile_spec(overlap, check_layout=True)

        # 2. 边穿过中间节点
        through = {
            "id": "bad2", "name": "穿节点", "width": 500, "height": 420,
            "nodes": [
                {"id": "n-1", "label": "上", "cx": 250, "y": 40, "w": 160, "h": 56},
                {"id": "n-mid", "label": "中", "cx": 250, "y": 170, "w": 160, "h": 56},
                {"id": "n-3", "label": "下", "cx": 250, "y": 300, "w": 160, "h": 56},
            ],
            "edges": [
                {"id": "e-pierce", "from": "n-1", "to": "n-3", "route": "direct"},
            ],
        }
        with self.assertRaisesRegex(ValueError, "穿过节点"):
            builder.compile_spec(through, check_layout=True)

        # 3. 两条边共线重合
        coincident = {
            "id": "bad3", "name": "重合", "width": 600, "height": 300,
            "nodes": [
                {"id": "n-1", "label": "左", "x": 40, "y": 100, "w": 140, "h": 60},
                {"id": "n-2", "label": "右", "x": 400, "y": 100, "w": 140, "h": 60},
            ],
            "edges": [
                {"id": "e-a", "from": "n-1", "to": "n-2", "from_port": "right:0.5", "to_port": "left:0.5"},
                {"id": "e-b", "from": "n-2", "to": "n-1", "from_port": "left:0.5", "to_port": "right:0.5"},
            ],
        }
        with self.assertRaisesRegex(ValueError, "重合"):
            builder.compile_spec(coincident, check_layout=True)

        # 4. 子节点压住容器标题
        clip_header = {
            "id": "bad4", "name": "压标题", "width": 500, "height": 300,
            "groups": [{"id": "g-1", "label": "分区标题", "x": 40, "y": 40, "w": 300, "h": 200}],
            "nodes": [{"id": "n-1", "label": "节点", "group": "g-1", "x": 80, "y": 50, "w": 160, "h": 56}],
        }
        with self.assertRaisesRegex(ValueError, "遮挡分区标题"):
            builder.compile_spec(clip_header, check_layout=True)

        # 5. 上下节点错用 top -> bottom 端口穿过源和目标节点自身
        wrong_ports = {
            "id": "bad5", "name": "反端口穿自身", "width": 500, "height": 360,
            "nodes": [
                {"id": "n-a", "label": "上节点", "cx": 250, "y": 50, "w": 180, "h": 56},
                {"id": "n-b", "label": "下节点", "cx": 250, "y": 210, "w": 180, "h": 56},
            ],
            "edges": [
                {"id": "e-backwards", "from": "n-a", "to": "n-b", "from_port": "top", "to_port": "bottom", "route": "direct"},
            ],
        }
        with self.assertRaisesRegex(ValueError, "穿过节点"):
            builder.compile_spec(wrong_ports, check_layout=True)

        # 6. 时序消息同一 y 相向重合
        seq_overlap = {
            "id": "bad6", "name": "时序重合", "preset": "sequence", "width": 520, "height": 420,
            "nodes": [
                {"id": "p-a", "label": "服务A", "x": 60, "y": 40, "w": 140, "h": 320},
                {"id": "p-b", "label": "服务B", "x": 320, "y": 40, "w": 140, "h": 320},
            ],
            "messages": [
                {"id": "m-1", "from": "p-a", "to": "p-b", "label": "请求", "y": 180},
                {"id": "m-2", "from": "p-b", "to": "p-a", "label": "返回", "y": 180},
            ],
        }
        with self.assertRaisesRegex(ValueError, "重叠"):
            builder.compile_spec(seq_overlap, check_layout=True)

        # 7. 标签偏移越画布 & 外侧长标签越画布
        label_oob = {
            "id": "bad7", "name": "标签越界", "width": 500, "height": 300,
            "nodes": [
                {"id": "n-a", "label": "入口", "cx": 250, "y": 40, "w": 160, "h": 56},
                {"id": "n-b", "label": "终点", "cx": 250, "y": 180, "w": 160, "h": 56},
            ],
            "edges": [
                {"id": "e-far", "from": "n-a", "to": "n-b", "label": "标签", "label_offset": [-500, 0]},
            ],
        }
        with self.assertRaisesRegex(ValueError, "标签超出画布范围"):
            builder.compile_spec(label_oob, check_layout=True)

        outer_long_label = {
            "id": "bad8", "name": "外侧长标签", "width": 440, "height": 340,
            "nodes": [
                {"id": "n-a", "label": "节点一", "x": 70, "y": 40, "w": 160, "h": 56},
                {"id": "n-b", "label": "节点二", "x": 70, "y": 200, "w": 160, "h": 56},
            ],
            "edges": [
                {"id": "e-loop", "from": "n-b", "to": "n-a", "label": "非常非常长的外侧回路条件标签", "route": "loop-left", "clearance": 36},
            ],
        }
        with self.assertRaisesRegex(ValueError, "标签超出画布范围"):
            builder.compile_spec(outer_long_label, check_layout=True)

        # 8. 节点过窄塞入长文案溢出
        squeezed_node = {
            "id": "bad9", "name": "节点溢出", "width": 500, "height": 300,
            "nodes": [
                {"id": "n-tiny", "label": "这是一段明显超过窄框容纳能力的中文长文案", "x": 60, "y": 80, "w": 80, "h": 50},
            ],
        }
        with self.assertRaisesRegex(ValueError, "容不下文案"):
            builder.compile_spec(squeezed_node, check_layout=True)

        # --no-layout-check 可跳过布局报错，但仍执行严格 XML 检查
        xml_text, _ = builder.compile_spec(through, check_layout=False)
        self.assertIn("e-pierce", xml_text)

    def test_stdin_stats_and_deterministic_reproducibility(self):
        spec_text = json.dumps(SIMPLE_SPEC, ensure_ascii=False)
        out1 = self.folder / "r1.drawio"
        out2 = self.folder / "r2.drawio"

        r1 = self.run_cli("-", out1, "--stats", stdin_text=spec_text)
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertIn("展开", r1.stdout)
        self.assertIn("输入缩减", r1.stdout)

        r2 = self.run_cli("-", out2, stdin_text=spec_text)
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertEqual(out1.read_bytes(), out2.read_bytes())


if __name__ == "__main__":
    unittest.main()
