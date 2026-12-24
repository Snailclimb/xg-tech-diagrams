<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="skills/xg-tech-diagrams/assets/brand/logo-horizontal-dark.svg">
    <img src="skills/xg-tech-diagrams/assets/brand/logo-horizontal.svg" width="460" alt="xg-tech-diagrams">
  </picture>
  <br>
  <a href="https://github.com/Snailclimb/xg-tech-diagrams/releases/latest"><img src="https://img.shields.io/github/v/release/Snailclimb/xg-tech-diagrams" alt="GitHub 最新正式版"></a>
</p>

# 技术文章配图

你好，我是小 G，[JavaGuide](https://javaguide.cn/) 作者。

我把写技术文章时常用的三种画图方式整理成了可以单独安装的 Skill。

- 如果想要更形象的可视化效果，可以用 `xg-tech-diagrams` 画插图。**这个需要模型支持生图，推荐用 GPT Image 或者 Nano Banana。**
- 如果后面还得调整，可以用 `xg-drawio` 生成可编辑的 `.drawio` 配图。**模型不支持生图也能用。**
- 想精确控制图里的数字和连线，直接把图放进正文，可以试试 `xg-svg`。**同样不用生图模型。** 我整理了 [24 张 SVG 样图](skills/xg-svg/references/sample-index.md)供大家参考。

**Codex、DeepSeek Harness、Claude Code、WorkBuddy** 等支持 Agent Skills 的工具都能用这三个 Skill。

拿**读缓存**举个例子。服务先查缓存，命中就直接返回，没命中才去查数据库，回填缓存后再返回。用三个 Skill 分别画一遍，大家可以点开看大图。

<table>
  <tr>
    <th width="34%">技术插画<br><code>xg-tech-diagrams</code></th>
    <th width="33%">可编辑流程图<br><code>xg-drawio</code></th>
    <th width="33%">两次请求对比<br><code>xg-svg</code></th>
  </tr>
  <tr>
    <td align="center"><a href="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-cache-read-illustration-049ef29050.webp"><img src="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-cache-read-illustration-049ef29050.webp" width="100%" alt="剪纸剧场画法，服务先查缓存，未命中时查数据库并回填缓存"></a></td>
    <td align="center"><a href="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-cache-read-drawio-8fa9597674.webp"><img src="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-cache-read-drawio-8fa9597674.webp" width="100%" alt="缓存命中后直接返回，未命中时查库、回填缓存再返回的可编辑流程图"></a></td>
    <td align="center"><a href="skills/xg-svg/assets/samples/cache-read.svg"><img src="skills/xg-svg/assets/samples/cache-read.svg" width="100%" alt="连续两次读商品价格，第一次查库回填 89 元，第二次命中缓存，无需查库"></a></td>
  </tr>
  <tr>
    <td>想换种画法？去<a href="https://draw.javaguide.cn/">在线配图风格库</a>浏览不同画风。</td>
    <td>想给查库加个异常分支？下载 <a href="skills/xg-drawio/examples/cache-read.drawio">.drawio 源文件</a>，直接拖动节点、修改连线。</td>
    <td>为什么第二次不用查库？看<a href="skills/xg-svg/assets/samples/cache-read.svg">这张 SVG</a>，下面那组箭头只在应用和缓存之间往返。</td>
  </tr>
</table>

## 怎么安装？

最省事的办法是让 Agent 帮你装，一句话的事：

> 帮我装一下这个仓库里的绘图 Skill： https://github.com/Snailclimb/xg-tech-diagrams

只需要其中一个，直接告诉它名字就行。习惯用命令行的同学，也可以按需执行下面的命令。

```bash
# 只装 AI 技术插图
npx skills add Snailclimb/xg-tech-diagrams --skill xg-tech-diagrams

# 只装可编辑图表
npx skills add Snailclimb/xg-tech-diagrams --skill xg-drawio

# 只装静态 SVG 配图
npx skills add Snailclimb/xg-tech-diagrams --skill xg-svg
```

**想手动安装？** 下载并解压仓库，把 `skills/` 下的 [xg-tech-diagrams](skills/xg-tech-diagrams/SKILL.md)、[xg-drawio](skills/xg-drawio/SKILL.md) 或 [xg-svg](skills/xg-svg/SKILL.md) 整个文件夹复制到对应目录。下面的路径都从你写文章的项目根目录算起。

| 平时用的工具 | 把 Skill 文件夹放到哪里 |
| --- | --- |
| Codex | `.agents/skills/` |
| DeepSeek Harness | `.dsh/skills/` 或 `.agents/skills/`，任选一个 |
| Claude Code | `.claude/skills/` |
| WorkBuddy（项目模式） | `.codebuddy/skills/` |

比如你在同一个项目里用 Codex 和 DeepSeek Harness，装一份就够了。以 `xg-drawio` 为例，装好后应该能看到 `.agents/skills/xg-drawio/SKILL.md`。

想先看看有哪些画风？直接打开[在线配图风格库](https://draw.javaguide.cn/)就行，不用安装。下载项目后，也可以用浏览器打开本地的 [gallery/index.html](skills/xg-tech-diagrams/gallery/index.html)。

## 如何使用？

写完文章后，最简单的方式就是直接把全文发给 Agent，或者告诉它文章的文件路径，让它自己判断哪些地方配上图更容易看懂。这里以 xg-tech-diagrams  为例：

> 用 $xg-tech-diagrams 给这篇文章配几张书架手绘风格的插图，告诉我每张图适合放在哪一段后面。

如果想先看看配图方案，可以换个说法。

> 用 $xg-tech-diagrams 看看这篇文章哪些地方值得配图，每张图要讲清楚什么，先别画。

### xg-tech-diagrams 绘制插图

下面是配图风格库的截图。我个人比较喜欢 **书架手绘**，截图下面的两张图用的就是这种风格。

<table>
  <tr>
    <td colspan="2">
      <a href="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-gallery-db1968031d.webp"><img src="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-gallery-db1968031d.webp" width="100%" alt="配图风格库，按文章内容筛选画风，并排查看书架手绘、概念手绘和场景手绘"></a>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <a href="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-bookshelf-design-2b1df5d03b.webp"><img src="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-bookshelf-design-2b1df5d03b.webp" width="100%" alt="上下两排对照直接写组件和先定 DESIGN.md 时的页面效果"></a>
      <br><strong>书架手绘 · 先定 DESIGN.md 再写组件</strong>
    </td>
    <td width="50%" align="center">
      <a href="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-bookshelf-debate-c0caf88433.webp"><img src="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-bookshelf-debate-c0caf88433.webp" width="100%" alt="上排展示研究员与分析师的分工，下排展示采集事实、立论与质疑、经理仲裁"></a>
      <br><strong>书架手绘 · 标准流程与辩论流程</strong>
    </td>
  </tr>
</table>

[本地图鉴](skills/xg-tech-diagrams/gallery/index.html)提供 21 种画风。想画清概念的区别、组成和职责，可以选[概念手绘](skills/xg-tech-diagrams/references/styles/concept-handdrawn.md)。[S01](skills/xg-tech-diagrams/assets/samples/S01.webp) 对齐检索器和查询引擎的返回值，[S06](skills/xg-tech-diagrams/assets/samples/S06.webp) 用一个字段说明两种返回方式的区别。

> 用 $xg-tech-diagrams 的概念手绘风格，参考样图 S01，比较模型上下文和程序上下文。两栏分别标明谁能看到、由谁提供，无须举业务例子。

书架手绘、概念手绘和场景手绘各有一张合集母版。点开[书架手绘六图合集](skills/xg-tech-diagrams/assets/style-references/bookshelf-handdrawn.png)看纸卡、物件和箭头，点开[概念手绘七图合集](skills/xg-tech-diagrams/assets/style-references/concept-handdrawn.png)看术语、图标和分区。画新图时沿用整组的画风，按题目安排构图，每次只画一幅。也可以指定单图，例如 [BK04 标准与辩论流程](https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-bookshelf-debate-c0caf88433.webp)。

[《AI 全栈开发实战》的 6 张示例](skills/xg-tech-diagrams/references/styles/bookshelf-handdrawn.md)展示了怎样用同一套纸卡讲不同的问题。比如 [BK17](skills/xg-tech-diagrams/assets/samples/BK17.png) 横排三个 Skill 讲交接，[BK21](skills/xg-tech-diagrams/assets/samples/BK21.png) 上下对齐同一批任务讲续采，[BK22](skills/xg-tech-diagrams/assets/samples/BK22.png) 用四行短箭头对照访问条件和结果。

> 用 $xg-tech-diagrams 的书架手绘风格，只借 BK22 的条件与结果布局，分三行画出查询商品价格的路径。第一行本地缓存命中，第二行本地未命中但 Redis 命中，第三行两级缓存都未命中，需要查数据库。

[T · 场景手绘](skills/xg-tech-diagrams/references/styles/scene-handdrawn.md) 收录了《多 Agent 股票分析实战》的 6 张图。默认用[场景手绘六图合集](skills/xg-tech-diagrams/assets/style-references/scene-handdrawn.png)统一画风。换题时可以借 [T02](skills/xg-tech-diagrams/assets/samples/T02.webp) 的请求路径或 [T06](skills/xg-tech-diagrams/assets/samples/T06.webp) 的额度变化。

> 用 $xg-tech-diagrams 的场景手绘风格，只借 T03 的构图。第一次请求从数据库读取商品价格并写入 Redis，第二次请求直接命中缓存。让读者看出哪一次访问了数据库。

拿上面截图里的 [LRU 缓存淘汰示意图](skills/xg-tech-diagrams/assets/samples/R01.webp) 举个例子。你可以直接把要讲的内容发给 Agent。

> 用 $xg-tech-diagrams 的图解百科插画风格，帮我画一张图，讲清楚 LRU 是怎么淘汰数据的。
>
> 缓存最多能放 3 条数据。用一个三格信架表示缓存，最近访问的卡片放在最左边。现在从左到右依次是 A、B、C。先访问一次 B，再放入 D，把每一步的变化画出来。

**没想好用哪种风格？** 把文章里需要配图的那一段贴过去，让它先帮你选。

> 用 $xg-tech-diagrams 给这段内容推荐两种配图风格，找现成的样图给我对比一下，先别画。

**只想要[绘图提示词](skills/xg-tech-diagrams/references/prompt-contract.md)？** 在需求后面加一句“只给我提示词，先别画”就行。

### xg-drawio 生成 drawio 配图

**电脑上没装 draw.io，也能用这个 Skill 画图。** 比如，想给一篇讲缓存的文章配图，直接把流程说清楚就行。

> 用 $xg-drawio 画一张缓存读取流程图。命中就直接返回，未命中才查数据库、回填缓存，最后返回数据。

默认会得到一份可编辑的 `.drawio` 文件。打开 [draw.io 在线编辑器](https://app.diagrams.net/)，选择「文件 → 从以下位置打开 → 设备」，就能打开这份文件，拖动节点、修改连线。想放到文章里，再点「文件 → 导出为」，选 PNG 或 SVG 就行。

如果你安装了 draw.io 桌面版，还可以让 Agent 改完图顺手导出 PNG。拿上面的缓存流程图试试。

> 用 $xg-drawio 修改这份缓存读取流程图。如果数据库里也没有这条记录，直接返回“未找到”，不回填缓存。保留原图，另存一份 .drawio，再导出 PNG。

我一般会顺着图里的箭头走一遍。比如这次修改，缓存命中时就不该查库，数据库没查到时也不该走到“回填缓存”。

**AgentInvest · 系统架构图和行情调用路径图**

后端拆成五个模块，就要部署五个服务吗？看图里的绿色框，Web、Service、Agent、Data 和 Common 都跑在同一个 Spring Boot 进程里。浏览器发起订阅后，后端沿着同一条连接陆续发回分析进度，这就是图里的 SSE 推送。

<p align="center"><a href="docs/system-overview.svg"><img src="docs/system-overview.svg" width="671" alt="Vue 前端、Spring Boot 后端的五个模块、外部服务和数据存储"></a></p>

在 `MarketDataService.getQuote` 上打个断点，程序停住了，就说明研究员开始查行情了吗？选股票时要展示股价，创建会话时要补充股票名称，这两步都会查行情。只有最右边这条路径经过研究员。

<p align="center"><a href="docs/quote-paths.svg"><img src="docs/quote-paths.svg" width="671" alt="选股、创建会话和研究员选用行情工具时，三条调用路径汇入同一个 getQuote 方法"></a></p>

两张图都可以用 draw.io 打开修改。[系统架构图源文件](skills/xg-drawio/examples/system-overview.drawio) · [行情调用路径图源文件](skills/xg-drawio/examples/quote-paths.drawio)

一篇文章要配好几张图，也可以放进同一个文件里。比如[这份订单示例](skills/xg-drawio/examples/order-lifecycle.drawio)就有两页。第一页讲订单在哪一步可以取消，第二页单独讲支付成功后谁来更新订单。

<p align="center"><a href="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-order-lifecycle-3a699a1b8c.webp"><img src="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-order-lifecycle-3a699a1b8c.webp" width="620" alt="订单状态图，待支付时可取消，支付确认后依次发货、签收"></a></p>

> 用 $xg-drawio 把订单示例的第二页导出成 SVG，再把两页合成一份 PDF。不要改源文件。

同样是讲订单，如果想让读者看懂订单表和订单明细表是怎么关联的，就可以画一张 ER 图。我把用 `xg-drawio` 画的 **6 种技术图** 拼在了一起，大家可以对比着看。

<p align="center"><a href="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-order-diagrams-c8dd718983.webp"><img src="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-order-diagrams-c8dd718983.webp" width="680" alt="一笔订单，六张技术图。用架构图、流程图、时序图、状态图、ER 图和思维导图分别展示商城服务、缓存读取、支付通知、订单流转、订单与明细的关系和订单信息"></a></p>

想自己改改看？下载[这 6 张图的 draw.io 源文件](skills/xg-drawio/examples/order-diagrams.drawio)。第 1 页是拼图，第 2～7 页每页一张图，可以单独修改和导出。

写到更复杂的后端设计时，同样用自然语言把边界、异步通道和异常出口讲清楚就行。比如讲**事务发件箱（Outbox）**怎么保证下单事件不丢：

> 用 $xg-drawio 画一张订单事务发件箱架构图，分生产侧、消息通道区和消费侧。生产侧同事务写订单表和发件箱表，中继拉取待发事件投递到主题并在确认入队后回写已发送；消费侧同事务记 event_id 去重并扣减库存、提交后再确认，重复只跳过已处理消息，重试耗尽转死信队列。

<p align="center"><a href="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-outbox-event-flow-664c281045.webp"><img src="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-outbox-event-flow-664c281045.webp" width="760" alt="订单事务发件箱架构图，分生产侧、消息通道区和消费侧，包含本地事务、异步投递、确认入队回写、消费事务幂等去重与死信队列"></a></p>

需要调整分区或增减下游服务？直接打开[事务发件箱 .drawio 源文件](skills/xg-drawio/examples/outbox-event-flow.drawio)拖动修改。

如果配图主要在文章正文或手机里阅读，可以让它画成两列竖向流程。比如讲**支付扣款超时与重试**时，把“超时或断网”和“明确终态”分开：

> 用 $xg-drawio 画一张适合手机正文阅读的支付扣款重试流程图。限定渠道支持幂等，只画成功、明确拒绝、超时或断网这几类结果：超时或断网带同一幂等键退避重试最多 2 次，耗尽后挂起待查单对账、不直接判失败；终态响应中成功更新已支付，明确拒绝直接标记失败不再重试，并在图底注明“处理中”需查单对账而非再次扣款。

<p align="center"><a href="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-payment-retry-flow-ea76fb747b.webp"><img src="https://oss.javaguide.cn/github/javaguide/ai/coding/skills/xg-tech-diagrams-payment-retry-flow-ea76fb747b.webp" width="440" alt="支付扣款超时与重试流程图，两列竖向排版，区分超时或断网的有限幂等重试、挂起待对账，以及终态响应中的明确成功和明确拒绝出口，并注明处理中需查单而非再次扣款"></a></p>

这份[支付重试 .drawio 源文件](skills/xg-drawio/examples/payment-retry-flow.drawio)也可以按你的业务重试次数直接改字。

画图不需要接入绘图模型。项目里附带的[生成](skills/xg-drawio/references/spec-and-routing.md)、[结构检查和单页编辑工具](skills/xg-drawio/references/xml-and-layout.md)以及[导出工具](skills/xg-drawio/references/export-and-files.md)都只用 Python 3.9+ 标准库。自动导出时找不到桌面版，Agent 会保留源文件，不会自动安装软件或把图传到网上。

### xg-svg 绘制技术配图

不确定怎么画，直接把想讲清楚的问题告诉 Agent 就行。比如，购物车合并时重试了一次，为什么没多出一双鞋？

> 用 $xg-svg 画出购物车合并的重试过程。游客车 1 双，账号车 2 双。首次合并已提交但响应丢失，重试时用原标识 M1 查回合并记录。让读者看清为什么仍是 3 双鞋。

<p align="center"><a href="skills/xg-svg/assets/samples/cart-merge.svg"><img src="skills/xg-svg/assets/samples/cart-merge.svg" width="520" alt="购物车首次合并得到 3 双鞋，重试时凭 M1 查回原结果，仍是 3 双"></a></p>

下面这三张图都是用 DeepSeek Harness 调用 `xg-svg` 画的，点开就能看原图。

**主从复制 · 时间轴图解**

同样是讲主从复制，想讲清楚「请求发给了谁」，画出请求和返回就行。想讲清楚「写入成功了，为什么还能读到旧价格」，把主库和从库的价格放在同一条时间轴上更直观。图里浅黄色的部分，就是两边价格不一致的那段时间。

<p align="center"><a href="docs/replication-lag.svg"><img src="docs/replication-lag.svg" width="680" alt="主库在 t1 提交 90 元，从库到 t3 才应用更新。同一客户端在 t2 读从库得到 80 元，在 t4 再读得到 90 元"></a></p>

**环形队列 · 数据结构图解**

C 写到了下标 0，为什么还排在 B 后面？从队首 `head` 开始读，读到 `tail` 前一格为止。经过的下标依次是 3、4、0，对应的元素就是 A、B、C。

<p align="center"><a href="docs/circular-queue.svg"><img src="docs/circular-queue.svg" width="680" alt="环形队列中 A、B 分别在下标 3、4，C 从下标 0 入队后，head 仍为 3，tail 指向下一次写入的位置 1"></a></p>

**重复通知 · 书架浅色**

一箱书有 12 本，这次要出库 3 本。同一条出库通知收到了两次，最后还剩几本？看看两封信上的事件号，再数数架子上的书。

<p align="center"><a href="docs/inventory-deduplication.svg"><img src="docs/inventory-deduplication.svg" width="680" alt="第一次在同一事务中登记事件 E7 并扣减库存，剩 9 本。确认丢失后再次收到 E7，查到处理记录便跳过，仍剩 9 本"></a></p>

下载项目后，用浏览器打开 [SVG 图集](skills/xg-svg/gallery/index.html)就能看 24 张原图。可以按位置、归属、时序等八类关系筛选，也可以直接搜图里的字，比如「布隆过滤器」「PUBLISH」。搜「Go 横版」能找到左右对照、逐列换算和共用时间轴的三张示例。点开图片能看原始尺寸，手机上可以用两根手指放大。

图集里还可以直接选画法，复制调用语句。默认用**书架浅色**，讲服务调用可以试试**极简工程**，讲数组、队列用**数据结构图解**，讲等待、延迟用**时间轴图解**。[这 23 个图元](skills/xg-svg/assets/primitives.svg)可以拆开用，文字和线条都能改。

担心手机上看不清？让 Agent 用[检查脚本](skills/xg-svg/references/review.md)按正文宽度和 320 px 各预览一次。打开对照页，能看到关键读数缩小后还有多大、哪些字可能贴边或被线穿过。脚本还能帮你找出交叉、重合和穿过其他节点的连线。只需要 Python 3.9+ 和浏览器。

### 配图风格选择

我建议先看看风格库里的 **同题对比**。同一段内容换个画法，区别就很直观了。

| 同一个问题 | 可以对比什么 |
| --- | --- |
| [开发工作流](https://draw.javaguide.cn/#topic-workflow) | 审批没通过，退回哪一步？对比 6 种画法，沿着流程图的折线或工厂的回送带找答案。 |
| [缓存读取](https://draw.javaguide.cn/#topic-cache) | 缓存没命中，查到数据后先做什么？对比 6 种画法，跟着仓库里的包裹或档案卡看回填过程。 |
| [工具编排](https://draw.javaguide.cn/#topic-tools) | 谁决定下一步调用哪个工具？对比 6 种画法，看看机器人什么时候只要交任务单，什么时候得自己操纵拨杆。 |

也可以自己挑 2–4 种风格，分别点“加入对比”。如果文章主要在手机上看，建议把图宽切到 320 像素，看看图里的小字和箭头还能不能看清楚。

选好后，点“复制调用”，把复制出来的这句话和正文一起发给 Agent。

> $xg-tech-diagrams 用书架手绘风格配图。

一般说清楚[风格名称](skills/xg-tech-diagrams/references/style-catalog.md)就够了。想让新图沿用某张样图的画风，再到详情里勾选“指定这张样图”，复制的内容就会带上[样图编号](skills/xg-tech-diagrams/references/sample-index.md)。

### 给配图加署名

点风格库顶部的“署名”，选择“自定义”，填上名字，选好位置，保存即可。比如，你想在左下角加上“技术笔记”，就可以这样调用。

> $xg-tech-diagrams 用书架手绘风格配图，左下角署名“技术笔记”。

默认跟随 Skill 的设置，首次安装不加署名。选“不署名”后，复制的语句里就不会带上你的名字。浏览器会记住你的选择，点“清除署名偏好”可以删掉保存的名字和位置。

如果你习惯直接在对话里用这个 Skill，可以把常用的画风、画幅和署名写到 `.local/preferences.md` 里。比如“默认用书架手绘，横版，右下角署名技术笔记”。具体见[本地设置](skills/xg-tech-diagrams/references/defaults.md)。

### 绘图提示词示例

想先试试出图效果，直接复制下面任意一段提示词就行，不用安装 Skill。

| 风格 | 提示词 | 重点检查 |
| --- | --- | --- |
| B 极简工程 | [文档读取权限](skills/xg-tech-diagrams/examples/engineering.txt) | 无权读取时停在 403 |
| F 扁平卡通 | [领取任务](skills/xg-tech-diagrams/examples/flat-cartoon.txt) | 每张卡只交给一个人 |
| I 等轴微缩 | [异步复制](skills/xg-tech-diagrams/examples/isometric.txt) | 写入到主库，备库可能滞后 |
| J 编辑拼贴 | [只暂存一处修改](skills/xg-tech-diagrams/examples/editorial-collage.txt) | 工作区里仍有两处改动 |
| P 黑板粉笔 | [查找第一个 5](skills/xg-tech-diagrams/examples/chalkboard.txt) | 命中重复值时继续缩小范围 |
| Q 工程手稿 | [齿轮和齿条](skills/xg-tech-diagrams/examples/engineering-sketch.txt) | 上方齿轮顺时针转，下方齿条向左移动 |

## 开发和测试

### 怎么维护配图风格库？

平时只用风格库的同学，和之前一样，双击 Skill 里的 [gallery/index.html](skills/xg-tech-diagrams/gallery/index.html) 就能用。保留整个 Skill 文件夹，页面会直接读取里面的样图和风格说明。

如果想改风格库，改下面这几个源文件就行。

| 想改什么 | 源文件 |
| --- | --- |
| 页面结构和帮助文案 | [index.template.html](gallery-src/index.template.html) |
| 布局、配色和手机端样式 | [gallery.css](gallery-src/gallery.css) |
| 搜索、对比、收藏和复制调用 | [gallery.js](gallery-src/gallery.js) |
| 风格、样图、同题分组和选用建议 | [catalog.json](gallery-src/catalog.json) |

改完后，在仓库根目录执行下面的命令。只需要 Python 3.9+ 标准库。

```bash
# 重新生成 Skill 里的 gallery/index.html
python3 scripts/build_gallery.py --offline

# 只检查生成页是否与源码一致
python3 scripts/build_gallery.py --check-offline
```

替换手绘样图后，用 ImageMagick 7 运行 `sh scripts/build_style_references.sh`，按原图尺寸重建三张透明合集。提交时记得带上更新的合集和生成的 HTML。想把 AI 插图风格库拷到另一台电脑上，只带一个文件也可以。下面的命令会把 AI 样图、风格说明和许可一起打包，生成的 HTML 可以单独打开，样图仍遵循[展示样图许可](skills/xg-tech-diagrams/ASSETS-LICENSE.md)。

```bash
python3 scripts/build_gallery.py --standalone ../xg-tech-diagrams-offline.html
```

### 怎么在本地预览三个图集？

比如你准备写一篇介绍缓存的文章，可以试着搜一下“缓存读取”。点顶部的 **AI 插图、SVG 技术图、draw.io 图表**，就能看到同一个问题的不同画法，不用反复输入关键词。

- 想借鉴构图，可以按技术关系筛选 SVG，点开后切到 320 像素，看看放在手机正文里能不能读清。
- 想自己拖动节点、调整连线，可以按图表类型挑一份 `.drawio` 文件。多页示例会展示第一页和目录，下载的源文件包含全部页面。
- 想换成自己的例子，点“复制调用”，把调用语句和原文一起发给装了对应 Skill 的 Coding Agent。收藏只保存在当前浏览器里。

单独安装 Skill 时，仍可分别打开 [AI 插图风格库](skills/xg-tech-diagrams/gallery/index.html)和 [SVG 图集](skills/xg-svg/gallery/index.html)，或直接编辑 [draw.io 缓存读取示例](skills/xg-drawio/examples/cache-read.drawio)。

在仓库根目录运行下面的命令，需要 ImageMagick 7 生成预览图。输出目录请用仓库外的新目录。

```bash
python3 scripts/build_gallery.py ../gallery-preview
python3 scripts/build_gallery.py --verify ../gallery-preview
python3 -m http.server 8000 --bind 127.0.0.1 --directory ../gallery-preview
```

在浏览器里打开 `127.0.0.1:8000` 就能预览。网站版的导航、搜索和布局在 [library.js](gallery-src/library.js) 和 [library.css](gallery-src/library.css) 里。SVG 从[样图索引](skills/xg-svg/references/sample-index.md)读取标题和分组，draw.io 的分类与调用语句在 [drawio.json](gallery-src/drawio.json) 里。更多检查步骤见[回归用例](tests/cases.md)。

### 运行测试

在仓库根目录执行下面的命令，无需额外安装第三方库。

```bash
python3 tests/check.py
python3 -m unittest discover -s tests
node tests/invocations.mjs
```

第一项检查三个 Skill 的文件、链接、样图、许可、分发范围和生成页是否同步。第二项检查 SVG 校验与独立预览、离线页构建和 draw.io 的图表生成、布局、示例技术关系、压缩页、局部编辑和导出失败处理，用模拟命令测试导出工具。第三项检查图鉴搜索、对比、收藏、复制调用和署名。[行为用例](tests/cases.md)里还有实际渲染、手机阅读和安装测试。

需要离线分发时，可以用 `python3 tests/check.py --pack ../xg-tech-diagrams.zip` 打包整个仓库。只收录通过检查的文件，跳过个人设置，不覆盖已有压缩包。

## 最近更新

### v1.2.0 · 2026-12-24

- 新增两种手绘风格。讲清两个概念的区别，试试[概念手绘](skills/xg-tech-diagrams/assets/samples/S05.webp)。想看一次请求怎么命中缓存，试试[场景手绘](skills/xg-tech-diagrams/assets/samples/T03.webp)。
- 书架手绘更新了 6 张样图。[配图风格库](https://draw.javaguide.cn/)现有 21 种画风、54 张 AI 插图。
- 后端拆成五个模块，就要部署五个服务吗？看看 [AgentInvest 系统架构图](docs/system-overview.svg)。

[查看完整更新记录](CHANGELOG.md) · [下载最新正式版](https://github.com/Snailclimb/xg-tech-diagrams/releases/latest)

## 开源许可

三个 Skill 的代码和文档采用 [MIT 许可证](LICENSE)。风格库里的 54 张样图和三张合集适用单独的[展示样图许可](skills/xg-tech-diagrams/ASSETS-LICENSE.md)，仅供随项目原样分发和展示。SVG 案例另见[样图说明](skills/xg-svg/ASSETS-LICENSE.md)。
