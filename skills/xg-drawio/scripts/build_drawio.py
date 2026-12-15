"""从精简 JSON 描述生成纯原生可编辑 .drawio 文件（仅用 Python 3.9+ 标准库）。

适用范围：新建流程图、状态图、分区架构图与时序图；自动展开稳定 ID、统一样式、
网格对齐、容器相对坐标、显式锚点、通道/回路布线、标签避让及严格结构与布局校验。
局部修改已有 .drawio 请改用 edit_page.py。默认拒绝覆盖已有输出文件。
"""
import argparse
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
from check_drawio import FILE_LIMIT, JS_PROTOTYPE_KEYS, MARKUP, check_file

SPEC_LIMIT = 4 * 1024 * 1024
GRID_DEFAULT = 10
LANE_STEP = 28
LOOP_CLEARANCE = 44
GROUP_HEADER_HEIGHT = 42

PRESETS = {
    "compact": {
        "title_font": 30,
        "subtitle_font": 18,
        "group_font": 19,
        "node_font": 21,
        "edge_font": 18,
        "min_node_w": 180,
        "min_node_h": 58,
        "margin": 24,
        "legend_font": 16,
    },
    "wide": {
        "title_font": 30,
        "subtitle_font": 18,
        "group_font": 19,
        "node_font": 19,
        "edge_font": 16,
        "min_node_w": 160,
        "min_node_h": 56,
        "margin": 28,
        "legend_font": 15,
    },
    "sequence": {
        "title_font": 30,
        "subtitle_font": 18,
        "group_font": 19,
        "node_font": 20,
        "edge_font": 18,
        "min_node_w": 150,
        "min_node_h": 380,
        "margin": 32,
        "legend_font": 16,
    },
}

# 保留仓库既有清晰配色，并补充克制的失败终态与浅色分区容器。
NODE_ROLES = {
    "terminal": {"fill": "#142F3C", "stroke": "#142F3C", "font": "#FFFFFF", "bold": 1},
    "action": {"fill": "#EAF1FC", "stroke": "#3362AE", "font": "#204882", "bold": 1},
    "decision": {"fill": "#FFFFFF", "stroke": "#142F3C", "font": "#142F3C", "bold": 1},
    "success": {"fill": "#E3F6EF", "stroke": "#087B69", "font": "#075B4C", "bold": 1},
    "warn": {"fill": "#FFF1DF", "stroke": "#CA5A1B", "font": "#A8430D", "bold": 1},
    "muted": {"fill": "#F2F5F8", "stroke": "#8095A4", "font": "#435F72", "bold": 1},
    "danger": {"fill": "#FDECEC", "stroke": "#C0392B", "font": "#8E241C", "bold": 1},
    "note": {"fill": "#F8FAFC", "stroke": "#94A3B8", "font": "#435F72", "bold": 0},
}

GROUP_TONES = {
    "neutral": {"fill": "#F8FAFC", "stroke": "#CBD5E1", "font": "#334155"},
    "blue": {"fill": "#F5F8FE", "stroke": "#B8CBEB", "font": "#204882"},
    "green": {"fill": "#F3FBF7", "stroke": "#A8DEC9", "font": "#075B4C"},
    "amber": {"fill": "#FFF9F0", "stroke": "#EBC79E", "font": "#A8430D"},
    "red": {"fill": "#FEF5F5", "stroke": "#E6B8B3", "font": "#8E241C"},
}

EDGE_TONES = {
    "neutral": "#435F72",
    "accent": "#3362AE",
    "success": "#087B69",
    "warn": "#A8430D",
    "danger": "#C0392B",
}

EDGE_KINDS = {
    "trunk": {"tone": "neutral", "width": 2.5, "dashed": False, "dash": "", "arrow": "block", "fill": 1},
    "branch": {"tone": "neutral", "width": 2.5, "dashed": False, "dash": "", "arrow": "block", "fill": 1},
    "async": {"tone": "accent", "width": 2.2, "dashed": True, "dash": "8 5", "arrow": "block", "fill": 1},
    "reply": {"tone": "success", "width": 2.2, "dashed": True, "dash": "6 4", "arrow": "open", "fill": 0},
    "loop": {"tone": "warn", "width": 2.2, "dashed": False, "dash": "", "arrow": "block", "fill": 1},
    "fail": {"tone": "danger", "width": 2.2, "dashed": False, "dash": "", "arrow": "block", "fill": 1},
}

VALID_SHAPES = frozenset({"rect", "pill", "diamond", "db", "queue", "note", "lifeline"})
VALID_ROUTES = frozenset({
    "auto", "direct", "via_x", "via_y", "points",
    "loop-left", "loop-right", "loop-top", "loop-bottom",
})
VALID_SIDES = frozenset({"top", "bottom", "left", "right"})
VALID_LABEL_SIDES = frozenset({"auto", "top", "bottom", "left", "right", "center"})
PAGE_KEYS = frozenset({
    "id", "name", "preset", "title", "subtitle", "width", "height",
    "background", "grid", "groups", "nodes", "edges", "messages", "legend",
})
GROUP_KEYS = frozenset({"id", "label", "parent", "tone", "dashed", "x", "y", "w", "h", "pad"})
NODE_KEYS = frozenset({
    "id", "label", "role", "shape", "group", "x", "y", "cx", "cy",
    "w", "h", "font_size",
})
EDGE_KEYS = frozenset({
    "id", "from", "to", "label", "kind", "tone", "dashed",
    "from_port", "to_port", "route", "via_x", "via_y", "points",
    "lane", "clearance", "label_pos", "label_seg", "label_side", "label_offset",
})
MSG_KEYS = frozenset({"id", "from", "to", "label", "kind", "tone", "y"})

ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_keys(obj, allowed, context):
    require(isinstance(obj, dict), f"{context} 必须是 JSON 对象")
    unknown = sorted(set(obj) - allowed)
    require(not unknown, f"{context} 包含未定义字段: {', '.join(unknown)}")


def check_number(value, name, *, positive=False, non_negative=False, lo=None, hi=None):
    require(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value),
            f"{name} 必须是有限数字")
    value = float(value)
    if positive:
        require(value > 0, f"{name} 必须大于 0")
    if non_negative:
        require(value >= 0, f"{name} 不能为负数")
    if lo is not None:
        require(value >= lo, f"{name} 不能小于 {lo}")
    if hi is not None:
        require(value <= hi, f"{name} 不能大于 {hi}")
    return value


def check_int(value, name, *, lo=None, hi=None):
    require(isinstance(value, int) and not isinstance(value, bool), f"{name} 必须是整数")
    if lo is not None:
        require(value >= lo, f"{name} 不能小于 {lo}")
    if hi is not None:
        require(value <= hi, f"{name} 不能大于 {hi}")
    return value


def check_enum(value, valid, name):
    require(isinstance(value, str) and value in valid, f"{name} 非法: {value!r}")
    return value


def check_ref(value, table, name):
    require(isinstance(value, str) and value in table, f"{name} 引用了不存在的对象 {value!r}")
    return value


def check_plain_text(value, name, *, allow_empty=False):
    require(isinstance(value, str), f"{name} 必须是字符串")
    if not allow_empty:
        require(value.strip() != "", f"{name} 不能为空")
    require(not MARKUP.search(value), f"{name} 包含 HTML 标签，新图请用纯文本和换行符")
    return value


def check_id(ident, name, seen):
    require(isinstance(ident, str) and ID_PATTERN.fullmatch(ident),
            f"{name} 非法 ({ident!r})，请使用字母数字与 - _ . 组合")
    require(ident not in ("0", "1") and not ident.startswith("legend-item-"),
            f"{name} 不能使用保留单元格 ID {ident!r}")
    require(ident not in JS_PROTOTYPE_KEYS,
            f"{name} {ident!r} 与 JavaScript 原型属性冲突，请加前缀如 n-{ident}")
    require(ident not in seen, f"重复的 ID: {ident!r}")
    seen.add(ident)
    return ident


def snap(value, grid):
    return round(value / grid) * grid


