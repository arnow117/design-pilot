# Design Pilot

用同一套设计取舍创作、改进和评审界面，并在不同产品中复用已确认的规则。

- [技能入口](skills/design-pilot/SKILL.md)按自然请求选择工作流。
- [使用说明和离线测试](skills/design-pilot/README.md)包含跨仓采纳、比较与回退的完整练习。
- [资料格式](skills/design-pilot/references/profile-format.md)说明四类 Profile、界面例外和当次覆盖。

## 在 Hansen 中使用

从 Hansen 根目录运行 `scripts/pilot-sync init design-pilot`，然后执行 `scripts/pilot-sync doctor design-pilot`。需要当前设备有本仓读取权限。Claude 和 Codex 通过相对链接共用 `external/design-pilot/skills/design-pilot/`。在其他宿主可单独检出本仓，按宿主约定链接整个技能目录。

## 在两台电脑间迭代

1. 开工前在 Hansen 执行 `scripts/pilot-sync pull design-pilot`，确认本仓 main 与上游一致。改动在本仓的功能分支完成，链接会立即反映工作区文件。
2. 按使用说明运行测试。需换机接续时，在本仓提交并推送工作分支，交接分支名和提交号。另一台电脑先确认本仓干净，再抓取并切换到该分支。一次只由一台电脑写同一工作分支。
3. 合入 main 后，两端都从干净的 main 运行同步命令。未提交修改、未推送提交以及本地临时材料不会自动出现在另一端。改动技能说明后，已加载旧说明的会话需要重新加载。

随包的共享资料在 [library](skills/design-pilot/library/) 中维护，更新时新增版本并登记摘要。各业务仓自行维护 `.design-pilot/config.yaml`。个人校准按[私人校准约定](skills/design-pilot/references/workflows.md#审美视角与私人校准)单独存放。
