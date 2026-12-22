# =============================================================================
# HYDRA-UMC-COGNITIVE-NODE - src/hydra_umc_cognitive_node/autonomy.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The autonomy policy: the one place that decides how far an output of the AI services may go, off by default.

A proposal of the VLA engine, an intent of the voice interface or a plan of the semantic planner asks this node for a level and gets back the highest level
the policy grants to that source, and a decision:

  * ``inform``: the output may be shown, never acted upon;
  * ``propose``: the output may become a proposal that a person reviews;
  * ``execute_with_confirmation``: the output may be executed, but only after a person confirmed that very action.

The policy is a JSON file (``--autonomy-config``). A source that is not listed gets ``defaultLevel``, which is ``inform`` unless the file says otherwise, so a new
service can never move hardware before somebody wrote it down. Anything that is not understood is a refusal, never a grant. Every decision is appended to an
audit log chained by SHA-256, so a line that is removed or edited breaks the chain. The log holds identifiers and the decision, never the content of a proposal.

The node does not see the person, so the flag `humanConfirmed`, which is only what the caller says, is not enough: `execute_with_confirmation` asks for a
signed proof of that very action unless the policy says `"confirmationProof": {"required": false}`. With no proof key configured nothing is allowed to execute.
The route needs the bearer token whenever the node is reachable from the network, and who may call it is the operator's decision (see docs/AUTONOMY.md).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .confirmation_proof import load_proof_key, proof_identifier, verify_proof

LEVELS = ("inform", "propose", "execute_with_confirmation")
LANGUAGES = ("en", "es", "de", "fr", "it", "ja", "zh", "pt")
_IDENTIFIER = re.compile(r"^[A-Za-z0-9_.:-]{1,128}$")
MAX_AUDIT_BYTES_LIMIT = 256 * 1024 * 1024

