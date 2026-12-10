# =============================================================================
# HYDRA-UMC-COGNITIVE-NODE - tests/test_llm_tools.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The tools a language model may ask for: a closed list of high-level actions, every argument checked on the server, no low-level tool can be declared."""
from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from hydra_umc_cognitive_node import main as main_module
from hydra_umc_cognitive_node.api import CognitiveNodeServer
from hydra_umc_cognitive_node.llm_tools import (
    LOW_LEVEL_PARTS,
    TOOLS_CONFIG_ENV,
    ToolGate,
    ToolsConfigError,
    load_tools_config,
    parse_tools_config,
)

RAW = {
    "enabled": True,
    "tools": {
        "start_mission": {
            "description": "Start a catalogued mission.",
            "arguments": {
                "mission": {"type": "string", "enum": ["pcb-1", "pcb-2"]},
                "speed_percent": {"type": "integer", "min": 10, "max": 100},
                "ratio": {"type": "number", "min": 0, "max": 1, "required": False},
                "dry_run": {"type": "boolean", "required": False},
                "note": {"type": "string", "pattern": "[a-z ]{1,20}", "max_length": 20, "required": False},
            },
        },
        "report_status": {"description": "Say how the cell is doing.", "arguments": {}},
    },
}


def _gate(raw: dict | None = None) -> ToolGate:
    return ToolGate(parse_tools_config(raw or RAW))


def _call(tool: object, arguments: object = None) -> dict:
    body: dict = {"tool": tool}
    if arguments is not None:
        body["arguments"] = arguments
    return _gate().check(body)


def test_a_call_that_follows_the_declaration_is_accepted_and_returned_as_understood() -> None:
    result = _call("start_mission", {"mission": "pcb-1", "speed_percent": 50.0, "ratio": 1, "dry_run": True, "note": "slow down"})
    assert result == {"accepted": True, "tool": "start_mission", "category": "propose", "arguments": {"mission": "pcb-1", "speed_percent": 50, "ratio": 1.0, "dry_run": True, "note": "slow down"}, "reason": ""}
    assert type(result["arguments"]["speed_percent"]) is int and type(result["arguments"]["ratio"]) is float


def test_a_tool_without_arguments_is_called_with_none_or_an_empty_object() -> None:
    assert _call("report_status")["accepted"] is True
    assert _call("report_status", {})["accepted"] is True
    assert _call("report_status", {"x": 1})["reason"] == "unknown_argument:x"


@pytest.mark.parametrize("tool", ["stop_everything", "START_MISSION", "", None, 3, ["start_mission"], "start_mission "])
def test_a_tool_that_is_not_listed_does_not_exist(tool: object) -> None:
    assert _call(tool, {"mission": "pcb-1", "speed_percent": 50}) == {"accepted": False, "tool": None, "reason": "unknown_tool"}


@pytest.mark.parametrize("call", [None, [], "start_mission", 5, {"tool": "report_status", "extra": 1}, {"name": "report_status"}])
def test_a_call_that_is_not_a_tool_and_arguments_is_refused(call: object) -> None:
    assert _gate().check(call)["accepted"] is False


def test_each_kind_of_refusal_has_its_stable_reason() -> None:
    ok = {"mission": "pcb-1", "speed_percent": 50}
    cases = [
        ({"mission": "pcb-1"}, "missing_argument:speed_percent"),
        ({**ok, "extra": 1}, "unknown_argument:extra"),
        ({**ok, "mission": "pcb-9"}, "not_in_enum:mission"),
        ({**ok, "mission": "PCB-1"}, "not_in_enum:mission"),
        ({**ok, "mission": 1}, "wrong_type:mission"),
        ({**ok, "speed_percent": 9}, "out_of_range:speed_percent"),
        ({**ok, "speed_percent": 101}, "out_of_range:speed_percent"),
        ({**ok, "speed_percent": 50.5}, "wrong_type:speed_percent"),
        ({**ok, "speed_percent": "50"}, "wrong_type:speed_percent"),
        ({**ok, "speed_percent": True}, "wrong_type:speed_percent"),
        ({**ok, "speed_percent": float("nan")}, "wrong_type:speed_percent"),
        ({**ok, "speed_percent": float("inf")}, "wrong_type:speed_percent"),
        ({**ok, "ratio": 1.5}, "out_of_range:ratio"),
        ({**ok, "ratio": False}, "wrong_type:ratio"),
        ({**ok, "dry_run": 1}, "wrong_type:dry_run"),
        ({**ok, "dry_run": "true"}, "wrong_type:dry_run"),
        ({**ok, "note": "A"}, "pattern_mismatch:note"),
        ({**ok, "note": "a" * 21}, "too_long:note"),
        ({**ok, "note": "x; rm -rf /"}, "pattern_mismatch:note"),
    ]
    for arguments, reason in cases:
        result = _call("start_mission", arguments)
        assert (result["accepted"], result["reason"]) == (False, reason), arguments
        assert "arguments" not in result