def fmt_num(value):
    rounded = round(float(value), 6)
    if abs(rounded - round(rounded)) < 1e-6:
        return str(int(round(rounded)))
    return f"{rounded:.6f}".rstrip("0").rstrip(".")


def estimate_text_box(text, font_size):
    lines = text.split("\n") if text else [""]
    max_w = 0.0
    for line in lines:
        w = 0.0
        for ch in line:
            code = ord(ch)
            if code > 127:
                w += font_size * 1.02
            elif ch.isspace():
                w += font_size * 0.35
            elif ch in "ilI1.,:;|!":
                w += font_size * 0.42
            else:
                w += font_size * 0.60
        max_w = max(max_w, w)
    height = len(lines) * font_size * 1.42
    return max_w, height


def auto_node_size(label, shape, font_size, preset, grid):
    text_w, text_h = estimate_text_box(label, font_size)
    min_w = preset["min_node_w"]
    min_h = preset["min_node_h"]
    if shape == "diamond":
        w = max(min_w, text_w * 1.55 + 44)
        h = max(96, text_h * 1.75 + 44)
    elif shape == "db":
        w = max(min_w, text_w + font_size * 2.2)
        h = max(min_h + 16, text_h + 38)
    elif shape == "lifeline":
        w = max(min_w, text_w + font_size * 2.2)
        h = max(min_h, 360)
    else:
        w = max(min_w, text_w + font_size * 2.2)
        h = max(min_h, text_h + 24)
    return snap(w, grid), snap(h, grid)


def parse_port(raw, context):
    """解析端口描述，返回 (side_or_none, (rx, ry)_or_none)。裸方向名留待同侧自动分槽。"""
    if raw is None:
        return None, None
    if isinstance(raw, str):
        parts = raw.split(":", 1)
        side = parts[0].strip()
        require(side in VALID_SIDES, f"{context} 端口方向非法: {raw!r}")
        if len(parts) == 1:
            return side, None
        try:
            ratio = float(parts[1])
        except ValueError as exc:
            raise ValueError(f"{context} 端口比例非法: {raw!r}") from exc
        check_number(ratio, f"{context} 端口比例", lo=0.0, hi=1.0)
        return side, side_to_port(side, ratio)
    if isinstance(raw, list) and len(raw) == 2:
        rx = check_number(raw[0], f"{context}[0]", lo=0.0, hi=1.0)
        ry = check_number(raw[1], f"{context}[1]", lo=0.0, hi=1.0)
        side = None
        if ry == 0.0:
            side = "top"
        elif ry == 1.0:
            side = "bottom"
        elif rx == 0.0:
            side = "left"
        elif rx == 1.0:
            side = "right"
        return side, (rx, ry)
    raise ValueError(f"{context} 端口格式应为 'left'/'right:0.3' 或 [x, y]")


def port_point(box, port):
    return (box["x"] + box["w"] * port[0], box["y"] + box["h"] * port[1])


def infer_sides(src, dst, route):
    if route == "loop-left":
        return "left", "left"
    if route == "loop-right":
        return "right", "right"
    if route == "loop-top":
        return "top", "top"
    if route == "loop-bottom":
        return "bottom", "bottom"
    scx, scy = src["x"] + src["w"] / 2.0, src["y"] + src["h"] / 2.0
    dcx, dcy = dst["x"] + dst["w"] / 2.0, dst["y"] + dst["h"] / 2.0
    dx, dy = dcx - scx, dcy - scy
    if route == "via_x":
        return ("right", "left") if dx >= 0 else ("left", "right")
    if route == "via_y":
        return ("bottom", "top") if dy >= 0 else ("top", "bottom")
    if abs(dx) > abs(dy) * 1.15:
        return ("right", "left") if dx >= 0 else ("left", "right")
    return ("bottom", "top") if dy >= 0 else ("top", "bottom")


def spread_ratios(count):
    if count <= 1:
        return [0.5]
    if count == 2:
        return [0.32, 0.68]
    if count == 3:
        return [0.24, 0.5, 0.76]
    step = 0.68 / (count - 1)
    return [round(0.16 + i * step, 3) for i in range(count)]


def side_to_port(side, ratio):
    if side == "top":
        return (ratio, 0.0)
    if side == "bottom":
        return (ratio, 1.0)
    if side == "left":
        return (0.0, ratio)
    return (1.0, ratio)


def clean_polyline(pts):
    """去掉相邻重复点及冗余共线中间点。"""
    dedup = []
    for pt in pts:
        if not dedup or math.hypot(pt[0] - dedup[-1][0], pt[1] - dedup[-1][1]) > 0.5:
            dedup.append((float(pt[0]), float(pt[1])))
    if len(dedup) <= 2:
        return dedup
    out = [dedup[0]]
    for i in range(1, len(dedup) - 1):
        a, b, c = out[-1], dedup[i], dedup[i + 1]
        collinear_x = abs(a[0] - b[0]) < 0.5 and abs(b[0] - c[0]) < 0.5
        collinear_y = abs(a[1] - b[1]) < 0.5 and abs(b[1] - c[1]) < 0.5
        if collinear_x or collinear_y:
            continue
        out.append(b)
    out.append(dedup[-1])
    return out


def segment_hits_box(p1, p2, box, pad=2.0):
    """检查正交或一般线段是否穿过矩形内部（端点触边不计）。"""
    x1, y1 = p1
    x2, y2 = p2
    left = box["x"] + pad
    right = box["x"] + box["w"] - pad
    top = box["y"] + pad
    bottom = box["y"] + box["h"] - pad
    if left >= right or top >= bottom:
        return False
    if abs(x1 - x2) < 0.5:
        x = (x1 + x2) / 2.0
        lo, hi = min(y1, y2), max(y1, y2)
        return left < x < right and hi > top and lo < bottom
    if abs(y1 - y2) < 0.5:
        y = (y1 + y2) / 2.0
        lo, hi = min(x1, x2), max(x1, x2)
        return top < y < bottom and hi > left and lo < right
    # 一般线段使用 Liang-Barsky 裁剪
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - left), (dx, right - x1), (-dy, y1 - top), (dy, bottom - y1)):
        if p == 0:
            if q <= 0:
                return False
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
    return t0 < t1 - 1e-4


def polyline_hits_any(poly, obstacles):
    for i in range(len(poly) - 1):
        for box in obstacles:
            if segment_hits_box(poly[i], poly[i + 1], box):
                return True
    return False


