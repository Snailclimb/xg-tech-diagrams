"""Conservative checks on connector centerlines in root viewBox units.

Only a declared endpoint establishes intent.  Without data-from/data-to we
leave attachment to visual review: arrows may point to lifelines or values.
"""
from itertools import combinations
import math
import re

IDENTITY = (1, 0, 0, 1, 0, 0)
TOKEN = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[Ee][-+]?\d+)?|[^\s,]")
ARITY = dict(M=2, L=2, H=1, V=1, C=6, S=4, Q=4, T=2, A=7, Z=0)


def number(value):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError
    return result


def apply(matrix, x, y):
    a, b, c, d, e, f = matrix
    return number(a*x + c*y + e), number(b*x + d*y + f)


def transform(parent, value):
    """Multiply in SVG list order. A child's translation scales with its parent."""
    while value:
        match = re.match(r"([A-Za-z]+)\s*\(([^()]*)\)[,\s]*", value)
        if not match:
            raise ValueError
        name, args = match.groups()
        params = [number(n) for n in TOKEN.findall(args)]
        if name == "translate" and len(params) in (1, 2):
            local = 1, 0, 0, 1, params[0], (params + [0])[1]
        elif name == "scale" and len(params) in (1, 2):
            local = params[0], 0, 0, params[-1], 0, 0
        elif name == "matrix" and len(params) == 6:
            local = params
        elif name == "rotate" and len(params) in (1, 3):
            theta = math.radians(params[0])
            x, y = params[1:] or (0, 0)
            u, v = math.cos(theta), math.sin(theta)
            local = u, v, -v, u, x - u*x + v*y, y - v*x - u*y
        else:
            raise ValueError
        a, b, c, d, _, _ = parent
        i, j, k, l, x, y = local
        parent = (a*i + c*j, b*i + d*j, a*k + c*l, b*k + d*l, *apply(parent, x, y))
        value = value[match.end():]
    return parent


def vertices(tag, attr, notes):
    """Yield (x, y, incoming segment): straight True, curve False, move None."""
    if tag == "line":
        for end in ("1", "2"):
            yield number(attr.get("x"+end, 0)), number(attr.get("y"+end, 0)), end == "2"
        return
    if tag == "polyline":
        values = [number(n) for n in TOKEN.findall(attr.get("points", ""))]
        if len(values) < 4 or len(values) % 2:
            raise ValueError
        for i in range(0, len(values), 2):
            yield values[i], values[i+1], i > 0
        return
    tokens = TOKEN.findall(attr.get("d", ""))
    if not tokens or tokens[0] not in ("m", "M"):
        raise ValueError
    i, command, x, y = 0, "", 0, 0
    while i < len(tokens):
        if tokens[i].isalpha():
            command = tokens[i]
            i += 1
        kind = command.upper()
        count = ARITY.get(kind)
        if count is None or i + count > len(tokens):
            raise ValueError
        args = [number(n) for n in tokens[i:i+count]]
        i += count
        if kind == "Z":
            x, y = start
            command = ""
        else:
            dx, dy = (x, y) if command.islower() else (0, 0)
            if kind == "H":
                x = dx + args[0]
            elif kind == "V":
                y = dy + args[0]
            else:
                x, y = dx + args[-2], dy + args[-1]
            if kind == "M":
                start = x, y
                command = "l" if command == "m" else "L"
            elif kind not in ("H", "V", "L"):
                notes.add("曲线段仅跟踪端点")
        yield x, y, None if kind == "M" else kind in ("H", "V", "L", "Z")


def has_hand_drawn_tip(points):
    """A short, symmetric V in its own subpath can end a hand-drawn shaft."""
    if len(points) < 5:
        return False
    prev, end, left, apex, right = points[-5:]
    if left[2] is not None or not (end[2] and apex[2] and right[2]):
        return False
    # Both wings point back along the shaft on opposite sides. Keep T junctions.
    dx, dy = prev[0] - end[0], prev[1] - end[1]
    u, v = left[0] - apex[0], left[1] - apex[1]
    w, h = right[0] - apex[0], right[1] - apex[1]
    side = math.dist(left[:2], apex[:2])
    return (min(dx*u + dy*v, dx*w + dy*h) > 0 and (dx*v - dy*u)*(dx*h - dy*w) < 0
            and side <= 16 and math.dist(end[:2], apex[:2]) < 1e-6
            and math.isclose(side, math.dist(right[:2], apex[:2])))


def rectangle(attr, matrix):
    x, y = number(attr.get("x", 0)), number(attr.get("y", 0))
    w, h = number(attr.get("width", 0)), number(attr.get("height", 0))
    a, b, c, d = matrix[:4]
    if w <= 0 or h <= 0 or min(abs(b)+abs(c), abs(a)+abs(d)) > 1e-8:
        raise ValueError
    x1, y1 = apply(matrix, x, y)
    x2, y2 = apply(matrix, x+w, y+h)
    return min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)


