from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_PACKAGES_FILE = "cleartext.packages.toml"
TOOLCHAIN_PATTERN = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:[A-Za-z0-9.-]+)?$")
ALLOWED_PRECEDENCE = {
    "local",
    "explicit_namespace",
    "project_dictionary",
    "third_party",
    "first_party",
    "core_stdlib",
}
ALLOWED_DICTIONARY_KINDS = {"personal", "third_party", "first_party"}
ALLOWED_POLICY_VALUES = {"error"}


@dataclass(frozen=True)
class ResolverConfig:
    precedence: tuple[str, ...]
    ambiguity_policy: str
    undefined_policy: str


@dataclass(frozen=True)
class DictionaryRef:
    name: str
    namespace: str
    kind: str
    path: Path


@dataclass(frozen=True)
class PackagesConfig:
    schema_version: str
    resolver: ResolverConfig
    project_dictionary_path: Path | None
    dictionaries: tuple[DictionaryRef, ...]
    source_path: Path
    toolchain: str | None = None
    strict_needs: bool = False


@dataclass(frozen=True)
class DictionaryAlias:
    source_name: str
    target_name: str
    namespace: str
    step: str
    dictionary_name: str
    source_path: Path


def default_packages_path(cwd: Path | None = None) -> Path:
    return (cwd or Path.cwd()) / DEFAULT_PACKAGES_FILE


def load_packages_config(
    path: Path | None = None,
    cwd: Path | None = None,
) -> PackagesConfig | None:
    source_path = path or default_packages_path(cwd)
    source_path = source_path.resolve(strict=False)
    if not source_path.exists():
        return None
    data = tomllib.loads(source_path.read_text(encoding="utf-8"))
    return _parse_packages_config(data, source_path=source_path)


def serialize_packages_config(config: PackagesConfig) -> dict[str, Any]:
    return {
        "schema_version": config.schema_version,
        "resolver": {
            "precedence": list(config.resolver.precedence),
            "ambiguity_policy": config.resolver.ambiguity_policy,
            "undefined_policy": config.resolver.undefined_policy,
        },
        "project_dictionary_path": (
            str(config.project_dictionary_path)
            if config.project_dictionary_path is not None
            else None
        ),
        "dictionaries": [
            {
                "name": item.name,
                "namespace": item.namespace,
                "kind": item.kind,
                "path": str(item.path),
            }
            for item in config.dictionaries
        ],
        "source_path": str(config.source_path),
        "toolchain": config.toolchain,
        "strict_needs": config.strict_needs,
    }


def load_packages_aliases(config: PackagesConfig) -> dict[str, tuple[DictionaryAlias, ...]]:
    aliases_by_step: dict[str, list[DictionaryAlias]] = {
        "project_dictionary": [],
        "third_party": [],
        "first_party": [],
    }
    if config.project_dictionary_path is not None and config.project_dictionary_path.exists():
        aliases_by_step["project_dictionary"].extend(
            _load_alias_entries(
                path=config.project_dictionary_path,
                dictionary_name="project_dictionary",
                step="project_dictionary",
            )
        )
    for dictionary in config.dictionaries:
        if dictionary.kind == "third_party":
            step = "third_party"
        else:
            step = "first_party"
        if not dictionary.path.exists():
            continue
        aliases_by_step[step].extend(
            _load_alias_entries(
                path=dictionary.path,
                dictionary_name=dictionary.name,
                step=step,
            )
        )
    return {step: tuple(entries) for step, entries in aliases_by_step.items()}


def _parse_packages_config(data: dict[str, Any], *, source_path: Path) -> PackagesConfig:
    if not isinstance(data, dict):
        raise ValueError("Top-level packages file must be a table.")

    schema_version = _require_string(data, "schema_version")

    resolver_raw = data.get("resolver")
    if not isinstance(resolver_raw, dict):
        raise ValueError("`resolver` must be a table.")

    precedence_raw = resolver_raw.get("precedence")
    if not isinstance(precedence_raw, list) or any(
        not isinstance(item, str) for item in precedence_raw
    ):
        raise ValueError("`resolver.precedence` must be an array of strings.")
    if not precedence_raw:
        raise ValueError("`resolver.precedence` must contain at least one entry.")
    precedence = tuple(item.strip() for item in precedence_raw)
    if any(not item for item in precedence):
        raise ValueError("`resolver.precedence` entries must be non-empty strings.")
    invalid_precedence = [item for item in precedence if item not in ALLOWED_PRECEDENCE]
    if invalid_precedence:
        raise ValueError(
            "`resolver.precedence` contains invalid entries: "
            + ", ".join(sorted(set(invalid_precedence)))
            + "."
        )
    if len(set(precedence)) != len(precedence):
        raise ValueError("`resolver.precedence` entries must be unique.")

    ambiguity_policy = _require_string(resolver_raw, "ambiguity_policy")
    undefined_policy = _require_string(resolver_raw, "undefined_policy")
    if ambiguity_policy not in ALLOWED_POLICY_VALUES:
        raise ValueError("`resolver.ambiguity_policy` must be `error`.")
    if undefined_policy not in ALLOWED_POLICY_VALUES:
        raise ValueError("`resolver.undefined_policy` must be `error`.")

    project_dictionary_path = _parse_project_dictionary_path(data, source_path.parent)
    dictionaries = _parse_dictionaries(data, source_path.parent)
    toolchain = _parse_toolchain(data)
    strict_needs = data.get("strict_needs", False)
    if not isinstance(strict_needs, bool):
        raise ValueError("`strict_needs` must be a boolean.")

    return PackagesConfig(
        schema_version=schema_version,
        resolver=ResolverConfig(
            precedence=precedence,
            ambiguity_policy=ambiguity_policy,
            undefined_policy=undefined_policy,
        ),
        project_dictionary_path=project_dictionary_path,
        dictionaries=dictionaries,
        source_path=source_path,
        toolchain=toolchain,
        strict_needs=strict_needs,
    )


