# 风格目录

[打开风格图鉴](../gallery/index.html)查看 21 种风格、54 张样图和 3 组同题对比。已知 ID 可直接读对应文件。按中文名、编号或下面的关系选一种。样图的画幅和内容不限制新图。标题、署名和人物按当前设置开关。

| 编号 | 风格 | 适合展示 |
| --- | --- | --- |
| A | <a id="whiteboard"></a>[白板 `whiteboard`](styles/whiteboard.md) | 通俗技术讲解、Agent 工作流 |
| B | <a id="engineering"></a>[极简工程 `engineering`](styles/engineering.md) | 架构、接口、调用链、权限 |
| C | <a id="editorial"></a>[暖纸编辑 `editorial`](styles/editorial.md) | 概念解释、对比、技术取舍 |
| D | <a id="duotone-swimlane"></a>[双色泳道 `duotone-swimlane`](styles/duotone-swimlane.md) | 调用时序、异步回调、并发等待 |
| E | <a id="highlighter-notes"></a>[荧光笔记 `highlighter-notes`](styles/highlighter-notes.md) | 易错点、条件判断、概念辨析 |
| F | <a id="flat-cartoon"></a>[扁平卡通 `flat-cartoon`](styles/flat-cartoon.md) | 入门科普、角色分工、连续分镜 |
| G | <a id="warm-paper-knowledge"></a>[暖纸精讲 `warm-paper-knowledge`](styles/warm-paper-knowledge.md) | Agent 分工、工具调用、数据流、执行机制 |
| H | <a id="pixel-art"></a>[像素游戏 `pixel-art`](styles/pixel-art.md) | 开发者工具、任务闯关、游戏相关内容 |
| I | <a id="isometric"></a>[等轴微缩 `isometric`](styles/isometric.md) | 部署拓扑、服务分区、工序流转 |
| J | <a id="editorial-collage"></a>[编辑拼贴 `editorial-collage`](styles/editorial-collage.md) | 文章封面、观点解释、工具概念 |
| K | <a id="cream-pixel-comic"></a>[奶油像素漫画 `cream-pixel-comic`](styles/cream-pixel-comic.md) | 方案对比、职责分工、简短机制讲解 |
| L | <a id="technical-cutaway"></a>[技术剖面 `technical-cutaway`](styles/technical-cutaway.md) | 存储布局、索引结构、协议封装 |
| M | <a id="paper-cut-theater"></a>[剪纸剧场 `paper-cut-theater`](styles/paper-cut-theater.md) | 入门科普、缓存与队列、角色协作 |
| N | <a id="data-tickets"></a>[数据票据 `data-tickets`](styles/data-tickets.md) | 消息去重、幂等处理、记录变化 |
| O | <a id="metro-wayfinding"></a>[地铁导视 `metro-wayfinding`](styles/metro-wayfinding.md) | 流量分流、版本切换、多路径对比 |
| P | <a id="chalkboard"></a>[黑板粉笔 `chalkboard`](styles/chalkboard.md) | 算法推演、数据结构操作、状态变化 |
| Q | <a id="engineering-sketch"></a>[工程手稿 `engineering-sketch`](styles/engineering-sketch.md) | 接口构造、部件配合、操作位置 |
| R | <a id="illustrated-encyclopedia"></a>[图解百科插画 `illustrated-encyclopedia`](styles/illustrated-encyclopedia.md) | 用物件解释状态、归属、时序、分工和执行流程 |
| S | <a id="concept-handdrawn"></a>[概念手绘 `concept-handdrawn`](styles/concept-handdrawn.md) | 概念辨析、组成拆解、分层架构、信息来源、职责分工 |
| T | <a id="scene-handdrawn"></a>[场景手绘 `scene-handdrawn`](styles/scene-handdrawn.md) | 项目实战、请求与重试、数据流转、缓存复用、资源分配 |
| 独立 | <a id="bookshelf-handdrawn"></a>[书架手绘 `bookshelf-handdrawn`](styles/bookshelf-handdrawn.md) | 角色交接、方案对比、需求分支、环境隔离、状态变化、条件与结果 |

## 用同一个问题比较画法

| 正文问题 | 对比时先看 | 复用前核对 |
| --- | --- | --- |
| [开发工作流](../gallery/index.html#topic-workflow)里谁退回给谁？ | B 看菱形的两个出口，G 看托盘，I 看回送带，F 跟着代码单走，H 看闸杆，R03 回到打字机。 | 退回要指向编写，批准后才能继续。F 上游的绿箭头表示交接，判断结果要看出口文字。 |
| [缓存读取](../gallery/index.html#topic-cache)何时查库？ | L01 和 M01 看查询条件。对照 I02 的包裹、R04 的档案卡、H02 的药水和 G02 的便签，找出回填动作。 | 命中直接返回。这里假定未命中后查库有结果，先回填再返回。L 和 M 的左右分支不能读成同时查询。 |
| [工具编排](../gallery/index.html#topic-tools)中谁控制分支？ | K01 左右对照，R02 上下比较。F02 和 I03 看谁在操纵拨杆，G03 看工具箱，B02 看分支起点。 | K 窄屏小注偏小。应用负责编排不能推出工具在本地执行。R 的分工示例不替换默认信架母版。 |

固定 320 或 512 CSS px 图宽，在「同位切换」中逐张检查关键字与箭头。这两个宽度只用于比较样图，交付时按目标页面的实际图宽验收。信息密度为建议。仅搜到相近风格时明确区分题材。例如比较 [R 的 LRU 信架](../gallery/index.html#illustrated-encyclopedia)与 [P 的 FIFO 队列](../gallery/index.html#chalkboard)，只能比较连续状态的画法。[D 的客户端超时](../gallery/index.html#duotone-swimlane)看双方的时间先后，[N 的消息去重](../gallery/index.html#data-tickets)看同一标识下的记录变化。[E 的消息入队](../gallery/index.html#highlighter-notes)用荧光笔和旁注区分「已入队」和「已执行」。

## 容易混淆的选项

- C 靠文字分栏讲取舍，G 靠物件与路径讲执行，R 用可观察的物件变化解释规则。
- B 画职责边界，D 看跨角色的时间先后，I 看模块空间分布，L 看内部，Q 看某个局部。
- E 标出改变结论的关键词，N 对齐同一条记录的关键字段。需要精确代码时保留源码。
- F 看角色动作，H 看游戏精灵与路径，K 看浅色漫画面板的对照。
- S 概念手绘用浅底、短标签和分组说明区别与归属。书架手绘跟着具体物件看动作和结果，正文优先透明留白。比如讲队列与栈各从哪一端取数据可选 S，跟踪队满时谁在等、何时恢复可选书架手绘。默认外观分别看[概念手绘七图合集](../assets/style-references/concept-handdrawn.png)和[书架手绘六图合集](../assets/style-references/bookshelf-handdrawn.png)。单图按需参考构图。
- T 场景手绘以[六图合集](../assets/style-references/scene-handdrawn.png)为默认外观母版。用同一次操作中的实物、编号和读数找原因。例如对比缓存和数据库的职责选 S，用纸卡列出命中与未命中两种分支选书架手绘，追踪同一批数据如何被再次读取选 [T03](../assets/samples/T03.webp)。
- 自定义示例「暖纸编辑的颜色，极简工程的分组」只组合指定属性。参考图只用作内容示例时，不改变原定外观。
