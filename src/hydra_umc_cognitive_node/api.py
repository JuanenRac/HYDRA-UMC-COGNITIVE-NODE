# =============================================================================
# HYDRA-UMC-COGNITIVE-NODE - src/hydra_umc_cognitive_node/api.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Plain JSON/HTTP surface (stdlib http.server) - same convention as this
family's other api.py files. GET /family-status reaches the exact same
check_family_status()/family_status_to_dict() the CLI's own `family-status
--json` already runs - this module doesn't add a second JSON shape, it
reuses the one main.py's own --json flag already produces."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

from . import __version__
from .access import HEALTH_PATH
from .http_common import DEFAULT_MAX_THREADS, SOCKET_TIMEOUT_SECONDS, BoundedThreadingHTTPServer, query_params, read_json_object, reject_unauthorized, write_error, write_json
from .autonomy import AutonomyPolicy, AutonomyRequestError
from .llm_tools import ToolGate
from .family_mqtt import FamilyPublisher
from .llm import LlmBusy, LlmRequestError, LlmUnavailable, Narrator
from .npu import NpuBusy, NpuRequestError, NpuScheduler
from .health_route import HealthRouteMixin
from .server_identity import _presented, accepts
from .service_metrics import MetricsHandlerMixin
from .family import check_family_status, family_status_to_dict, load_minimum_versions
from .probe import health_to_dict, probe_family
from .models import check_shared_models
from .host_guard import HostGuardMixin


def _write_json(handler: BaseHTTPRequestHandler, status: int, payload: object) -> None:
    write_json(handler, status, payload)


def _write_error(handler: BaseHTTPRequestHandler, status: int, message: str) -> None:
    write_error(handler, status, message)


def _query_params(handler: BaseHTTPRequestHandler) -> dict[str, str]:
    return query_params(handler)  # a name that occurs twice is refused


class Handler(HostGuardMixin, HealthRouteMixin, MetricsHandlerMixin, BaseHTTPRequestHandler):
    server: "CognitiveNodeServer"
    metrics_service = "hydra-umc-cognitive-node"
    metrics_version = __version__

    # Seconds a client may stay silent on its connection before the server
    # drops it, so a client that connects and sends nothing cannot hold a
    # handler thread forever. Socket I/O only; never the time a check takes.
    timeout = SOCKET_TIMEOUT_SECONDS

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass  # quiet by default, same reasoning as this family's other api.py files

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        server = self.server
        routes = {"/narrative": server.narrator is not None, "/autonomy/evaluate": server.autonomy is not None,
                  "/npu/acquire": server.scheduler is not None, "/npu/release": server.scheduler is not None,
                  "/tools/check": server.tools is not None}
        if not routes.get(path):
            _write_error(self, 404, "not found")  # a route does not exist while the feature behind it is off
            return
        if not accepts(self, self.server.token, self.server.identity_key):
            reject_unauthorized(self)
            return
        try:
            body = read_json_object(self, 8 * 1024)
        except ValueError as error:
            _write_error(self, 400, f"invalid request: {error}")
            return
        if path == "/autonomy/evaluate":
            self._autonomy(body)
            return
        if path == "/tools/check":
            assert self.server.tools is not None
            _write_json(self, 200, self.server.tools.check(body.get("call")))
            return
        if path in ("/npu/acquire", "/npu/release"):
            self._npu(path, body)
            return
        assert self.server.narrator is not None
        try:
            _write_json(self, 200, self.server.narrator.narrate(body))
        except LlmRequestError as error:
            _write_error(self, 400, f"invalid request: {error}")
        except LlmBusy as error:
            self.send_response(503)
            self.send_header("Retry-After", "2")
            payload = ('{"error": "%s"}' % error).encode("utf-8")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
        except LlmUnavailable as error:
            _write_error(self, 503, f"the language model is not available: {error}")

    def _autonomy(self, body: dict[str, object]) -> None:
        assert self.server.autonomy is not None
        try:
            _write_json(self, 200, self.server.autonomy.evaluate(body, _presented(self)))
        except AutonomyRequestError as error:
            _write_error(self, 400, f"invalid request: {error}")
        except OSError as error:
            # a decision that cannot be written to the audit log is not given: the caller must treat it as a refusal
            _write_error(self, 503, f"the audit log cannot be written, no decision was given: {error}")

    def _npu(self, path: str, body: dict[str, object]) -> None:
        scheduler = self.server.scheduler
        assert scheduler is not None
        try:
            if path == "/npu/release":
                lease = body.get("lease")
                if set(body) != {"lease"} or not isinstance(lease, str):
                    raise NpuRequestError('the body must be {"lease": "<id>"}')
                _write_json(self, 200, {"released": scheduler.release(lease)})
                return
            consumer, wait = body.get("consumer"), body.get("waitSeconds")
            if set(body) - {"consumer", "waitSeconds"} or not isinstance(consumer, str):
                raise NpuRequestError('the body must be {"consumer": "<name>", "waitSeconds": <optional>}')
            if wait is not None and (isinstance(wait, bool) or not isinstance(wait, (int, float))):
                raise NpuRequestError('"waitSeconds" must be a number')
            _write_json(self, 200, {"lease": scheduler.acquire(consumer, None if wait is None else float(wait))})
        except NpuRequestError as error:
            _write_error(self, 400, f"invalid request: {error}")
        except NpuBusy as error:
            self.send_response(503)
            self.send_header("Retry-After", "1")
            payload = ('{"error": "%s"}' % str(error).replace('"', "'")).encode("utf-8")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    def do_GET(self) -> None:  # noqa: N802
        if self.serve_health(self.server.token):
            return
        authorized = accepts(self, self.server.token, self.server.identity_key)
        if self.serve_metrics(authorized=authorized):
            return
        path = urlparse(self.path).path
        # the health path stays open so the container health check and the service registry can read it without the token; everything else needs it when one is set
        if (path != HEALTH_PATH or self.server.identity_key is not None) and not authorized:  # with the identity of the SERVER on, not even the health path is open
            reject_unauthorized(self)
            return
        try:
            params = _query_params(self)
        except ValueError as error:
            _write_error(self, 400, str(error))
            return

        if path == "/family-status":
            if "workspace" in params:
                # which directory is scanned is decided by whoever starts the
                # service, never by a request (it would be a file-existence oracle)
                _write_error(self, 400, "the workspace is fixed when the service starts")
                return
            statuses = check_family_status(self.server.workspace)
            shared_models = check_shared_models(self.server.repo_root, self.server.models_dir)
            health = None
            if params.get("probe") in ("1", "true"):
                # where the children are is fixed when the node starts (see probe.py); a request only says whether to ask them
                health = {h.name: health_to_dict(h) for h in probe_family(self.server.workspace)}
            _write_json(self, 200, family_status_to_dict(statuses, shared_models, health, load_minimum_versions()))
        elif path == "/stats":
            _write_json(self, 200, {"status": "ok"})
        elif path == "/autonomy/policy" and self.server.autonomy is not None:
            _write_json(self, 200, self.server.autonomy.describe())
        elif path == "/autonomy/audit" and self.server.autonomy is not None:
            limit = params.get("limit", "50")
            if not limit.isdigit() or not 1 <= int(limit) <= 500:
                _write_error(self, 400, "limit must be a whole number from 1 to 500")
                return
            _write_json(self, 200, {"entries": self.server.autonomy.audit.recent(int(limit))})
        elif path == "/tools" and self.server.tools is not None:
            _write_json(self, 200, self.server.tools.describe())
        elif path == "/npu" and self.server.scheduler is not None:
            _write_json(self, 200, self.server.scheduler.stats())
        elif path == "/family-mqtt" and self.server.publisher is not None:
            _write_json(self, 200, self.server.publisher.stats())
        else:
            _write_error(self, 404, "not found")


class CognitiveNodeServer(BoundedThreadingHTTPServer):
    health_open: bool = False  # GET /health answers only when the operator opens it (health_route.py)
    identity_key: bytes | None = None  # the signing key of HYDRA-UMC-SERVER, when the operator turned the identity of the server on (server_identity.py)
    def __init__(
        self,
        address: tuple[str, int],
        workspace: Path,
        repo_root: Path,
        models_dir: Path | None = None,
        token: str = "",
        max_threads: int = DEFAULT_MAX_THREADS,
        narrator: Narrator | None = None,
        autonomy: AutonomyPolicy | None = None,
        scheduler: NpuScheduler | None = None,
        publisher: FamilyPublisher | None = None,
        tools: ToolGate | None = None,
    ) -> None:
        super().__init__(address, Handler, max_threads)
        # empty means no token (see access.py); with one, every route but the health path needs it
        self.token = token
        self.workspace = workspace
        self.repo_root = repo_root
        self.models_dir = models_dir
        # POST /narrative (llm.py) exists only with a narrator, which main.py builds when the language model is switched on
        self.narrator = narrator
        # the autonomy policy (autonomy.py), the budget of the accelerator (npu.py) and the MQTT publisher (family_mqtt.py) exist only when switched on
        self.autonomy = autonomy
        self.scheduler = scheduler
        self.publisher = publisher
        # the tools a language model may ask for and the check of a call (llm_tools.py) exist only when the tools file switches them on
        self.tools = tools
