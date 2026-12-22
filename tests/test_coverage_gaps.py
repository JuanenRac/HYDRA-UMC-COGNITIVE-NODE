# =============================================================================
# HYDRA-UMC-COGNITIVE-NODE - tests/test_coverage_gaps.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Limits and failures that were not exercised yet: the weight probe, the Hailo backend failing closed, the simulator without facts,
the autonomy configuration and the audit log on bad input, the child manifest on bytes that are not text, and the busy answers of the routes.
Everything is deterministic and touches no device."""
from __future__ import annotations

import hashlib
import json
import sys
import threading
import types
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from hydra_umc_cognitive_node import model_weights
from hydra_umc_cognitive_node.api import CognitiveNodeServer
from hydra_umc_cognitive_node.autonomy import (
    AuditLog, AutonomyConfigError, AutonomyPolicy, AutonomyRequestError, parse_autonomy_config, parse_question, verify_chain,
)
from hydra_umc_cognitive_node.llm import HailoBackend, LlmBusy, LlmUnavailable, SimulatedBackend
from hydra_umc_cognitive_node.manifest import read_child_manifest


# ------------------------------------------------------------------------------------------------------------ model weights
def test_the_weight_probe_gives_up_after_the_inspection_limit(tmp_path: Path) -> None:
    # the files of a directory are walked before those of its sub-directories, whatever order the system lists them in
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    (tmp_path / "b.txt").write_text("x", encoding="utf-8")
    (tmp_path / "models").mkdir()
    (tmp_path / "models" / "c.hef").write_bytes(b"weights")
    assert model_weights.contains_model_artifact(tmp_path) is True
    assert model_weights.contains_model_artifact(tmp_path, max_files=3) is True
    # the walk stops before it reaches the artifact: a huge tree is never walked to the end
    assert model_weights.contains_model_artifact(tmp_path, max_files=2) is False
    assert model_weights.contains_model_artifact(tmp_path, max_files=0) is False


def test_the_weight_probe_ignores_empty_files_and_other_suffixes(tmp_path: Path) -> None:
    (tmp_path / "empty.gguf").write_bytes(b"")
    (tmp_path / "tokenizer.json").write_text("{}", encoding="utf-8")
    assert model_weights.contains_model_artifact(tmp_path) is False
    (tmp_path / "UPPER.ONNX").write_bytes(b"w")
    assert model_weights.contains_model_artifact(tmp_path) is True
    assert model_weights.contains_model_artifact(tmp_path, suffixes=(".hef",)) is False


def test_the_weight_probe_never_raises_on_a_filesystem_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken_walk(*_args: object, **_kwargs: object) -> Iterator[object]:
        raise OSError("the disk went away")

    monkeypatch.setattr(model_weights.os, "walk", broken_walk)
    assert model_weights.contains_model_artifact(tmp_path) is False
    assert model_weights.contains_model_artifact(tmp_path / "missing") is False


# ------------------------------------------------------------------------------------------------------------ Hailo backend
def test_the_hailo_backend_fails_closed_without_the_runtime(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    model = tmp_path / "model.hef"
    model.write_bytes(b"w")
    monkeypatch.setitem(sys.modules, "hailo_platform", None)  # an import of a module set to None raises ImportError
    with pytest.raises(LlmUnavailable, match="not installed"):
        HailoBackend(str(model)).generate("prompt", 16)


def test_the_hailo_backend_fails_closed_when_the_device_refuses_the_model(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    model = tmp_path / "model.hef"
    model.write_bytes(b"w")

    class Device:
        def __init__(self) -> None:
            raise RuntimeError("busy")

    platform = types.ModuleType("hailo_platform")
    platform.VDevice = Device  # type: ignore[attr-defined]
    genai = types.ModuleType("hailo_platform.genai")
    genai.LLM = object  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "hailo_platform", platform)
    monkeypatch.setitem(sys.modules, "hailo_platform.genai", genai)
    with pytest.raises(LlmUnavailable, match="could not load"):
        HailoBackend(str(model)).generate("prompt", 16)


def test_the_hailo_backend_turns_a_generation_failure_into_unavailable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    model = tmp_path / "model.hef"
    model.write_bytes(b"w")

    class Model:
        def __init__(self, _device: object, _path: str) -> None:
            self.calls = 0

        def generate_all(self, prompt: str, max_generated_tokens: int) -> str:
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("out of memory")
            return f"{prompt}:{max_generated_tokens}"

    platform = types.ModuleType("hailo_platform")
    platform.VDevice = object  # type: ignore[attr-defined]
    genai = types.ModuleType("hailo_platform.genai")
    genai.LLM = Model  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "hailo_platform", platform)
    monkeypatch.setitem(sys.modules, "hailo_platform.genai", genai)
    backend = HailoBackend(str(model))
    with pytest.raises(LlmUnavailable, match="accelerator failed"):
        backend.generate("p", 8)
    # the model stays loaded after a failed request and answers the next one
    assert backend.generate("p", 8) == "p:8"


def test_the_simulator_without_facts_is_unavailable_and_unknown_language_falls_back_to_english() -> None:
    backend = SimulatedBackend()
    with pytest.raises(LlmUnavailable, match="no facts"):
        backend.generate("LANGUAGE: en", 16)
    facts = {"series": "rms", "samples": 3, "min": 1.0, "max": 2.0, "average": 1.5, "latest": 2.0, "direction": "up"}
    prompt = "LANGUAGE: xx\nFACTS: " + json.dumps(facts)
    assert backend.generate(prompt, 16) == backend.generate("FACTS: " + json.dumps(facts), 16)


# ------------------------------------------------------------------------------------------------------------ autonomy
def test_the_autonomy_configuration_refuses_a_crowd_of_sources() -> None:
    sources = {f"source-{n}": "inform" for n in range(257)}
    with pytest.raises(AutonomyConfigError, match="more than 256"):
        parse_autonomy_config({"sources": sources})
    assert len(parse_autonomy_config({"sources": dict(list(sources.items())[:256])}).sources) == 256


@pytest.mark.parametrize("proof", [[], "on", {"unknown": 1}, {"required": "yes"}, {"approvalKeyFile": ""}, {"voiceKeyFile": 7}, {"required": True}])
def test_the_autonomy_configuration_refuses_a_bad_confirmation_proof(proof: object) -> None:
    with pytest.raises(AutonomyConfigError):
        parse_autonomy_config({"confirmationProof": proof})


@pytest.mark.parametrize("key", ["auditMaxBytes", "auditMemory"])
@pytest.mark.parametrize("value", [True, 1.5, "10", 0, -1, 10**12])
def test_the_audit_sizes_must_be_whole_numbers_in_range(key: str, value: object) -> None:
    with pytest.raises(AutonomyConfigError, match=key):
        parse_autonomy_config({key: value})


def test_the_audit_log_skips_lines_without_a_hash_when_it_reopens(tmp_path: Path) -> None:
    path = tmp_path / "audit.jsonl"
    first = AuditLog(str(path), 1 << 20, 10)
    last = first.record({"decision": "allow"})["hash"]
    with path.open("a", encoding="utf-8") as handle:
        handle.write("not json at all\n")
        handle.write('{"no": "hash"}\n')
        handle.write("[1, 2]\n")
    reopened = AuditLog(str(path), 1 << 20, 10)
    assert reopened.record({"decision": "deny"})["prev"] == last


def test_the_audit_log_of_a_file_without_a_valid_line_starts_a_new_chain(tmp_path: Path) -> None:
    path = tmp_path / "audit.jsonl"
    path.write_text("garbage\n", encoding="utf-8")
    assert AuditLog(str(path), 1 << 20, 10).record({"decision": "allow"})["prev"] == "0" * 64


def test_the_chain_check_names_the_first_line_that_is_not_a_log_line() -> None:
    log = AuditLog(None, 4096, 10)
    good = json.dumps(log.record({"decision": "allow"}), sort_keys=True, separators=(",", ":"))
    assert verify_chain([good]) == 1
    for bad in ("not json", "[1, 2]", '{"no": "hash"}'):
        with pytest.raises(ValueError, match="line 2 is not a log line"):
            verify_chain([good, bad])


def test_the_chain_check_detects_a_line_that_does_not_follow_and_an_edited_line() -> None:
    log = AuditLog(None, 4096, 10)
    first = log.record({"decision": "allow"})
    second = log.record({"decision": "deny"})
    one, two = (json.dumps(line, sort_keys=True, separators=(",", ":")) for line in (first, second))
    assert verify_chain([one, two]) == 2
    with pytest.raises(ValueError, match="line 2 does not follow"):
        verify_chain([one, one])
    edited = dict(second, decision="allow")
    with pytest.raises(ValueError, match="line 2 was changed"):
        verify_chain([one, json.dumps(edited, sort_keys=True, separators=(",", ":"))])
    # a line whose hash was recomputed over the edit but whose predecessor is not the previous hash is still refused
    forged = {key: value for key, value in second.items() if key != "hash"}
    forged["prev"] = "f" * 64
    forged["hash"] = hashlib.sha256(json.dumps({k: v for k, v in forged.items() if k != "hash"}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    with pytest.raises(ValueError, match="line 2 does not follow"):
        verify_chain([one, json.dumps(forged, sort_keys=True, separators=(",", ":"))])


@pytest.mark.parametrize("subject", [7, None, ["a"], "has space", "x" * 129])
def test_a_question_refuses_a_bad_subject(subject: object) -> None:
    body = {"source": "cam-1", "kind": "grip", "actionId": "a1", "level": "inform", "subjectId": subject}
    with pytest.raises(AutonomyRequestError, match="subjectId"):
        parse_question(body)


def test_a_question_that_is_not_an_object_is_refused() -> None:
    for body in ([], "text", None, 5):
        with pytest.raises(AutonomyRequestError, match="JSON object"):
            parse_question(body)


def test_the_policy_refuses_to_start_with_an_unreadable_proof_key(tmp_path: Path) -> None:
    config = parse_autonomy_config({"enabled": True, "confirmationProof": {"required": True, "approvalKeyFile": str(tmp_path / "missing.key")}})
    with pytest.raises(AutonomyConfigError, match="confirmationProof"):
        AutonomyPolicy(config)


def test_with_the_proof_switched_off_no_key_is_read(tmp_path: Path) -> None:
    config = parse_autonomy_config({"enabled": True, "confirmationProof": {"required": False, "approvalKeyFile": str(tmp_path / "missing.key")}})
    AutonomyPolicy(config)


# ------------------------------------------------------------------------------------------------------------ manifest
def test_a_child_manifest_that_is_not_text_is_not_ready(tmp_path: Path) -> None:
    (tmp_path / "hydra-umc.project.json").write_bytes(b"\xff\xfe\x00\xd8 not utf-8")
    assert read_child_manifest(tmp_path) is None


def test_a_child_manifest_that_is_not_an_object_is_not_ready(tmp_path: Path) -> None:
    for text in ("[]", "null", '"text"', "5"):
        (tmp_path / "hydra-umc.project.json").write_text(text, encoding="utf-8")
        assert read_child_manifest(tmp_path) is None


# ------------------------------------------------------------------------------------------------------------ routes
class _BusyNarrator:
    def narrate(self, _body: object) -> dict[str, object]:
        raise LlmBusy("the model is busy")


class _Publisher:
    def stats(self) -> dict[str, object]:
        return {"connected": False, "published": 0}


@contextmanager
def _server(**parts: object) -> Iterator[str]:
    server = CognitiveNodeServer(("127.0.0.1", 0), Path("."), Path("."), None, "", **parts)  # type: ignore[arg-type]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_a_busy_model_answers_503_with_a_retry_hint() -> None:
    with _server(narrator=_BusyNarrator()) as base:
        request = urllib.request.Request(base + "/narrative", data=b"{}", method="POST", headers={"Content-Type": "application/json"})
        with pytest.raises(urllib.error.HTTPError) as caught:
            urllib.request.urlopen(request, timeout=5)
        assert caught.value.code == 503
        assert caught.value.headers["Retry-After"] == "2"
        assert json.loads(caught.value.read()) == {"error": "the model is busy"}


def test_the_mqtt_publisher_statistics_are_served() -> None:
    with _server(publisher=_Publisher()) as base:
        with urllib.request.urlopen(base + "/family-mqtt", timeout=5) as response:
            assert response.status == 200
            assert json.loads(response.read()) == {"connected": False, "published": 0}
