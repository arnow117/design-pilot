# Design Pilot

在既有 Repo 提取有出处的设计取舍，由负责人选定可复用的固定版本。用于开始一个设计、优化已有界面、对照匿名候选或复验取舍。技能入口见 [SKILL.md](SKILL.md)，各工作入口见[设计工作流](references/workflows.md)。

只想选工具或复用设计方法时，查看[设计资源索引](references/resources.md)。[视觉约定与离线示例](references/visual-system.md)使用随包 Hallmark 目录和 Unslop 快照，见[来源与许可](assets/NOTICE.md)。外部组件和检测器按需选用。Profile CLI 只负责规则解析与取证。

方向仍开放时，可从[用户动作找灵感](references/inspiration.md)，用[方案探索](references/exploration.md)比较在同一任务和后续状态下的取舍。已定方向和局部编辑按指定范围推进。

## 轻量维护技能

对助手说「`$design-pilot evolve`，根据这份脱敏的任务反馈，检查是否该修改 Improve 的收起操作建议」。也可用 `/design-pilot evolve` 或直接说明要维护 Design Pilot 自身。助手按 [Evolve](references/evolve.md) 先给依据、适用范围和反例，再依授权处理源码。

单独复制整个技能目录也能分析和回放最小正反例。实际编辑需定位可写的源码仓。以上入口由宿主的技能提示处理。

## 使用准备

把整个 `design-pilot/` 目录复制到宿主的本地技能目录，由宿主加载 `SKILL.md`。CLI 可以从任何工作目录调用，内置资料跟随脚本的位置。需要 Python 3.10+、`uv`、本地可用的 PyYAML 和支持目录文件描述符的 macOS 或 Linux。以下命令使用已有的 `uv` 缓存，默认离线。缓存缺失时，在有权限的环境准备依赖后重试。

以下是一套连贯的练习。用同一个 shell 从技能目录开始。它只在临时目录中生成两个样例 Repo 和资料，`exit` 时清理。

```sh
DP_SKILL="$(pwd -P)"
DP_TRIAL="$(mktemp -d)"
trap 'rm -rf "$DP_TRIAL"' EXIT

dp() {
  uv run --offline --no-config --no-project --with pyyaml python -B "$DP_SKILL/design_pilot.py" "$@"
}

mkdir -p "$DP_TRIAL/a/.design-pilot" "$DP_TRIAL/b/.design-pilot"
```

## 梳理已有界面并采纳可复用取舍

提供 Repo 根与逐项授权的材料路径，材料都相对 Repo 根。每个 surface 单独执行。以下样例演练 S1。

```sh
cat > "$DP_TRIAL/a/PRODUCT.md" <<'EOF'
编辑时必须保持作品预览可见。
EOF
cat > "$DP_TRIAL/a/DESIGN.md" <<'EOF'
优先显示首要操作，其余操作放入次级菜单。
EOF
cat > "$DP_TRIAL/a/editor.html" <<'EOF'
<section class="preview"></section>
<details><summary>高级操作</summary></details>
<style>.toolbar { gap: 8px }</style>
EOF

dp extract --repo "$DP_TRIAL/a" --surface editor.narrow \
  --product PRODUCT.md --design DESIGN.md --ui editor.html
```

输出会分别定位文档意图、源码实现和局部偶然值，并给出整理后的可复核候选。样例中修改参数后的预览可见性有产品文字与源码线索，实际布局与操作仍待验。可提供 `--render path/to/capture.png` 登记图片，实际打开和观察时参照[取证与采纳](references/evidence.md)。缺少显式文件会列为缺口；非法路径、明显的配置或凭据材料、文件链接及非常规文件会报错。CLI 不输出证据原文或偶然数值。候选可由调用方重定向后审阅。

假设本次演练中的负责人阅读报告后采纳预览取舍。创建单独的本地资料根，登记固定版本，并让两个 Repo 显式采用该版本。A 在窄屏上保留当前试点例外，B 的规则只来自共享版。

