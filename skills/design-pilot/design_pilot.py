"""Offline command-line entry point for Design Pilot."""

import argparse
import json
import os
import sys
from pathlib import Path

from extraction import extract
from profile_rules import DEFAULT_CONFIG, Library, compare, explain, resolve
from safe_input import InputError, bounded_read, open_root, read_file

PACKAGE = Path(__file__).resolve().parent


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse diagnostics can contain raw, user-supplied arguments.
        self.exit(2, "design-pilot：参数无效或缺失，请查看对应子命令的 --help。\n")


def parser():
    root = Parser(prog="design-pilot", description="本地设计证据与固定版本 Profile")
    commands = root.add_subparsers(dest="command", required=True)
    evidence = commands.add_parser("extract", help="登记显式证据与设计规则候选")
    evidence.add_argument("--repo", required=True, type=Path, help="显式仓库根目录")
    evidence.add_argument("--surface", help="材料适用的精确 surface")
    for option, help_text in (
        ("product", "产品约定文本"),
        ("design", "设计约定文本"),
        ("ui", "静态界面文件"),
        ("render", "提供的截图文件，仅登记"),
    ):
        evidence.add_argument(
            f"--{option}",
            action="append",
            default=[],
            help=f"{help_text}，相对路径，可重复",
        )
    profile = commands.add_parser("profile", help="查看、解释、检查或比较生效资料")
    actions = profile.add_subparsers(dest="action", required=True)
    for action, description in (
        ("inspect", "列出生效规则和来源链"),
        ("explain", "解释一个偏好键或 lenses.<角色>"),
        ("check", "检查结构与解析范围"),
        ("diff", "比较两个显式候选配置"),
    ):
        command = actions.add_parser(action, help=description)
        command.add_argument("--repo", required=True, type=Path, help="显式仓库根目录")
        command.add_argument("--surface", help="精确 surface；缺失时使用 Repo 层")
        command.add_argument(
            "--library",
            type=Path,
            default=PACKAGE / "library",
            help="带固定版本索引的本地资料根",
        )
        command.add_argument(
            "--override", help="当次非私人覆盖 YAML；仓内相对路径或 -（stdin）"
        )
        if action == "explain":
            command.add_argument("key", help="偏好键或 lenses.<角色>")
        if action == "diff":
            command.add_argument(
                "--before", required=True, help="基准配置的仓内相对路径"
            )
            command.add_argument(
                "--after", required=True, help="候选配置的仓内相对路径"
            )
    return root


def require_yaml_path(path, label):
    if Path(path).suffix.lower() not in {".yaml", ".yml"}:
        raise InputError(f"{label}：需要显式的 .yaml 或 .yml 路径。")


def profile_command(args):
    library = Library(args.library)
    override = None
    if args.override == "-":
        override = ("stdin", bounded_read(sys.stdin.buffer, "当次覆盖 stdin"))
    elif args.override is not None:
        require_yaml_path(args.override, "当次覆盖")
        raw = read_file(args.repo, args.override, "当次覆盖")
        override = (args.override, raw)
    if args.action == "diff":
        require_yaml_path(args.before, "基准配置")
        require_yaml_path(args.after, "候选配置")
        before = resolve(args.repo, args.before, library, args.surface, override)
        after = resolve(args.repo, args.after, library, args.surface, override)
        return compare(before, after)
    result = resolve(
        args.repo, DEFAULT_CONFIG, library, args.surface, override, optional=True
    )
    if args.action == "explain":
        return explain(result, args.key)
    if args.action == "check":
        status = "valid" if result["status"] == "configured" else "unconfigured"
        message = (
            "已完成结构与解析检查；布局、操作与可访问性需另行复验。"
            if status == "valid"
            else "未配置 Profile；使用项目既有约定。"
        )
        return {
            **result,
            "status": status,
            "check_scope": "structure-and-resolution",
            "message": message,
        }
    return result


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        os.close(open_root(args.repo, "Repo"))
        if args.command == "extract":
            evidence = {
                role: getattr(args, role)
                for role in ("product", "design", "ui", "render")
            }
            report = extract(args.repo, evidence, args.surface)
        else:
            report = profile_command(args)
    except InputError as error:
        print(f"design-pilot：{error}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
