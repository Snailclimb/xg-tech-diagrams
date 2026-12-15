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

有不少读者朋友好奇我的文章里的图片是怎么绘制的，于是我把自己写技术文章时常用的两个画图 Skill 一起开源了：

- 如果想要更形象的可视化效果，可以用 `xg-tech-diagrams` 画插图。**这个需要模型支持生图，推荐用 GPT Image 或者 Nano Banana。**
- 如果后面还得调整，可以用 `xg-drawio` 生成可编辑的`.drawio` 配图。**模型不支持生图也能用。**

**Codex、DeepSeek Harness、Claude Code、WorkBuddy** 等支持 Agent Skills 的工具都能用这两个 Skill。

拿**读缓存**举个例子。服务先查缓存，命中就直接返回，没命中才去查数据库，回填缓存后再返回。下面是用两个 Skill 分别画出来的效果。

<table>
  <tr>
    <th width="50%">文章插图 · xg-tech-diagrams</th>
    <th width="50%">可编辑流程图 · xg-drawio</th>
  </tr>
  <tr>
    <td align="center"><a href="skills/xg-tech-diagrams/assets/samples/M01.webp"><img src="skills/xg-tech-diagrams/assets/samples/M01.webp" width="100%" alt="剪纸剧场画法，服务先查缓存，未命中时查数据库并回填缓存"></a></td>
    <td align="center"><a href="docs/cache-read.png"><img src="docs/cache-read.png" width="100%" alt="缓存命中后直接返回，未命中时查库、回填缓存再返回的可编辑流程图"></a></td>
  </tr>
  <tr>
    <td>想换种画法？去<a href="https://draw.javaguide.cn/">在线配图风格库</a>看看 19 种风格、38 张样图。</td>
    <td>想给查库加个异常分支？下载 <a href="skills/xg-drawio/examples/cache-read.drawio">.drawio 源文件</a>，直接拖动节点、修改连线。</td>
  </tr>
</table>

## 最近更新

### v1.0.0 · 2026-12-15

