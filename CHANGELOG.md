# Design Pilot 变更记录

## [0.1.0] — 2026-12-30

### 首个带版本标签的 UI/UX 技能包

- 可独立创建设计、优化现有界面、匿名评审和复验。Design Profile 支持按仓库与界面范围复用已确认的设计取舍。
- 新增设计资源索引、视觉约定和截图校对方法。随包提供 Hallmark 离线风格检索和 Unslop 诊断资料，来源及许可见[资源说明](skills/design-pilot/assets/NOTICE.md)。
- 与 SDLC Pilot 联合使用时，Design Pilot 负责设计取舍与专项资源选择。原型沿用已确认的决定，产品行为和正式验收仍由 SDLC 负责。
- 完整仓库提供 8 道判断题、3 道视觉题、5 道审美专项和 Evolve 维护入口。评测区分画面观察、任务操作和使用者偏好。

### 安装与升级

按[安装说明](README.md#安装)使用完整的 `skills/design-pilot/` 目录，保留资源与许可文件。现有用户无需更名或迁移 Profile。离线资料查询可独立运行，Profile CLI 需要 Python 3.10+、uv 和 PyYAML。使用本技能不要求安装 SDLC Pilot。
