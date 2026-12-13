# 中文技术配图 · xg-tech-diagrams

`xg-tech-diagrams` 是我自己写技术文章用的配图 Skill。

把需要配图的那段内容发给 Coding Agent，就可以让它帮你选配图风格、写绘图提示词，或者直接画图。

目前支持 **19 种配图风格**。为了方便大家对比，我把 **29 张样图** 放到了同一个页面里。我个人比较喜欢书架手绘，截图下面的两张图用的就是这种风格。

<table>
  <tr>
    <td colspan="2">
      <a href="assets/readme/gallery.png"><img src="assets/readme/gallery.png" width="100%" alt="配图风格库，按文章内容筛选 19 种风格，并排查看书架手绘、图解百科插画和极简工程"></a>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <a href="assets/samples/BK03.png"><img src="assets/samples/BK03.png" width="100%" alt="用喇叭、取号机和待确认清单对比 Redis 的 Pub/Sub、List 和 Stream"></a>
      <br><strong>书架手绘 · Redis 消息机制对比</strong>
    </td>
    <td width="50%" align="center">
      <a href="assets/samples/BK04.png"><img src="assets/samples/BK04.png" width="100%" alt="上排展示研究员与分析师的分工，下排展示采集事实、立论与质疑、经理仲裁"></a>
      <br><strong>书架手绘 · 标准流程与辩论流程</strong>
    </td>
  </tr>
</table>

## 怎么安装？

在你平时写文章的项目里打开 Coding Agent（比如 Codex、Claude Code），把下面这句话发给它就行了。

> 帮我把 https://github.com/Snailclimb/xg-tech-diagrams 里的 Skill 安装到当前项目，装好后打开配图风格库。

如果已经下载到本地，把仓库地址换成本地目录的路径即可。只想先看看有哪些风格的话，用浏览器打开本地的 [gallery/index.html](gallery/index.html) 就行，不用安装。

## 怎么用？

拿上面截图里的 [LRU 缓存淘汰示意图](assets/samples/R01.webp) 举个例子。你可以直接把要讲的内容发给 Coding Agent。

> 用 $xg-tech-diagrams 的图解百科插画风格，帮我画一张图，讲清楚 LRU 是怎么淘汰数据的。
>
> 缓存最多能放 3 条数据。用一个三格信架表示缓存，最近访问的卡片放在最左边。现在从左到右依次是 A、B、C。先访问一次 B，再放入 D，把每一步的变化画出来。

画完之后，建议重点看一下卡片的顺序。访问 B 之后，B 要移到最左边，顺序变成 `B、A、C`。这时，C 已经最久没被访问了。再放入 D，淘汰的就是 C，信架上剩下 `D、B、A`。

**没想好用哪种风格？** 把文章里需要配图的那一段贴过去，让它先帮你选。

> 用 $xg-tech-diagrams 给这段内容推荐两种配图风格，找现成的样图给我对比一下，先别画。

**只想要提示词？** 在需求后面加一句“只给我绘图提示词，先别画”就行。

直接出图需要 Coding Agent 能调用绘图工具。你也可以把它写好的[绘图提示词](references/prompt-contract.md)复制到常用的绘图工具里，比如 GPT Image、Nano Banana 等。

## 怎么选配图风格？

我建议先看看风格库里的 **同题对比**。同一段内容换个画法，区别就很直观了。

| 同一个问题 | 可以对比什么 |
| --- | --- |
| [开发工作流](gallery/index.html#topic-workflow) | 审批没通过，退回哪一步？看看 5 种画法分别怎么画这条回线。 |
| [缓存读取](gallery/index.html#topic-cache) | 缓存没命中，什么时候查数据库？对比技术剖面和剪纸剧场的画法。 |
| [工具编排](gallery/index.html#topic-tools) | 谁决定下一步调用哪个工具？看看左右对照和上下分组的区别。 |

也可以自己挑 2–4 种风格，分别点“加入对比”。如果文章主要在手机上看，建议把图宽切到 320 像素，看看图里的小字和箭头还能不能看清楚。

选好后，点“复制调用”，把复制出来的这句话和正文一起发给 Coding Agent。

> $xg-tech-diagrams 用书架手绘风格配图。

一般说清楚[风格名称](references/style-catalog.md)就够了。想让新图沿用某张样图的画风，再到详情里勾选“指定这张样图”，复制的内容就会带上[样图编号](references/sample-index.md)。

## 怎么给配图加署名？

点风格库顶部的“署名”，选择“自定义”，填上名字，选好位置，保存即可。比如，你想在左下角加上“技术笔记”，就可以这样调用。

> $xg-tech-diagrams 用书架手绘风格配图，左下角署名“技术笔记”。

默认跟随 Skill 的设置，首次安装不加署名。选“不署名”后，复制的语句里就不会带上你的名字。浏览器会记住你的选择，点“清除署名偏好”可以删掉保存的名字和位置。

如果你习惯直接在对话里用这个 Skill，可以把常用的画风、画幅和署名写到 `.local/preferences.md` 里。比如“默认用书架手绘，横版，右下角署名技术笔记”。具体见[本地设置](references/defaults.md)。

## 绘图提示词示例

想先试试出图效果，直接复制下面任意一段提示词就行，不用安装 Skill。

| 风格 | 提示词 | 重点检查 |
| --- | --- | --- |
| B 极简工程 | [文档读取权限](examples/engineering.txt) | 无权读取时停在 403 |
| F 扁平卡通 | [领取任务](examples/flat-cartoon.txt) | 每张卡只交给一个人 |
| I 等轴微缩 | [异步复制](examples/isometric.txt) | 写入到主库，备库可能滞后 |
| J 编辑拼贴 | [只暂存一处修改](examples/editorial-collage.txt) | 工作区里仍有两处改动 |
| P 黑板粉笔 | [查找第一个 5](examples/chalkboard.txt) | 命中重复值时继续缩小范围 |
| Q 工程手稿 | [齿轮和齿条](examples/engineering-sketch.txt) | 上方齿轮顺时针转，下方齿条向左移动 |

## 开发和测试

在项目根目录运行 `python3 tests/check.py`（Python 3.9+），检查文件、图片和链接。运行 `node tests/invocations.mjs` 可以检查图鉴里复制出来的调用语句。两项检查都不用额外安装依赖。实际出图后，还要对照[测试用例](tests/cases.md)检查中文、箭头方向和手机上的阅读效果。

图鉴、样图和 [SKILL.md](SKILL.md) 放在同一个项目里。更新时保留 `.local/` 下的个人配置，提交前用 `git ls-files -- .local` 确认没有跟踪私人文件。

如果需要离线分发，可以运行 `python3 tests/check.py --pack ../xg-tech-diagrams.zip`。脚本只打包检查通过的项目文件，跳过本机配置，不覆盖已有压缩包。

## 许可与样图使用范围

| 内容 | 许可与用法 |
| --- | --- |
| Skill 指令、风格规范、示例提示词、文档、图鉴代码和测试 | 采用 [MIT 许可证](LICENSE)。分发时请保留版权和许可声明。 |
| `assets/samples/` 中的 29 张样图 | 适用独立的[展示样图许可](ASSETS-LICENSE.md)，仅供随项目原样分发和展示。请勿单独转载、上传给绘图服务或直接用作文章插图。 |

图中的署名、项目名和讲师形象不会自动带入新图。你可以使用文字规则独立绘图并自定署名。项目不附带独立头像、历史提示词或私人设置。