def build_orthogonal_waypoints(start, end, src_side, dst_side, route, edge, nodes, grid):
    """按路由范式生成画布坐标下的折点列表与完整折线。"""
    sx, sy = start
    tx, ty = end
    obstacles = [n for nid, n in nodes.items() if nid not in (edge["from"], edge["to"])]

    if route == "points":
        pts = edge["points"]
        poly = clean_polyline([start, *pts, end])
        return pts, poly

    if route == "via_x":
        vx = edge["via_x"]
        pts = [(vx, sy), (vx, ty)]
        poly = clean_polyline([start, *pts, end])
        return poly[1:-1], poly

    if route == "via_y":
        vy = edge["via_y"]
        pts = [(sx, vy), (tx, vy)]
        poly = clean_polyline([start, *pts, end])
        return poly[1:-1], poly

    if route in ("loop-left", "loop-right", "loop-top", "loop-bottom"):
        clearance = edge["clearance"] + edge["lane"] * LANE_STEP
        if route in ("loop-left", "loop-right"):
            y_lo, y_hi = min(sy, ty) - 12, max(sy, ty) + 12
            span_boxes = [nodes[edge["from"]], nodes[edge["to"]]] + [
                n for n in obstacles if n["y"] + n["h"] > y_lo and n["y"] < y_hi
            ]
            if route == "loop-left":
                edge_x = min(b["x"] for b in span_boxes) - clearance
            else:
                edge_x = max(b["x"] + b["w"] for b in span_boxes) + clearance
            vx = snap(edge_x, grid)
            pts = [(vx, sy), (vx, ty)]
        else:
            x_lo, x_hi = min(sx, tx) - 12, max(sx, tx) + 12
            span_boxes = [nodes[edge["from"]], nodes[edge["to"]]] + [
                n for n in obstacles if n["x"] + n["w"] > x_lo and n["x"] < x_hi
            ]
            if route == "loop-top":
                edge_y = min(b["y"] for b in span_boxes) - clearance
            else:
                edge_y = max(b["y"] + b["h"] for b in span_boxes) + clearance
            vy = snap(edge_y, grid)
            pts = [(sx, vy), (tx, vy)]
        poly = clean_polyline([start, *pts, end])
        return poly[1:-1], poly

    # direct / auto
    src_horiz = src_side in ("left", "right")
    dst_horiz = dst_side in ("left", "right")
    # 同轴直连
    if src_horiz and dst_horiz and abs(sy - ty) < 1.0:
        poly = clean_polyline([start, end])
        if route == "direct" or not polyline_hits_any(poly, obstacles):
            return [], poly
    if (not src_horiz) and (not dst_horiz) and abs(sx - tx) < 1.0:
        poly = clean_polyline([start, end])
        if route == "direct" or not polyline_hits_any(poly, obstacles):
            return [], poly

    # 正交单折（L 形）
    if src_horiz and not dst_horiz:
        corner = (tx, sy)
        poly = clean_polyline([start, corner, end])
        if route == "direct" or not polyline_hits_any(poly, obstacles):
            return ([corner] if len(poly) > 2 else []), poly
    if (not src_horiz) and dst_horiz:
        corner = (sx, ty)
        poly = clean_polyline([start, corner, end])
        if route == "direct" or not polyline_hits_any(poly, obstacles):
            return ([corner] if len(poly) > 2 else []), poly

    # 同向 Z 折或避障通道
    lane_delta = edge["lane"] * LANE_STEP
    if src_horiz and dst_horiz:
        base_x = snap((sx + tx) / 2.0, grid) + lane_delta
        candidates = [base_x]
        if route == "auto":
            for step in (30, -30, 60, -60, 100, -100):
                candidates.append(base_x + step)
        for vx in candidates:
            poly = clean_polyline([start, (vx, sy), (vx, ty), end])
            if route == "direct" or not polyline_hits_any(poly, obstacles):
                return poly[1:-1], poly
        poly = clean_polyline([start, (base_x, sy), (base_x, ty), end])
        return poly[1:-1], poly

    base_y = snap((sy + ty) / 2.0, grid) + lane_delta
    candidates = [base_y]
    if route == "auto":
        for step in (30, -30, 60, -60, 100, -100):
            candidates.append(base_y + step)
    for vy in candidates:
        poly = clean_polyline([start, (sx, vy), (tx, vy), end])
        if route == "direct" or not polyline_hits_any(poly, obstacles):
            return poly[1:-1], poly
    poly = clean_polyline([start, (sx, base_y), (tx, base_y), end])
    return poly[1:-1], poly


def compute_label_placement(poly, label, font_size, edge):
    """选择远离折点与箭头的最长清晰直线段，计算 draw.io 相对坐标 x 与偏移 offset。"""
    if not label:
        return 0.0, (0.0, 0.0)
    seg_lens = [math.hypot(poly[i + 1][0] - poly[i][0], poly[i + 1][1] - poly[i][1])
                for i in range(len(poly) - 1)]
    total = sum(seg_lens)
    if total < 1.0:
        return 0.0, (0.0, 0.0)

    seg_idx = edge["label_seg"]
    if seg_idx is None:
        # 优先选择最长的直线段，略微避开紧邻箭头的极短末段
        best_score = -1.0
        seg_idx = 0
        for idx, length in enumerate(seg_lens):
            score = length
            if len(seg_lens) >= 3 and idx == len(seg_lens) - 1:
                score *= 0.85
            if score > best_score:
                best_score = score
                seg_idx = idx
    else:
        require(0 <= seg_idx < len(seg_lens),
                f"边 {edge['id']} 的 label_seg={seg_idx} 超出折线段数 {len(seg_lens)}")

    if edge["label_pos"] is not None:
        rel_x = edge["label_pos"]
    else:
        prefix = sum(seg_lens[:seg_idx])
        mid = prefix + seg_lens[seg_idx] * 0.5
        rel_x = round((mid / total) * 2.0 - 1.0, 3)

    if edge["label_offset"] is not None:
        return rel_x, (edge["label_offset"][0], edge["label_offset"][1])

    p1, p2 = poly[seg_idx], poly[seg_idx + 1]
    horiz = abs(p1[1] - p2[1]) <= abs(p1[0] - p2[0])
    side = edge["label_side"]
    text_w, text_h = estimate_text_box(label, font_size)

    if side == "center":
        return rel_x, (0.0, 0.0)
    if side == "auto":
        if horiz:
            side = "top"
        else:
            # 竖段优先放外侧（左回路放左，右回路放右，否则按段相对中心方向）
            if edge["route"] == "loop-left":
                side = "left"
            elif edge["route"] == "loop-right":
                side = "right"
            else:
                side = "right" if p1[0] >= poly[0][0] else "left"

    if side == "top":
        return rel_x, (0.0, -round(text_h * 0.5 + 10))
    if side == "bottom":
        return rel_x, (0.0, round(text_h * 0.5 + 10))
    if side == "left":
        return rel_x, (-round(text_w * 0.5 + 12), 0.0)
    return rel_x, (round(text_w * 0.5 + 12), 0.0)


def find_lca(group_a, group_b, groups):
    """查找两个容器在容器树中的最近公共祖先，跨根则返回 '1'。"""
    chain_a = []
    cur = group_a
    while cur:
        chain_a.append(cur)
        cur = groups[cur]["parent"]
    set_a = set(chain_a)
    cur = group_b
    while cur:
        if cur in set_a:
            return cur
        cur = groups[cur]["parent"]
    return "1"


def polyline_point_at(poly, rel_x):
    """按 draw.io 相对参数 rel_x (-1..1) 求折线上的锚点坐标。"""
    seg_lens = [math.hypot(poly[i + 1][0] - poly[i][0], poly[i + 1][1] - poly[i][1])
                for i in range(len(poly) - 1)]
    total = sum(seg_lens)
    if total < 1e-6:
        return poly[0]
    target = max(0.0, min(total, (rel_x + 1.0) * 0.5 * total))
    acc = 0.0
    for i, length in enumerate(seg_lens):
        if acc + length >= target or i == len(seg_lens) - 1:
            t = (target - acc) / length if length > 1e-6 else 0.0
            x = poly[i][0] + (poly[i + 1][0] - poly[i][0]) * t
            y = poly[i][1] + (poly[i + 1][1] - poly[i][1]) * t
            return (x, y)
        acc += length
    return poly[-1]


def check_node_text_fit(node):
    """检查显式或自动尺寸节点是否被长文案明显挤压溢出。"""
    font = node["font_size"]
    shape = node["shape"]
    w, h = node["w"], node["h"]
    if shape == "lifeline":
        avail_w, avail_h = w - 12.0, 52.0
    elif shape == "diamond":
        avail_w, avail_h = w * 0.68, h * 0.66
    elif shape == "db":
        avail_w, avail_h = w - 16.0, h - 22.0
    elif shape == "queue":
        avail_w, avail_h = w * 0.82 - 8.0, h - 10.0
    else:
        avail_w, avail_h = w - 16.0, h - 10.0
    if avail_w < font * 1.2 or avail_h < font * 1.1:
        return f"节点 {node['id']} 尺寸 ({w:.0f}x{h:.0f}) 过小，无法容纳字号 {font} 的文案"
    total_lines = 0
    for line in node["label"].split("\n"):
        lw, _ = estimate_text_box(line, font)
        total_lines += max(1, math.ceil(lw / avail_w)) if lw > 0 else 1
    needed_h = total_lines * font * 1.28
    if needed_h > avail_h + 2.0:
        return f"节点 {node['id']} 尺寸 ({w:.0f}x{h:.0f}) 容不下文案（约需 {total_lines} 行），请加大 w/h、缩短文案或显式换行"
    return None


