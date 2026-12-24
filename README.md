# 落款 · luokuan

一个给 Claude Code 等 AI 助手用的设计 skill。画完敢签上自己的名，才算做完：一眼看得出“这是专门为这件事做的”，并且让人想继续看。

原名“一眼真”（yiyan-zhen）。

*A design skill for AI agents (written in Chinese): web, UI, slides, posters, branding, social, charts, illustration, motion and 3D. It starts from one idea, keeps one thing fixed while everything else is free to change, calls in other skills for craft, and trusts only rendered output.*

## 管什么

网页、界面和仪表盘、PPT 和报告、海报和印刷、logo 和品牌、社媒图、图表和信息图、插画和图标、动画和视频、3D，以及中文排印。

## 和别的设计 skill 有什么不同

- **先问清楚，再动手**。`references/ask.md` 按返工的代价排队问，每题带推荐，说回去、点头才做；小改和“直接做”不问。
- **先有主意，后做样式**。每个大决定都要指到题材里一件具体的东西，换个名字就不成立。
- **一样不变，其余放开**。不变的那样给主线，变的那些给惊喜。
- **分三档劲头**。简历该安静，短片该炫，不拿一套“高级感”管所有东西。
- **字也是设计**。`references/words.md` 管作品里的字要不要写、写什么、摆在哪：字是平的、少的，炫交给画面，不说 AI 腔。
- **答辩有专门一份**。`references/defense.md` 教怎么跟着具体的一趟讲下来，最难的那处让同一张真画面连着长几页，连评委会问什么都列好了。
- **成套的先选路**。拿最难的一页做三种骨架不同的小样，你挑一张再铺开。
- **证据和气氛分开**。结果只用真截图，封面和背景可以生图，`scripts/photo.py` 能调用本机的 Codex 出图。
- **先治割裂，再谈转场**。`references/transitions.md`：先定一样东西从头走到尾，再搭路过的地方。
- **审的是人，不是清单**。`references/review.md` 请来的评审像老设计师坐在旁边说话：哪一秒走了神，为什么，怎么改。
- **能接着做**。`scripts/flow.py` 把建目录、渲染、检查、送审串起来，中断了跑一次就知道下一步。
- **先看好的，再动手**。`references/gallery.md` 列了看过的真作品，每件写清好在哪、能借哪条规则。
- **有一本招式菜单**。`references/moves.md` 收了好主意的例子和开场、换段、构图、画法的招，挑着用。
- **动画讲究演**。`references/animation-craft.md` 把拉塞特 1987 年那篇论文和皮克斯的制片先后，写成了能对症查的手册。
- **会找帮手**。`references/helpers.md` 记着哪件事哪个 skill 更拿手，需要时去调用；没装的先读再借，要装先问你。
- **清单放在最后用**。只列禁令，模型会躲进下一种套路，用了本 skill 也会长出自己的套路，所以 `anti-ai.md` 里连它自己的老毛病也记着。
- **中文优先**。断行、标点、字距、行长都按中文写。
- **看得见的检查**。几个小工具负责截图、抽帧、对比度、溢出、灰度、冻帧和响度。
- **会记住你的口味**。用户的意见和用过的外观写进 `references/taste.md`，下次不重样。

## 安装

```powershell
git clone https://github.com/HENGEVER/luokuan.git "$env:USERPROFILE\.claude\skills\luokuan"
```

macOS 和 Linux：

```bash
git clone https://github.com/HENGEVER/luokuan.git ~/.claude/skills/luokuan
```

装好后，让 Claude 做任何视觉成品时会自动用上，也可以直接输入 `/luokuan`。

## 工具

