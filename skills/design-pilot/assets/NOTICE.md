# 随包设计资源的来源与许可

以下六个文件逐字节迁自 SDLC Pilot 的 `skills/sdlc-prototype/`。表中路径相对于技能目录，可用 `git hash-object --no-filters <path>` 核对迁入基线。 [arnow117/sdlc-pilot @ `0bfee73e219cfa3f8884d789268574d09a71c87b`](https://github.com/arnow117/sdlc-pilot/tree/0bfee73e219cfa3f8884d789268574d09a71c87b/skills/sdlc-prototype)

| 文件 | 原提交 Git blob |
| --- | --- |
| `assets/hallmark/aliases.json` | `bb5c1d205b9a64fe5c63f6687d8512b3f69942fc` |
| `assets/hallmark/catalog.json` | `051fccb827d0ea8f38a3a23412cdae953b13f725` |
| `assets/unslop/snapshot.json` | `5e91fda037c9f3408d4d5eef7255f399f08efc71` |
| `scripts/hallmark_catalog.py` | `48d458c2c8ba0a0c975f33b0ddd2ee721e8d97d8` |
| `scripts/unslop_snapshot.py` | `b79bf4a48ab74061ce8744d38a38548c51a597cf` |
| `scripts/snapshot_common.py` | `c0ebe7fd00741daf631c61e92ed0e3cb360a3f16` |

- **SDLC Pilot** 提供检索脚本、快照打包格式和本地双语别名。适用本技能随附的 [MIT 许可全文](../LICENSE)，版权为 `Copyright (c) 2026 arnow117`。
- **Hallmark** 的署名和版权为 `Copyright (c) 2026 Hallmark contributors`，适用 MIT。迁入的 [catalog.json](hallmark/catalog.json) 固定在 `4f6a46c6dc325d40ab268c93e25c7b96676ebccd`，其中 `files.LICENSE.content` 保留 MIT 许可全文和原版权声明。 [固定版本源码](https://github.com/Nutlope/hallmark/tree/4f6a46c6dc325d40ab268c93e25c7b96676ebccd)
- **Unslop** 由 Damir Sokolovsky（`@heydamir`）创作，适用 CC BY 4.0。[snapshot.json](unslop/snapshot.json) 固定在 `620163eedb3529d9cd23a3994ed8d287d06f760d`，其中 `files.LICENSE.content` 保留上游许可全文。快照收录许可和七份方法文档，收录的正文保持上游原文。转用或改编时保留作者、来源和许可，并注明所作改动。 [作者](https://github.com/heydamir) · [固定版本源码](https://github.com/heydamir/unslop/tree/620163eedb3529d9cd23a3994ed8d287d06f760d) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

分发技能副本时随包保留本页、技能的 `LICENSE` 及两个快照内的原始许可。

## 维护与刷新

Design Pilot 是这两项设计资源的后续维护源。SDLC Pilot 的旧副本冻结在迁入基线，供旧入口兼容。日常查询通过 Python 标准库读取随包资源，`status` 校验本地快照，Hallmark 的 `recall`、`show` 和 Unslop 的 `list`、`show` 均可离线运行。`check` 会访问上游。需要刷新工作区缓存时，显式传入 `update --cache-dir <workspace-cache>`。

维护随包快照时，在 Design Pilot 源码检出中准备固定提交的输入 JSON，包含 `repository`、`ref`（`main`）、`commit`、`fetched_at` 和 `files`。每个文件条目含上游 Git blob `sha` 和原文 `content`。运行相应脚本的 `bundle --input <pinned-input.json> --output <candidate.json>`，它会校验纳入范围、文件哈希和快照完整性，在工作区的临时路径生成候选。复核来源、许可和内容差异后，再用候选替换 Design Pilot 对应资源、更新本页的现行来源及变更说明，并运行离线测试。Hallmark 的 `aliases.json` 由 Design Pilot 单独维护。上表保留本次迁入的原始基线，后续版本记录在 Design Pilot 的 Git 历史中。
