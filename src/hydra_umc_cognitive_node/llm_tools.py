# =============================================================================
# HYDRA-UMC-COGNITIVE-NODE - src/hydra_umc_cognitive_node/llm_tools.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The tools a language model may ask for: a short list of HIGH-level actions, and every call checked here, on the server.

A language model that can call a tool is a language model that can be talked into calling it. The schema it is shown (names, enums,
minimum and maximum) is advice; the check here is the rule. A call is accepted only when:

- the tool is on the list of the configuration file (a tool that is not listed does not exist);
- the arguments are exactly the ones the tool declares, no more, no fewer (an optional argument may be left out);
- every argument has its declared type (a boolean is not a number, a number is finite) and sits inside its declared limits: an
  enumeration, a minimum and a maximum, or a short text of an allowed shape. A free text without a shape is not a possible argument.

The answer of the check is the call as it was understood (`accepted`), or the reason it was refused as a stable code. Nothing here
carries out the call: the caller decides what an accepted call does, and a person still confirms what moves hardware (`autonomy.py`).

Every tool has a category: `read` (it only looks) or `propose` (it asks for something, and whoever runs the loop must not carry it out
without a person). A tool that declares none is `propose`, so only what the operator wrote down as reading counts as reading; the
category travels with the answer of the check.

As a second net against a mistake in the file, a name that stands for raw motion or raw bus access (`gcode`, `can_frame`, `register`,
`jog`, `servo`, `gpio`, `shell`, `flash`, `firmware`, ...) is refused when the file is read. The configuration may add words to that list,
never remove one. A list of words cannot catch every name (`move_arm`, `unlock_door`): what keeps a model away from the machine is that
the caller executes nothing of category `propose` on its own.

The route exists only when `HYDRA_UMC_COGNITIVE_NODE_TOOLS_CONFIG` names a file with `"enabled": true` (off by default). Every limit,
name and description is in that file, none in the code.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from hydra_umc_cognitive_node.finite import is_finite

TOOLS_CONFIG_ENV = "HYDRA_UMC_COGNITIVE_NODE_TOOLS_CONFIG"
TYPES = ("string", "integer", "number", "boolean")
MAX_TOOLS = 64
MAX_ARGUMENTS = 16
MAX_ENUM = 64
MAX_TEXT = 128
MAX_BODY_ARGUMENTS_BYTES = 4096
# Parts of a name that stand for raw motion or raw access to a bus, a register or the shell: never a tool a model may call.
LOW_LEVEL_PARTS = (
    "raw", "gcode", "g_code", "can_frame", "canframe", "register", "firmware", "flash", "shell", "exec", "eval", "sudo", "gpio", "pwm", "servo", "jog",
    "set_joint", "write_", "estop_release", "release_stop", "bootloader", "spi_", "i2c_", "serial",
)
_NAME = re.compile(r"^[a-z][a-z0-9_]{0,47}$")
_ARGUMENT = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
CATEGORIES = ("read", "propose")
DEFAULT_CATEGORY = "propose"
_TOOL_KEYS = {"description", "arguments", "category"}
_ARGUMENT_KEYS = {"type", "required", "enum", "min", "max", "pattern", "max_length"}
_CONFIG_KEYS = {"enabled", "tools", "extra_low_level_parts"}


class ToolsConfigError(ValueError):
    """The tools file cannot be used."""


@dataclass(frozen=True)
class ArgumentSpec:
    type: str
    required: bool = True
    enum: tuple[Any, ...] | None = None
    minimum: float | None = None
    maximum: float | None = None
    pattern: re.Pattern[str] | None = None
    max_length: int = 0


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    arguments: dict[str, ArgumentSpec] = field(default_factory=dict)
    category: str = DEFAULT_CATEGORY


@dataclass(frozen=True)
class ToolsConfig:
    enabled: bool = False
    tools: dict[str, ToolSpec] = field(default_factory=dict)
    low_level_parts: tuple[str, ...] = LOW_LEVEL_PARTS