def _parse_toolchain(data: dict[str, Any]) -> str | None:
    value = data.get("toolchain")
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError("`toolchain` must be a non-empty version string.")
    toolchain = value.strip()
    if toolchain.startswith("v"):
        toolchain = toolchain[1:]
    if not TOOLCHAIN_PATTERN.match(toolchain):
        raise ValueError(f"`toolchain` is not a valid version: {value!r}.")
    return toolchain


def _parse_project_dictionary_path(data: dict[str, Any], base_dir: Path) -> Path | None:
    project_dictionary_raw = data.get("project_dictionary")
    if project_dictionary_raw is None:
        return None
    if not isinstance(project_dictionary_raw, dict):
        raise ValueError("`project_dictionary` must be a table.")
    dictionary_path = _require_string(project_dictionary_raw, "path")
    return _resolve_relative_path(base_dir, dictionary_path)


def _parse_dictionaries(data: dict[str, Any], base_dir: Path) -> tuple[DictionaryRef, ...]:
    raw_items = data.get("dictionary", [])
    if not isinstance(raw_items, list):
        raise ValueError("`dictionary` must be an array of tables.")
    dictionaries: list[DictionaryRef] = []
    names_seen: set[str] = set()
    namespaces_seen: set[str] = set()
    for item in raw_items:
        if not isinstance(item, dict):
            raise ValueError("Each `dictionary` item must be a table.")
        name = _require_string(item, "name")
        namespace = _require_string(item, "namespace")
        kind = _require_string(item, "kind")
        if kind not in ALLOWED_DICTIONARY_KINDS:
            raise ValueError(
                "`dictionary.kind` must be one of: "
                + ", ".join(sorted(ALLOWED_DICTIONARY_KINDS))
                + "."
            )
        path_value = _require_string(item, "path")
        if name in names_seen:
            raise ValueError(f"Duplicate dictionary name `{name}`.")
        if namespace in namespaces_seen:
            raise ValueError(f"Duplicate dictionary namespace `{namespace}`.")
        names_seen.add(name)
        namespaces_seen.add(namespace)
        dictionaries.append(
            DictionaryRef(
                name=name,
                namespace=namespace,
                kind=kind,
                path=_resolve_relative_path(base_dir, path_value),
            )
        )
    return tuple(dictionaries)


def _resolve_relative_path(base_dir: Path, value: str) -> Path:
    candidate = Path(value)
    if candidate.is_absolute():
        return candidate.resolve(strict=False)
    return (base_dir / candidate).resolve(strict=False)


def _load_alias_entries(path: Path, dictionary_name: str, step: str) -> list[DictionaryAlias]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Dictionary file `{path}` must be a table.")
    entries_raw = data.get("entry", [])
    if not isinstance(entries_raw, list):
        raise ValueError(f"Dictionary file `{path}` must declare [[entry]] items.")
    aliases: list[DictionaryAlias] = []
    for entry in entries_raw:
        if not isinstance(entry, dict):
            raise ValueError(f"Dictionary file `{path}` has a non-table entry.")
        source_name = _require_string(entry, "source_name")
        target_name = _require_string(entry, "target_name")
        namespace = _require_string_optional(entry, "namespace")
        aliases.append(
            DictionaryAlias(
                source_name=source_name,
                target_name=target_name,
                namespace=namespace,
                step=step,
                dictionary_name=dictionary_name,
                source_path=path,
            )
        )
    return aliases


def _require_string(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"`{key}` must be a non-empty string.")
    return value.strip()


def _require_string_optional(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError(f"`{key}` must be a string.")
    return value.strip()