- **[配图风格库](https://draw.javaguide.cn/)上线了！** 19 种风格、38 张样图。没想好用哪种画风？可以先看看同一个技术问题用不同风格画出来的效果，选好后直接复制调用语句。
- 想自己改图的同学，可以试试 `xg-drawio`。**不用接入绘图模型，也不用安装 draw.io，就能生成可编辑的源文件。**
- 补了两张后端开发中常见的图，分别讲[订单事件怎么可靠投递](docs/outbox-event-flow.png)和[扣款超时后怎么重试](docs/payment-retry-flow.png)。画这类图时，Agent 只需要描述节点、连线和布局，重复的 XML 交给本地脚本生成。

[查看完整更新记录](CHANGELOG.md) · [下载最新正式版](https://github.com/Snailclimb/xg-tech-diagrams/releases/latest)

## 怎么安装？

最省事的办法是让 Agent 帮你装，一句话的事：

> 帮我装一下这个仓库里的绘图 Skill： https://github.com/Snailclimb/xg-tech-diagrams

只需要其中一个，直接告诉它名字就行。习惯用命令行的同学，也可以按需执行下面的命令。

```bash
# 只装 AI 技术插图
npx skills add Snailclimb/xg-tech-diagrams --skill xg-tech-diagrams

# 只装可编辑图表
npx skills add Snailclimb/xg-tech-diagrams --skill xg-drawio
```

**想手动安装？** 下载并解压仓库，把 `skills/` 下的 [xg-tech-diagrams](skills/xg-tech-diagrams/SKILL.md) 或 [xg-drawio](skills/xg-drawio/SKILL.md) 整个文件夹复制到对应目录。下面的路径都从你写文章的项目根目录算起。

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
      <a href="skills/xg-tech-diagrams/assets/readme/gallery.png"><img src="skills/xg-tech-diagrams/assets/readme/gallery.png" width="100%" alt="配图风格库，按文章内容筛选 19 种风格，并排查看书架手绘、图解百科插画和极简工程"></a>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <a href="skills/xg-tech-diagrams/assets/samples/BK03.png"><img src="skills/xg-tech-diagrams/assets/samples/BK03.png" width="100%" alt="用喇叭、取号机和待确认清单对比 Redis 的 Pub/Sub、List 和 Stream"></a>
      <br><strong>书架手绘 · Redis 消息机制对比</strong>
    </td>
    <td width="50%" align="center">
      <a href="skills/xg-tech-diagrams/assets/samples/BK04.png"><img src="skills/xg-tech-diagrams/assets/samples/BK04.png" width="100%" alt="上排展示研究员与分析师的分工，下排展示采集事实、立论与质疑、经理仲裁"></a>
      <br><strong>书架手绘 · 标准流程与辩论流程</strong>
    </td>
  </tr>
</table>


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

一篇文章要配好几张图，也可以放进同一个文件里。比如[这份订单示例](skills/xg-drawio/examples/order-lifecycle.drawio)就有两页。第一页讲订单在哪一步可以取消，第二页单独讲支付成功后谁来更新订单。

<p align="center"><a href="docs/order-lifecycle.png"><img src="docs/order-lifecycle.png" width="620" alt="订单状态图，待支付时可取消，支付确认后依次发货、签收"></a></p>

> 用 $xg-drawio 把订单示例的第二页导出成 SVG，再把两页合成一份 PDF。不要改源文件。

同样是讲订单，如果想让读者看懂订单表和订单明细表是怎么关联的，就可以画一张 ER 图。我把用 `xg-drawio` 画的 **6 种技术图** 拼在了一起，大家可以对比着看。

<p align="center"><a href="docs/order-diagrams.png"><img src="docs/order-diagrams.png" width="680" alt="一笔订单，六张技术图。用架构图、流程图、时序图、状态图、ER 图和思维导图分别展示商城服务、缓存读取、支付通知、订单流转、订单与明细的关系和订单信息"></a></p>

想自己改改看？下载[这 6 张图的 draw.io 源文件](skills/xg-drawio/examples/order-diagrams.drawio)。第 1 页是拼图，第 2～7 页每页一张图，可以单独修改和导出。

写到更复杂的后端设计时，同样用自然语言把边界、异步通道和异常出口讲清楚就行。比如讲**事务发件箱（Outbox）**怎么保证下单事件不丢：

> 用 $xg-drawio 画一张订单事务发件箱架构图，分生产侧、消息通道区和消费侧。生产侧同事务写订单表和发件箱表，中继拉取待发事件投递到主题并在确认入队后回写已发送；消费侧同事务记 event_id 去重并扣减库存、提交后再确认，重复只跳过已处理消息，重试耗尽转死信队列。

<p align="center"><a href="docs/outbox-event-flow.png"><img src="docs/outbox-event-flow.png" width="760" alt="订单事务发件箱架构图，分生产侧、消息通道区和消费侧，包含本地事务、异步投递、确认入队回写、消费事务幂等去重与死信队列"></a></p>

需要调整分区或增减下游服务？直接打开[事务发件箱 .drawio 源文件](skills/xg-drawio/examples/outbox-event-flow.drawio)拖动修改。

如果配图主要在文章正文或手机里阅读，可以让它画成两列竖向流程。比如讲**支付扣款超时与重试**时，把“超时或断网”和“明确终态”分开：

> 用 $xg-drawio 画一张适合手机正文阅读的支付扣款重试流程图。限定渠道支持幂等，只画成功、明确拒绝、超时或断网这几类结果：超时或断网带同一幂等键退避重试最多 2 次，耗尽后挂起待查单对账、不直接判失败；终态响应中成功更新已支付，明确拒绝直接标记失败不再重试，并在图底注明“处理中”需查单对账而非再次扣款。

<p align="center"><a href="docs/payment-retry-flow.png"><img src="docs/payment-retry-flow.png" width="440" alt="支付扣款超时与重试流程图，两列竖向排版，区分超时或断网的有限幂等重试、挂起待对账，以及终态响应中的明确成功和明确拒绝出口，并注明处理中需查单而非再次扣款"></a></p>

这份[支付重试 .drawio 源文件](skills/xg-drawio/examples/payment-retry-flow.drawio)也可以按你的业务重试次数直接改字。

画图不需要接入绘图模型。项目里附带的[生成](skills/xg-drawio/references/spec-and-routing.md)、[结构检查和单页编辑工具](skills/xg-drawio/references/xml-and-layout.md)以及[导出工具](skills/xg-drawio/references/export-and-files.md)都只用 Python 3.9+ 标准库。自动导出时找不到桌面版，Agent 会保留源文件，不会自动安装软件或把图传到网上。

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

提交时记得带上生成的 HTML。想把风格库拷到另一台电脑上，只带一个文件也可以。下面的命令会把现有样图、风格说明和许可一起打包，生成的 HTML 可以单独打开，样图仍遵循[展示样图许可](skills/xg-tech-diagrams/ASSETS-LICENSE.md)。

```bash
python3 scripts/build_gallery.py --standalone ../xg-tech-diagrams-offline.html
```

网站的静态目录另用 ImageMagick 7 生成预览图，构建和复核步骤见[回归用例](tests/cases.md)。

### 运行测试

在仓库根目录执行下面的命令，无需额外安装第三方库。

```bash
python3 tests/check.py
python3 -m unittest discover -s tests
node tests/invocations.mjs
```

第一项检查两个 Skill 的文件、链接、样图、许可、分发范围和生成页是否同步。第二项检查离线页构建和 draw.io 的图表生成、布局、示例技术关系、压缩页、局部编辑和导出失败处理，用模拟命令测试导出工具。第三项检查图鉴搜索、对比、收藏、复制调用和署名。[行为用例](tests/cases.md)里还有实际渲染、手机阅读和安装测试。

需要离线分发时，可以用 `python3 tests/check.py --pack ../xg-tech-diagrams.zip` 打包整个仓库。只收录通过检查的文件，跳过个人设置，不覆盖已有压缩包。

## 开源许可

两个 Skill 的代码和文档采用 [MIT 许可证](LICENSE)。风格库里的 38 张样图适用单独的[展示样图许可](skills/xg-tech-diagrams/ASSETS-LICENSE.md)，仅供随项目原样分发和展示。