def _number(value: object, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not is_finite(value):
        raise ToolsConfigError(f"{what} must be a finite number")
    return float(value)


def _parse_argument(tool: str, name: str, raw: object) -> ArgumentSpec:
    where = f"{tool}.{name}"
    if not _ARGUMENT.match(name):
        raise ToolsConfigError(f"{where}: not a usable argument name")
    if not isinstance(raw, dict) or set(raw) - _ARGUMENT_KEYS or raw.get("type") not in TYPES:
        raise ToolsConfigError(f"{where}: an argument is an object with a type ({', '.join(TYPES)}) and only {', '.join(sorted(_ARGUMENT_KEYS))}")
    kind = raw["type"]
    required = raw.get("required", True)
    if not isinstance(required, bool):
        raise ToolsConfigError(f"{where}.required must be true or false")
    enum = raw.get("enum")
    if enum is not None:
        if not isinstance(enum, list) or not 1 <= len(enum) <= MAX_ENUM or len(set(map(repr, enum))) != len(enum):
            raise ToolsConfigError(f"{where}.enum must be a list of 1 to {MAX_ENUM} distinct values")
        if kind == "boolean" or any(not _fits_type(item, kind) for item in enum):
            raise ToolsConfigError(f"{where}.enum holds a value that is not of the type {kind}")
    minimum = maximum = None
    pattern = None
    max_length = 0
    if kind in ("integer", "number"):
        if enum is None:
            if "min" not in raw or "max" not in raw:
                raise ToolsConfigError(f"{where}: a number needs an enum, or both min and max")
            minimum, maximum = _number(raw["min"], f"{where}.min"), _number(raw["max"], f"{where}.max")
            if minimum > maximum:
                raise ToolsConfigError(f"{where}: min is above max")
    elif kind == "string":
        if enum is None:
            text = raw.get("pattern")
            max_length = raw.get("max_length", 32)
            if not isinstance(text, str) or not text or isinstance(max_length, bool) or not isinstance(max_length, int) or not 1 <= max_length <= MAX_TEXT:
                raise ToolsConfigError(f"{where}: a text needs an enum, or a pattern and a max_length from 1 to {MAX_TEXT}")
            try:
                pattern = re.compile(text)
            except re.error as error:
                raise ToolsConfigError(f"{where}.pattern is not a regular expression") from error
    if kind == "boolean" and ({"enum", "min", "max", "pattern", "max_length"} & set(raw)):
        raise ToolsConfigError(f"{where}: a boolean has no limits to declare")
    values = tuple(_normal(item, kind) for item in enum) if enum is not None else None
    return ArgumentSpec(kind, required, values, minimum, maximum, pattern, max_length)


def parse_tools_config(raw: object) -> ToolsConfig:
    if not isinstance(raw, dict) or set(raw) - _CONFIG_KEYS:
        raise ToolsConfigError(f"the file is an object with only {', '.join(sorted(_CONFIG_KEYS))}")
    enabled = raw.get("enabled", False)
    if not isinstance(enabled, bool):
        raise ToolsConfigError("enabled must be true or false")
    extra = raw.get("extra_low_level_parts", [])
    if not isinstance(extra, list) or any(not isinstance(item, str) or not item.strip() for item in extra):
        raise ToolsConfigError("extra_low_level_parts must be a list of words")
    parts = LOW_LEVEL_PARTS + tuple(item.strip().lower() for item in extra)
    tools_raw = raw.get("tools", {})
    if not isinstance(tools_raw, dict) or len(tools_raw) > MAX_TOOLS:
        raise ToolsConfigError(f"tools is an object with at most {MAX_TOOLS} tools")
    tools: dict[str, ToolSpec] = {}
    for name, spec in tools_raw.items():
        if not isinstance(name, str) or not _NAME.match(name):
            raise ToolsConfigError(f"{name!r} is not a usable tool name (lower case letters, digits and underscores)")
        hit = next((part for part in parts if part in name), None)
        if hit is not None:
            raise ToolsConfigError(f"{name}: the name stands for a low-level action ({hit}); only high-level tools can be declared")
        if not isinstance(spec, dict) or set(spec) - _TOOL_KEYS or not isinstance(spec.get("description"), str) or not spec["description"].strip():
            raise ToolsConfigError(f"{name}: a tool is an object with a description and arguments")
        arguments_raw = spec.get("arguments", {})
        if not isinstance(arguments_raw, dict) or len(arguments_raw) > MAX_ARGUMENTS:
            raise ToolsConfigError(f"{name}.arguments is an object with at most {MAX_ARGUMENTS} arguments")
        category = spec.get("category", DEFAULT_CATEGORY)
        if category not in CATEGORIES:
            raise ToolsConfigError(f"{name}.category must be one of {', '.join(CATEGORIES)}")
        tools[name] = ToolSpec(name, spec["description"].strip(), {arg: _parse_argument(name, arg, body) for arg, body in arguments_raw.items()}, category)
    if enabled and not tools:
        raise ToolsConfigError("enabled needs at least one tool")
    return ToolsConfig(enabled, tools, parts)


def load_tools_config(path: str) -> ToolsConfig:
    try:
        return parse_tools_config(json.loads(Path(path).read_text(encoding="utf-8-sig")))
    except (OSError, ValueError) as error:
        if isinstance(error, ToolsConfigError):
            raise
        raise ToolsConfigError(f"cannot read {path}: {type(error).__name__}") from error


def _fits_type(value: object, kind: str) -> bool:
    if kind == "boolean":
        return isinstance(value, bool)
    if isinstance(value, bool):
        return False
    if kind == "integer":
        return isinstance(value, int) or (isinstance(value, float) and is_finite(value) and value == int(value))
    if kind == "number":
        return isinstance(value, (int, float)) and is_finite(value)
    return isinstance(value, str)


def _normal(value: object, kind: str) -> object:
    """The value as its declared type spells it: a whole number as an int, a number as a float."""
    if kind == "integer":
        return int(value)  # type: ignore[call-overload]
    if kind == "number":
        return float(value)  # type: ignore[arg-type]
    return value


def _check_argument(name: str, spec: ArgumentSpec, value: object) -> str | None:
    """The reason code the value is refused for, or None. The value has the declared type already (`_normal`)."""
    if spec.enum is not None:
        return None if any(value == item and type(value) is type(item) for item in spec.enum) else f"not_in_enum:{name}"
    if spec.type in ("integer", "number"):
        assert spec.minimum is not None and spec.maximum is not None
        return None if spec.minimum <= value <= spec.maximum else f"out_of_range:{name}"  # type: ignore[operator]
    if spec.type == "string":
        assert isinstance(value, str) and spec.pattern is not None
        if len(value) > spec.max_length:
            return f"too_long:{name}"
        return None if spec.pattern.fullmatch(value) else f"pattern_mismatch:{name}"
    return None


class ToolGate:
    """The list of tools and the check of a call. `check()` never raises: whatever it does not understand is a refusal."""

    def __init__(self, config: ToolsConfig) -> None:
        self.config = config

    def check(self, call: object) -> dict[str, Any]:
        try:
            return self._check(call)
        except Exception:  # noqa: BLE001 - fail closed
            return {"accepted": False, "tool": None, "reason": "call_unreadable"}

    def _check(self, call: object) -> dict[str, Any]:
        if not isinstance(call, dict) or set(call) - {"tool", "arguments"}:
            return {"accepted": False, "tool": None, "reason": "call_not_understood"}
        name = call.get("tool")
        tool = self.config.tools.get(name) if isinstance(name, str) else None
        if tool is None:
            return {"accepted": False, "tool": None, "reason": "unknown_tool"}
        arguments = call.get("arguments", {})
        if not isinstance(arguments, dict):
            return {"accepted": False, "tool": name, "reason": "arguments_not_object"}
        if len(json.dumps(arguments, default=str)) > MAX_BODY_ARGUMENTS_BYTES:
            return {"accepted": False, "tool": name, "reason": "arguments_too_large"}
        for given in arguments:
            if given not in tool.arguments:
                return {"accepted": False, "tool": name, "reason": f"unknown_argument:{given}"}
        understood: dict[str, Any] = {}
        for argument, spec in tool.arguments.items():
            if argument not in arguments:
                if spec.required:
                    return {"accepted": False, "tool": name, "reason": f"missing_argument:{argument}"}
                continue
            if not _fits_type(arguments[argument], spec.type):
                return {"accepted": False, "tool": name, "reason": f"wrong_type:{argument}"}
            value = _normal(arguments[argument], spec.type)
            reason = _check_argument(argument, spec, value)
            if reason is not None:
                return {"accepted": False, "tool": name, "reason": reason}
            understood[argument] = value
        return {"accepted": True, "tool": name, "category": tool.category, "arguments": understood, "reason": ""}

    def describe(self) -> dict[str, Any]:
        """The tools as a JSON schema the model is shown (advice: the check above is the rule)."""
        tools = []
        for tool in self.config.tools.values():
            properties: dict[str, Any] = {}
            for argument, spec in tool.arguments.items():
                entry: dict[str, Any] = {"type": spec.type}
                if spec.enum is not None:
                    entry["enum"] = list(spec.enum)
                if spec.minimum is not None:
                    entry["minimum"], entry["maximum"] = spec.minimum, spec.maximum
                if spec.pattern is not None:
                    entry["pattern"], entry["maxLength"] = spec.pattern.pattern, spec.max_length
                properties[argument] = entry
            required = [argument for argument, spec in tool.arguments.items() if spec.required]
            tools.append({"name": tool.name, "description": tool.description, "category": tool.category,
                          "parameters": {"type": "object", "properties": properties, "required": required, "additionalProperties": False}})
        return {"tools": tools}