def validate_layout(plan):
    """检查节点重叠、文案挤压、容器越界、穿节点（含源/目标）、共线重合与标签越界。"""
    issues = []
    page_w = plan["width"]
    page_h = plan["height"]
    nodes = plan["nodes"]
    groups = plan["groups"]
    edges = plan["edges"]
    edge_font = plan["preset"]["edge_font"]

    # 1. 画布边界与标题/图例区避让检查
    top_floor = 92 if plan["subtitle"] else (62 if plan["title"] else 4)
    bottom_ceil = page_h - 48 if plan["legend"] else page_h - 4
    for item_kind, items in (("节点", nodes.values()), ("分区", groups.values())):
        for item in items:
            if (item["x"] < 4 or item["y"] < top_floor
                    or item["x"] + item["w"] > page_w - 4
                    or item["y"] + item["h"] > bottom_ceil):
                issues.append(f"{item_kind} {item['id']} 超出正文画布区 ({page_w:.0f}x{page_h:.0f})")

    # 2. 节点文案挤压检查 + 非容器节点互不重叠
    node_list = list(nodes.values())
    for node in node_list:
        fit_err = check_node_text_fit(node)
        if fit_err:
            issues.append(fit_err)
    for i in range(len(node_list)):
        a = node_list[i]
        for j in range(i + 1, len(node_list)):
            b = node_list[j]
            if (a["x"] < b["x"] + b["w"] - 1 and a["x"] + a["w"] > b["x"] + 1
                    and a["y"] < b["y"] + b["h"] - 1 and a["y"] + a["h"] > b["y"] + 1):
                issues.append(f"节点 {a['id']} 与 {b['id']} 重叠")

    # 3. 子节点必须完全落在父容器正文区域内（不压标题）
    for node in node_list:
        gid = node["group"]
        if gid:
            g = groups[gid]
            header = GROUP_HEADER_HEIGHT if g["label"] else 8
            if (node["x"] < g["x"] + 4 or node["x"] + node["w"] > g["x"] + g["w"] - 4
                    or node["y"] < g["y"] + header - 2 or node["y"] + node["h"] > g["y"] + g["h"] - 4):
                issues.append(f"节点 {node['id']} 超出所属分区 {gid} 或遮挡分区标题")

    # 4. 同级容器不重叠，子容器在父容器内
    group_list = list(groups.values())
    for g in group_list:
        if g["parent"]:
            pg = groups[g["parent"]]
            header = GROUP_HEADER_HEIGHT if pg["label"] else 8
            if (g["x"] < pg["x"] + 4 or g["x"] + g["w"] > pg["x"] + pg["w"] - 4
                    or g["y"] < pg["y"] + header - 2 or g["y"] + g["h"] > pg["y"] + pg["h"] - 4):
                issues.append(f"子分区 {g['id']} 超出父分区 {g['parent']} 范围")
    for i in range(len(group_list)):
        a = group_list[i]
        for j in range(i + 1, len(group_list)):
            b = group_list[j]
            if a["parent"] != b["parent"]:
                continue
            if (a["x"] < b["x"] + b["w"] - 1 and a["x"] + a["w"] > b["x"] + 1
                    and a["y"] < b["y"] + b["h"] - 1 and a["y"] + a["h"] > b["y"] + 1):
                issues.append(f"同级分区 {a['id']} 与 {b['id']} 重叠")

    # 5. 连线穿节点（含源/目标内部）、越界、标签越界及共线重合检测
    segments = []
    seq_msgs = []
    for edge in edges:
        poly = edge["polyline"]
        for pt in poly:
            if pt[0] < 4 or pt[1] < 4 or pt[0] > page_w - 4 or pt[1] > page_h - 4:
                issues.append(f"边 {edge['id']} 的折点 ({pt[0]:.0f}, {pt[1]:.0f}) 超出画布范围")
        if edge["label"]:
            ax, ay = polyline_point_at(poly, edge["rel_x"])
            lx = ax + edge["offset"][0]
            ly = ay + edge["offset"][1]
            lw, lh = estimate_text_box(edge["label"], edge_font)
            if (lx - lw * 0.5 < 2 or lx + lw * 0.5 > page_w - 2
                    or ly - lh * 0.5 < 2 or ly + lh * 0.5 > page_h - 2):
                issues.append(f"边 {edge['id']} 的标签超出画布范围，请缩短文案、调整 label_offset 或加大画布")
        if edge["is_sequence"]:
            if abs(poly[0][1] - poly[-1][1]) > 0.5:
                issues.append(f"时序消息 {edge['id']} 两端未水平对齐")
            seq_msgs.append((edge["id"], poly[0][1], min(poly[0][0], poly[-1][0]), max(poly[0][0], poly[-1][0])))
            continue
        for idx in range(len(poly) - 1):
            p1, p2 = poly[idx], poly[idx + 1]
            for nid, box in nodes.items():
                if segment_hits_box(p1, p2, box):
                    issues.append(f"边 {edge['id']} 穿过节点 {nid}（请检查端口方向或通道）")
            segments.append((edge["id"], p1, p2))

    for i in range(len(seq_msgs)):
        id1, y1, lo1, hi1 = seq_msgs[i]
        for j in range(i + 1, len(seq_msgs)):
            id2, y2, lo2, hi2 = seq_msgs[j]
            if abs(y1 - y2) < 16.0 and min(hi1, hi2) - max(lo1, lo2) > 4.0:
                issues.append(f"时序消息 {id1} 与 {id2} 在 y={y1:.0f} 处重叠或间距过近")

    for i in range(len(segments)):
        eid1, a1, a2 = segments[i]
        h1 = abs(a1[1] - a2[1]) < 0.5
        v1 = abs(a1[0] - a2[0]) < 0.5
        for j in range(i + 1, len(segments)):
            eid2, b1, b2 = segments[j]
            if eid1 == eid2:
                continue
            h2 = abs(b1[1] - b2[1]) < 0.5
            v2 = abs(b1[0] - b2[0]) < 0.5
            if h1 and h2 and abs(a1[1] - b1[1]) < 2.0:
                overlap = min(max(a1[0], a2[0]), max(b1[0], b2[0])) - max(min(a1[0], a2[0]), min(b1[0], b2[0]))
                if overlap > 8.0:
                    issues.append(f"边 {eid1} 与 {eid2} 在 y={a1[1]:.0f} 处发生水平线段重合")
            elif v1 and v2 and abs(a1[0] - b1[0]) < 2.0:
                overlap = min(max(a1[1], a2[1]), max(b1[1], b2[1])) - max(min(a1[1], a2[1]), min(b1[1], b2[1]))
                if overlap > 8.0:
                    issues.append(f"边 {eid1} 与 {eid2} 在 x={a1[0]:.0f} 处发生竖直线段重合")
    return issues


