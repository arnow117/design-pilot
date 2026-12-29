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
MARKDOWN_LIST = re.compile(r"^[ \t]*(?:[-+*]|[0-9]{1,9}[.)])[ \t]+(?:\[[ xX]\][ \t]+)?")
MARKDOWN_HEADING = re.compile(r"^[ \t]*#{1,6}[ \t]+(.*?)(?:[ \t]+#+)?[ \t]*$")
CLAUSE = re.compile(r"([^，,；;。！？!?]+)([，,；;。！？!?]*)")
CLAUSE_LEAD = (
    r"(?:(?:但|而)?(?:实际(?:上)?|仍(?:然)?)|但|而|然而)?\s*(?:必须|应当|应该|应)?\s*"
)
UNCERTAIN = re.compile(
    r"是否|要不要|待定|待确认|尚未确定|未决定|考虑|可能|备选|试验|示例|举例|如果|假设|[？?]"
    r"|\b(?:may|might|could|whether|if|tbd|example|optional)\b",
    re.IGNORECASE,
)
REJECT = (
    r"(?:禁止|不得|不能|不应(?:当)?|不(?:允许|支持|建议|推荐|需要|采用|必|用|要)|无需)"
)
NEGATED = re.compile(
    rf"(?:{REJECT}|避免|防止|不再|不是|而非|并非|\b(?:avoid|never|not|without|don't|do not)\b).{{0,16}}$"
    r"|[不未没]\s*$",
    re.IGNORECASE,
)
PREVIEW = r"(?:作品预览|预览|作品|画布)"
ADVANCED = r"(?:(?:高级|专业|低频)(?:操作|设置|选项|功能|参数|能力|工具))"
ADVANCED_EN = r"advanced (?:actions?|controls?|options?|settings?|features?)"
ON_DEMAND = r"(?:按需(?:再)?(?:展开|显示|打开|呈现)|默认(?:先)?(?:收起|折叠|隐藏))"
ALWAYS_OPEN = (
    r"(?:(?:始终|一直|总是|默认)(?:保持(?:为|在)?|全部|直接)?"
    r"(?:展开|显示|展示|打开|可见)(?:状态)?)"
)
PRIMARY = r"(?:首要(?:动作|操作|按钮)|主要(?:动作|操作|按钮)|主操作|主按钮)"
KEYBOARD = r"(?:键盘焦点(?:指示|轮廓)?|焦点(?:指示|轮廓))"
SYSTEM_ICON = r"(?:(?:品牌|系统|组件库)(?:的|现有)?图标)"
ALLOWED = {"product": TEXT, "design": TEXT, "ui": SOURCE, "render": IMAGE}
INTENT = re.compile(
    r"优先|必须|应当|应该|始终|默认|保留|避免|禁止|不得|不要|约定|确保|"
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
    topic: str
    support: str
    oppose: str
    implementation: str
    continuation: tuple[tuple[str, str], ...] = ()

    def document_kinds(self, line):
        kinds = set()
        uncertain = UNCERTAIN.search(line)
        can_continue = False
        for clause, boundary in CLAUSE.findall(line):
            clause = clause.strip()
            explicit_topic = re.search(self.topic, clause, re.IGNORECASE)
            if explicit_topic:
                matches = {
                    kind
                    for kind, pattern in (
                        ("documented-intent", self.support),
                        ("documented-opposition", self.oppose),
                    )
                    for match in re.finditer(pattern, clause, re.IGNORECASE)
                    if not NEGATED.search(clause[: match.start()])
                }
            elif can_continue:
                # The entire clause must be a known bare predicate with no named subject.
                matches = {
                    kind
                    for kind, pattern in self.continuation
                    if re.fullmatch(rf"{CLAUSE_LEAD}{pattern}", clause, re.IGNORECASE)
                }
            else:
                continue

            # Carry a complete, explicit statement across one comma on the same line.
            can_continue = bool(
                self.continuation
                and explicit_topic
                and len(matches) == 1
                and not uncertain
                and boundary in {",", "，"}
                and re.fullmatch(
                    rf"{CLAUSE_LEAD}(?:{self.support}|{self.oppose})",
                    clause,
                    re.IGNORECASE,
                )
            )
            if matches and not uncertain:
                kinds.update(matches)
            elif matches or (explicit_topic and (uncertain or INTENT.search(clause))):
                kinds.add("documented-uncertainty")
        return sorted(kinds)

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
        rf"{PREVIEW}|\b(?:preview|canvas)\b",
        rf"(?:保持|确保|保证|始终让){PREVIEW}(?:持续)?可见"
        rf"|{PREVIEW}(?:应当|应该|必须)?(?:保持|始终|持续)可见"
        rf"|(?:避免|防止|不得|不应).{{0,12}}(?:遮挡|遮住|盖住)(?:当前)?{PREVIEW}"
        r"|\b(?:keep|ensure) (?:the )?(?:work )?(?:preview|canvas) (?:visible|in view|unobstructed)\b",
        rf"(?:隐藏|关闭|移除|遮挡|遮住|盖住)(?:当前)?{PREVIEW}"
        rf"|{PREVIEW}(?:不必|无需|不应|不得)(?:保持)?可见"
        r"|\b(?:hide|remove|disable) (?:the )?(?:work )?(?:preview|canvas)\b",
        r"<(?:[\w.-]*Preview|Canvas)\b|\b(?:class(?:Name)?|id|aria-label)\s*=\s*['\"][^'\"]{0,50}\b(?:preview|canvas)\b",
    ),
    Signal(
        "product.controls",
        "reveal-advanced-on-demand",
        "起步操作保持易找，熟手能自行进入高级操作。",
        "用户完成基本操作后，能在无提示下找到并完成一个高级动作吗？",
        rf"{ADVANCED}|\b{ADVANCED_EN}\b",
        rf"{ON_DEMAND}{ADVANCED}|{ADVANCED}(?:必须|应当|应该|应|可)?{ON_DEMAND}"
        rf"|\b(?:reveal|show|expand) (?:the )?{ADVANCED_EN} on demand\b"
        rf"|\b{ADVANCED_EN} (?:must |should |are )?(?:only )?(?:be )?(?:shown|expanded) on demand\b"
        rf"|\b{ADVANCED_EN} (?:must be |should be |are )?collapsed by default\b",
        rf"{ALWAYS_OPEN}{ADVANCED}|{ADVANCED}(?:必须|应当|应该|应)?{ALWAYS_OPEN}"
        rf"|{REJECT}按需(?:展开|显示|打开){ADVANCED}"
        rf"|{ADVANCED}{REJECT}按需(?:展开|显示|打开)"
        rf"|默认不(?:收起|折叠){ADVANCED}|{ADVANCED}(?:默认不|不能|不得)(?:收起|折叠)"
        rf"|\b(?:always (?:show|expand) (?:the )?{ADVANCED_EN}|"
        rf"{ADVANCED_EN} (?:must be |should be |are )?(?:always (?:shown|visible|expanded)|expanded by default))\b",
        r"<(?:details|Disclosure|Accordion|AdvancedOptions)\b",
        continuation=(
            ("documented-intent", ON_DEMAND),
            ("documented-opposition", ALWAYS_OPEN),
        ),
    ),
    Signal(
        "product.action-hierarchy",
        "one-clear-primary-action",
        "清楚的首要动作帮助用户从当前状态开始操作。",
        "进入这个界面后，用户首次会选择哪项操作，原因是什么？",
        rf"{PRIMARY}|\bprimary (?:action|button|cta)\b",
        rf"(?:优先显示|突出|明确标记|清楚呈现){PRIMARY}"
        rf"|{PRIMARY}(?:应当|应该|必须)?(?:突出显示|保持可见)"
        r"|\b(?:highlight|prioriti[sz]e|clearly show) (?:the )?primary (?:action|button|cta)\b",
        rf"(?:隐藏|弱化|移除){PRIMARY}|\b(?:hide|remove|de-emphasi[sz]e) (?:the )?primary (?:action|button|cta)\b",
        r"(?:\bvariant\s*=\s*['\"]primary['\"]|\b(?:class|className)\s*=\s*['\"][^'\"]{0,50}\b(?:btn-primary|primary-action)\b)",
    ),
    Signal(
        "platform.focus",
        "keep-keyboard-focus-visible",
        "键盘用户需要知道当前操作位置。",
        "只用键盘完成代表任务时，每一步都能看到当前焦点吗？",
        rf"{KEYBOARD}|\b(?:keyboard )?focus (?:indicator|outline)\b",
        rf"(?:保留|显示|突出){KEYBOARD}|{KEYBOARD}(?:应当|应该|必须)?保持可见"
        r"|\b(?:show|keep|retain) (?:the )?(?:keyboard )?focus (?:indicator|outline)\b",
        rf"(?:隐藏|移除|取消){KEYBOARD}|\b(?:hide|remove) (?:the )?(?:keyboard )?focus (?:indicator|outline)\b",
        r":focus-visible\b",
    ),
    Signal(
        "brand.icon",
        "reuse-system-icons",
        "已有组件和图标保持常用动作的视觉识别一致。",
        "检查同一动作的各界面和状态时，图标含义和辨识度是否一致？",
        rf"{SYSTEM_ICON}|\b(?:brand|design system|shared) icons?\b",
        rf"(?:沿用|复用|统一使用|使用){SYSTEM_ICON}"
        r"|\b(?:re-?use|use|retain) (?:the )?(?:brand|design system|shared) icons?\b",
        rf"(?:弃用|替换|移除){SYSTEM_ICON}|\b(?:replace|remove) (?:the )?(?:brand|design system|shared) icons?\b",
        r"<(?:BrandIcon|SystemIcon)\b",
    ),
    Signal(
        "aesthetic.arrangement",
        "group-related-actions",
        "相近位置便于按任务顺序识别同组动作。",
        "弱化颜色后，用户能从距离和对齐辨清组内与组间动作吗？",
        r"(?:同组|相关)(?:的)?(?:动作|操作)|\brelated actions\b",
        r"(?:将|把)?(?:同组|相关)(?:的)?(?:动作|操作)(?:集中|成组|分组|一起|对齐|并排)"
        r"|(?:集中|归组|对齐)(?:同组|相关)(?:的)?(?:动作|操作)|\bgroup related actions\b",
        r"(?:分散|分开)(?:同组|相关)(?:的)?(?:动作|操作)"
        r"|(?:同组|相关)(?:的)?(?:动作|操作)(?:分开|分散)|\b(?:separate|scatter) related actions\b",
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


def evidence_lines(content, role, *, markdown=False):
    if role == "ui":
        # Exclude implementation comments without changing the cited line numbers.
        content = re.sub(
            r"<!--.*?-->|/\*.*?\*/",
            lambda match: "\n" * match[0].count("\n") or " ",
            content,
            flags=re.DOTALL,
        )
    fence = None
    fence_indent = 0
    for number, line in enumerate(content.splitlines(), start=1):
        if role == "ui":
            if not line.lstrip().startswith("//"):
                yield number, line
            continue
        # Inside a fence, a list marker belongs to the example being skipped.
        item = MARKDOWN_LIST.match(line) if markdown and fence is None else None
        if item:
            line = line[item.end() :]
        fence_line = line
        if fence_indent:
            expanded = line.expandtabs(4)
            indentation = len(expanded) - len(expanded.lstrip(" "))
            fence_line = expanded[min(fence_indent, indentation) :]
        marker = FENCE.match(fence_line)
        if marker is not None:
            run = marker[1]
            if fence is None:
                # Backtick fence info strings cannot themselves contain backticks.
                if markdown and run[0] == "`" and "`" in fence_line[marker.end() :]:
                    continue
                fence = run
                fence_indent = len(item[0].expandtabs(4)) if item else 0
            elif (
                run[0] == fence[0]
                and len(run) >= len(fence)
                and not fence_line[marker.end() :].strip()
            ):
                fence = None
                fence_indent = 0
            continue
        if fence is None:
            heading = MARKDOWN_HEADING.match(line) if markdown else None
            yield number, heading[1] if heading else line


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
        counts = {"incidental": 0}
        markdown = path.lower().endswith((".md", ".mdx"))
        for line_no, line in evidence_lines(content, role, markdown=markdown):
            if SENSITIVE.search(line) or CONTROL.search(line):
                suppressed += 1
                continue
            for signal in SIGNALS:
                if role == "ui":
                    kinds = (
                        ["current-implementation"]
                        if re.search(signal.implementation, line, re.IGNORECASE)
                        else []
                    )
                else:
                    kinds = signal.document_kinds(line)
                for kind in kinds:
                    bucket = (signal.key, kind)
                    counts[bucket] = counts.get(bucket, 0) + 1
                    if counts[bucket] <= REF_LIMIT:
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
    candidates, review = assess_signals(signals)
    return {
        "surface": surface,
        "materials": materials,
        "candidates": candidates,
        "review": review,
        "incidental": incidental,
        "gaps": gaps,
    }


def assess_signals(signals):
    candidates, review = [], []
    for signal in SIGNALS:
        evidence = signals[signal.key]
        document = [ref for ref in evidence if ref["kind"] != "current-implementation"]
        kinds = {ref["kind"] for ref in document}
        has_support = "documented-intent" in kinds
        if "documented-opposition" in kinds:
            review.append(
                {
                    "key": signal.key,
                    "status": "conflict" if has_support else "opposed",
                    "evidence": document,
                }
            )
            continue
        if "documented-uncertainty" in kinds:
            review.append(
                {
                    "key": signal.key,
                    "status": "uncertain",
                    "evidence": [
                        ref
                        for ref in document
                        if ref["kind"] == "documented-uncertainty"
                    ],
                }
            )
            if not has_support:
                continue
        supporting = [
            ref for ref in evidence if ref["kind"] != "documented-uncertainty"
        ]
        if supporting:
            candidates.append(signal.candidate(supporting))
    return candidates, review
