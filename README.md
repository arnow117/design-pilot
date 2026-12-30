# ![Design Pilot](docs/images/design-pilot.jpg)

**让 AI 说清设计取舍，把好决定留在项目里。**

Design Pilot 是给 **Codex 和 Claude Code** 的开源 UI/UX 技能。给它一张截图、一段需求或一个已有项目，它帮你比较方案、说清取舍，把团队认可的决定留给下一次设计。

[安装](#安装) · [试试你的截图](#第一次使用) · [Design Profile](#design-profile) · [评测题库](evals/README.md) · [English](README.en.md)

## 为了多看一行画面，值得多点一次吗？

> 手机上剪视频，我想看清构图，又要经常换镜头、裁画面。工具栏怎么放？

![剪辑器设计示意。A 分两行显示替换、裁剪、调速、音量、滤镜和倒放。B 只显示替换、裁剪和更多，把省下的一行留给预览。](docs/images/editor.jpg)

**这个场景我选 B。** 换镜头和裁剪都在手边，预览还能多留一行。代价是调速藏进了「更多」。如果这支片子需要反复调速，我会把调速放回第一层。

怎么知道选对了？让人先换掉第二个镜头，再把它调到半速。别提示入口，观察他在哪里停住，最后检查变慢的是哪个镜头。**图上能看见布局差异，操作结果要在原型里验证。**

这组概念图由 Design Pilot 规划、AI 生成。你可以用仓库里的[示例配置](skills/design-pilot/examples/composition.yaml)查看窄屏规则的理由和复验问题。

## 安装

在 macOS 或 Linux 上克隆仓库，再选一个宿主。同一个终端里运行下面两步，已有的技能目录或链接会保留。

```sh
git clone https://github.com/arnow117/design-pilot.git
cd design-pilot
skill="$PWD/skills/design-pilot"
```

**Codex**

```sh
mkdir -p "$HOME/.agents/skills"
dest="$HOME/.agents/skills/design-pilot"
if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then
  ln -s "$skill" "$dest"
fi
```

**Claude Code**

```sh
mkdir -p "$HOME/.claude/skills"
dest="$HOME/.claude/skills/design-pilot"
if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then
  ln -s "$skill" "$dest"
fi
```

保留克隆目录，在目标项目里打开新会话。只想在一个项目里用，也可以把整个 [design-pilot 目录](skills/design-pilot/) 复制到项目的技能目录。

## 第一次使用

找一张你觉得「哪里不对」的截图，附图后复制这段。Claude Code 用户把开头换成 `/design-pilot`。

```text
$design-pilot 看这张截图。用户此刻最想做什么？第一眼最抢眼的东西帮到他了吗？
只改一个地方，给出改前和改后的区别。保留现有品牌和功能，告诉我怎么验证。
```

想再往前走一步，可以直接把下面的话交给助手。

| 你手上有 | 可以这样问 |
| --- | --- |
| 一个想法 | 设计一个手机书摘页。对比「先读原文」和「先看笔记」两种布局，翻到下一条时也给我看看。 |
| 两份设计稿 | 帮我组织盲评。先收集第一眼看到的东西，再让评审者完成同一项任务，最后解释你选哪版。 |
| 一套成熟产品 | 从我指定的页面和组件里找出新项目值得沿用的设计决定。列出证据和例外，等我确认。 |
| 一个动效问题 | 抽屉展开到一半立刻关闭，画面会跳一下。先查项目现有做法，再找能复用的资源。 |

[设计工作流](skills/design-pilot/references/workflows.md)覆盖创作、改进、评审与复验。盲评需要隔离上下文，做不到时按普通走查记录。方向开放时，助手可以[按操作找灵感](skills/design-pilot/references/inspiration.md)，再用[同一个任务比较方案](skills/design-pilot/references/exploration.md)。

## Design Profile

**把「为什么这样设计」跟代码放在一起。** 例如，团队希望常用工具直接可见，但窄屏剪辑器需要留出预览空间。把这条例外加入项目的 `.design-pilot/config.yaml`，它只在 `editor.narrow` 生效。

```yaml
# 摘自完整示例中的 surfaces 段
surfaces:
  editor.narrow:
    preferences:
      product.controls:
        prefer: top-two-and-more
        why: 优先显示替换和裁剪，为预览留出空间。
        check: 能直接替换或裁剪，并通过更多完成调速吗？
```

不同仓库可以共用固定版本的产品、品牌、平台和审美规则，各自保留例外。私人偏好单独保存，独立评审后才按授权参考。CLI 不读取私人知识库。

<details>
<summary><strong>跑一次示例，查看窄屏规则覆盖了什么</strong></summary>

在仓库根目录运行。需要 [uv](https://docs.astral.sh/uv/)、Python 3.10+ 和 PyYAML，首次准备依赖可能需要联网。示例配置只写进临时目录。

```sh
(
  set -eu
  trial="$(mktemp -d)"
  trap 'rm -rf "$trial"' EXIT
  mkdir -p "$trial/.design-pilot"
  cp skills/design-pilot/examples/composition.yaml "$trial/.design-pilot/config.yaml"
  uv run --no-project --python '>=3.10' --with pyyaml python -B \
    skills/design-pilot/design_pilot.py profile explain product.controls \
    --repo "$trial" --surface editor.narrow
)
```

窄屏结果为 `top-two-and-more`。去掉 `--surface editor.narrow` 再运行，默认值为 `keep-common-actions-visible`。这条命令可以验证规则来源和优先级。

</details>

[从两个仓库演练提取、采纳和回退](skills/design-pilot/README.md) · [配置与优先级](skills/design-pilot/references/profile-format.md) · [取证与采纳](skills/design-pilot/references/evidence.md)

## 想知道它有没有用？

拿[工作台截图](evals/aesthetic/materials/desk.png)和 [A01 题面](evals/aesthetic/A01.md)，在两个新会话里用同一模型各做一次，只有一边加载 Design Pilot。收齐答案后再打开[判据](evals/aesthetic/guide.md)。哪一份能指到画面上的具体位置，说清可能造成的误读，并提出可验证的改法？

完整[评测题库](evals/README.md)包含 11 道设计判断题、3 道视觉任务和 7 道审美专项题。比如 [J02](evals/judgment/J02.md) 用两种选色请求，检查助手能否分清找灵感和精确交付色值。

遇到反例时，可以直接用 [Evolve](skills/design-pilot/references/evolve.md) 评估该改哪条规则。

```text
$design-pilot evolve 收起高级操作后，连续核单要反复展开菜单。
请给一个相反场景，判断该改通用方法还是只改这个项目。先不写入。
```

## 资源与协作

- **排版精修**　遇到金额更新时跳动、标题断行或图标看着偏时，按[可见问题](skills/design-pilot/references/typography.md)查调整办法和反例。
- **离线使用**　优先复用项目组件。完整技能目录自带 [Hallmark 风格检索与 Unslop 诊断资料](skills/design-pilot/references/visual-system.md#随包参考)，需要其他工具时查[设计资源索引](skills/design-pilot/references/resources.md)。
- **接入开发流程**　Design Pilot 可以独立使用。与 [SDLC Pilot](https://github.com/arnow117/sdlc-pilot) [联合使用](skills/design-pilot/references/workflows.md#sdlc-交接)时，Design Pilot 提供设计取舍和复验证据，SDLC Pilot 负责原型安排、交互演示与正式验收。

## 更新与贡献

在干净的 `main` 上运行 `git pull --ff-only`，再打开新会话。每台电脑独立更新。[查看版本变化](CHANGELOG.md)

欢迎带着一个可公开复现的案例提交改进。说明原来的结果、希望改变的行为和需要保留的反例。共享 Profile 有变更时请新增版本并更新[索引](skills/design-pilot/library/index.yaml)。提交前按[测试指南](docs/testing.md)选择回归检查，并在仓库根目录运行测试。

```sh
uv run --no-project --python '>=3.10' --with pyyaml python -B \
  -m unittest discover -s skills/design-pilot/tests -v
```

## 许可证

[MIT](LICENSE) © 2026 arnow117。随包第三方资料沿用[各自许可与署名](skills/design-pilot/assets/NOTICE.md)。
