# Profile 资料格式

每条偏好是包含三个非空文本字段的映射，或显式 `null`。版本与键属于设计资料。配置文件可显示 `prefer`、`why` 与 `check`，请只填可共享的设计说明。

```yaml
preferences:
  product.controls:
    prefer: keep-common-actions-visible
    why: 连续编辑时常用操作需要反复访问。
    check: 修改两个片段时，能否在各自的状态中直接找到操作？
```

## Repo 配置

路径为 `.design-pilot/config.yaml`。见 [schema 1 示例](../examples/legacy.yaml)和 [schema 2 示例](../examples/composition.yaml)。

| 字段 | Schema 1 | Schema 2 |
| --- | --- | --- |
| `schema` | 整数 `1` | 整数 `2` |
| 共享引用 | 可选 `extends: id@1.2.0` | 可选 `profiles`，Product、Brand、Platform、Aesthetic 各零或一个 |
| 偏好键 | 不带类型的短标识 | `product.*`、`brand.*`、`platform.*`、`aesthetic.*` |
| `lenses` | `primary`、`challenger`、`explorer` 角色 | 同 schema 1，由共享 Product 提供默认角色 |
| `surfaces` | 精确 surface 下的 `preferences` 或 `lenses` | 同 schema 1 |

标识以小写字母开头，可用小写字母、数字、连字符和下划线。surface 允许大小写字母、数字、连字符和下划线，并可用点号或斜线分段，匹配始终区分大小写且只认全名。版本写为完整三段数字，无前导零。引号可避免 YAML 将设计文本或标识读成布尔值、日期或数字。YAML 锚点、别名、合并键、重复键和多文档会被拒绝。

优先级为共享默认 → Repo → 精确 surface → 当次要求。每次把整条偏好替换为新选择、理由和复验问题。键省略时继承，显式 `null` 释放该项，更具体的明确值可再次指定。角色逐一覆盖或释放。Profile 偏好优先级用于同键选择，项目权威约束及组合冲突仍由工作流处理。

`--override` 只接受当次 YAML 的 `preferences` 和 `lenses`。可用 Repo 内 YAML 或 stdin。需要有效 Repo 配置来确定 schema，处理完毕后退出即可恢复原行为。

## 本地固定版本资料

资料根包含 `index.yaml` 与 `<id>/<version>.yaml`。索引的 `schema: 1` 表示索引格式，`releases` 将完整引用映射到原始文件的 SHA-256 十六进制摘要。条目路径从引用推导。版本内容如需调整应发布新版本并保留旧版文件与索引。摘要校验依赖团队认可的索引，建议和版本文件一起由版本控制审阅。

- 单继承资料提供 `schema: 1`、`id`、字符串 `version`，可选 `intent`、`preferences`、`lenses`。
- 组合资料提供 `kind`、`id`、字符串 `version`、可选 `preferences`。文件自身使用无前缀键；解析器根据其类型附加前缀。仅 Product 可额外提供 `lenses`。通用类别含义见下表。

| 类型 | 负责的问题 |
| --- | --- |
| Product | 用户任务、对象优先级、常用与低频操作的可见性 |
| Brand | 品牌图标、视觉语汇、已存在的样式约定 |
| Platform | 输入方式、设备适配、互动与命中范围 |
| Aesthetic | 构图、分组、留白和视觉节奏 |

`--library` 显式选定一个资料根。它需要提供本次使用的全部共享版本。缺少或校验失败的引用会退出并指出受影响版本。索引、内容、身份和类型需要一致。

## 结果字段

`inspect` 与 `explain` 的槽位包含 `state`、`effective`、生效 `origin` 与从低到高的 `chain`。在 `explain` 查询中，从未声明的槽标为 `unset`，显式释放的槽标为 `released`。`surface.status` 为 `matched`、`unknown` 或 `unspecified`。未知界面使用 Repo 层，并标记没有匹配的例外。

`diff` 先按槽的状态和整条值比较，含理由与问题。有效结果一致时，优先识别被局部层覆盖的上游值变化，再比较来源链。候选配置的文件名只是各自的位置，比较来源时用规则层、精确 surface 和共享版本身份。改变的引用也可在两份结果的 `releases` 中直接查到。
