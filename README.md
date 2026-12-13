# 技术文章配图 · xg-tech-diagrams

我把自己写技术文章时常用的两个配图 Skill 放到了一起。想把一个原理讲得更直观，我会用 `xg-tech-diagrams` 画插图。要是后面还得改节点、调连线，我就用 `xg-drawio` 生成可编辑的图表。

比如你平时用 Codex 写文章，如果能调用生图工具，直接把需要配图的那段正文发给它，让它画就行。

**模型不支持生图也能用。** 你可以让它帮你选画风、写提示词，再把提示词交给 GPT Image、Nano Banana 等模型来画。要是只想生成可编辑的 `.drawio` 文件，用文本模型就够了。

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
    <td>想换种画法？去<a href="skills/xg-tech-diagrams/gallery/index.html">配图风格库</a>看看 19 种风格、29 张样图。</td>
    <td>想给查库加个异常分支？下载 <a href="skills/xg-drawio/examples/cache-read.drawio">.drawio 源文件</a>，直接拖动节点、修改连线。</td>
  </tr>
</table>

## 怎么安装？

**之前装过的同学，请先备份。** 覆盖安装可能会清空旧目录。如果你在 `xg-tech-diagrams` 里保存过画风或署名，更新前先把整个 `.local/` 复制到安装目录之外。装好后再放回新 Skill 目录，核对 `.local/preferences.md` 里的设置。直接用仓库源码的同学，旧版根目录里的 `.local/` 现在应放在 `skills/xg-tech-diagrams/.local/`。

在平时写文章的项目里打开 Coding Agent，比如 Codex、Claude Code，把下面这句话发给它就行了。

> 帮我把 https://github.com/Snailclimb/xg-tech-diagrams 里 skills 目录下的两个 Skill 安装到当前项目。如果已经装过，先把旧版的 .local/ 备份到安装目录之外，更新后恢复并核对配置。装好后打开配图风格库。

只需要其中一个，直接告诉它名字就行。习惯用命令行的同学，也可以按需执行下面的命令。

```bash
# 只装 AI 技术插图
npx skills add Snailclimb/xg-tech-diagrams --skill xg-tech-diagrams

# 只装可编辑图表
npx skills add Snailclimb/xg-tech-diagrams --skill xg-drawio
```

如果已经下载到本地，分别安装 [skills/xg-tech-diagrams](skills/xg-tech-diagrams/SKILL.md) 和 [skills/xg-drawio](skills/xg-drawio/SKILL.md) 所在的完整目录。想先看看效果，直接在浏览器里打开本地的 [gallery/index.html](skills/xg-tech-diagrams/gallery/index.html) 即可。

原来在 AIGuide 里维护的 `drawio-chart` 已改名为 `xg-drawio`。用上面的命令安装后，把常用提示词里的调用名换成 `$xg-drawio`。确认新版本可用后，停用旧版，避免重复加载。

## 想自己改图，怎么用 draw.io？

可以先拿上面的缓存流程图试试。

> 用 $xg-drawio 修改这份缓存读取流程图。如果数据库里也没有这条记录，直接返回“未找到”，不回填缓存。保留原图，另存一份 .drawio，再导出 PNG。

我一般会顺着图里的箭头走一遍。比如这次修改，缓存命中时就不该查库，数据库没查到时也不该走到“回填缓存”。

一篇文章要配好几张图，也可以放进同一个文件里。比如[这份订单示例](skills/xg-drawio/examples/order-lifecycle.drawio)就有两页。第一页讲订单在哪一步可以取消，第二页单独讲支付成功后谁来更新订单。

<p align="center"><a href="docs/order-lifecycle.png"><img src="docs/order-lifecycle.png" width="620" alt="订单状态图，待支付时可取消，支付确认后依次发货、签收"></a></p>

> 用 $xg-drawio 把订单示例的第二页导出成 SVG，再把两页合成一份 PDF。不要改源文件。

生成 `.drawio` 文件不需要接入绘图模型。自动导出 PNG、SVG 或 PDF 需要本机安装 draw.io 桌面版。项目里还附了[结构检查和单页编辑工具](skills/xg-drawio/references/xml-and-layout.md)以及[导出工具](skills/xg-drawio/references/export-and-files.md)，都只用 Python 3.9+ 标准库。