def resolve_page(raw_page, index, total_pages):
    check_keys(raw_page, PAGE_KEYS, f"第 {index} 页")
    preset_name = check_enum(raw_page.get("preset", "compact"), PRESETS, f"第 {index} 页 preset")
    preset = PRESETS[preset_name]
    grid = check_int(raw_page.get("grid", GRID_DEFAULT), "grid", lo=1, hi=100)
    bg = raw_page.get("background", "#FFFFFF")
    require(isinstance(bg, str) and HEX_COLOR.fullmatch(bg), f"background 需为 6 位十六进制色值: {bg!r}")

    page_id = raw_page.get("id", f"page-{index}")
    require(isinstance(page_id, str) and ID_PATTERN.fullmatch(page_id), f"页面 ID 非法: {page_id!r}")
    page_name = raw_page.get("name", f"第 {index} 页")
    check_plain_text(page_name, f"第 {index} 页 name")

    title = raw_page.get("title")
    if title is not None:
        check_plain_text(title, "title")
    subtitle = raw_page.get("subtitle")
    if subtitle is not None:
        check_plain_text(subtitle, "subtitle")

    seen_ids = set()
    # 预留标题和图例内部 ID，防止冲突
    reserved_ids = {"title", "subtitle", "legend-bar"}

    # 解析分组定义
    raw_groups = raw_page.get("groups", [])
    require(isinstance(raw_groups, list), "groups 必须是列表")
    groups = {}
    group_order = []
    for idx, rg in enumerate(raw_groups, 1):
        check_keys(rg, GROUP_KEYS, f"groups[{idx}]")
        gid = check_id(rg.get("id"), f"groups[{idx}].id", seen_ids)
        require(gid not in reserved_ids, f"分组 ID 不能使用保留名 {gid!r}")
        label = check_plain_text(rg.get("label", ""), f"groups[{idx}].label", allow_empty=True)
        tone = check_enum(rg.get("tone", "neutral"), GROUP_TONES, f"分组 {gid}.tone")
        dashed = rg.get("dashed", False)
        require(isinstance(dashed, bool), f"分组 {gid} 的 dashed 必须是布尔值")
        parent = rg.get("parent")
        if parent is not None:
            require(isinstance(parent, str) and parent != gid, f"分组 {gid} 的 parent 非法")
        pad = rg.get("pad", [50 if label else 20, 24, 24, 24])
        if isinstance(pad, (int, float)) and not isinstance(pad, bool):
            p = check_number(pad, f"groups[{idx}].pad", non_negative=True)
            pad_vals = (max(p, 48 if label else p), p, p, p)
        elif isinstance(pad, list) and len(pad) == 4:
            pad_vals = tuple(check_number(v, f"groups[{idx}].pad", non_negative=True) for v in pad)
        else:
            raise ValueError(f"分组 {gid} 的 pad 需为数字或 4 元数组")
        explicit = {}
        for k in ("x", "y", "w", "h"):
            if k in rg:
                explicit[k] = check_number(rg[k], f"分组 {gid}.{k}", positive=k in ("w", "h"), non_negative=k in ("x", "y"))
        require(not explicit or len(explicit) == 4, f"分组 {gid} 若显式指定坐标，需同时给出 x, y, w, h")
        groups[gid] = {
            "id": gid, "label": label, "parent": parent, "tone": tone, "dashed": dashed,
            "pad": pad_vals, "explicit": explicit, "x": 0.0, "y": 0.0, "w": 0.0, "h": 0.0,
        }
        group_order.append(gid)

    # 检查分组父链有效性且无环
    for gid, g in groups.items():
        cur = g["parent"]
        visited = {gid}
        while cur is not None:
            check_ref(cur, groups, f"分组 {gid}.parent")
            require(cur not in visited, f"分组 {gid} 的父链成环")
            visited.add(cur)
            cur = groups[cur]["parent"]

    # 按父在子前的拓扑顺序排列分组
    topo_groups = []
    placed = set()
    while len(topo_groups) < len(group_order):
        progressed = False
        for gid in group_order:
            if gid in placed:
                continue
            if groups[gid]["parent"] is None or groups[gid]["parent"] in placed:
                topo_groups.append(gid)
                placed.add(gid)
                progressed = True
        require(progressed, "分组拓扑排序失败")

    # 解析节点
    raw_nodes = raw_page.get("nodes", [])
    require(isinstance(raw_nodes, list) and len(raw_nodes) > 0, f"第 {index} 页至少需要 1 个节点")
    nodes = {}
    node_order = []
    for idx, rn in enumerate(raw_nodes, 1):
        check_keys(rn, NODE_KEYS, f"nodes[{idx}]")
        nid = check_id(rn.get("id"), f"nodes[{idx}].id", seen_ids)
        require(nid not in reserved_ids, f"节点 ID 不能使用保留名 {nid!r}")
        label = check_plain_text(rn.get("label"), f"nodes[{idx}].label")
        role = check_enum(rn.get("role", "action"), NODE_ROLES, f"节点 {nid}.role")
        default_shape = "lifeline" if preset_name == "sequence" else ("diamond" if role == "decision" else ("note" if role == "note" else "rect"))
        shape = check_enum(rn.get("shape", default_shape), VALID_SHAPES, f"节点 {nid}.shape")
        group = rn.get("group")
        if group is not None:
            check_ref(group, groups, f"节点 {nid}.group")
        font_size = check_int(rn.get("font_size", preset["node_font"]), f"节点 {nid}.font_size", lo=8, hi=96)
        auto_w, auto_h = auto_node_size(label, shape, font_size, preset, grid)
        w = check_number(rn["w"], f"节点 {nid}.w", positive=True) if "w" in rn else auto_w
        h = check_number(rn["h"], f"节点 {nid}.h", positive=True) if "h" in rn else auto_h

        require(("x" in rn) ^ ("cx" in rn), f"节点 {nid} 必须且只能提供 x 或 cx 之一")
        require(("y" in rn) ^ ("cy" in rn), f"节点 {nid} 必须且只能提供 y 或 cy 之一")
        if "x" in rn:
            x = check_number(rn["x"], f"节点 {nid}.x", non_negative=True)
        else:
            cx = check_number(rn["cx"], f"节点 {nid}.cx", non_negative=True)
            x = cx - w / 2.0
        if "y" in rn:
            y = check_number(rn["y"], f"节点 {nid}.y", non_negative=True)
        else:
            cy = check_number(rn["cy"], f"节点 {nid}.cy", non_negative=True)
            y = cy - h / 2.0
        require(x >= 0 and y >= 0, f"节点 {nid} 计算得到的左上角坐标为负 ({x}, {y})")
        nodes[nid] = {
            "id": nid, "label": label, "role": role, "shape": shape, "group": group,
            "x": x, "y": y, "w": w, "h": h, "font_size": font_size,
        }
        node_order.append(nid)

    # 自底向上计算未显式指定几何的分组外框
    for gid in reversed(topo_groups):
        g = groups[gid]
        if g["explicit"]:
            g["x"], g["y"], g["w"], g["h"] = (
                g["explicit"]["x"], g["explicit"]["y"], g["explicit"]["w"], g["explicit"]["h"]
            )
            continue
        child_boxes = [n for n in nodes.values() if n["group"] == gid]
        child_boxes.extend(cg for cg in groups.values() if cg["parent"] == gid)
        require(child_boxes, f"自动计算尺寸的分组 {gid} 必须至少包含一个子节点或子分组")
        pt, pr, pb, pl = g["pad"]
        min_x = min(b["x"] for b in child_boxes) - pl
        min_y = min(b["y"] for b in child_boxes) - pt
        max_x = max(b["x"] + b["w"] for b in child_boxes) + pr
        max_y = max(b["y"] + b["h"] for b in child_boxes) + pb
        g["x"] = snap(min_x, grid)
        g["y"] = snap(min_y, grid)
        g["w"] = snap(max_x - g["x"], grid)
        g["h"] = snap(max_y - g["y"], grid)

    # 解析边与时序消息
    raw_edges = raw_page.get("edges", [])
    raw_msgs = raw_page.get("messages", [])
    require(isinstance(raw_edges, list), "edges 必须是列表")
    require(isinstance(raw_msgs, list), "messages 必须是列表")

    parsed_edges = []
    for idx, re_item in enumerate(raw_edges, 1):
        check_keys(re_item, EDGE_KEYS, f"edges[{idx}]")
        src = check_ref(re_item.get("from"), nodes, f"edges[{idx}].from")
        dst = check_ref(re_item.get("to"), nodes, f"edges[{idx}].to")
        require(src != dst, f"edges[{idx}] 起点与终点不能相同 ({src!r})，暂不支持自环")
        raw_eid = re_item["id"] if "id" in re_item else f"e-{idx}-{src}-{dst}"
        eid = check_id(raw_eid, f"edges[{idx}].id", seen_ids)
        label = check_plain_text(re_item.get("label", ""), f"edges[{idx}].label", allow_empty=True)
        kind = check_enum(re_item.get("kind", "trunk"), EDGE_KINDS, f"边 {eid}.kind")
        tone = check_enum(re_item.get("tone", EDGE_KINDS[kind]["tone"]), EDGE_TONES, f"边 {eid}.tone")
        dashed = re_item.get("dashed", EDGE_KINDS[kind]["dashed"])
        require(isinstance(dashed, bool), f"边 {eid} 的 dashed 必须是布尔值")
        route = check_enum(re_item.get("route", "auto"), VALID_ROUTES, f"边 {eid}.route")

        via_x = check_number(re_item["via_x"], f"边 {eid}.via_x") if "via_x" in re_item else None
        via_y = check_number(re_item["via_y"], f"边 {eid}.via_y") if "via_y" in re_item else None
        if route == "via_x":
            require(via_x is not None, f"边 {eid} 使用 route='via_x' 时必须指定 via_x")
        if route == "via_y":
            require(via_y is not None, f"边 {eid} 使用 route='via_y' 时必须指定 via_y")
        points = None
        if "points" in re_item:
            raw_pts = re_item["points"]
            require(isinstance(raw_pts, list) and len(raw_pts) > 0, f"边 {eid}.points 必须是非空坐标列表")
            points = []
            for p_idx, pair in enumerate(raw_pts, 1):
                require(isinstance(pair, list) and len(pair) == 2, f"边 {eid}.points[{p_idx}] 需为 [x, y]")
                points.append((check_number(pair[0], f"边 {eid}.points[{p_idx}][0]"),
                               check_number(pair[1], f"边 {eid}.points[{p_idx}][1]")))
            if route == "auto":
                route = "points"
        if route == "points":
            require(points is not None, f"边 {eid} 使用 route='points' 时必须指定 points")

        from_side, from_port = parse_port(re_item.get("from_port"), f"边 {eid}.from_port")
        to_side, to_port = parse_port(re_item.get("to_port"), f"边 {eid}.to_port")
        lane = check_int(re_item.get("lane", 0), f"边 {eid}.lane", lo=0, hi=20)
        clearance = check_number(re_item.get("clearance", LOOP_CLEARANCE), f"边 {eid}.clearance", positive=True)
        label_pos = check_number(re_item["label_pos"], f"边 {eid}.label_pos", lo=-1.0, hi=1.0) if "label_pos" in re_item else None
        label_seg = check_int(re_item["label_seg"], f"边 {eid}.label_seg", lo=0) if "label_seg" in re_item else None
        label_side = check_enum(re_item.get("label_side", "auto"), VALID_LABEL_SIDES, f"边 {eid}.label_side")
        label_offset = None
        if "label_offset" in re_item:
            lo_val = re_item["label_offset"]
            require(isinstance(lo_val, list) and len(lo_val) == 2, f"边 {eid}.label_offset 需为 [dx, dy]")
            label_offset = (check_number(lo_val[0], f"边 {eid}.label_offset[0]"),
                            check_number(lo_val[1], f"边 {eid}.label_offset[1]"))

        # 自动补齐未显式指定的方向
        inf_src, inf_dst = infer_sides(nodes[src], nodes[dst], route)
        if from_side is None and from_port is None:
            from_side = inf_src
        if to_side is None and to_port is None:
            to_side = inf_dst

        parsed_edges.append({
            "id": eid, "from": src, "to": dst, "label": label, "kind": kind, "tone": tone,
            "dashed": dashed, "route": route, "via_x": via_x, "via_y": via_y, "points": points,
            "from_side": from_side, "to_side": to_side, "from_port": from_port, "to_port": to_port,
            "lane": lane, "clearance": clearance, "label_pos": label_pos, "label_seg": label_seg,
            "label_side": label_side, "label_offset": label_offset, "is_sequence": False,
        })

    # 对同一节点同一侧未显式固定比例的多条边自动分槽，避免叠在同一点
    side_buckets = {}
    for edge in parsed_edges:
        for role_key, node_key, side_key, port_key, other_key in (
            ("out", "from", "from_side", "from_port", "to"),
            ("in", "to", "to_side", "to_port", "from"),
        ):
            if edge[port_key] is None and edge[side_key] is not None:
                bucket = side_buckets.setdefault((edge[node_key], edge[side_key]), [])
                other = nodes[edge[other_key]]
                sort_val = other["y"] + other["h"] / 2.0 if edge[side_key] in ("left", "right") else other["x"] + other["w"] / 2.0
                bucket.append((sort_val, edge, port_key, edge[side_key]))

    for (_, side), items in side_buckets.items():
        items.sort(key=lambda row: row[0])
        ratios = spread_ratios(len(items))
        for (_, edge, port_key, s), ratio in zip(items, ratios):
            edge[port_key] = side_to_port(s, ratio)

    # 计算每条普通边的正交折线与标签偏移
    for edge in parsed_edges:
        src_box, dst_box = nodes[edge["from"]], nodes[edge["to"]]
        start = port_point(src_box, edge["from_port"])
        end = port_point(dst_box, edge["to_port"])
        waypoints, poly = build_orthogonal_waypoints(
            start, end, edge["from_side"] or "bottom", edge["to_side"] or "top",
            edge["route"], edge, nodes, grid,
        )
        rel_x, offset = compute_label_placement(poly, edge["label"], preset["edge_font"], edge)
        edge["waypoints"] = waypoints
        edge["polyline"] = poly
        edge["rel_x"] = rel_x
        edge["offset"] = offset
        edge["parent"] = find_lca(src_box["group"], dst_box["group"], groups)

    # 解析时序消息（自动换算等高生命线比例）
    for idx, rm in enumerate(raw_msgs, 1):
        check_keys(rm, MSG_KEYS, f"messages[{idx}]")
        src = check_ref(rm.get("from"), nodes, f"messages[{idx}].from")
        dst = check_ref(rm.get("to"), nodes, f"messages[{idx}].to")
        require(src != dst, f"messages[{idx}] 不支持自发消息 ({src!r})")
        require(nodes[src]["shape"] == "lifeline" and nodes[dst]["shape"] == "lifeline",
                f"messages[{idx}] 的两端必须为 lifeline 节点")
        raw_mid = rm["id"] if "id" in rm else f"m-{idx}-{src}-{dst}"
        mid = check_id(raw_mid, f"messages[{idx}].id", seen_ids)
        label = check_plain_text(rm.get("label", ""), f"messages[{idx}].label", allow_empty=True)
        kind = check_enum(rm.get("kind", "trunk"), EDGE_KINDS, f"消息 {mid}.kind")
        tone = check_enum(rm.get("tone", EDGE_KINDS[kind]["tone"]), EDGE_TONES, f"消息 {mid}.tone")
        sbox, dbox = nodes[src], nodes[dst]
        y = check_number(rm.get("y"), f"messages[{idx}].y", positive=True)
        for box, side_name in ((sbox, "from"), (dbox, "to")):
            require(box["y"] + 56 < y < box["y"] + box["h"] - 8,
                    f"消息 {mid} 的 y={y} 不在 {side_name} 生命线有效范围内")
        exit_y = (y - sbox["y"]) / sbox["h"]
        entry_y = (y - dbox["y"]) / dbox["h"]
        start = (sbox["x"] + sbox["w"] * 0.5, y)
        end = (dbox["x"] + dbox["w"] * 0.5, y)
        parsed_edges.append({
            "id": mid, "from": src, "to": dst, "label": label, "kind": kind, "tone": tone,
            "dashed": EDGE_KINDS[kind]["dashed"], "route": "direct",
            "from_port": (0.5, exit_y), "to_port": (0.5, entry_y),
            "waypoints": [], "polyline": [start, end],
            "rel_x": 0.0, "offset": (0.0, -14.0),
            "parent": find_lca(sbox["group"], dbox["group"], groups),
            "is_sequence": True,
        })

    # 解析图例
    legend_items = []
    raw_legend = raw_page.get("legend", [])
    require(isinstance(raw_legend, list), "legend 必须是列表")
    for idx, item in enumerate(raw_legend, 1):
        check_keys(item, frozenset({"kind", "tone", "label"}), f"legend[{idx}]")
        l_kind = check_enum(item.get("kind", "trunk"), EDGE_KINDS, f"legend[{idx}].kind")
        l_tone = check_enum(item.get("tone", EDGE_KINDS[l_kind]["tone"]), EDGE_TONES, f"legend[{idx}].tone")
        l_label = check_plain_text(item.get("label"), f"legend[{idx}].label")
        legend_items.append({"kind": l_kind, "tone": l_tone, "label": l_label})

    # 计算或校验画布宽高
    margin = preset["margin"]
    max_x = max([n["x"] + n["w"] for n in nodes.values()]
                + [g["x"] + g["w"] for g in groups.values()]
                + [pt[0] for e in parsed_edges for pt in e["polyline"]] + [400.0])
    max_y = max([n["y"] + n["h"] for n in nodes.values()]
                + [g["y"] + g["h"] for g in groups.values()]
                + [pt[1] for e in parsed_edges for pt in e["polyline"]] + [240.0])
    extra_legend_h = 46 if legend_items else 0
    width = check_number(raw_page["width"], "width", positive=True) if "width" in raw_page else snap(max_x + margin, grid)
    height = check_number(raw_page["height"], "height", positive=True) if "height" in raw_page else snap(max_y + margin + extra_legend_h, grid)

    return {
        "id": page_id, "name": page_name, "preset_name": preset_name, "preset": preset,
        "title": title, "subtitle": subtitle, "width": width, "height": height,
        "background": bg, "grid": grid,
        "groups": groups, "group_order": topo_groups,
        "nodes": nodes, "node_order": node_order,
        "edges": parsed_edges, "legend": legend_items,
    }