```sh
mkdir -p "$DP_TRIAL/releases/fixture-creator"
cat > "$DP_TRIAL/releases/fixture-creator/1.0.0.yaml" <<'EOF'
kind: product
id: fixture-creator
version: "1.0.0"
preferences:
  focus:
    prefer: keep-preview-visible
    why: 编辑过程中持续看到作品，有利于核对修改结果。
    check: 打开编辑控件并修改一项内容后，用户还能看到作品及变化吗？
EOF
DP_DIGEST="$(shasum -a 256 "$DP_TRIAL/releases/fixture-creator/1.0.0.yaml" | cut -d ' ' -f 1)"
{
  printf 'schema: 1\nreleases:\n'
  printf '  fixture-creator@1.0.0: %s\n' "$DP_DIGEST"
} > "$DP_TRIAL/releases/index.yaml"

cat > "$DP_TRIAL/b/.design-pilot/config.yaml" <<'EOF'
schema: 2
profiles:
  product: fixture-creator@1.0.0
EOF
cp "$DP_TRIAL/b/.design-pilot/config.yaml" "$DP_TRIAL/a/.design-pilot/config.yaml"
cat >> "$DP_TRIAL/a/.design-pilot/config.yaml" <<'EOF'
surfaces:
  editor.narrow:
    preferences:
      product.focus:
        prefer: compact-visible-preview-during-trim
        why: 窄屏精修时缩小预览，给时间轴留出空间，同时保持作品可见。
        check: 拖动裁剪边界时，用户能否同时看清预览画面和时间刻度？
EOF

dp profile explain product.focus --repo "$DP_TRIAL/a" --surface editor.narrow --library "$DP_TRIAL/releases"
dp profile explain product.focus --repo "$DP_TRIAL/b" --surface editor.narrow --library "$DP_TRIAL/releases"
```

两份结果都列出 `fixture-creator@1.0.0`。A 的生效来源是精确 surface，B 请求的 surface 无匹配例外，生效来源是共享版。只允许将经审阅的共享规则放入资料。正式采用与版本回退步骤见[资料格式](references/profile-format.md)。

## 查看、解释、试验与回退

以下样例演练 S2。用内置的四类共享资料检查一个精确 surface，查询一次显式释放，然后通过 stdin 做临时对照。

```sh
cp "$DP_SKILL/examples/composition.yaml" "$DP_TRIAL/a/.design-pilot/config.yaml"
dp profile inspect --repo "$DP_TRIAL/a" --surface editor.narrow
dp profile check --repo "$DP_TRIAL/a" --surface editor.narrow
dp profile explain aesthetic.arrangement --repo "$DP_TRIAL/a" --surface cover

dp profile explain product.controls --repo "$DP_TRIAL/a" --surface editor.narrow --override - <<'EOF'
preferences:
  product.controls:
    prefer: all-in-two-rows
    why: 对照所有操作直接可达时的发现成本。
    check: 两行操作能否保持足够命中范围并留出作品预览？
EOF
dp profile explain product.controls --repo "$DP_TRIAL/a" --surface editor.narrow
```

`check` 只证明结构和解析有效。临时覆盖输出 `all-in-two-rows`，下一次回到 `top-two-and-more`。显式释放的槽会输出 `released` 并保留覆盖链。

用两份显式候选配置预览共享版本的升级。下面的编辑器密度被局部规则覆盖，原版密度的上游变化可在 `shadowed` 中查到。未取代的同值默认可在 `source_only` 中看到来源变更。

```sh
cp "$DP_SKILL/examples/legacy.yaml" "$DP_TRIAL/a/before.yaml"
sed 's/creator-tool@1.2.0/creator-tool@1.3.0/' "$DP_TRIAL/a/before.yaml" > "$DP_TRIAL/a/after.yaml"
dp profile diff --repo "$DP_TRIAL/a" --before before.yaml --after after.yaml --surface editor
cp "$DP_TRIAL/a/after.yaml" "$DP_TRIAL/a/.design-pilot/config.yaml"
dp profile explain density --repo "$DP_TRIAL/a" --surface editor
cp "$DP_TRIAL/a/before.yaml" "$DP_TRIAL/a/.design-pilot/config.yaml"
dp profile explain density --repo "$DP_TRIAL/a" --surface editor
```

CLI 正常退出为 0，结构错误、范围错误或资料缺失为 2，诊断写到 stderr。发现缺失引用或摘要不符时，核对并恢复曾获准的版本文件与索引后重跑。配置缺席是正常结果（`unconfigured`）。可对任意命令运行 `--help`。除显式指定的 Repo 根与资料根外，配置与证据路径均为相对路径。输入文件最多 256 KiB，截图登记最多 12 MiB，每次提取最多 24 个文件。

## 设计、优化、盲评与复验

对助手说「为窄屏设计剪辑工具栏」「优化现有工具栏的查找路径」，或「盲评两份稿并复验替换第二个镜头」。提供准确 surface、现有设计约定和目标条件。盲评由主持人先提交匿名作品，锁定第一印象后给出同一个操作目标，再比较结果。请按[分轮评审与复验](references/workflows.md#review)留下可以复核的证据。素材只有源码或截图时，按可访问的证据等级报告。

## 离线自测

在技能目录运行。两仓夹具、配置、测试资产与复制的技能由测试在临时目录创建并清理。

```sh
uv run --offline --no-config --no-project --with pyyaml python -B -m unittest discover -s tests -v
uvx --offline ruff check --no-cache .
uvx --offline ruff format --no-cache --check .
```