def collect(root, notes):
    nodes, edges = {}, []
    targets = {node.get(k) for node in root.iter() for k in ("data-from", "data-to")} - {None}
    stack = [(root, IDENTITY, {})]
    while stack:
        el, matrix, inherited = stack.pop()
        tag = el.tag.rsplit("}", 1)[-1]
        if tag == "use":
            notes.add("未展开 use 内的节点和连线")
        if tag not in ("svg", "g", "line", "path", "polyline", "rect"):
            continue  # Skip entire definition, marker and clipping subtrees.
        attr = el.attrib
        inline = dict(tuple(s.strip() for s in entry.split(":", 1))
                      for entry in el.get("style", "").split(";") if ":" in entry)
        style = {**inherited, **attr, **inline}
        if style.get("display") == "none" or style.get("opacity") == "0":
            continue
        try:
            if "transform" in inline or (tag == "svg" and el is not root):
                raise ValueError
            matrix = transform(matrix, el.get("transform", "").strip())
            if tag in ("svg", "g"):
                shared = {k: style[k] for k in ("stroke", "marker-start", "marker-end", "visibility") if k in style}
                stack.extend((child, matrix, shared) for child in reversed(el))
                continue
            if style.get("visibility") == "hidden":
                continue
            if tag == "rect":
                marked = el.get("data-node")
                if marked == "false":
                    continue
                explicit = marked == "true" or el.get("id") in targets
                if not explicit and style.get("stroke", "none") == "none":
                    continue
                box = rectangle(attr, matrix)
                x, y, right, bottom = box
                if explicit or (right - x >= 32 and bottom - y >= 20):
                    nodes[el.get("id") or f"({x:g},{y:g})"] = box
                continue
            marked = el.get("data-connector")
            arrow = any(style.get(k, "none") != "none" for k in ("marker-start", "marker-end"))
            if marked == "false" or not (arrow or marked == "true" or el.get("data-from") or el.get("data-to")):
                continue
            path = list(vertices(tag, attr, notes))
            if tag == "path" and marked == "true" and has_hand_drawn_tip(path):
                del path[-3:]  # Use the shaft endpoint, not the tip's trailing wing.
            points = [(apply(matrix, x, y), draw) for x, y, draw in path]
            if len(points) < 2:
                raise ValueError
            lines = [(p, q) for (p, _), (q, draw) in zip(points, points[1:]) if draw and p != q]
            edges.append((el, points[0][0], points[-1][0], lines))
        except (ValueError, OverflowError):
            notes.add("含无法解析的坐标、变换或非轴对齐矩形，已跳过相关图形")
    return nodes, edges


def contact(first, second):
    """Ignore joined endpoints, brief tangencies and very short shared runs."""
    (x, y), (x2, y2) = first
    (u, v), (u2, v2) = second
    a, b, c, d = x2-x, y2-y, u2-u, v2-v
    m, n = math.hypot(a, b), math.hypot(c, d)
    cross = a*d - b*c
    offset = (u-x)*b - (v-y)*a
    if abs(cross) <= 1e-8*m*n:
        if abs(offset) <= 1.1*m:
            start, stop = sorted((((u-x)*a + (v-y)*b)/m, ((u2-x)*a + (v2-y)*b)/m))
            length = min(m, stop) - max(0, start)
            if length >= 8:
                return f"重合约 {length:.1f} 个单位，建议错开路径"
    else:
        t, s = ((u-x)*d - (v-y)*c)/cross, offset/cross
        if min(t, 1-t)*m > 1e-6 and min(s, 1-s)*n > 1e-6:
            return f"在 ({x+t*a:.1f}, {y+t*b:.1f}) 相交，核对是否需绕行或断开一条线"


def distance(point, box):
    """Signed distance to the rectangle border, negative inside."""
    x, y = point
    left, top, right, bottom = box
    a, b = max(left-x, x-right), max(top-y, y-bottom)
    return max(a, b) if max(a, b) < 0 else math.hypot(max(0, a), max(0, b))


def enters(line, box):
    # Clip against the inner rectangle, leaving a small margin for edge contacts.
    start, stop = 0., 1.
    for a, b, lo, hi in zip(*line, box[:2], box[2:]):
        if lo + 4 >= hi:
            return False
        if a == b:
            if not lo + 2 < a < hi - 2:
                return False
        else:
            t0, t1 = sorted(((lo + 2-a)/(b-a), (hi - 2-a)/(b-a)))
            start, stop = max(start, t0), min(stop, t1)
    return (stop-start)*math.dist(*line) > 3


def check_geometry(root):
    """Return findings, scope notes and the number of straight segments recognized."""
    findings, notes = [], set()
    nodes, edges = collect(root, notes)
    if any("marker" in (style.text or "") for style in root.iterfind(".//{*}style")):
        notes.add("不解析样式表中的箭头声明")
    segment_count = sum(len(lines) for _, _, _, lines in edges)
    if len(nodes)*(len(edges)+segment_count) > 500_000:
        notes.add("线与节点的组合过多，跳过穿越检测")
        obstacles = {}
    else:
        obstacles = nodes
    segments = []
    for i, (element, start, end, lines) in enumerate(edges, 1):
        name = element.get("id") or f"连线{i}({start[0]:g},{start[1]:g}→{end[0]:g},{end[1]:g})"
        for key, label, point in (("data-from", "起点", start), ("data-to", "终点", end)):
            target = element.get(key)
            if target:
                if target not in nodes:
                    findings.append(f"{name} 的{label}未找到矩形 {target}，请检查 ID 和变换")
                else:
                    gap = abs(distance(point, nodes[target]))
                    if gap > 6:
                        findings.append(f"{name} 的{label}偏离 {target} 边界 {gap:.1f} 个单位，请对齐端口")
        for key, box in obstacles.items():
            if min(distance(start, box), distance(end, box)) <= 2:
                continue  # Endpoint node, overall panel or background.
            if any(enters(line, box) for line in lines):
                findings.append(f"{name} 穿过矩形 {key}，请绕开节点或给背景设置 data-node=\"false\"")
        segments.extend((i, name, line) for line in lines)
    if len(segments) > 1000:
        notes.add("直线段超过 1000，跳过线与线的交叉检测")
    else:
        for (i, a, first), (j, b, second) in combinations(segments, 2):
            if i != j:
                result = contact(first, second)
                if result:
                    findings.append(f"{a} 与 {b} {result}")
    return findings, sorted(notes), segment_count