def node_style(node):
    palette = NODE_ROLES[node["role"]]
    shape = node["shape"]
    parts = [
        "html=0", "fontFamily=Helvetica", "align=center", "verticalAlign=middle", "whiteSpace=wrap",
        f"fontSize={node['font_size']}", f"fontStyle={palette['bold']}",
        f"fillColor={palette['fill']}", f"strokeColor={palette['stroke']}", f"fontColor={palette['font']}",
    ]
    if shape == "rect":
        parts.extend(["rounded=1", "arcSize=18", "strokeWidth=2"])
    elif shape == "pill":
        parts.extend(["rounded=1", "arcSize=50", "strokeWidth=2"])
    elif shape == "diamond":
        parts.extend(["rhombus", "strokeWidth=2"])
    elif shape == "db":
        parts.extend(["shape=cylinder3", "boundedLbl=1", "size=10", "spacingTop=8", "strokeWidth=2"])
    elif shape == "queue":
        parts.extend(["shape=process", "size=0.08", "rounded=1", "arcSize=14", "strokeWidth=2"])
    elif shape == "note":
        parts.extend(["rounded=1", "arcSize=12", "dashed=1", "dashPattern=6 4", "strokeWidth=1.5"])
    elif shape == "lifeline":
        parts.extend(["shape=umlLifeline", "perimeter=lifelinePerimeter", "size=56",
                      "container=0", "collapsible=0", "strokeWidth=2"])
    return ";".join(parts) + ";"


