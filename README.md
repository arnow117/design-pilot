# Design Pilot

给 Claude Code 和 Codex 使用的产品设计技能。它帮你设计界面、改进已有流程、组织匿名评审，还能把团队确认过的设计取舍带到下一个项目。

比如，在手机剪辑器里，工具栏应该放几个按钮？设计师希望常用操作随手可达，用户还需要看清画面。用本仓的示例配置，同一个问题在两种范围里有不同答案。

| 范围 | 设计决定 | 怎样验证 |
| --- | --- | --- |
| 编辑器默认 | 常用操作直接显示 | 选中片段后，能否直接找到替换和裁剪？ |
| 窄屏编辑器 | 保留替换和裁剪，把调速收进「更多」 | 能否看到预览，并在没有提示的情况下完成调速？ |

[示例配置](skills/design-pilot/examples/composition.yaml)记录了每项选择的理由和复验问题。命令行工具能解释哪条规则生效。用户能否找到调速，需要在真实界面上观察。

## 安装

在 macOS 或 Linux 上克隆仓库。下面的命令只在入口空缺时创建链接，保留已有安装。按需执行对应宿主的步骤。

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

保留克隆目录，在要设计的项目里打开新会话。用 Codex 时输入 `$design-pilot`，用 Claude Code 时输入 `/design-pilot`，再写下你的任务。也可以把整个 [技能目录](skills/design-pilot/) 放到项目的技能目录，只在该项目中使用。

## 第一次使用

- **创作**　「为手机剪辑器设计一个窄屏工具栏。比较两种布局，说明各自牺牲了什么，以及你会选哪一种。」
- **改进**　「看这张截图，找出最容易被误认为主操作的元素。保留必要功能，给出改前改后的对照任务。」
- **评审**　「对这两版方案做盲评。先记录第一眼看到了什么，再让观察者完成同一个操作。」主持人先收集独立观察，主设计师再裁决。无法隔离评审上下文时，按普通走查记录。
- **复用**　「从我指定的产品说明和界面文件里提取取舍，标出来源。把值得两个项目共用的规则列出来，等我确认。」
- **选资源**　「新菜单要加展开反馈，旧抽屉快速开关时会跳回起点。分别能复用什么？只有 Design Pilot 时怎么查？」

设计时先用项目现有组件和约定。遇到具体缺口，Agent 可按[设计资源索引](skills/design-pilot/references/resources.md)找专项资料。完整技能目录自带 [Hallmark 风格检索和 Unslop 诊断资料](skills/design-pilot/references/visual-system.md#随包参考)，可离线使用。外部技能按需选用，例如新菜单可参考 `emil-design-eng`，已有抽屉可参考 `improve-animations`。

方向开放时，可沿[用户动作找灵感](skills/design-pilot/references/inspiration.md)，用[方案探索](skills/design-pilot/references/exploration.md)比较首屏和一个会暴露取舍的后续状态。已选方向和定稿修改按指定范围推进，只求一稿时交付一稿。

与 SDLC Pilot [联合使用](skills/design-pilot/references/workflows.md#sdlc-交接)时，Design Pilot 负责界面取舍、专项资源和审美评审。SDLC 决定是否做原型，负责交互演示与正式验收。已确认的规约仍由业务项目维护。

详见[设计工作流](skills/design-pilot/references/workflows.md)和[取证与采纳](skills/design-pilot/references/evidence.md)。

## 试一次规则解析

命令行工具需要 Python 3.10+ 和 PyYAML。下面使用 [uv](https://docs.astral.sh/uv/) 准备环境。首次安装依赖可能需要联网。请从仓库根目录运行。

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

输出中的 `top-two-and-more` 来自窄屏例外。去掉 `--surface editor.narrow` 再运行，默认值为 `keep-common-actions-visible`。练习只写临时目录。

真实项目把确认过的选择存入各自的 `.design-pilot/config.yaml`，可组合产品、品牌、平台和审美四类固定版本的 Profile。私人偏好单独保存，独立评审完成后才可按授权参考。CLI 不读取私人知识库。

- [从两个仓库演练提取、采纳、比较和回退](skills/design-pilot/README.md)
- [配置格式、版本与优先级](skills/design-pilot/references/profile-format.md)

## 评测与改进技能

完整仓库提供 11 道设计判断题、3 道视觉任务和 5 道审美专项题。按[评测指南](evals/README.md)挑一题即可开始。

- 想看 Agent 能否随任务改变方案？分别发送 [J02 的两份选色请求](evals/judgment/J02.md)，一次找灵感，一次准确交付色值。收齐后用[判断题判据](evals/judgment/guide.md)核对。
- 想看 Agent 能否指出界面哪里值得改？发送 [A01](evals/aesthetic/A01.md) 的题面和[工作台截图](evals/aesthetic/materials/desk.png)。只发图和题面。收到清单后打开[审美专项判据](evals/aesthetic/guide.md)，逐项看它能否指出问题的位置和后果。

要改进技能本身，可以在 Codex 里这样说，Claude Code 使用 `/design-pilot evolve`。

```text
$design-pilot evolve 同事反馈：收起高级操作后，连续核单要反复展开菜单。
请检查现有规则，给一个相反场景，判断该改通用方法还是只改这个项目。先不写入。
```

[Evolve](skills/design-pilot/references/evolve.md) 是现有技能的维护入口，由助手处理。单独安装也可以用自己的案例。选择回归检查见[测试指南](docs/testing.md)。

## 更新与贡献

在干净的 `main` 上执行 `git pull --ff-only`，重新打开会话即可使用链接指向的新版本。每台电脑独立更新。Design Pilot 可单独使用，也能把设计决定和复验证据[交给 SDLC Pilot](skills/design-pilot/references/workflows.md#sdlc-交接)。

改进技能时，请在分支中保留一个可复现的任务，说明原来的结果、希望改变的行为和应该保持不变的情况。改了共享 Profile 时，增加新版本并更新[索引](skills/design-pilot/library/index.yaml)，让旧项目仍能复现原来的结果。提交前从仓库根目录运行测试。

```sh
uv run --no-project --python '>=3.10' --with pyyaml python -B \
  -m unittest discover -s skills/design-pilot/tests -v
```

请用可公开的示例提交问题和改动，保留私人材料在本地。

## 许可证

[MIT](LICENSE) © 2026 arnow117。随包第三方资料沿用[各自许可与署名](skills/design-pilot/assets/NOTICE.md)。