| 工具 | 做什么 | 需要 |
|---|---|---|
| `scripts/flow.py` | 总控：开工、检查、送审、收工，随时能接着做 | Python 3，其余看用到哪个 |
| `scripts/ppt.ps1` | 把 PPT 逐页导成图，量字号和溢出 | Windows，PowerPoint |
| `scripts/look.mjs` | 给网页截图，查溢出、重叠、对比度、小字、模板零件、控制台报错 | Node 22+，Chrome 或 Edge |
| `scripts/render.mjs` | 把带 `window.seek(秒)` 的网页逐帧截下来，直接出 MP4 | Node 22+，Chrome 或 Edge，ffmpeg |
| `scripts/film.py` | 查视频规格、冻帧、黑帧、切点、响度，导出接触表和切点帧条 | Python 3，ffmpeg |
| `scripts/palette.py` | 从图片取色，算对比度 | Python 3，取色要 Pillow |
| `scripts/thumbs.py` | 一张图里看缩略图、灰度、眯眼、剪影 | Python 3，Pillow |
| `scripts/subset.py` | 把中文字体裁成只剩用到的字，几 MB 变几十 KB | Python 3 |
| `scripts/blender_start.py` | 能直接跑的 Blender 起步场景，复制出来改 | Blender 4.2 以上，在 5.3 上测过 |
| `scripts/draw.py` | 在合题的候选里随机抽一个 | Python 3 |
| `scripts/photo.py` | 用本机的 Codex 出图 | Python 3，登录过的 Codex；会用掉 ChatGPT 额度 |

工具只报线索。好不好看，要打开图看。

## 实测过什么

下面三轮测的是改名前的版本（2026年12月24日又重写了 PPT 和答辩两份），现在这版改动很大，还没有重新比过。同一道题，一个新代理带着 skill 做，另一个不带，再请没看过过程的新代理匿名盲评。

| 轮 | 题目 | 结果 |
|---|---|---|
| 一 | 三道成品题 | 带 skill 的三题都胜 |
| 二 | 小红书封面、信息图、查空位界面 | 封面和信息图略好；界面明显输了，因为材质太重，压住了状态 |
| 三 | 取号平板、业主大会演示稿 | 两题都略好；不带 skill 的那版第一屏更好按，也更敢讲代价 |

每题只比过一次，样本小，裁判也是 AI。输在哪、为什么，已经改进手册。

## 改成你自己的

改 `references/taste.md` 就够了：换掉里面的口味，让它从你的意见里慢慢长。

## 参考与致谢

规则用自己的话重写，没有复制这些项目的代码和模板。每份手册的具体出处在 [SOURCES.md](SOURCES.md)。

- Anthropic：frontend-design、canvas-design（Apache-2.0），《Harness design for long-running application development》，《Getting the most out of Opus 5.6》
- pbakaus/impeccable（Apache-2.0）、Nutlope/hallmark（MIT）、Leonxlnx/taste-skill（MIT）、emilkowalski/skills（MIT）、alchaincyf/huashu-design（MIT）
- vercel-labs/web-interface-guidelines（MIT）、google-labs-code/design.md（Apache-2.0）
- zarazhangrui/frontend-slides（MIT）、hugohe3/ppt-master（MIT）、tw93/Kami（MIT）、Gabberflast/academic-pptx-skill（MIT）
- obra/superpowers（MIT）、mattpocock/skills（MIT）、elayadesign/ai-design-skills（MIT）
- John Lasseter《Principles of Traditional Animation Applied to 3D Computer Animation》（SIGGRAPH 1987）、alchaincyf/huashu-motion（MIT）、Leonxlnx/cinetic（MIT）
- addsumtech/slides_maker（MIT）、minorun365/minorun-marp-skill（Apache-2.0）、forguse/ref-to-pptx-skill（MIT）
- petergyang/no-ai-slop（MIT）、LifelongLazyLearner/qu-ai-wei（MIT）、yoshitakagiii/natural-slides（MIT）
- LottieFiles/motion-design-skill（MIT）、heygen-com/hyperframes（Apache-2.0）、scenario-labs/skills（MIT）
- W3C《中文排版需求》、WCAG 2.2、Apple HIG、Datawrapper 博客、NN/g、Butterick《Practical Typography》

清单和数值多为从业者经验，没有对照实验。当起点用，以眼睛看到的为准。

## 许可

MIT