def group_style(group, preset):
    palette = GROUP_TONES[group["tone"]]
    parts = [
        "rounded=1", "arcSize=8", "html=0", "fontFamily=Helvetica",
        "align=left", "verticalAlign=top", "spacingTop=10", "spacingLeft=14", "whiteSpace=wrap",
        f"fontSize={preset['group_font']}", "fontStyle=1",
        f"fillColor={palette['fill']}", f"strokeColor={palette['stroke']}", f"fontColor={palette['font']}",
        "strokeWidth=1.5", "container=1", "collapsible=0", "recursiveResize=0",
    ]
    if group["dashed"]:
        parts.extend(["dashed=1", "dashPattern=6 4"])
    return ";".join(parts) + ";"


def edge_style(edge, preset):
    spec = EDGE_KINDS[edge["kind"]]
    color = EDGE_TONES[edge["tone"]]
    parts = [
        "edgeStyle=none" if edge["is_sequence"] else "edgeStyle=orthogonalEdgeStyle",
        "rounded=1", "jettySize=12", "html=0", "fontFamily=Helvetica",
        "align=center", "verticalAlign=middle",
        f"endArrow={spec['arrow']}", f"endFill={spec['fill']}",
        f"strokeColor={color}", f"strokeWidth={fmt_num(spec['width'])}",
        f"fontSize={preset['edge_font']}", "fontStyle=1", f"fontColor={color}",
        "labelBackgroundColor=#FFFFFF",
        f"exitX={fmt_num(edge['from_port'][0])}", f"exitY={fmt_num(edge['from_port'][1])}",
        f"entryX={fmt_num(edge['to_port'][0])}", f"entryY={fmt_num(edge['to_port'][1])}",
    ]
    if edge["is_sequence"]:
        parts.extend(["exitPerimeter=0", "entryPerimeter=0"])
    if edge["dashed"]:
        parts.append("dashed=1")
        if spec["dash"]:
            parts.append(f"dashPattern={spec['dash']}")
    return ";".join(parts) + ";"


def build_page_element(plan):
    preset = plan["preset"]
    diagram = ET.Element("diagram", {"id": plan["id"], "name": plan["name"]})
    model = ET.SubElement(diagram, "mxGraphModel", {
        "grid": "1", "gridSize": str(plan["grid"]), "page": "1", "pageScale": "1",
        "pageWidth": fmt_num(plan["width"]), "pageHeight": fmt_num(plan["height"]),
        "background": plan["background"], "shadow": "0",
    })
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", {"id": "0"})
    ET.SubElement(root, "mxCell", {"id": "1", "parent": "0"})

    if plan["title"]:
        t_cell = ET.SubElement(root, "mxCell", {
            "id": "title", "value": plan["title"],
            "style": (f"text;html=0;fontFamily=Helvetica;align=center;verticalAlign=middle;"
                      f"strokeColor=none;fillColor=none;fontColor=#142F3C;fontStyle=1;"
                      f"fontSize={preset['title_font']};"),
            "vertex": "1", "parent": "1",
        })
        ET.SubElement(t_cell, "mxGeometry", {
            "x": "12", "y": "12", "width": fmt_num(plan["width"] - 24), "height": "46", "as": "geometry",
        })
    if plan["subtitle"]:
        s_cell = ET.SubElement(root, "mxCell", {
            "id": "subtitle", "value": plan["subtitle"],
            "style": (f"text;html=0;fontFamily=Helvetica;align=center;verticalAlign=middle;"
                      f"strokeColor=none;fillColor=none;fontColor=#435F72;"
                      f"fontSize={preset['subtitle_font']};"),
            "vertex": "1", "parent": "1",
        })
        ET.SubElement(s_cell, "mxGeometry", {
            "x": "12", "y": "58", "width": fmt_num(plan["width"] - 24), "height": "30", "as": "geometry",
        })

    groups = plan["groups"]
    for gid in plan["group_order"]:
        g = groups[gid]
        parent_id = g["parent"] or "1"
        ox = groups[parent_id]["x"] if parent_id != "1" else 0.0
        oy = groups[parent_id]["y"] if parent_id != "1" else 0.0
        cell = ET.SubElement(root, "mxCell", {
            "id": gid, "value": g["label"], "style": group_style(g, preset),
            "vertex": "1", "parent": parent_id,
        })
        ET.SubElement(cell, "mxGeometry", {
            "x": fmt_num(g["x"] - ox), "y": fmt_num(g["y"] - oy),
            "width": fmt_num(g["w"]), "height": fmt_num(g["h"]), "as": "geometry",
        })

    for nid in plan["node_order"]:
        n = plan["nodes"][nid]
        parent_id = n["group"] or "1"
        ox = groups[parent_id]["x"] if parent_id != "1" else 0.0
        oy = groups[parent_id]["y"] if parent_id != "1" else 0.0
        cell = ET.SubElement(root, "mxCell", {
            "id": nid, "value": n["label"], "style": node_style(n),
            "vertex": "1", "parent": parent_id,
        })
        ET.SubElement(cell, "mxGeometry", {
            "x": fmt_num(n["x"] - ox), "y": fmt_num(n["y"] - oy),
            "width": fmt_num(n["w"]), "height": fmt_num(n["h"]), "as": "geometry",
        })

    for edge in plan["edges"]:
        parent_id = edge["parent"]
        ox = groups[parent_id]["x"] if parent_id != "1" else 0.0
        oy = groups[parent_id]["y"] if parent_id != "1" else 0.0
        cell = ET.SubElement(root, "mxCell", {
            "id": edge["id"], "value": edge["label"], "style": edge_style(edge, preset),
            "edge": "1", "source": edge["from"], "target": edge["to"], "parent": parent_id,
        })
        geo = ET.SubElement(cell, "mxGeometry", {
            "relative": "1", "x": fmt_num(edge["rel_x"]), "as": "geometry",
        })
        if edge["waypoints"]:
            arr = ET.SubElement(geo, "Array", {"as": "points"})
            for px, py in edge["waypoints"]:
                ET.SubElement(arr, "mxPoint", {"x": fmt_num(px - ox), "y": fmt_num(py - oy)})
        dx, dy = edge["offset"]
        if edge["label"] and (abs(dx) > 0.5 or abs(dy) > 0.5):
            pt_attrs = {"as": "offset"}
            if abs(dx) > 0.5:
                pt_attrs["x"] = fmt_num(dx)
            if abs(dy) > 0.5:
                pt_attrs["y"] = fmt_num(dy)
            ET.SubElement(geo, "mxPoint", pt_attrs)

    if plan["legend"]:
        # 用原生着色文字项放到底部图例条，保留颜色语义且无需未绑定自由线
        font = preset["legend_font"]
        chips = []
        total_w = 0.0
        gap = 20.0
        for idx, item in enumerate(plan["legend"], 1):
            spec = EDGE_KINDS[item["kind"]]
            color = EDGE_TONES[item["tone"]]
            arrow = "⇢" if spec["dashed"] and spec["arrow"] == "open" else ("┄▸" if spec["dashed"] else "──▸")
            text = f"{arrow} {item['label']}"
            cw = snap(estimate_text_box(text, font)[0] + 16, 2)
            chips.append((f"legend-item-{idx}", text, color, cw))
            total_w += cw
        total_w += gap * max(0, len(chips) - 1)
        bar_w = min(plan["width"] - 36, max(total_w + 36, 260))
        bar_x = (plan["width"] - bar_w) / 2.0
        bar_y = plan["height"] - 42
        bar = ET.SubElement(root, "mxCell", {
            "id": "legend-bar", "value": "",
            "style": ("rounded=1;arcSize=18;html=0;fillColor=#F8FAFC;strokeColor=#CBD5E1;"
                      "strokeWidth=1;container=1;collapsible=0;recursiveResize=0;"),
            "vertex": "1", "parent": "1",
        })
        ET.SubElement(bar, "mxGeometry", {
            "x": fmt_num(bar_x), "y": fmt_num(bar_y),
            "width": fmt_num(bar_w), "height": "30", "as": "geometry",
        })
        cursor = max(12.0, (bar_w - total_w) / 2.0)
        for cid, text, color, cw in chips:
            item_cell = ET.SubElement(root, "mxCell", {
                "id": cid, "value": text,
                "style": (f"text;html=0;fontFamily=Helvetica;align=center;verticalAlign=middle;"
                          f"strokeColor=none;fillColor=none;fontStyle=1;fontSize={font};fontColor={color};"),
                "vertex": "1", "parent": "legend-bar",
            })
            ET.SubElement(item_cell, "mxGeometry", {
                "x": fmt_num(cursor), "y": "2", "width": fmt_num(cw), "height": "26", "as": "geometry",
            })
            cursor += cw + gap

    return diagram