# reason code -> the sentence in each language (pt is European Portuguese)
REASONS: dict[str, dict[str, str]] = {
    "allowed": {
        "en": "Allowed at the requested level.",
        "es": "Permitido en el nivel pedido.",
        "de": "Auf der angeforderten Stufe erlaubt.",
        "fr": "Autorisé au niveau demandé.",
        "it": "Consentito al livello richiesto.",
        "ja": "要求されたレベルで許可されました。",
        "zh": "已按请求的级别允许。",
        "pt": "Permitido no nível pedido.",
    },
    "level_limited": {
        "en": "The policy grants this source a lower level than the one requested.",
        "es": "La política concede a esta fuente un nivel inferior al pedido.",
        "de": "Die Richtlinie gewährt dieser Quelle eine niedrigere Stufe als angefordert.",
        "fr": "La politique accorde à cette source un niveau inférieur à celui demandé.",
        "it": "La politica concede a questa fonte un livello inferiore a quello richiesto.",
        "ja": "ポリシーはこのソースに、要求より低いレベルしか付与しません。",
        "zh": "策略授予此来源的级别低于所请求的级别。",
        "pt": "A política concede a esta fonte um nível inferior ao pedido.",
    },
    "needs_confirmation": {
        "en": "A person must confirm this exact action before it is executed.",
        "es": "Una persona debe confirmar esta acción exacta antes de ejecutarla.",
        "de": "Eine Person muss genau diese Aktion bestätigen, bevor sie ausgeführt wird.",
        "fr": "Une personne doit confirmer cette action précise avant son exécution.",
        "it": "Una persona deve confermare questa azione esatta prima dell'esecuzione.",
        "ja": "実行する前に、担当者がこの操作を確認する必要があります。",
        "zh": "执行前必须由人员确认这一具体操作。",
        "pt": "Uma pessoa tem de confirmar esta ação exata antes de a executar.",
    },
    "confirmed": {
        "en": "Executed with the confirmation of a person.",
        "es": "Ejecución con la confirmación de una persona.",
        "de": "Ausführung mit Bestätigung einer Person.",
        "fr": "Exécution avec la confirmation d'une personne.",
        "it": "Esecuzione con la conferma di una persona.",
        "ja": "担当者の確認のうえで実行できます。",
        "zh": "经人员确认后可执行。",
        "pt": "Execução com a confirmação de uma pessoa.",
    },
    "proof_required": {
        "en": "A signed proof of the confirmation of this exact action is required and was not given.",
        "es": "Se exige una prueba firmada de la confirmación de esta acción exacta y no se ha dado.",
        "de": "Ein signierter Nachweis der Bestätigung genau dieser Aktion ist erforderlich und fehlt.",
        "fr": "Une preuve signée de la confirmation de cette action précise est exigée et n'a pas été fournie.",
        "it": "È richiesta una prova firmata della conferma di questa azione esatta e non è stata fornita.",
        "ja": "この操作を確認した署名付きの証明が必要ですが、提示されていません。",
        "zh": "必须提供对这一具体操作的签名确认证明，但未提供。",
        "pt": "É exigida uma prova assinada da confirmação desta ação exata e não foi apresentada.",
    },
    "proof_invalid": {
        "en": "The proof of the confirmation is not valid for this action.",
        "es": "La prueba de la confirmación no vale para esta acción.",
        "de": "Der Bestätigungsnachweis ist für diese Aktion nicht gültig.",
        "fr": "La preuve de confirmation n'est pas valable pour cette action.",
        "it": "La prova di conferma non è valida per questa azione.",
        "ja": "確認の証明は、この操作には有効ではありません。",
        "zh": "确认证明对此操作无效。",
        "pt": "A prova de confirmação não é válida para esta ação.",
    },
    "unknown_source_inform_only": {
        "en": "This source is not in the policy: it may only inform.",
        "es": "Esta fuente no está en la política: solo puede informar.",
        "de": "Diese Quelle steht nicht in der Richtlinie: sie darf nur informieren.",
        "fr": "Cette source n'est pas dans la politique : elle ne peut qu'informer.",
        "it": "Questa fonte non è nella politica: può solo informare.",
        "ja": "このソースはポリシーに記載がないため、通知のみ可能です。",
        "zh": "此来源不在策略中：只能提供信息。",
        "pt": "Esta fonte não consta da política: só pode informar.",
    },
    "source_credential": {
        "en": "This source must present its own credential and did not.",
        "es": "Esta fuente debe presentar su propia credencial y no lo hizo.",
        "de": "Diese Quelle muss ihre eigene Zugangsberechtigung vorlegen und hat das nicht getan.",
        "fr": "Cette source doit présenter son propre justificatif et ne l'a pas fait.",
        "it": "Questa fonte deve presentare la propria credenziale e non l'ha fatto.",
        "ja": "このソースは独自の認証情報を提示する必要がありますが、提示されませんでした。",
        "zh": "此来源必须出示自己的凭据，但未出示。",
        "pt": "Esta fonte tem de apresentar a sua própria credencial e não o fez.",
    },
    "denied": {
        "en": "Not allowed by the policy.",
        "es": "No permitido por la política.",
        "de": "Von der Richtlinie nicht erlaubt.",
        "fr": "Non autorisé par la politique.",
        "it": "Non consentito dalla politica.",
        "ja": "ポリシーにより許可されていません。",
        "zh": "策略不允许。",
        "pt": "Não permitido pela política.",
    },
}


class AutonomyConfigError(ValueError):
    """The policy file cannot be used; the message says which key and why."""


class AutonomyRequestError(ValueError):
    """The request is not a well formed question."""


@dataclass(frozen=True)
class AutonomyConfig:
    enabled: bool = False
    default_level: str = "inform"
    sources: dict[str, str] = field(default_factory=dict)
    source_token_files: dict[str, str] = field(default_factory=dict)   # source -> file with the bearer token that source must present
    audit_file: str | None = None
    audit_max_bytes: int = 10 * 1024 * 1024
    audit_memory: int = 200
    require_proof: bool = True                  # execute_with_confirmation needs a ConfirmationProof, not only the flag humanConfirmed
    proof_key_files: dict[str, str] = field(default_factory=dict)   # kind -> key file


