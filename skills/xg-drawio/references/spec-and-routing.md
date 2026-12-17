# 精简生成速查

新建流程图、状态图、分区架构图或时序图时，用 [build_drawio.py](../scripts/build_drawio.py)（Python 3.9+ 标准库）把短 JSON 展开为原生可编辑 `.drawio`，自动做 `--strict` 结构与布局检查。旧图局部修改走 `edit_page.py`，无 Python 或自定义 ER 表/拼图手写 XML，见[原生结构与布局](xml-and-layout.md)。默认只交付 `.drawio`，不自动探测桌面版。

## 直接用 stdin 生成

```bash
python3 scripts/build_drawio.py - "缓存读取.drawio" <<'EOF'
{
  "id": "cache-demo", "name": "缓存读取", "preset": "compact",
  "nodes": [
    {"id": "n-svc", "label": "订单服务", "cx": 140, "y": 40},
    {"id": "n-cache", "label": "商品缓存", "role": "success", "cx": 420, "y": 40}
  ],
  "edges": [{"from": "n-svc", "to": "n-cache", "label": "读取"}]
}
EOF
```

加 `--stats` 输出输入与 XML 长度实测对比；单页写顶层，多页写 `{"pages": [...]}`。

## 字段速查（与代码一致）

- **页级**：`id`、`name`、`preset`（`compact`/`wide`/`sequence`）、`title`、`subtitle`、`width`/`height`（省略自动包框）、`grid`（整数 1–100，默认 10）、`groups`、`nodes`、`edges`、`messages`、`legend`。
- **分组 `groups[]`**：`id`、`label`、`parent`（可嵌套）、`tone`（`neutral`/`blue`/`green`/`amber`/`red`）、`dashed`、`x/y/w/h`（省略按子项自动包框并对齐 `grid`）。
- **节点 `nodes[]`**：`id`、`label`（`\n` 换行）、`role`（`terminal`/`action`/`decision`/`success`/`warn`/`danger`/`muted`/`note`，默认 `action`）、`shape`（`rect`/`pill`/`diamond`/`db`/`queue`/`note`/`lifeline`）、`group`、`x` 或 `cx`、`y` 或 `cy`、`w/h`（省略按中英文估算并对齐 `grid`）、`font_size`（整数 8–96）。**显式给定的坐标与尺寸原样保留，不自动吸附网格。**
- **连线 `edges[]`**：`from`、`to`、`id`、`label`、`kind`（6 种：`trunk`/`branch`/`async`/`reply`/`loop`/`fail`，默认 `trunk`）、`tone`（`neutral`/`accent`/`success`/`warn`/`danger`）、`from_port`/`to_port`、`route`（`auto`/`direct`/`via_x`/`via_y`/`points`/`loop-left|right|top|bottom`）、`via_x`/`via_y`/`points`、`lane`（非负整数）、`clearance`、`label_seg`/`label_pos`/`label_side`/`label_offset`。
  - 端口：`left`/`right`/`top`/`bottom` 省略比例时，单边取中点 `0.5`，同侧多条未固定比例的边自动分槽；写 `right:0.32` 或 `[1, 0.32]` 则固定。
  - 通道：`via_x`/`via_y` 显式路由严格按给定坐标，**不**叠 `lane`；`lane` 仅对 `loop-*` 与 `auto` 生效。跨组边自动挂公共祖先容器。
- **时序 `messages[]`**：`from`、`to`、`label`、`kind`、`y`（画布纵坐标，自动换算生命线比例）。

## 易错项

1. 输出路径已存在或为软链接时拒绝覆盖。
2. 不支持 `from == to` 自环；`grid`/`font_size`/`lane`/`label_seg` 须为整数；禁 HTML 标签与 `fill`/`map`/`length` 等 JS 原型键 ID。
3. 布局校验拦截节点重叠、文案明显溢出、压容器标题、穿节点（含端口反穿源/目标）、线段重合（含时序同 `y` 相向重叠）与估算标签越画布。结构检查无法判断真实字形。明确要求视觉验收时按[导出说明](export-and-files.md)检查目标成品。

复杂布线范式见[原生结构与布局](xml-and-layout.md)，示例说明与长度对比见[图型与示例](use-cases.md)。