def compile_spec(spec, *, check_layout=True):
    """编译 JSON 字典，返回 (xml_text, plans)。"""
    require(isinstance(spec, dict), "顶层配置必须是 JSON 对象")
    if "pages" in spec:
        require(set(spec) == {"pages"}, "多页模式顶层只允许包含 pages 字段")
        raw_pages = spec["pages"]
        require(isinstance(raw_pages, list) and len(raw_pages) > 0, "pages 必须是非空列表")
    else:
        raw_pages = [spec]

    plans = []
    seen_page_ids = set()
    seen_page_names = set()
    for idx, raw_page in enumerate(raw_pages, 1):
        plan = resolve_page(raw_page, idx, len(raw_pages))
        require(plan["id"] not in seen_page_ids, f"重复的页面 ID: {plan['id']!r}")
        if len(raw_pages) > 1:
            require(plan["name"] not in seen_page_names, f"多页图存在重复页名: {plan['name']!r}")
        seen_page_ids.add(plan["id"])
        seen_page_names.add(plan["name"])
        if check_layout:
            issues = validate_layout(plan)
            if issues:
                raise ValueError(f"第 {idx} 页 {plan['name']!r} 布局检查未通过：" + "；".join(issues))
        plans.append(plan)

    mxfile = ET.Element("mxfile")
    for plan in plans:
        mxfile.append(build_page_element(plan))
    ET.indent(mxfile, space="  ")
    xml_body = ET.tostring(mxfile, encoding="unicode")
    xml_text = '<?xml version="1.0" encoding="UTF-8"?>\n' + xml_body + "\n"
    return xml_text, plans


def measure_reduction(spec_text, xml_text):
    spec_chars = len(spec_text)
    xml_chars = len(xml_text)
    spec_bytes = len(spec_text.encode("utf-8"))
    xml_bytes = len(xml_text.encode("utf-8"))
    spec_lines = len(spec_text.splitlines())
    xml_lines = len(xml_text.splitlines())
    ratio = (xml_chars / spec_chars) if spec_chars else 0.0
    saved_pct = (1.0 - spec_chars / xml_chars) * 100.0 if xml_chars else 0.0
    return {
        "spec_chars": spec_chars,
        "xml_chars": xml_chars,
        "spec_bytes": spec_bytes,
        "xml_bytes": xml_bytes,
        "spec_lines": spec_lines,
        "xml_lines": xml_lines,
        "expansion_ratio": round(ratio, 2),
        "input_saved_pct": round(saved_pct, 1),
    }


def write_drawio(spec_text, output_path, *, check_layout=True):
    dest = Path(output_path).expanduser()
    require(dest.suffix.lower() == ".drawio", "输出文件扩展名必须为 .drawio")
    require(not (dest.exists() or dest.is_symlink()), "输出路径已存在，请换一个文件名")
    require(dest.parent.is_dir(), f"输出目录不存在: {dest.parent}")
    try:
        spec = json.loads(spec_text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"JSON 解析失败 ({exc})") from exc
    xml_text, plans = compile_spec(spec, check_layout=check_layout)
    xml_bytes = xml_text.encode("utf-8")
    require(len(xml_bytes) <= FILE_LIMIT, "生成的 XML 超过大小上限")

    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        checked = Path(tmp) / "generated.drawio"
        checked.write_bytes(xml_bytes)
        pages = check_file(checked, strict=True)
        require(pages == len(plans), "校验页数与配置不一致")
        os.link(checked, dest)
    return dest, plans, measure_reduction(spec_text, xml_text)


def read_spec_text(source):
    if source == "-":
        data = sys.stdin.buffer.read(SPEC_LIMIT + 1)
    else:
        path = Path(source).expanduser()
        with path.open("rb") as src:
            data = src.read(SPEC_LIMIT + 1)
    require(len(data) <= SPEC_LIMIT, "输入描述文件超过大小上限")
    return data.decode("utf-8-sig")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", help="精简 JSON 描述文件路径，传 '-' 表示从标准输入读取")
    parser.add_argument("output", type=Path, help="新建的 .drawio 输出路径（不覆盖已有文件）")
    parser.add_argument("--no-layout-check", action="store_true", help="跳过重叠/穿节点布局检查（仍执行严格 XML 结构检查）")
    parser.add_argument("--stats", action="store_true", help="输出输入描述与生成 XML 的字符/字节/行数实测对比")
    args = parser.parse_args(argv)
    try:
        spec_text = read_spec_text(args.spec)
        dest, plans, stats = write_drawio(spec_text, args.output, check_layout=not args.no_layout_check)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"生成失败。{exc}\n")
    if args.stats:
        print(
            f"{dest} 已生成（{len(plans)} 页；"
            f"输入 {stats['spec_chars']} 字符/{stats['spec_lines']} 行 -> "
            f"XML {stats['xml_chars']} 字符/{stats['xml_lines']} 行，"
            f"展开 {stats['expansion_ratio']}x，输入缩减 {stats['input_saved_pct']}%）"
        )
    else:
        print(dest)


if __name__ == "__main__":
    main()