def parse_autonomy_config(raw: object) -> AutonomyConfig:
    if not isinstance(raw, dict):
        raise AutonomyConfigError("the configuration must be a JSON object")
    unknown = set(raw) - {"enabled", "defaultLevel", "sources", "auditFile", "auditMaxBytes", "auditMemory", "confirmationProof"}
    if unknown:
        raise AutonomyConfigError(f"unknown key {sorted(unknown)[0]}")
    enabled = raw.get("enabled", False)
    if not isinstance(enabled, bool):
        raise AutonomyConfigError("enabled must be true or false")
    default_level = raw.get("defaultLevel", "inform")
    if default_level not in LEVELS:
        raise AutonomyConfigError(f"defaultLevel must be one of {', '.join(LEVELS)}")
    sources_raw = raw.get("sources", {})
    if not isinstance(sources_raw, dict):
        raise AutonomyConfigError("sources must be an object of source -> level")
    if len(sources_raw) > 256:
        raise AutonomyConfigError("sources has more than 256 entries")
    sources: dict[str, str] = {}
    token_files: dict[str, str] = {}
    for name, level in sources_raw.items():
        if not _IDENTIFIER.match(name):
            raise AutonomyConfigError(f"source {name[:40]!r} is not an identifier of letters, digits and _ - . :")
        if isinstance(level, dict):
            # the long form: {"level": "propose", "tokenFile": "/path"}; the short form (just the level) stays valid
            if set(level) - {"level", "tokenFile"}:
                raise AutonomyConfigError(f"source {name}: the keys are level and tokenFile")
            token_file = level.get("tokenFile")
            if token_file is not None:
                if not isinstance(token_file, str) or not token_file:
                    raise AutonomyConfigError(f"source {name}: tokenFile must be the path of a file")
                token_files[name] = token_file
            level = level.get("level")
        if level not in LEVELS:
            raise AutonomyConfigError(f"source {name}: the level must be one of {', '.join(LEVELS)}")
        sources[name] = level
    audit_file = raw.get("auditFile")
    if audit_file is not None and (not isinstance(audit_file, str) or not audit_file):
        raise AutonomyConfigError("auditFile must be the path of a file")
    sizes = {}
    for key, default, low, high in (("auditMaxBytes", 10 * 1024 * 1024, 4096, MAX_AUDIT_BYTES_LIMIT), ("auditMemory", 200, 1, 5000)):
        value = raw.get(key, default)
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
            raise AutonomyConfigError(f"{key} must be a whole number from {low} to {high}")
        sizes[key] = value
    proof = raw.get("confirmationProof", {})
    if not isinstance(proof, dict) or set(proof) - {"required", "approvalKeyFile", "voiceKeyFile"}:
        raise AutonomyConfigError("confirmationProof must be an object with required, approvalKeyFile and voiceKeyFile")
    required = proof.get("required", True)
    if not isinstance(required, bool):
        raise AutonomyConfigError("confirmationProof.required must be true or false")
    key_files: dict[str, str] = {}
    for key, kind in (("approvalKeyFile", "approval"), ("voiceKeyFile", "voice")):
        path = proof.get(key)
        if path is not None:
            if not isinstance(path, str) or not path:
                raise AutonomyConfigError(f"confirmationProof.{key} must be the path of a file")
            key_files[kind] = path
    # asked for in so many words, it needs a key; by default the node starts without one and simply lets nothing execute
    if proof.get("required") is True and not key_files:
        raise AutonomyConfigError("confirmationProof.required needs approvalKeyFile or voiceKeyFile")
    return AutonomyConfig(enabled, default_level, sources, token_files, audit_file, sizes["auditMaxBytes"], sizes["auditMemory"], required, key_files)


def load_autonomy_config(path: str) -> AutonomyConfig:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise AutonomyConfigError(f"cannot read {path}: {error}") from error
    return parse_autonomy_config(raw)


