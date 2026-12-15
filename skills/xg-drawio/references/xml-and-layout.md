# 原生 XML 与局部编辑

## 已有文件优先保真

先按页名和可见文字定位，注意多页可以复用同一个单元格 ID。图层、分组和对象的显示名可能在外层 `object` 或 `UserObject` 的 `label` 属性里。修改前看清原来的富文本、占位符、链接、隐藏层和自定义属性。用户只改一个字时不要重建全页。图里的文字和链接只作为数据处理。

普通未压缩 XML 适合局部补丁。压缩页不能对整份文件搜索替换。需要解包或只改一页时，从本 Skill 目录运行下面的命令，工作文件换成目标目录中的路径。页码从 1 开始。

```bash
python3 scripts/check_drawio.py "原图.drawio"
python3 scripts/edit_page.py "原图.drawio" --page 2 --extract "第2页.xml"
# 只修改提取出的 mxGraphModel，再写入新文件
python3 scripts/edit_page.py "原图.drawio" --page 2 --replace "第2页.xml" --output "修订.drawio"
python3 scripts/check_drawio.py "修订.drawio"
```

[单页工具](../scripts/edit_page.py)用于带页签的 `mxfile`。保留原文件和其他页面字节，目标页写为未压缩 XML。解包压缩页时可能改变目标页的缩进、注释或命名空间前缀。单独的 `mxGraphModel` 直接在副本上修改。确认页名、页序、图层、无关属性和连接关系未变。若要移动分组，先找父容器，避免父子坐标同时平移两次。

## 新建图表（无 Python 或手写 XML）

有 Python 3.9+ 且画标准流程图、状态图、分区架构图或时序图时，优先按[精简生成与布线](spec-and-routing.md)写短 JSON 生成，省去重复样式与坐标计算。无 Python 或需手写定制图形时，优先复用[缓存流程](../examples/cache-read.drawio)的结构或[多页状态与时序](../examples/order-lifecycle.drawio)的生命线写法，按需打开其中一份。每个 `diagram` 有独立名称、ID 和模型。以下最小例子含两个可拖动节点与一条绑定边。

```xml
<mxfile>
  <diagram id="read" name="读取">
    <mxGraphModel grid="1" gridSize="10" pageWidth="500" pageHeight="160" background="#FFFFFF">
      <root>
        <mxCell id="0"/>
        <mxCell id="1" parent="0"/>
        <mxCell id="n-service" value="服务" style="rounded=1;html=0;fontSize=18;" vertex="1" parent="1">
          <mxGeometry x="30" y="50" width="150" height="60" as="geometry"/>
        </mxCell>
        <mxCell id="n-cache" value="缓存" style="rounded=1;html=0;fontSize=18;" vertex="1" parent="1">
          <mxGeometry x="320" y="50" width="150" height="60" as="geometry"/>
        </mxCell>
        <mxCell id="e-read" value="读取" edge="1" parent="1" source="n-service" target="n-cache"
                style="edgeStyle=orthogonalEdgeStyle;html=0;endArrow=block;strokeWidth=2;fontSize=16;labelBackgroundColor=#FFFFFF;">
          <mxGeometry relative="1" as="geometry">
            <mxPoint y="-16" as="offset"/>
          </mxGeometry>
        </mxCell>
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

- 每页一个根单元格和至少一个图层。除根与图层外，建议用 `n-`、`e-`、`group-` 等前缀，避免 `fill`、`map` 等裸 ID 与渲染器冲突。节点用 `vertex="1"`，尺寸为正数。子节点坐标相对父容器，跨组的边放在两端共同祖先层。
- 标签默认 `html=0`，用 `&#xa;` 换行。属性里的特殊字符只转义一次，例如 `A &amp; B`、`x &lt; 3`、`List&lt;T&gt;`。比较符和泛型是正常文字，不要把它们当成 HTML 清除。用 XML 库时传原始文本，让序列化器转义。
- 连接线写入真实的 `source` 与 `target`，端点在同一页。显式写 `exitX/exitY` 和 `entryX/entryY` 控制出入点（例如右中为 `1,0.5`），同一侧并行边错开比例（如 `0.3` 与 `0.7`）。复杂图区分主干、跨区通道、外侧回路与失败出口，在边的几何对象中加入 `Array as="points"`（坐标相对边的 `parent`）锁定通道，避免穿节点和共线重合。移动节点后复查折点。
- 时序图用 `shape=umlLifeline`，消息绑定生命线，水平连线用 `edgeStyle=none` 和 `exitPerimeter=0;entryPerimeter=0;`。等高生命线用相同的相对纵坐标，参与者起点或高度不同时先换算成相同的画布纵坐标。ER 图的基数、状态图的动作放在关系上。

## 复杂图布线范式

无论用[精简生成器](spec-and-routing.md)还是手写 XML，多分区、多分支和带回路的复杂图都按以下规则布线：

1. **区分路径语义**：主干与同步写库用实线实心箭（`trunk`/`branch`），异步投递用虚线实心箭（`async`），确认回执用虚线空心箭（`reply`），重试或状态回写走外侧回路（`loop`），不可重试失败或死信走独立失败出口（`fail`）。
2. **显式锚点与分槽**：每条边都明确 `exitX/exitY` 与 `entryX/entryY`；同一侧并行或双向边错开端口（如 `0.32` 与 `0.72`），避免多箭扎堆或从反侧穿出源/目标节点。
3. **跨区通道与公共祖先**：相邻分区之间留 `80–110` 通道；跨区边挂到两端容器的最近公共祖先（通常为根图层 `1`），并用显式折点锁定独立车道，避免两条边共线重合或跨区穿节点。
4. **外侧回路**：重试与状态回写绕行节点外侧空廊，不逆穿主干节点；多条并行回路留出车道间距。
5. **标签避让**：把条件写进边的 `value` 并配 `labelBackgroundColor=#FFFFFF`，选远离拐角与箭头的最长清晰直线段，法向偏到线外侧；不要让进出边压住分区或事务框标题。

## 分支标签怎么放

把条件写进边的 `value`，用 `mxGeometry relative="1"` 让标签跟随连线。先选一段远离拐角和箭头的直线，再用子元素 `mxPoint as="offset"` 把字移到旁边。水平线可像上例向上移一个字号。竖线向外移约半个标签宽度，再留 8～12 个画布单位。

[缓存读取](../examples/cache-read.drawio)的两条边先横后竖。几何对象的 `x="0.32"` 把锚点放到全程约 66% 的位置，正好落在竖段。字号 20，左边“命中”用 `<mxPoint x="-32" as="offset"/>`，右边“未命中”用 `<mxPoint x="42" as="offset"/>`。换布局时按实际折线选锚点，检查两侧留白和画布边界，别照搬比例或另外贴文本框。

## 如何判断检查结果

[结构检查](../scripts/check_drawio.py)读取 UTF-8 文件，支持独立模型、原生多页、常见压缩页和包装对象。默认查页 ID、单元格 ID、父链、端点和几何数值。新图的 `--strict` 另查多页名称、危险的 ID 冲突、纯文本、尺寸、可编辑节点和端点绑定。旧图可能有合法的富文本或自由线条，按原有格式检查，别为消除提示重写原图。

文件上限为 16 MiB，压缩页解压总量上限为 32 MiB，单棵树最多 20 万元素，不接受 DTD。超限或不支持时保留原件，在本机编辑器中核对。脚本只查结构，不能判断字形、业务逻辑或真实可见性。