def test_the_arguments_must_be_an_object_and_not_too_large() -> None:
    assert _call("start_mission", [1]) ["reason"] == "arguments_not_object"
    assert _call("start_mission", {"mission": "pcb-1", "speed_percent": 50, "note": "a" * 5000})["reason"] == "arguments_too_large"


def test_the_edges_of_a_range_are_inside() -> None:
    assert _call("start_mission", {"mission": "pcb-1", "speed_percent": 10})["accepted"] is True
    assert _call("start_mission", {"mission": "pcb-1", "speed_percent": 100})["accepted"] is True


@pytest.mark.parametrize("name", [f"{part}_arm" if part.endswith("_") is False else f"{part}arm" for part in LOW_LEVEL_PARTS])
def test_a_tool_that_stands_for_a_low_level_action_cannot_be_declared(name: str) -> None:
    if not name[0].isalpha():
        name = "x" + name
    raw = {"enabled": True, "tools": {name.lower(): {"description": "d", "arguments": {}}}}
    with pytest.raises(ToolsConfigError, match="low-level"):
        parse_tools_config(raw)


def test_a_tool_is_a_proposal_unless_the_file_says_it_only_reads() -> None:
    raw = {"enabled": True, "tools": {"move_arm": {"description": "d"}, "list_robots": {"description": "d", "category": "read"}}}
    gate = ToolGate(parse_tools_config(raw))
    assert gate.check({"tool": "move_arm"})["category"] == "propose"
    assert gate.check({"tool": "list_robots"})["category"] == "read"
    assert {tool["name"]: tool["category"] for tool in gate.describe()["tools"]} == {"move_arm": "propose", "list_robots": "read"}
    for bad in ("execute", "", None, 1):
        with pytest.raises(ToolsConfigError, match="category"):
            parse_tools_config({"enabled": True, "tools": {"x": {"description": "d", "category": bad}}})


def test_the_configuration_can_add_words_to_the_low_level_list_and_never_remove_one() -> None:
    raw = {"enabled": True, "extra_low_level_parts": ["laser"], "tools": {"laser_on": {"description": "d"}}}
    with pytest.raises(ToolsConfigError, match="laser"):
        parse_tools_config(raw)
    with pytest.raises(ToolsConfigError):
        parse_tools_config({"enabled": True, "tools": {"mission_gcode": {"description": "d"}}, "extra_low_level_parts": []})


@pytest.mark.parametrize("raw", [
    [], "x", {"tools": [], "enabled": False}, {"enabled": 1}, {"enabled": True}, {"enabled": True, "tools": {}}, {"typo": 1},
    {"tools": {"Bad": {"description": "d"}}}, {"tools": {"a": {"description": ""}}}, {"tools": {"a": {}}}, {"tools": {"a": {"description": "d", "extra": 1}}},
    {"tools": {"a": {"description": "d", "arguments": {"Bad": {"type": "boolean"}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "object"}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "integer"}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "integer", "min": 5, "max": 1}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "number", "min": 0, "max": float("inf")}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "string"}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "string", "pattern": "(", "max_length": 5}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "string", "pattern": ".*", "max_length": 100000}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "string", "enum": []}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "string", "enum": ["a", "a"]}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "integer", "enum": ["a"]}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "boolean", "enum": [True]}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "boolean", "min": 0}}}}},
    {"tools": {"a": {"description": "d", "arguments": {"x": {"type": "boolean", "required": "yes"}}}}},
])
def test_a_tools_file_that_cannot_be_used_is_refused(raw: object) -> None:
    with pytest.raises(ToolsConfigError):
        parse_tools_config(raw)


def test_no_free_text_can_be_an_argument() -> None:
    """A text without an enumeration or a shape is not declarable, so the model cannot pass its own words to the machine."""
    with pytest.raises(ToolsConfigError):
        parse_tools_config({"tools": {"say_it": {"description": "d", "arguments": {"words": {"type": "string"}}}}})


