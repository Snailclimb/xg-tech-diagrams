# 更新日志

`xg-tech-diagrams`、`xg-drawio` 和 `xg-svg` 共用一个版本号，三个 Skill 可以单独安装。

## 未发布

- `xg-tech-diagrams` 在讲解代码行为和排查故障时，会把影响结果的调用、字段或中间状态画出来。审图时会检查能否从图中看出原因，保留已经讲清楚的类比。调用方式不变。
- 在线配图风格库新增「作者小 G」入口，点击可打开个人站点。

## v1.1.0 · 2026-12-17

- 新增 [`xg-svg`](skills/xg-svg/SKILL.md)，提供 4 种画法、24 张样图和 23 个可编辑图元，支持检查字号、文字遮挡和连线。
- 配图风格库支持跨图集搜索、同题对比和收藏，可下载 SVG 和 draw.io 源文件。AI 插图图集可导出为单个离线 HTML。
- 书架手绘新增 Go Channel、HTTP 优雅停机和事务与连接池 3 张样图，AI 插图增至 41 张。

原有调用方式不变，升级时保留 `.local/`。

## v1.0.0 · 2026-12-15

这是项目的第一个正式版。想看看两个 Skill 画同一个问题有什么区别，可以先看 [README 里的缓存读取示例](README.md)。

### 给技术文章配插图

- 可以把整篇文章交给 `xg-tech-diagrams`，让它推荐配图位置和画风。只想先看看方案或拿到绘图提示词，也可以暂时不画。
- [配图风格库](skills/xg-tech-diagrams/gallery/index.html)收录 19 种风格、38 张样图。开发工作流、缓存读取和工具编排三个主题都能并排比较画风。下载项目后，直接用浏览器打开这个 HTML 文件即可离线使用。
- 可以按场景筛选、收藏风格、自定义文字署名及位置，再复制调用语句。收藏和偏好保存在当前浏览器里，默认不加署名。

### 生成可编辑的 draw.io 图表

- `xg-drawio` 支持流程图、架构图、时序图、状态图、ER 图和思维导图。可以新建多页文件，也可以只改已有图表中的一页。
- 新画常用图表时，Agent 可以把简短描述交给[本地生成工具](skills/xg-drawio/references/spec-and-routing.md)，由脚本展开重复的样式和 XML，绑定节点与连线。生成时会检查节点重叠、连线穿过节点、标签越界等问题。
- [订单事务发件箱](skills/xg-drawio/examples/outbox-event-flow.drawio)展示了跨区投递、确认回写和消费端去重。[支付扣款重试](skills/xg-drawio/examples/payment-retry-flow.drawio)区分了超时、明确拒绝和需要查单的情况。两份源文件均可直接编辑。

### 安装和使用

- 两个 Skill 的名字和安装目录保持不变。更新时请保留自己的 `.local/` 设置。
- 生成 `.drawio` 文件不需要绘图模型或 draw.io 桌面版。生成和检查脚本只用 Python 3.9+ 标准库。
- 只有明确需要预览或导出时才调用桌面版。自动导出 PNG、SVG 或 PDF 默认限时 15 秒，失败时保留源文件。详见[导出说明](skills/xg-drawio/references/export-and-files.md)。
- 代码和文档采用 [MIT 许可证](LICENSE)。38 张风格展示图适用单独的[展示样图许可](skills/xg-tech-diagrams/ASSETS-LICENSE.md)。