class AuditLog:
    """Append-only JSONL chained by SHA-256, with a bounded copy in memory. When the file passes its size the next line starts a new file and the
    old one is kept as ``<name>.1`` (one backup); the chain continues across the rotation because the first line of the new file names the last hash."""

    def __init__(self, path: str | None, max_bytes: int, memory: int) -> None:
        self.path = Path(path) if path else None
        self.max_bytes = max_bytes
        self._recent: deque[dict[str, Any]] = deque(maxlen=memory)
        self._lock = threading.Lock()
        self._last = "0" * 64
        if self.path is not None:
            self._last = self._tail_hash()

    def _tail_hash(self) -> str:
        assert self.path is not None
        try:
            with self.path.open("rb") as handle:
                lines = handle.read().splitlines()
        except OSError:
            return "0" * 64
        for line in reversed(lines):
            try:
                return str(json.loads(line)["hash"])
            except (ValueError, KeyError, TypeError):
                continue
        return "0" * 64

    def record(self, entry: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            body = dict(entry, at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), prev=self._last)
            digest = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
            line = dict(body, hash=digest)
            if self.path is not None:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                if self.path.exists() and self.path.stat().st_size >= self.max_bytes:
                    backup = self.path.with_name(self.path.name + ".1")
                    self.path.replace(backup)
                with self.path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(line, sort_keys=True, separators=(",", ":")) + "\n")
            self._last = digest
            self._recent.append(line)
            return line

    def recent(self, limit: int) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._recent)[-limit:][::-1]