## 想给文章配一张插图，怎么用？

下面是配图风格库的截图。我个人比较喜欢书架手绘，截图下面的两张图用的就是这种风格。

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

拿上面截图里的 [LRU 缓存淘汰示意图](skills/xg-tech-diagrams/assets/samples/R01.webp) 举个例子。你可以直接把要讲的内容发给 Coding Agent。

> 用 $xg-tech-diagrams 的图解百科插画风格，帮我画一张图，讲清楚 LRU 是怎么淘汰数据的。
>
> 缓存最多能放 3 条数据。用一个三格信架表示缓存，最近访问的卡片放在最左边。现在从左到右依次是 A、B、C。先访问一次 B，再放入 D，把每一步的变化画出来。

画完之后，建议重点看一下卡片的顺序。访问 B 之后，B 要移到最左边，顺序变成 `B、A、C`。这时，C 已经最久没被访问了。再放入 D，淘汰的就是 C，信架上剩下 `D、B、A`。

**没想好用哪种风格？** 把文章里需要配图的那一段贴过去，让它先帮你选。

> 用 $xg-tech-diagrams 给这段内容推荐两种配图风格，找现成的样图给我对比一下，先别画。

**只想要[绘图提示词](skills/xg-tech-diagrams/references/prompt-contract.md)？** 在需求后面加一句“只给我提示词，先别画”就行。

### 怎么选配图风格？

我建议先看看风格库里的 **同题对比**。同一段内容换个画法，区别就很直观了。

| 同一个问题 | 可以对比什么 |
| --- | --- |
| [开发工作流](skills/xg-tech-diagrams/gallery/index.html#topic-workflow) | 审批没通过，退回哪一步？看看 5 种画法分别怎么画这条回线。 |
| [缓存读取](skills/xg-tech-diagrams/gallery/index.html#topic-cache) | 缓存没命中，什么时候查数据库？对比技术剖面和剪纸剧场的画法。 |
| [工具编排](skills/xg-tech-diagrams/gallery/index.html#topic-tools) | 谁决定下一步调用哪个工具？看看左右对照和上下分组的区别。 |

也可以自己挑 2–4 种风格，分别点“加入对比”。如果文章主要在手机上看，建议把图宽切到 320 像素，看看图里的小字和箭头还能不能看清楚。

选好后，点“复制调用”，把复制出来的这句话和正文一起发给 Coding Agent。

> $xg-tech-diagrams 用书架手绘风格配图。

一般说清楚[风格名称](skills/xg-tech-diagrams/references/style-catalog.md)就够了。想让新图沿用某张样图的画风，再到详情里勾选“指定这张样图”，复制的内容就会带上[样图编号](skills/xg-tech-diagrams/references/sample-index.md)。

### 怎么给配图加署名？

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

在仓库根目录执行下面的命令，无需额外安装第三方库。

```bash
python3 tests/check.py
python3 -m unittest discover -s tests
node tests/invocations.mjs
```

第一项检查两个 Skill 的文件、链接、样图、许可和分发范围。第二项检查 draw.io 示例里的技术关系、压缩页、局部编辑和导出失败处理，用模拟命令测试导出工具。第三项检查图鉴复制的调用语句、署名和样图选择。[行为用例](tests/cases.md)里还有实际渲染、手机阅读和安装测试。

需要离线分发时，可以用 `python3 tests/check.py --pack ../xg-tech-diagrams.zip` 打包整个仓库。只收录通过检查的文件，跳过个人设置，不覆盖已有压缩包。

## 许可与样图使用范围

| 内容 | 许可与用法 |
| --- | --- |
| 两个 Skill 的指令、脚本、图鉴代码、示例提示词、draw.io 源文件及导出示例、文档和测试 | 采用 [MIT 许可证](LICENSE)。分发时请保留版权和许可声明。 |
| `skills/xg-tech-diagrams/assets/samples/` 中的 29 张样图 | 适用独立的[展示样图许可](skills/xg-tech-diagrams/ASSETS-LICENSE.md)，仅供随项目原样分发和展示。请勿单独转载、上传给绘图服务或直接用作文章插图。 |

图中的署名、项目名和讲师形象不会自动带入新图。你可以使用文字规则独立绘图并自定署名。项目不附带独立头像、历史提示词或私人设置。
