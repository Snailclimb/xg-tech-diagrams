# 版本管理与更新日志

`xg-tech-diagrams`、`xg-drawio` 和 `xg-svg` 可以单独安装，共用仓库的版本号、Git 标签和 GitHub Release。即使只改了一个 Skill，也按整个项目发版。

## 日常维护

- 用户能感知的改动，随代码一起写进 [CHANGELOG.md](CHANGELOG.md) 顶部的 `## 未发布`。用中文说明哪个功能变了、解决了什么问题、用户是否需要调整用法。合并同类改动，不逐条复制提交信息。
- 只改错别字、内部重构、测试或维护说明，且不影响使用时，可以跳过更新日志。
- 日常提交和推送可以积累多次改动。[README.md](README.md) 的「最近更新」只展示最新正式版。未发布的功能可以更新使用说明，先不要改正式版标题、日期或动态徽章。

## 维护配图风格库

- 源文件在 `gallery-src/`。页面结构、样式、交互、样图数据分别改 `index.template.html`、`gallery.css`、`gallery.js`、`catalog.json`。样图原件仍放在 Skill 的 `assets/samples/`。
- 样图沿用稳定的 `sampleId`。下架后不复用编号，例如 BK05–BK07 已停用，避免历史链接、收藏和调用语句指向别的图。新增样图时同步维护 `tests/check.py` 的分发清单。
- `tags` 表示风格适用场景，`scenes` 表示这张图真实展示的场景。`fit` 是选用建议。`topics[].samples` 按展示顺序填写样图 ID。同题的正文预览 `preview` 写在主题下，其他图写在图片下，每组依次为图前、图后两段文字。
- 修改源码后在仓库根目录运行 `python3 scripts/build_gallery.py --offline`，把生成的 `skills/xg-tech-diagrams/gallery/index.html` 与源码一同提交。不要手改生成页。运行 `python3 tests/check.py` 会核对成品是否同步。
- 网站版额外加载 `gallery-src/library.js`、`library.css` 和网站图集数据。SVG 复用离线索引。新增 draw.io 示例时同步更新 `gallery-src/drawio.json`，使用 `skills/xg-drawio/examples/` 的源文件和 `docs/` 下同名的 PNG 或 SVG 预览，每份示例只保留一种预览格式。保留原文件名，图集类型和文件名共同决定分享链接与收藏标识。
- `gallery-src/image-viewer.js` 供网站版和 SVG 离线页共用，修改后运行 `python3 scripts/build_svg_gallery.py`。仅修改网站专用文件时无需重建 Skill 内的 HTML。网站版改动按[回归用例](tests/cases.md)构建和复核。
- 保持三个 Skill 可单独安装。离线页不能依赖仓库中的源码、服务器或联网加载。便携 HTML 和网站构建目录输出到仓库外。详见 [README](README.md) 和[回归用例](tests/cases.md)。

## 维护 SVG 图集

- 四种画法共用 `skills/xg-svg/assets/primitives.svg` 中的四个分组。调整图元时同步核对 `references/styles.md` 的 ID、`scripts/build_svg_gallery.py` 的画法入口和 `gallery-src/svg-styles.css`。重建离线页和临时网站版，检查两边复制的调用一致。样图中的关键读数标记为 `data-text-role="key"`，手画箭头可用 `data-connector="true"` 标记线身。

- 在 `skills/xg-svg/assets/samples/` 维护独立 SVG，在 `skills/xg-svg/references/sample-index.md` 维护分组、标题和说明。页面模板为 `gallery-src/svg.template.html`。运行 `python3 scripts/build_svg_gallery.py` 重新生成离线页，检查样图分发清单、来源说明和链接。
- 搜索数据由构建脚本从图内文字和索引生成。改图内文案也要重建离线页。三个 Skill 均须独立可用。SVG 预览和校验只依赖本目录文件、Python 标准库和本地浏览器。

## 怎么选版本号

从上一个正式版开始，按本次发布中影响最大的改动选择版本号。以下均以 `v1.0.0` 为起点。

| 改动 | 下一个版本 | 例子 |
| --- | --- | --- |
| 兼容的修复 | `v1.0.1` | 修复连线遮挡标签、图鉴复制内容错误 |
| 兼容的新功能 | `v1.1.0` | 增加画风、图表类型或导出能力 |
| 需要用户调整现有用法的不兼容变更 | `v2.0.0` | 移除已有调用方式、改变安装目录且不兼容旧路径 |

## 发布正式版

只在用户明确要求发版时执行。单独要求提交或推送时，不创建版本标签或 GitHub Release。

1. 对照上个正式版以来的实际改动，核对发布范围和版本号，确认远端没有同名标签或 Release。保留已发布的标签和历史记录。
2. 将本次要发布的条目移到 `## 未发布` 下方的新章节，标题用 `## vX.Y.Z · YYYY-MM-DD`，填写实际发布日期。保留「未发布」标题和暂不发布的条目。历史版本按新到旧排列。不兼容变更要写清迁移步骤。
3. 替换 README「最近更新」的摘要，标题用 `### vX.Y.Z · YYYY-MM-DD`，版本和日期与更新日志一致。挑两三条用户最关心的变化，保留完整日志链接、最新版下载入口和动态徽章。
4. 在仓库根目录运行下列检查。按改动范围补做[行为回归](tests/cases.md)。增删分发文件时同步核对 [tests/check.py](tests/check.py) 的文件清单，排除个人配置和临时产物。

   ```bash
   python3 tests/check.py
   python3 -m unittest discover -s tests
   node tests/invocations.mjs
   git diff --check
   git diff --cached --check
   ```

   风格库有改动时，按[构建检查](tests/cases.md)从待发布版本构建并复核静态目录。网站部署与 GitHub 发版分别处理。获准部署后，核对线上样图编号、同题对比和分享链接与发布版本一致。

5. 检查通过后，将本次改动与发布文档一起提交，在该提交上创建同名附注标签，推送主分支和标签。根据这版更新日志撰写中文 GitHub Release，使用该标签并标记为最新正式版。
6. 核对远端标签指向已验证的提交，确认 Release 已公开、非预发布且标为 Latest。检查下载包、示例图和文档链接，向用户提供发布页和提交链接。