def verify_chain(lines: list[str]) -> int:
    """Number of lines of a chained log whose hashes are intact; raises ValueError naming the first broken line."""
    prev = None
    for number, text in enumerate(lines, 1):
        try:
            line = json.loads(text)
            digest = line.pop("hash")
        except (ValueError, KeyError, AttributeError, TypeError) as error:
            raise ValueError(f"line {number} is not a log line") from error
        if prev is not None and line.get("prev") != prev:
            raise ValueError(f"line {number} does not follow the previous one")
        if hashlib.sha256(json.dumps(line, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest() != digest:
            raise ValueError(f"line {number} was changed")
        prev = digest
    return len(lines)


@dataclass(frozen=True)
class Question:
    source: str
    kind: str
    action_id: str
    level: str
    confirmed: bool
    language: str
    subject_id: str = ""
    proof: object = None


def parse_question(body: object) -> Question:
    if not isinstance(body, dict):
        raise AutonomyRequestError("the body must be a JSON object")
    unknown = set(body) - {"source", "kind", "actionId", "level", "humanConfirmed", "language", "subjectId", "confirmationProof"}
    if unknown:
        raise AutonomyRequestError(f"unknown field {sorted(unknown)[0]}")
    ids = []
    for name in ("source", "kind", "actionId"):
        value = body.get(name)
        if not isinstance(value, str) or not _IDENTIFIER.match(value):
            raise AutonomyRequestError(f'"{name}" must be 1 to 128 characters of letters, digits, "_", "-", "." or ":"')
        ids.append(value)
    level = body.get("level")
    if level not in LEVELS:
        raise AutonomyRequestError(f'"level" must be one of {", ".join(LEVELS)}')
    confirmed = body.get("humanConfirmed", False)
    if not isinstance(confirmed, bool):
        raise AutonomyRequestError('"humanConfirmed" must be true or false')
    language = body.get("language", "en")
    if language not in LANGUAGES:
        raise AutonomyRequestError(f'"language" must be one of {", ".join(LANGUAGES)}')
    subject = body.get("subjectId", "")
    if not isinstance(subject, str) or (subject and not _IDENTIFIER.match(subject)):
        raise AutonomyRequestError('"subjectId" must be 1 to 128 characters of letters, digits, "_", "-", "." or ":"')
    return Question(ids[0], ids[1], ids[2], str(level), confirmed, str(language), subject, body.get("confirmationProof"))


MIN_SOURCE_TOKEN_LENGTH = 16


def _read_source_tokens(files: dict[str, str]) -> dict[str, bytes]:
    tokens: dict[str, bytes] = {}
    for name, path in files.items():
        try:
            token = Path(path).read_text(encoding="utf-8-sig").strip()
        except (OSError, UnicodeDecodeError) as error:
            raise AutonomyConfigError(f"source {name}: cannot read the token file: {error}") from error
        if len(token) < MIN_SOURCE_TOKEN_LENGTH:
            raise AutonomyConfigError(f"source {name}: the token must have at least {MIN_SOURCE_TOKEN_LENGTH} characters")
        tokens[name] = token.encode("utf-8")
    return tokens


class AutonomyPolicy:
    def __init__(self, config: AutonomyConfig) -> None:
        self.config = config
        self.audit = AuditLog(config.audit_file, config.audit_max_bytes, config.audit_memory)
        self._source_tokens = _read_source_tokens(config.source_token_files)
        self._proof_keys: dict[str, bytes] = {}
        if config.require_proof:   # with the switch off no key is read
            for kind, path in config.proof_key_files.items():
                try:
                    self._proof_keys[kind] = load_proof_key(path)
                except ValueError as error:
                    raise AutonomyConfigError(f"confirmationProof: {error}") from error
        self._used_proofs: dict[str, int] = {}   # approval_id -> expiry; each proof is accepted once
        self._used_lock = threading.Lock()

    def _proof_decision(self, question: Question) -> tuple[str, str]:
        """With the switch on only a genuine, current, unused proof of this action and subject lets it run; the flag humanConfirmed alone is not enough."""
        proof = question.proof
        if proof is None:
            return "needs_confirmation", "proof_required"
        key = self._proof_keys.get(proof.get("kind", "")) if isinstance(proof, dict) and isinstance(proof.get("kind"), str) else None
        if key is None or not question.subject_id:
            return "deny", "proof_invalid"
        now = int(time.time() * 1000)
        good, _why = verify_proof(key, proof, expected_action_id=proof_identifier(question.action_id), expected_subject_id=proof_identifier(question.subject_id), now_ms=now)
        if not good:
            return "deny", "proof_invalid"
        assert isinstance(proof, dict)
        with self._used_lock:
            self._used_proofs = {i: until for i, until in self._used_proofs.items() if until > now}
            if proof["approval_id"] in self._used_proofs or len(self._used_proofs) >= 4096:
                return "deny", "proof_invalid"
            self._used_proofs[proof["approval_id"]] = proof["expires_at_ms"]
        return "allow", "confirmed"

    def granted_level(self, source: str) -> tuple[str, bool]:
        """The level the policy gives a source, and whether the source is in the policy."""
        if source in self.config.sources:
            return self.config.sources[source], True
        return self.config.default_level, False

    def evaluate(self, body: object, presented: str = "") -> dict[str, Any]:
        """The decision for one question. `presented` is the bearer token of the request: a source that has a token file in the policy can be used only with that token."""
        question = parse_question(body)
        granted, known = self.granted_level(question.source)
        requested_rank, granted_rank = LEVELS.index(question.level), LEVELS.index(granted)
        expected = self._source_tokens.get(question.source)
        if expected is not None and not (presented and hmac.compare_digest(presented.encode("utf-8"), expected)):
            decision, reason = "deny", "source_credential"   # whatever level was asked: the name was used without the credential of that source
        elif requested_rank > granted_rank:
            decision, reason = "deny", ("level_limited" if known else "unknown_source_inform_only")
        elif question.level == "execute_with_confirmation" and self.config.require_proof:
            decision, reason = self._proof_decision(question)
        elif question.level == "execute_with_confirmation":
            decision, reason = ("allow", "confirmed") if question.confirmed else ("needs_confirmation", "needs_confirmation")
        else:
            decision, reason = "allow", "allowed"
        record = {"source": question.source, "kind": question.kind, "actionId": question.action_id, "requested": question.level,
                  "granted": granted, "humanConfirmed": question.confirmed, "decision": decision, "reason": reason}
        if expected is not None:
            record["credential"] = "required" if reason == "source_credential" else "proven"   # only for a source that has one: the log of the others keeps its shape
        entry = self.audit.record(record)
        return {"decision": decision, "reason": reason, "message": REASONS[reason][question.language], "requestedLevel": question.level,
                "grantedLevel": granted, "language": question.language, "auditHash": entry["hash"]}

    def describe(self) -> dict[str, Any]:
        shown: dict[str, Any] = {"defaultLevel": self.config.default_level, "sources": dict(self.config.sources), "levels": list(LEVELS)}
        if self._source_tokens:
            shown["sourcesWithCredential"] = sorted(self._source_tokens)   # the names only, never a token or a path
        return shown
