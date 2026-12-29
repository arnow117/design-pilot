"""Bounded, read-only input for the repository and the release library."""

import os
import re
import stat
from contextlib import ExitStack
from pathlib import Path
from unicodedata import category

import yaml
from yaml.events import AliasEvent

TEXT_LIMIT = 256 * 1024
SENSITIVE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"sk-(?:proj-)?[\w-]{20,}|(?:AKIA|ASIA)[A-Z0-9]{16}|xox[baprs]-[\w-]{12,})\b|"
    r"\b(?:bearer\s+[\w./+=-]{12,}|https?://[^\s/:]+:[^\s/@]+@)|"
    r"""["']?\b(?:api[_-]?key|(?:access|auth|refresh)[_-]?token|"""
    r"""client[_-]?secret|password|passwd|secret|token)\b["']?\s*[:=]\s*\S|"""
    r"(?:密码|凭据|密钥)\s*[:：=]\s*\S",
    re.IGNORECASE,
)


class InputError(Exception):
    """An input was rejected without attaching its contents."""


class MissingFile(InputError):
    """A permitted path does not exist."""


def relative_parts(path, label):
    parts = path.split("/")
    if (
        len(path) > 512
        or len(parts) > 32
        or any(
            not part
            or part in {".", ".."}
            or part != part.strip()
            or not all(char.isalnum() or char in " ._@-" for char in part)
            for part in parts
        )
        or any(part.casefold() == ".git" for part in parts)
        or SENSITIVE.search(path)
    ):
        raise InputError(
            f"{label}：请提供范围内的相对路径，不使用链接、绝对路径或上级路径。"
        )
    return parts


def open_root(root, label):
    try:
        return os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        raise InputError(f"{label}：无法打开指定根目录或根目录是链接。") from None


def read_file(root, path, label, *, limit=TEXT_LIMIT):
    parts = relative_parts(path, label)
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    file_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with ExitStack() as resources:
        # The caller designates the root; every path below it is opened by descriptor.
        directory = open_root(root, label)
        resources.callback(os.close, directory)
        try:
            for part in parts[:-1]:
                directory = os.open(part, directory_flags, dir_fd=directory)
                resources.callback(os.close, directory)
            meta = os.stat(parts[-1], dir_fd=directory, follow_symlinks=False)
            if not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1:
                raise InputError(f"{label}：仅接受无链接的常规文件。")
            descriptor = os.open(parts[-1], file_flags, dir_fd=directory)
            resources.callback(os.close, descriptor)
            actual = os.fstat(descriptor)
            if (
                not stat.S_ISREG(actual.st_mode)
                or actual.st_nlink != 1
                or (actual.st_dev, actual.st_ino) != (meta.st_dev, meta.st_ino)
            ):
                raise InputError(f"{label}：文件身份或类型已改变。")
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                return bounded_read(stream, label, limit)
        except FileNotFoundError:
            raise MissingFile(f"{label}：文件不存在。") from None
        except OSError:
            raise InputError(
                f"{label}：无法读取范围内文件；检查链接、权限或文件类型。"
            ) from None


def bounded_read(stream, label, limit=TEXT_LIMIT):
    data = stream.read(limit + 1)
    if len(data) > limit:
        raise InputError(f"{label}：文件超过大小限制。")
    return data


def decode_text(data, label):
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        raise InputError(f"{label}：内容需要严格 UTF-8。") from None


class StrictLoader(yaml.SafeLoader):
    def __init__(self, stream):
        super().__init__(stream)
        self.depth = 0

    def compose_node(self, parent, index):
        event = self.peek_event()
        self.depth += 1
        try:
            if (
                isinstance(event, AliasEvent)
                or getattr(event, "anchor", None)
                or self.depth > 24
            ):
                raise yaml.YAMLError("unsupported YAML structure")
            return super().compose_node(parent, index)
        finally:
            self.depth -= 1

    def construct_mapping(self, node, deep=False):
        mapping = {}
        for key_node, value_node in node.value:
            if key_node.tag != "tag:yaml.org,2002:str":
                raise InputError(
                    f"YAML 第 {key_node.start_mark.line + 1} 行：字段名须为普通文本。"
                )
            key = self.construct_object(key_node, deep=deep)
            if (
                not isinstance(key, str)
                or len(key) > 160
                or any(category(char).startswith("C") for char in key)
            ):
                raise InputError(
                    f"YAML 第 {key_node.start_mark.line + 1} 行：字段名须为普通文本。"
                )
            if key in mapping:
                raise InputError(
                    f"YAML 第 {key_node.start_mark.line + 1} 行：存在重复键。"
                )
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


def read_yaml(data, label):
    try:
        return yaml.load(decode_text(data, label), Loader=StrictLoader)
    except InputError as error:
        if str(error).startswith("YAML "):
            raise InputError(f"{label}：{error}") from None
        raise
    # SafeLoader constructors can also raise standard exceptions for malformed tags.
    except (
        yaml.YAMLError,
        ValueError,
        TypeError,
        LookupError,
        AttributeError,
        OverflowError,
        RecursionError,
    ) as error:
        mark = getattr(error, "problem_mark", None)
        line = f"第 {mark.line + 1} 行" if mark is not None else ""
        raise InputError(
            f"{label}：YAML {line}无法解析或使用了不支持的结构。"
        ) from None


def evidence_path(path, label, suffixes):
    parts = relative_parts(path, label)
    if (
        any(
            part.startswith(".")
            or re.search(
                r"(?:^|[._ -])(?:env|config|configuration|settings|credentials?|secrets?|"
                r"passwords?|private|tokens?|auth|keys?|passwd|id_rsa|id_ed25519)(?:$|[._ -])",
                part,
                flags=re.IGNORECASE,
            )
            for part in parts
        )
        or Path(parts[-1]).suffix.lower() not in suffixes
    ):
        raise InputError(f"{label}：仅接受指定角色的公开设计证据文件类型。")
    return path