def test_the_file_is_read_from_disk_and_a_missing_one_is_an_error(tmp_path: Path) -> None:
    path = tmp_path / "tools.json"
    path.write_bytes(b"\xef\xbb\xbf" + json.dumps(RAW).encode())
    assert load_tools_config(str(path)).enabled is True
    path.write_text("{", encoding="utf-8")
    with pytest.raises(ToolsConfigError):
        load_tools_config(str(path))
    with pytest.raises(ToolsConfigError):
        load_tools_config(str(tmp_path / "missing.json"))


def test_the_schema_shown_to_the_model_carries_the_limits_and_forbids_other_arguments() -> None:
    tools = {tool["name"]: tool for tool in _gate().describe()["tools"]}
    parameters = tools["start_mission"]["parameters"]
    assert parameters["additionalProperties"] is False
    assert parameters["required"] == ["mission", "speed_percent"]
    assert parameters["properties"]["mission"]["enum"] == ["pcb-1", "pcb-2"]
    assert (parameters["properties"]["speed_percent"]["minimum"], parameters["properties"]["speed_percent"]["maximum"]) == (10, 100)
    assert parameters["properties"]["note"]["maxLength"] == 20
    assert tools["report_status"]["parameters"]["properties"] == {}


def test_a_call_that_breaks_the_check_is_a_refusal_not_an_error() -> None:
    class Hostile(dict):
        def get(self, *args: object) -> object:
            raise RuntimeError("boom")

    assert _gate().check(Hostile(tool="report_status")) == {"accepted": False, "tool": None, "reason": "call_unreadable"}


@contextmanager
def _server(gate: ToolGate | None, token: str = "") -> Iterator[str]:
    server = CognitiveNodeServer(("127.0.0.1", 0), Path("."), Path("."), None, token, tools=gate)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _http(url: str, body: object | None = None, token: str | None = None) -> tuple[int, dict]:
    headers = {"Content-Type": "application/json", **({"Authorization": f"Bearer {token}"} if token else {})}
    request = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode(), headers=headers, method="GET" if body is None else "POST")
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def test_the_routes_do_not_exist_while_the_tools_are_off() -> None:
    with _server(None) as base:
        assert _http(f"{base}/tools")[0] == 404
        assert _http(f"{base}/tools/check", {"call": {"tool": "report_status"}})[0] == 404


def test_the_routes_list_the_tools_and_check_a_call() -> None:
    with _server(_gate()) as base:
        status, body = _http(f"{base}/tools")
        assert status == 200 and [tool["name"] for tool in body["tools"]] == ["start_mission", "report_status"]
        assert _http(f"{base}/tools/check", {"call": {"tool": "report_status"}}) == (200, {"accepted": True, "tool": "report_status", "category": "propose", "arguments": {}, "reason": ""})
        status, body = _http(f"{base}/tools/check", {"call": {"tool": "start_mission", "arguments": {"mission": "pcb-1", "speed_percent": 5}}})
        assert (status, body["accepted"], body["reason"]) == (200, False, "out_of_range:speed_percent")
        assert _http(f"{base}/tools/check", {})[1]["reason"] == "call_not_understood"


def test_the_routes_need_the_token_when_one_is_set() -> None:
    with _server(_gate(), token="secret-token-value") as base:
        assert _http(f"{base}/tools")[0] == 401
        assert _http(f"{base}/tools/check", {"call": {"tool": "report_status"}})[0] == 401
        assert _http(f"{base}/tools", token="secret-token-value")[0] == 200


def test_serve_builds_the_gate_only_from_an_enabled_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[ToolGate | None] = []

    class Stop(Exception):
        pass

    class Fake:
        def __init__(self, *args: object, **kwargs: object) -> None:
            self.identity_key = None

        def __setattr__(self, name: str, value: object) -> None:
            object.__setattr__(self, name, value)
            if name == "tools":
                seen.append(value)  # type: ignore[arg-type]
                raise Stop

    monkeypatch.setattr(main_module, "CognitiveNodeServer", Fake)
    path = tmp_path / "tools.json"
    for enabled, expected in ((True, True), (False, False)):
        path.write_text(json.dumps({**RAW, "enabled": enabled}), encoding="utf-8")
        monkeypatch.setenv(TOOLS_CONFIG_ENV, str(path))
        with pytest.raises(Stop):
            main_module._run_serve("127.0.0.1", 0, Path("."))  # noqa: SLF001
        assert isinstance(seen[-1], ToolGate) is expected
    path.write_text("{", encoding="utf-8")
    assert main_module._run_serve("127.0.0.1", 0, Path(".")) == 2  # noqa: SLF001
