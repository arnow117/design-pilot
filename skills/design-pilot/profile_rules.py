"""Validate, resolve, explain, and compare local Design Pilot rules."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from unicodedata import category

from safe_input import SENSITIVE, InputError, MissingFile, read_file, read_yaml

KINDS = ("product", "brand", "platform", "aesthetic")
ROLES = {"primary", "challenger", "explorer"}
OVERLAY = {"preferences", "lenses"}
DEFAULT_CONFIG = ".design-pilot/config.yaml"
SLUG = r"[a-z][a-z0-9]*(?:[-_][a-z0-9]+)*"
VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
REFERENCE = rf"({SLUG})@({VERSION})"
SURFACE = r"[A-Za-z0-9][A-Za-z0-9_-]*(?:[./][A-Za-z0-9][A-Za-z0-9_-]*)*"


def named(value, pattern, label):
    if (
        not isinstance(value, str)
        or len(value) > 128
        or not re.fullmatch(pattern, value, flags=re.ASCII)
        or SENSITIVE.search(value)
    ):
        raise InputError(f"{label}：标识不符合格式或类型归属。")
    return value


def pinned(value, label):
    try:
        return named(value, REFERENCE, label)
    except InputError:
        raise InputError(f"{label}：需要 id@主.次.补丁 固定版本。") from None


def text_field(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 1000:
        raise InputError(f"{label}：需要非空设计说明文本（最多 1000 字符）。")
    if any(category(char).startswith("C") for char in value):
        raise InputError(f"{label}：含有不支持的字符。")
    if SENSITIVE.search(value):
        raise InputError(f"{label}：字段中疑似包含敏感数据。")
    return value


def fields(data, label, allowed=None, required=()):
    if not isinstance(data, dict):
        raise InputError(f"{label}：需要映射。")
    if allowed is not None:
        unexpected = data.keys() - allowed
        if unexpected:
            known = unexpected & {
                "schema",
                "extends",
                "profiles",
                "preferences",
                "surfaces",
                "lenses",
                "kind",
                "id",
                "version",
                "intent",
            }
            suffix = f"（{', '.join(sorted(known))}）" if known else ""
            raise InputError(f"{label}：存在未知字段或当前格式不允许的字段{suffix}。")
    missing = set(required) - data.keys()
    if missing:
        raise InputError(f"{label}：缺少字段 {', '.join(sorted(missing))}。")
    return data


def preference_key(value, schema, label):
    pattern = SLUG if schema == 1 else rf"(?:{'|'.join(KINDS)})\.{SLUG}"
    return named(value, pattern, label)


def parse_overlay(data, schema, label, *, allow_lenses=True):
    for key, value in fields(
        data.get("preferences", {}), f"{label}.preferences"
    ).items():
        preference_key(key, schema, f"{label}.preferences")
        location = f"{label}.preferences.{key}"
        if value is not None:
            fields(
                value, location, {"prefer", "why", "check"}, {"prefer", "why", "check"}
            )
            for field, content in value.items():
                text_field(content, f"{location}.{field}")
    if "lenses" in data and not allow_lenses:
        raise InputError(f"{label}.lenses：共享角色由 Product 提供。")
    for role, value in fields(data.get("lenses", {}), f"{label}.lenses", ROLES).items():
        if value is not None:
            named(value, SLUG, f"{label}.lenses.{role}")
    return {key: data.get(key, {}) for key in sorted(OVERLAY)}


def read_config(repo, path, *, optional=False):
    try:
        raw = read_file(repo, path, "配置 config.yaml" if optional else "候选配置")
    except MissingFile:
        if optional:
            return None
        raise
    label = f"配置 {path}"
    data = fields(read_yaml(raw, label), label, required={"schema"})
    schema = data["schema"]
    if type(schema) is not int or schema not in (1, 2):
        raise InputError(f"{label}.schema：只支持整数 1 或 2。")
    fields(
        data,
        label,
        OVERLAY | {"schema", "surfaces", "extends" if schema == 1 else "profiles"},
    )
    references = {}
    if schema == 1 and "extends" in data:
        references["legacy"] = pinned(data["extends"], f"{label}.extends")
    if schema == 2:
        profiles = fields(data.get("profiles", {}), f"{label}.profiles", set(KINDS))
        for kind in KINDS:
            if kind in profiles:
                reference = pinned(profiles[kind], f"{label}.profiles.{kind}")
                if reference in references.values():
                    raise InputError(f"{label}.profiles.{kind}：固定版本引用重复。")
                references[kind] = reference
    overlays = {}
    for name, item in fields(data.get("surfaces", {}), f"{label}.surfaces").items():
        named(name, SURFACE, f"{label}.surfaces")
        location = f"{label}.surfaces.{name}"
        overlays[name] = parse_overlay(
            fields(item, location, OVERLAY), schema, location
        )
    return schema, references, parse_overlay(data, schema, label), overlays


@dataclass
class Library:
    root: Path
    index: dict | None = None

    def load(self, reference, kind):
        label = f"资料 {reference}"
        if self.index is None:
            try:
                raw = read_file(self.root, "index.yaml", "资料索引")
                manifest = fields(
                    read_yaml(raw, "资料索引"),
                    "资料索引",
                    {"schema", "releases"},
                    {"schema", "releases"},
                )
                if type(manifest["schema"]) is not int or manifest["schema"] != 1:
                    raise InputError("资料索引.schema：只支持整数 1。")
                index = fields(manifest["releases"], "资料索引.releases")
                for key, digest in index.items():
                    pinned(key, "资料索引.releases")
                    named(
                        digest, r"[0-9a-f]{64}", f"资料索引.releases.{key}（SHA-256）"
                    )
                self.index = index
            except InputError as error:
                raise InputError(f"{label}：{error}") from None
        if reference not in self.index:
            raise InputError(f"{label}：固定版本未登记。")
        slug, version = reference.split("@")
        path = f"{slug}/{version}.yaml"
        raw = read_file(self.root, path, label)
        digest = hashlib.sha256(raw).hexdigest()
        if digest != self.index[reference]:
            raise InputError(f"{label}：SHA-256 摘要与索引不符。")
        identity = {"id", "version", "schema" if kind == "legacy" else "kind"}
        allowed = identity | OVERLAY
        if kind == "legacy":
            allowed.add("intent")
        data = fields(read_yaml(raw, label), label, allowed, identity)
        if data["id"] != slug:
            raise InputError(f"{label}.id：与引用不匹配。")
        if data["version"] != version:
            raise InputError(f"{label}.version：与引用不匹配。")
        if kind == "legacy":
            if type(data["schema"]) is not int or data["schema"] != 1:
                raise InputError(f"{label}.schema：单继承要求 schema 1 共享资料。")
        elif data["kind"] != kind:
            raise InputError(f"{label}.kind：预期类型 {kind}。")
        overlay = parse_overlay(
            data, 1, label, allow_lenses=kind in {"legacy", "product"}
        )
        if kind != "legacy":
            overlay["preferences"] = {
                f"{kind}.{key}": value for key, value in overlay["preferences"].items()
            }
        meta = {"ref": reference, "kind": kind, "path": path, "sha256": digest}
        if "intent" in data:
            meta["intent"] = text_field(data["intent"], f"{label}.intent")
        return meta, overlay


def apply_layer(slots, overlay, origin):
    for section, values in overlay.items():
        for key, value in values.items():
            slot = slots[section].setdefault(key, {"chain": []})
            slot["chain"].append({"origin": origin, "value": value})
            slot.update(
                effective=value,
                origin=origin,
                state="released" if value is None else "selected",
            )


def resolve(repo, path, library, surface, override=None, *, optional=False):
    if surface is not None:
        named(surface, SURFACE, "surface")
    slots = {"preferences": {}, "lenses": {}}
    config = read_config(repo, path, optional=optional)
    if config is None and override is not None:
        raise InputError("当次覆盖：需要 Repo 配置以确定 schema。")
    schema, references, overlay, surfaces = config or (None, {}, {}, {})
    releases = {}
    for kind, reference in references.items():
        meta, shared = library.load(reference, kind)
        releases[kind] = meta
        apply_layer(slots, shared, {"layer": "shared", **meta})
    apply_layer(slots, overlay, {"layer": "repo", "path": path})
    surface_status = "unspecified"
    if surface is not None:
        surface_status = "matched" if surface in surfaces else "unknown"
        if surface in surfaces:
            apply_layer(
                slots,
                surfaces[surface],
                {"layer": "surface", "path": path, "surface": surface},
            )
    if override is not None:
        label, raw = override
        task = parse_overlay(
            fields(read_yaml(raw, label), label, OVERLAY), schema, label
        )
        apply_layer(slots, task, {"layer": "task", "path": label})
    return {
        "status": "configured" if config is not None else "unconfigured",
        "schema": schema,
        "config": path if config is not None else None,
        "surface": {"requested": surface, "status": surface_status},
        "releases": releases,
        **slots,
    }


def explain(result, key):
    section = "lenses" if key.startswith("lenses.") else "preferences"
    if section == "lenses":
        key = named(
            key.removeprefix("lenses."), r"(?:primary|challenger|explorer)", "lenses"
        )
    else:
        # With no schema, either spelling may be queried; it has no configured slot.
        schema = result["schema"] or (2 if "." in key else 1)
        preference_key(key, schema, "preferences")
    slot = result[section].get(
        key, {"state": "unset", "effective": None, "origin": None, "chain": []}
    )
    return {**result, "preferences": {}, "lenses": {}, section: {key: slot}}


def source_signature(slot):
    return [
        {
            key: value
            for key, value in entry["origin"].items()
            if key not in {"path", "intent"}
        }
        for entry in slot.get("chain", [])
    ]


def compare_slots(before, after):
    diff = {"effective": [], "source_only": [], "shadowed": []}
    for key in sorted(before.keys() | after.keys()):
        old, new = before.get(key, {}), after.get(key, {})
        entry = {"key": key, "before": old or None, "after": new or None}
        if (old.get("state"), old.get("effective")) != (
            new.get("state"),
            new.get("effective"),
        ):
            diff["effective"].append(entry)
            continue
        old_values = {item["origin"]["layer"]: item["value"] for item in old["chain"]}
        new_values = {item["origin"]["layer"]: item["value"] for item in new["chain"]}
        hidden_layers = {
            item["origin"]["layer"] for item in old["chain"][:-1] + new["chain"][:-1]
        }
        absent = object()
        layers = sorted(
            layer
            for layer in hidden_layers
            if old_values.get(layer, absent) != new_values.get(layer, absent)
        )
        if layers:
            diff["shadowed"].append({**entry, "changed_layers": layers})
        elif source_signature(old) != source_signature(new):
            diff["source_only"].append(entry)
    return diff


def compare(before, after):
    sections = ("preferences", "lenses")
    return {
        "before": {key: value for key, value in before.items() if key not in sections},
        "after": {key: value for key, value in after.items() if key not in sections},
        "differences": {
            section: compare_slots(before[section], after[section])
            for section in sections
        },
    }
