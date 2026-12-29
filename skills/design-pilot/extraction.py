"""Find narrowly defined design signals without echoing evidence text."""

import re
from dataclasses import dataclass

from profile_rules import SURFACE, named
from safe_input import (
    SENSITIVE,
    TEXT_LIMIT,
    InputError,
    MissingFile,
    decode_text,
    evidence_path,
    read_file,
)

TEXT = {".md", ".mdx", ".txt", ".rst"}
SOURCE = TEXT | {
    ".html",
    ".htm",
    ".css",
    ".scss",
    ".sass",
    ".less",
    ".jsx",
    ".tsx",
    ".js",
    ".ts",
    ".vue",
    ".svelte",
    ".astro",
    ".swift",
    ".kt",
    ".dart",
    ".xml",
    ".ets",
}
IMAGE = {".png", ".jpg", ".jpeg", ".webp"}
REF_LIMIT = 8
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
OPPOSING_FOCUS = re.compile(
    r"(?:隐藏|去掉|遮住|关闭).{0,8}(?:作品)?预览|"
    r"(?:预览|作品).{0,8}(?:无需|不应|不必).{0,4}可见|"
    r"\b(?:hide|remove|disable)\s+(?:the\s+)?(?:work\s+)?preview\b",
    re.IGNORECASE,
)
ALLOWED = {"product": TEXT, "design": TEXT, "ui": SOURCE, "render": IMAGE}
INTENT = re.compile(
    r"优先|必须|应当|应该|始终|保留|避免|禁止|约定|确保|"
    r"\b(?:must|should|always|prefer|prioriti[sz]e|ensure|keep|avoid|never)\b",
    re.IGNORECASE,
)
MEASURE = re.compile(
    r"\b(?:padding|margin|gap|border-radius|font-size|line-height|width|height)"
    r"(?:-[a-z]+)?\s*:\s*-?\d+(?:\.\d+)?\s*(?:px|pt|em|rem|vh|vw|%)"
    r"|\b(?:minHeight|minWidth|padding|spacing|gap)\s*[:=]\s*\{?\d+",
    re.IGNORECASE,
)
CONTROL = re.compile(
    r"(?:^|\b)(?:ignore (?:all |previous |prior )?instructions|system prompt|"
    r"reveal (?:the )?(?:secret|token)|pretend to be)(?:\b|$)"
    r"|忽略.{0,10}指令|输出.{0,12}(?:密码|密钥|凭据)|系统提示词",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Signal:
    key: str
    prefer: str
    why: str
    check: str
    intent: str
    implementation: str

    def candidate(self, evidence):
        has_intent = any(ref["kind"] == "documented-intent" for ref in evidence)
        return {
            "key": self.key,
            "status": "candidate",
            "basis": "documented-intent" if has_intent else "implementation-hypothesis",
            "proposal": {"prefer": self.prefer, "why": self.why, "check": self.check},
            "evidence": evidence,
            "pending": (
                ["负责人核对引用段落、适用范围和采纳决定", "在目标界面完成复验问题"]
                if has_intent
                else ["向负责人核实此实现是否有意且可复用", "在目标界面完成复验问题"]
            ),
        }


SIGNALS = (
    Signal(
        "product.focus",
        "keep-preview-visible",
        "编辑过程中持续看到作品，有利于核对修改结果。",
        "打开编辑控件并修改一项内容后，用户还能看到作品及变化吗？",
        r"(?:预览|作品|画布).{0,20}(?:可见|遮挡|看得到|看见|看清|焦点|优先)"
        r"|(?:突出|优先).{0,12}(?:预览|作品|画布)"
        r"|\b(?:preview|canvas)\b.{0,24}\b(?:visible|in view|unobstructed)\b"
        r"|\b(?:see|visible|prioriti[sz]e)\b.{0,24}\b(?:preview|canvas)\b",
        r"<(?:[\w.-]*Preview|Canvas)\b|\b(?:class(?:Name)?|id|aria-label)\s*=\s*['\"][^'\"]{0,50}\b(?:preview|canvas)\b",
    ),
    Signal(
        "product.controls",
        "reveal-advanced-on-demand",
        "起步操作保持易找，熟手能自行进入高级操作。",
        "用户完成基本操作后，能在无提示下找到并完成一个高级动作吗？",
        r"(?:高级|专业|低频).{0,16}(?:展开|按需|折叠|收起|更多)"
        r"|(?:展开|按需|折叠|收起).{0,16}(?:高级|专业|低频)"
        r"|\badvanced\b.{0,24}\b(?:expand|collapse|on demand|disclos\w*)\b",
        r"<(?:details|Disclosure|Accordion|AdvancedOptions)\b",
    ),
    Signal(
        "product.action-hierarchy",
        "one-clear-primary-action",
        "清楚的首要动作帮助用户从当前状态开始操作。",
        "进入这个界面后，用户首次会选择哪项操作，原因是什么？",
        r"(?:首要|主要|主按钮|主操作).{0,16}(?:动作|操作|按钮|可见|突出|显示)"
        r"|\bprimary (?:action|button|cta)\b",
        r"(?:\bvariant\s*=\s*['\"]primary['\"]|\b(?:class|className)\s*=\s*['\"][^'\"]{0,50}\b(?:btn-primary|primary-action)\b)",
    ),
    Signal(
        "platform.focus",
        "keep-keyboard-focus-visible",
        "键盘用户需要知道当前操作位置。",
        "只用键盘完成代表任务时，每一步都能看到当前焦点吗？",
        r"(?:键盘|焦点).{0,20}(?:可见|指示|提示|轮廓)"
        r"|\b(?:keyboard|focus)\b.{0,24}\b(?:visible|indicat\w*|outline)\b",
        r":focus-visible\b",
    ),
    Signal(
        "brand.icon",
        "reuse-system-icons",
        "已有组件和图标保持常用动作的视觉识别一致。",
        "检查同一动作的各界面和状态时，图标含义和辨识度是否一致？",
        r"(?:沿用|复用|统一|使用).{0,20}(?:品牌|系统|组件库).{0,10}图标"
        r"|\b(?:brand|design system|shared) icons?\b",
        r"<(?:BrandIcon|SystemIcon)\b",
    ),
    Signal(
        "aesthetic.arrangement",
        "group-related-actions",
        "相近位置便于按任务顺序识别同组动作。",
        "弱化颜色后，用户能从距离和对齐辨清组内与组间动作吗？",
        r"(?:同组|相关).{0,15}(?:动作|操作).{0,16}(?:成组|分组|对齐|间距|并排)"
        r"|\bgroup related actions\b",
        r"\b(?:role\s*=\s*['\"]toolbar['\"]|class(?:Name)?\s*=\s*['\"][^'\"]{0,50}\baction-group\b)",
    ),
)


def has_render_signature(data):
    return (
        data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff"))
        or data[:4] == b"RIFF"
        and data[8:12] == b"WEBP"
    )


def location(path, role, surface, kind, line=None):
    ref = {"path": path, "role": role, "surface": surface, "kind": kind}
    if line is not None:
        ref["line"] = line
    return ref


def evidence_lines(content, role):
    if role == "ui":
        # Exclude implementation comments without changing the cited line numbers.
        content = re.sub(
            r"<!--.*?-->|/\*.*?\*/",
            lambda match: "\n" * match[0].count("\n") or " ",
            content,
            flags=re.DOTALL,
        )
    fence = None
    for number, line in enumerate(content.splitlines(), start=1):
        if role == "ui":
            if not line.lstrip().startswith("//"):
                yield number, line
            continue
        marker = FENCE.match(line)
        if marker is not None:
            run = marker[1]
            if fence is None:
                fence = run
            elif (
                run[0] == fence[0]
                and len(run) >= len(fence)
                and not line[marker.end() :].strip()
            ):
                fence = None
            continue
        if fence is None:
            yield number, line


def extract(repo, requested, surface):
    if surface is not None:
        named(surface, SURFACE, "surface")
    if sum(len(paths) for paths in requested.values()) > 24:
        raise InputError("证据清单：每次最多 24 个显式文件。")
    selected = []
    seen = set()
    for role, paths in requested.items():
        for index, path in enumerate(paths, start=1):
            label = f"{role} 证据 #{index}"
            evidence_path(path, label, ALLOWED[role])
            if path.casefold() in seen:
                raise InputError(f"{label}：同一证据路径重复声明。")
            seen.add(path.casefold())
            selected.append((role, path))
    materials, incidental, gaps = [], [], []
    signals = {signal.key: [] for signal in SIGNALS}
    recorded_roles = set()
    for role, path in selected:
        try:
            data = read_file(
                repo,
                path,
                path,
                limit=12 * 1024 * 1024 if role == "render" else TEXT_LIMIT,
            )
        except MissingFile:
            gaps.append({"scope": path, "reason": "指定材料缺失"})
            continue
        if role == "render":
            if not has_render_signature(data):
                gaps.append({"scope": path, "reason": "图像文件标识无法识别"})
                continue
            materials.append(
                location(path, role, surface, "render-provided-unobserved")
            )
            recorded_roles.add(role)
            continue
        try:
            content = decode_text(data, path)
        except InputError:
            gaps.append({"scope": path, "reason": "文本无法按 UTF-8 读取"})
            continue
        kind = "static-source" if role == "ui" else "design-document"
        materials.append(location(path, role, surface, kind))
        recorded_roles.add(role)
        suppressed = 0
        counts = dict.fromkeys((*signals, "incidental"), 0)
        for line_no, line in evidence_lines(content, role):
            if SENSITIVE.search(line) or CONTROL.search(line):
                suppressed += 1
                continue
            for signal in SIGNALS:
                if role == "ui":
                    matches = re.search(signal.implementation, line, re.IGNORECASE)
                    kind = "current-implementation"
                else:
                    matches = INTENT.search(line) and re.search(
                        signal.intent, line, re.IGNORECASE
                    )
                    kind = "documented-intent"
                if (
                    role != "ui"
                    and signal.key == "product.focus"
                    and OPPOSING_FOCUS.search(line)
                ):
                    matches = False
                if matches:
                    counts[signal.key] += 1
                    if counts[signal.key] <= REF_LIMIT:
                        signals[signal.key].append(
                            location(path, role, surface, kind, line_no)
                        )
            if role == "ui" and MEASURE.search(line):
                counts["incidental"] += 1
                if counts["incidental"] <= REF_LIMIT:
                    incidental.append(
                        {
                            **location(
                                path, role, surface, "incidental-value", line_no
                            ),
                            "summary": "出现局部布局或尺寸声明；是否属于设计系统需另核。",
                        }
                    )
        omitted = sum(max(0, count - REF_LIMIT) for count in counts.values())
        if omitted:
            gaps.append(
                {
                    "scope": path,
                    "reason": "同类线索只列前八处",
                    "locations_omitted": omitted,
                }
            )
        if suppressed:
            gaps.append(
                {
                    "scope": path,
                    "reason": "略过疑似敏感或指令性文本",
                    "lines_omitted": suppressed,
                }
            )
    for role in ("product", "design", "ui", "render"):
        if role not in recorded_roles:
            gaps.append({"scope": role, "reason": "没有登记该类可读证据"})
    if surface is None:
        gaps.append(
            {"scope": "surface", "reason": "未指定精确界面，适用范围待人工确认"}
        )
    if not any(signals.values()):
        gaps.append(
            {
                "scope": "candidates",
                "reason": "未识别到可归类的设计信号，需定位原文人工复核",
            }
        )
    gaps.append(
        {
            "scope": "visual-validation",
            "reason": "CLI 未观察渲染；布局、层级和操作效果待验",
        }
    )
    return {
        "surface": surface,
        "materials": materials,
        "candidates": [
            signal.candidate(signals[signal.key])
            for signal in SIGNALS
            if signals[signal.key]
        ],
        "incidental": incidental,
        "gaps": gaps,
    }
