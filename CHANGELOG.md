# Changelog

All notable changes to this project are documented here.

## [Unreleased]

- Repository structure: the number of automated tests shown in the tree and in the picture is the current one (565).
## [0.2.6] - Audit log check fix and tests of the limits and failures

### Added

- A screenshot of the command line in the README, in the eight languages, from a real run with made-up sample data.

- READMEs: the safety note says which real machines motion commands have moved (a 3D printer and a pick and place machine, not a CNC or a laser).

### Changed

- The README files in the eight languages state the current number of automated tests, 565.
- The identity module is the current shared copy.
- The headers of the host guard are typed, so the type check passes.
- The lock of the shared tools records the current text of `tools/status_lights.py` and `tools/universal_readme_check.py`.
- The name and e-mail of the author are now in the file headers.

### Fixed

- Checking an audit log that holds a line which is a JSON array now names that line as not being a log line (`ValueError`) instead of failing with a `TypeError`.

### Tests

- `tests/test_coverage_gaps.py` covers the limits and failures that had no test: the weight probe (inspection limit, checked the same whatever order the file system lists a directory in, empty files, suffix case, filesystem errors), the Hailo backend failing closed (no runtime, device refusing the model, failed generation then recovery), the simulator without facts, the autonomy configuration (more than 256 sources, bad confirmation proof, audit sizes out of range), the audit log reopened over damaged lines, the chain check on lines that are not log lines, and the busy and statistics answers of the routes.

## [0.2.5] - No user profile folder in the CLI reference, a stricter check and no scheduled workflows

- **The shared project tool is refreshed:** `doctor` counts a CHANGELOG note written right under the version heading, and the ecosystem release check reports a clear problem when `repositories` is not a list.
- **The README is regenerated from its source:** the iOS app is listed as SwiftUI in the related repositories, in the eight languages.

- **The shared tool lock no longer names the removed workflow:** `tools/shared_tools.lock.json` drops `dashboard-dispatch.yml`, which is not part of the repository any more.

- **No workflow runs on a timer any more:** the scheduled triggers (and the notice sent to the central dashboard, where there was one) are removed, so GitHub Actions only works on the software of this repository when it changes or when a person starts it.

- **The example output in `docs/CLI_REFERENCE.md` no longer shows a folder of a user profile:** the workspace and the model folder are written as `<workspace-root>`. `tools/extra_checks.py` also fails when a versioned text file holds a path into a user profile (`C:/Users/<name>/...`, with backslashes or seen from WSL), tested in `tests/test_profile_paths.py`.

## [0.2.4] - Hardening and fixes

- **Saying "a person confirmed it" is no longer enough to execute (behaviour change):** `execute_with_confirmation` was granted on the flag `humanConfirmed` that the caller sends. It now needs the signed proof of that action (`confirmationProof` with `approvalKeyFile` or `voiceKeyFile`); with no key configured the answer is `needs_confirmation`. `"confirmationProof": {"required": false}` restores the old behaviour.

- **Every tool a model may ask for has a category:** `read` or `propose` (`"category"` in the tools file; `propose` when it says nothing), and `GET /tools` and `POST /tools/check` answer it. The list of forbidden words in a name stays as a second net, and the documentation no longer presents it as the guarantee.

- **A web page can no longer use this service through the browser of its own machine:** with no token configured, a page opened on the same computer could point its domain at 127.0.0.1 (DNS rebinding) and read from and post to the API. While the service listens on loopback with no token, a request whose `Host` or `Origin` header does not name this machine now gets `421`; `HYDRA_UMC_COGNITIVE_NODE_ALLOWED_HOSTS` lists other names to accept (comma separated). A service with a token is not affected.

- **A number too large for a float is refused instead of failing with an overflow:** every check of a finite number now goes through one helper, and a test keeps `math.isfinite` from being called anywhere else in the package.

- **The refusals of the confirmation proof are covered by tests:** malformed, forged, expired and misdirected proofs, a validity window that is not acceptable, and key files that cannot be used.

## [0.2.3]

- **The tools a language model may ask for are a closed list checked on the server (`HYDRA_UMC_COGNITIVE_NODE_TOOLS_CONFIG`, `docs/TOOLS.md`):** off by default (`GET /tools` and `POST /tools/check` answer 404 while it is off). A tool exists only when the file lists it; its arguments are exactly the declared ones, each with its type and an enumeration, a range or a short text of an allowed shape (a free text cannot be declared); a name that stands for raw motion or raw bus access is refused when the file is read. A call is answered as understood or refused with a stable reason code, and nothing is carried out here.
- **Token and password files saved with a byte order mark are read:** a file written by an editor of Windows as "UTF-8 with BOM" kept the mark in front of the secret, so the credential was refused or could not be sent in a header. The mark is dropped now; a file in another encoding (UTF-16) is refused with a clear message. The same holds for the identity key file of the server (shared module of the SDK).
- **The autonomy page says who asks:** the VLA engine and the voice interface can now ask the node before they hand out a confirmation, with the subject and the proof (off by default in both).
- **The node can ask for the proof of a confirmation:** with `confirmationProof.required` in the autonomy file, `execute_with_confirmation` is allowed only with a genuine, current, unused `ConfirmationProof` (signed by the VLA engine or the voice interface) for that action and machine; `humanConfirmed` alone is not enough. Off by default.
- **A source of the autonomy policy can have a credential of its own:** in the policy file a source may be written as `{"level": "propose", "tokenFile": "/path"}`; a request that names that source gets `deny` (reason `source_credential`, in the eight languages) unless its bearer token is the one in the file, so the name of a service can no longer be used by a caller that holds only the token of the node. The short form keeps working, a source without `tokenFile` behaves as before, the audit line of a source with a credential says `credential`, and the policy route lists only the names. Tests cover the right token, a missing one, the token of the node, the old form and a file that cannot be used.


## [0.2.2]

- **The SDK pin and the shared tools are up to date:** the SDK dependency names the newest release tag, and the shared tools are the canonical copies again.
- **A simulation bench for the hub:** `tests/test_simulation_bench.py` runs the real probe and the real narrator against stand-ins of the children of the family (healthy, sick, closed route, slow, garbled, oversized, not there) and against a simulated language model with a fixed seed, a lost accelerator, a busy accelerator and a model that answers with control characters or nothing. The workflow "Simulation bench" runs it on every change and `docs/SIMULATION.md` describes it. The manifest now declares the evidence level `simulator`.
- **The coverage of the tests is measured on every change:** the workflow "Coverage floor" runs the whole suite under line and branch coverage and fails when it falls under 92 %.
- **The family publisher, the shared HTTP helpers and the metrics text are tested at their edges:** `tests/test_family_mqtt_edges.py` (configuration keys that are refused, packets over the size of the standard, credential files, a broker that is not there, refused or half-answered connections, a publisher whose snapshot or broker fails), `tests/test_http_common_edges.py` (bodies that are too long, not a number, not JSON or not an object, repeated query names, the bearer token, the limit of simultaneous requests) and `tests/test_service_metrics_edges.py` (labels, escaping, the health of the service when a check fails).

- **`family-status --remote` reads the manifests of the children from their published repositories (off by default):** with a workspace that has no checkouts, `--remote` (and `--remote-ref`, a plain branch or tag name, `main` by default) fetches `hydra-umc.project.json` of each expected child from `raw.githubusercontent.com/JuanenRac` and gives the same result as the local check. Only that one address shape is ever requested, redirects are not followed, an answer larger than a local manifest is dropped, and any failure is "not found" like a missing checkout; it cannot be combined with `--probe`. `manifest.parse_child_manifest` is the shared parser. `tests/test_family_remote.py` (18 tests, no network).

- **README: the platform statement:** a note says that where the README speaks of the CM5 it means the pilot bench that runs today, and that the target platform of HYDRA-UMC, an NVIDIA Jetson Orin NX 16 GB, is a design that has not been built or tested.
- **`family-status` can judge the versions of the children against minimums:** `HYDRA_UMC_FAMILY_MINIMUMS=FILE` names a JSON file of `"HYDRA-UMC-VOICE-UI": "0.2.0"` pairs (three or four numbers; a pair that cannot be read is dropped, a file that is missing, too large or not an object gives no minimums). With minimums, each child of the answer carries `minimum_version` and `compatible` (`false` for a child older than its minimum, compared as numbers and not as text; `null` when the child is missing or has no minimum) and the answer carries `all_children_compatible`. Without them the answer is the one it was. Off by default. Tested with generated manifests and files.

- **The start of the service is tested with stand-ins for the server and the optional parts:** `tests/test_main_serve.py` (17 tests) checks what `serve` builds from each configuration file, that a bad key file, a language model without its place in the accelerator budget and the autonomy policy on an open address without a credential stop it with exit 2 before it listens, what it announces, that a configuration that is switched off builds nothing, that the family snapshot of the publisher reads the family, and that the publisher is stopped and the server closed even when serving fails. Line coverage of `main.py` goes from 69 % to 97 %.

- **The identity of the server is tested at its edges:** `tests/test_server_identity_edges.py` (60 tests) checks every reason a token is refused (shape, header, algorithm, signature, expiry, claims), the key files, the choice of key by flag or environment, the decision of `accepts` for each method and role, and the probe and its command line against a small local service. Line coverage of `server_identity.py` goes from 63 % to 98 %.

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.1] - The build test of the repository compiles only on CI or when allowed: for the stacks that compile (rust, go, android, flutter, firmware-c), tools/buildtest.py prints BUILDTEST=SKIPPED with exit status 2 on a plain PC, never a... (and 1 more changes)

- **The build test of the repository compiles only on CI or when allowed:** for the stacks that compile (`rust`, `go`, `android`, `flutter`, `firmware-c`), `tools/build_test.py` prints `BUILD_TEST=SKIPPED` with exit status 2 on a plain PC, never a pass; `ALLOW_LOCAL_BUILD=1` allows it and a CI runner always may. The `python` and `node` stacks are not locked.

- **With the identity of HYDRA-UMC-SERVER on, nothing is open:** the health path of the service and `GET /health` ask for an identity too, and a token of the server whose expiry is not a finite number, or that was issued in the future, is refused. `python -m hydra_umc_cognitive_node.server_identity probe --port PORT --key-file FILE` is the probe of a container: it signs a short-lived token of its own with the key file. Without the switch nothing changes.

## [0.2.0] - The identity of HYDRA-UMC-SERVER, off by default (serve --identity-key-file FILE, or HYDRAUMCCOGNITIVENODEIDENTITYKEYFILE): the service verifies the signed token (HS256 JWT with exp, username and role) that the server issues... (and 2 more changes)

- **The identity of HYDRA-UMC-SERVER, off by default (`serve --identity-key-file FILE`, or `HYDRA_UMC_COGNITIVE_NODE_IDENTITY_KEY_FILE`):** the service verifies the signed token (HS256 JWT with `exp`, `username` and `role`) that the server issues at login and accepts it next to its own token. A viewer may read but not change, a request with no credential is refused even on loopback, and an address that is not loopback no longer needs a token of the service. The key is the signing key of the server, read from a file that only the group of the service may read, at least 32 characters; without the switch nothing changes. `server_identity.py` is the canonical copy of the SDK. 2 tests.

- **The manifest declares the uniform `GET /health` route and the probe falls back to `/stats`:** `service.health_path` is `/health` now. A service keeps that route closed (404) until its own switch opens it, so the probe of the children asks `/stats` after a 404 on `/health`; any other answer stands as it is.

- **The check for model weights uses the probe the family shares:** `model_weights.py` (vendored byte for byte from the shared SDK, kept identical by its sync) replaces the walk that this node and VLA-ENGINE each had; the node still accepts any weight format it can provision. Nothing changes in what `family-status` reports: the same tests (a `.gitkeep`, an empty file, a symbolic link or a tokenizer is not a model) pass against the shared walk.

## [0.1.9] - The service answers a uniform GET /health that is closed by default and opens only with an explicit switch

- **A uniform `GET /health`, closed by default:** `serve --health-open` (or `HYDRA_UMC_COGNITIVE_NODE_HEALTH_OPEN=1`) makes the service answer `GET /health` with `{"status": "ok", "service": ..., "version": ...}`, the same body in every service of the family, so a watchdog reads the health of any of them the same way. Without the switch the route answers `404` like a route that does not exist. A caller that is not on loopback must present the bearer token of the service (a service started without a token never answers one). The body carries no path, configuration or secret; the health path the manifest declares does not change.

## [0.1.8] - A central autonomy policy with a chained audit log, a budget of the accelerator shared between the consumers and the state of the family published over MQTT

- **An autonomy policy, off by default (`serve --autonomy-config FILE`, `docs/AUTONOMY.md`):** the node is the one place that says how far an output of the AI services may go: inform, propose, or execute with the confirmation of a person. A source that is not in the file may only inform, a request above the level granted is denied, the messages come in the eight languages, and every decision goes to an audit log chained by SHA-256 (`POST /autonomy/evaluate`, `GET /autonomy/policy`, `GET /autonomy/audit`). An audit that cannot be written gives no decision, and the policy refuses to start on an address that is not loopback without the bearer token. New `autonomy.py` and `tests/test_autonomy.py`.
- **A budget of the accelerator, off by default (`serve --npu-config FILE`, `docs/NPU_BUDGET.md`):** the Hailo-10 is handed out to the VLA engine, the speech-to-text and the language model with leases that expire, a queue ordered by priority and a longest wait per consumer (`POST /npu/acquire`, `POST /npu/release`, `GET /npu`); the language model of `POST /narrative` takes a lease around each narrative. It decides who may and opens no device. Tried with threads that stand in for the services, never on a Hailo-10. New `npu.py` and `tests/test_npu.py`.
- **The state of the family on a retained MQTT topic, off by default (`serve --mqtt-config FILE`, `docs/FAMILY_MQTT.md`):** the readiness of the four children goes to `hydra/cognitive/family` when it changes and once in a while, and `{"online": false}` when the node stops, so the Studio and the phones need not ask. No path in the payload, TLS or a plaintext choice made on purpose for a broker that is not on this machine, no new dependency. New `family_mqtt.py` and `tests/test_family_mqtt.py`.

## [0.1.7] - A narrative route that takes only facts and writes the sentence in eight languages, with a simulator backend and a Hailo backend

- **`POST /narrative`, a local language model for trend summaries, off by default:** with `--llm-config FILE` (or `HYDRA_UMC_COGNITIVE_NODE_LLM_CONFIG`) and `"enabled": true` the node writes a short sentence from the numbers of a trend summary, in the eight languages. It takes facts only (identifiers of plain characters, finite numbers, a direction, a language), builds the prompt itself, cleans the answer and needs the bearer token when the node has one; a request that is not facts is a `400` and an unavailable accelerator or a busy model a `503`. The backends are a deterministic `simulator` (also with an `altered` variant that changes a number, to prove that the caller's check rejects it) and the Hailo-10 through HailoRT, written but never run on a real accelerator, which fails closed. Without the file the route does not exist. See `docs/NARRATIVE.md`. New `tests/test_llm.py`.

- **An optional bearer token and a limit on simultaneous requests, from the HTTP helpers shared with the other Python services:** `serve --token-file FILE` (or `HYDRA_UMC_COGNITIVE_NODE_TOKEN`, at least 16 characters; off by default) makes every route but `GET /stats` (the health path of the container health check and the service registry) need `Authorization: Bearer <token>`, compared in constant time, including `GET /metrics`. Without a token the API answers anyone who can reach it as before, and binding an address that is not loopback without one is reported on the standard error each time (the container image does it on purpose). `--max-threads` (1 to 1024, 32 by default) bounds the requests handled at the same time and one more is answered `503` with `Retry-After` at once. `http_common.py` is the canonical copy of HYDRA-UMC-SDK, kept identical by its sync script; a test compares it when the SDK checkout is next to this repository.
- **`GET /metrics` in the text format of Prometheus:** the version, the uptime, the responses by class of status (2xx to 5xx) and the health, the aggregate of the checks of the service; only numbers about the service, never a path, an address, a token or a body. Open like `/stats`. The code is the canonical `service_metrics.py` of HYDRA-UMC-SDK, copied byte for byte. 3 tests against a real server.

## [0.1.6] - The compose file checked by the tests without Docker and the universal README

- **`docker-compose.yml` is checked by the tests without Docker:** it must parse, every service must say where its image comes from, a dependency must name a service of the file, a build context that exists must hold a Dockerfile, and healthchecks and published ports must be well formed (PyYAML joins the development extras).
- **README in the universal layout:** the README and its seven translations follow the layout that the four families share (22 sections in a fixed order), with an architecture picture and a repository-structure picture drawn from `docs/architecture.json` and `docs/structure.json`; the CI validator checks both pictures and the file tree. Where the repository has a service or an MQTT transport, the README now says how to start it and which environment variables it reads.

- **The layout of the README is checked in the CI:** the validator runs `tools/universal_readme_check.py` and lists, as a warning, what differs from the universal layout of the README.

## [0.1.5] - `family-status --probe` asks the running children for their health

- **`family-status --probe` asks the running children for their health.** `src/hydra_umc_cognitive_node/probe.py`: one GET to the health route each child's manifest declares (`/stats` otherwise) with a 2 s timeout; it reports whether the child answered, the status, the latency and the verdict in its answer, and exits non-zero when one is not well. `GET /family-status?probe=1` does the same. Where the children are is fixed at start (loopback ports, or `HYDRA_UMC_COGNITIVE_NODE_CHILD_URLS`, which docker-compose.yml sets for the stack). The compose images are tagged `HYDRA_UMC_<NAME>_VERSION` or `latest` instead of an invented `1.0.0` (`family-versions` prints the lines from the manifests), the vla-engine service mounts `models/` where the engine looks for it (it reported `no_model_weights` in a container whatever was provisioned), and a workflow runs `docker compose config`. Tried against stand-in services.
- The manifest declares the health route of the service (`/stats`), so the service registry, the ecosystem status of the server and the watchdog know where to probe it.
- Building no longer changes the version; raising it is the explicit `bump` command (`python tools/hydra_project_tool.py bump`). The build scripts only report the version they built, and CI fails if a build script runs a bump.
- The build and run scripts use the Python of the `.venv` directly instead of an activate script, and create the venv with the `py` launcher when there is one; CI fails if a script activates a venv.
- The banner follows the animated style of the ecosystem banners, with the name, the kind and the technologies of the project.
- Added `tools/hydra_project_tool.py`: the same `validate`, `test`, `version`, `status` and `bump` commands in every repository. The checks run with `HYDRA_UMC_CI=1` and fail if the version changes; only `bump` changes it.

## [0.1.4]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.
- The licence is written as GPL-3.0-or-later in every header and in the package metadata.

## [0.1.3] - A container can actually see its children and its weights

- **Docker deployment:** inside the image the package is installed in site-packages, so the "parent of the repository" defaults pointed at nothing and `/family-status` reported every child and the weights as missing. `serve` and `family-status` now take `--models-dir` (and the `HYDRA_UMC_COGNITIVE_NODE_WORKSPACE` / `HYDRA_UMC_COGNITIVE_NODE_MODELS_DIR` variables), the image passes them explicitly, and the compose file mounts the four children's manifests under `/workspace`.
- **Compose file:** the services publish their ports on the host's loopback (where the Server's proxy looks for them), `depends_on` waits for healthy services, the Voice UI gets the confirmation-signing secret it needs so a restart no longer invalidates confirmations, the node no longer claims the Hailo device it never opens, the obsolete `version` key is gone and the comments no longer describe service-to-service flows that do not exist yet.
- **Service:** a request can no longer choose which directory `/family-status` scans (it answers 400), `/stats` no longer reveals the absolute workspace path, and the weights probe stops after 20,000 files instead of walking a whole model snapshot on every request.
- **Repository:** `models/` and `os/` are kept as placeholders (weights are ignored by git), `build.sh`/`build.bat` compile the whole package instead of a fixed list of four files, and the manifest maturity reads functional.
- **Docs:** the CLI reference shows the current version and children, and the README documents the fixed workspace in all languages (35 tests).

## [0.1.2] - Idle connections dropped, Portuguese README

- **Idle connections are dropped:** the HTTP handler of `serve` had no connection timeout, so a client that opened a connection and sent nothing held a handler thread forever. A silent client is now dropped after 15 seconds; the limit covers socket I/O only, never the time a check takes.
- **Tests:** a new test covers the dropped idle connection (34 tests).
- **Docs:** the README test count and the sample version line are corrected, and a README in Portuguese (`README_por.md`) joins the other translations.

## [0.1.1] - Dockerfiles for all 4 children, stricter manifest/model checks

- **All 4 children now have a real Dockerfile** (HYDRA-UMC-VOICE-UI,
  HYDRA-UMC-SEMANTIC-PLANNER, HYDRA-UMC-VLA-ENGINE, HYDRA-UMC-DOCS-QA):
  this repo's own
  `docker-compose.yml` referenced 4 child images with no Dockerfile of
  their own, so `docker compose up` could never actually work. Each new
  Dockerfile mirrors the exact `--addr`/`--port` (or, for Voice-UI,
  `--host`/`--port`) CLI its own real CM5 systemd unit already runs,
  bound to `0.0.0.0` instead of `127.0.0.1` - a container's own network
  namespace is the real isolation boundary here, not the loopback bind,
  and `127.0.0.1` inside a container would be unreachable from this
  node's own container over the compose network. Voice-UI's own
  `docker-compose.yml` service now also requires a real
  `HYDRA_UMC_VOICE_UI_TOKEN` at run time (its gateway already refuses to
  bind beyond loopback without one, by design - never baked into the
  image). DOCS-QA's own Dockerfile points `--docs` at its real, copied-in
  docs instead of relying on a `pip install`-fragile default. Not
  build-tested (no Docker runtime on this dev machine) - every path/flag
  matches what each child's own systemd unit already runs live on the
  real CM5, same standard as HYDRA-UMC-VISION-NODE's own sibling
  Dockerfiles (0.0.7).
- **Strict child-manifest fields:** family discovery accepts `name`, `version`,
  `maturity` and `role` only as non-empty text. Numeric, array or blank values
  now degrade to unavailable instead of being coerced into an apparent contract.
- **Conservative shared-model readiness:** `family-status` no longer treats
  any file or directory under `models/` as runnable weights. It reports
  `present` only for a non-empty local candidate artifact with a recognised
  Hailo/LLM weight extension, ignores symlinks, and continues to make no
  physical-runtime compatibility claim.
- **Documented evidence boundary:** `docs/CLI_REFERENCE.md` now defines the
  exact readiness criterion and distinguishes local inventory evidence from
  Hailo-10 validation on real hardware.

## [0.1.0] - This repo's own Dockerfile, plus real resource limits and healthchecks for the whole compose stack

`docker-compose.yml`'s own `cognitive-node` service declared `build: .`, but this repo never actually
had a `Dockerfile` at its root - `docker compose up` could never have succeeded even after all 4
children gained their own Dockerfiles, since the top-level service itself had nothing to build. New
`Dockerfile` mirrors the same real `--addr`/`--port` (8096) the CM5 systemd unit
(`systemd/hydra-umc-cognitive-node.service`) already runs, non-root, matching that unit's own user.
Also added to every service in `docker-compose.yml`: a real `mem_limit` (mirroring each service's own
already-chosen `MemoryMax` from its systemd unit - never a new, invented number) and a `healthcheck`
against each service's own real, already-existing lightweight GET route (`/health` for Voice-UI,
`/stats` everywhere else), so an unhealthy container is now detectable instead of silently accepting
unlimited memory and no liveness signal.

## [0.0.9]

- **`models.py`** - the shared model-weights inventory check now walks `models/` with `os.walk(followlinks=False)` instead of `Path.rglob("*")`. On every Python release this project actually declares support for (`requires-python >=3.10`, i.e. everything before 3.13), `rglob("*")` has no way to refuse recursing into a symlinked subdirectory, silently defeating the "does not follow symlinked directories" guarantee the function already documented for itself.
- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.0.8] - The 0.0.7 workspace approach was unreadable by its own service account

- **`systemd/hydra-umc-cognitive-node.service`** - `--workspace` no
  longer points at a symlink to the real sibling-repo checkout root.
  Live-verified failure on the real CM5 this was first installed on:
  that checkout root lives under the operator's own home directory,
  itself `0700` (Debian's own default) - unreadable by this service's
  own unprivileged account no matter how `ProtectHome` is set (see
  HYDRA-UMC-VISION-NODE's own CHANGELOG, 0.0.6, for the full writeup -
  same real bug, found there first). `install_cognitive_node.sh` now
  copies out just each expected child's small `hydra-umc.project.json`
  into a real `root:root 0755` tree under `/opt` instead - `ProtectHome`
  reverts to this family's usual `true`.

## [0.0.7] - Real v0: JSON/HTTP server mode, plus CM5 deployment

- **`api.py`** (new) - `GET /family-status` reaches the exact same
  `check_family_status()`/`family_status_to_dict()` the CLI's own
  `family-status --json` already runs - reuses that one JSON shape
  rather than inventing a second. Real gap this closes: this project's
  own readiness check was only ever reachable as a one-shot CLI.
- **`main.py`** - new `serve` subcommand (`--workspace`/`--addr`/`--port`,
  default `127.0.0.1:8096`).
- **`systemd/hydra-umc-cognitive-node.service`** (new) - unit for
  `HYDRA-UMC-OS/provisioning/install_cognitive_node.sh` (new, that repo).
  `--workspace` points at a symlink to the real sibling-checkout root
  already on the CM5, rather than a second copy - `ProtectHome` is
  `read-only`, not the family's usual `true`, since that root lives
  under the operator's home directory (same real lesson from
  HYDRA-UMC-VISION-NODE's own install).
- 6 new tests (`tests/test_api.py`, real end-to-end HTTP, reusing this
  repo's own `tests/test_family.py` fixture shapes) - 32 total.

## [0.0.6] - Versioned family-status schema, resource-limited manifest reads, shared-model degradation

- **A real, versioned JSON schema for `family-status`** (`family.py`'s `family_status_to_dict()`, `FAMILY_STATUS_SCHEMA_VERSION`) - the one real input/output contract this integration hub has today. New `family-status --json` prints it directly; the existing human-readable table is unchanged. Every field is real data the check already computed - `schema_version`, `shared_models.{present,path}`, one entry per child (`name`/`present`/`version`/`maturity`/`role`), `all_children_present`.
- **A real resource limit on sibling manifest reads** (`manifest.py`'s `MAX_MANIFEST_BYTES`, 64 KiB) - a corrupted or malicious sibling checkout whose `hydra-umc.project.json` has been replaced by an oversized file now degrades to "not found", the same as any other malformed manifest, instead of being read unbounded into memory.
- **Real degradation-awareness when this node's own shared model weights are missing** (`models.py`, new) - `docker-compose.yml` already documents that this repo owns the quantized LLM/VLA weights (`models/`) shared by its four children; `check_shared_models()` is a real, honest check of that real (currently empty, unprovisioned-on-this-machine) directory. `family-status` now always reports `Shared model weights: present`/`MISSING` in its text output and `shared_models` in its JSON output, so a caller can tell "children are checked out" apart from "children can actually run a model" without inventing a fake ready state.
- 11 new tests (`test_models.py` new, plus additions to `test_manifest.py`/`test_family.py`/`test_cli.py`) = 23 total, including the real oversized-manifest rejection, the real schema-shape assertions for both the all-present and some-missing cases, and both CLI output modes.
- Real verification beyond the test suite: ran `family-status`/`family-status --json` against the actual local ecosystem checkout - correctly reported all 4 real children present with their real, independently-verified version/maturity, and honestly reported this machine's real, empty `models/` directory as missing.

## [0.0.5] - Real v0 family-readiness check

- `manifest.py` - a real, minimal, defensive reader for a sibling repo's own `hydra-umc.project.json` (name/version/maturity/role), returning `None` for every real failure mode (missing checkout, missing file, malformed JSON, missing field) rather than raising.
- `family.py` - `check_family_status()`: a real check of this node's four real children (`HYDRA-UMC-VLA-ENGINE`/`HYDRA-UMC-VOICE-UI`/`HYDRA-UMC-SEMANTIC-PLANNER`/`HYDRA-UMC-DOCS-QA`) against a real local workspace, reading each one's own manifest rather than a second hand-maintained list.
- `main.py` - new `family-status [--workspace PATH]` subcommand, defaulting to this repo's own parent directory (the real sibling-checkout layout this whole ecosystem already uses). Bare invocation is unchanged: identity/version/role.
- 12 new real tests (`tests/`) - manifest reading for every real failure mode, family-status coverage for all-present/some-missing/none-present, and a real end-to-end CLI round-trip.
- Real verification beyond the test suite: ran `family-status` against the actual local ecosystem checkout on this machine - correctly reported `HYDRA-UMC-VLA-ENGINE` as still `scaffolding` and the other three real siblings as `functional`, matching their real, independently-verified state.

## [0.0.4]

- Copyright/license header on every source file and build/run script.
- `CHANGELOG.md` (this file).
- Extended documentation across `README.md` and its 4 translations:
  advanced technical/architecture section, detailed build/run
  troubleshooting, and a full "Related Projects" section.

- Inline comments explaining the *why* behind non-obvious decisions
  (versioning scheme, src-layout, `docker-compose.yml` wiring).

## [0.0.0]

- Initial Python scaffolding: `pyproject.toml` (setuptools, src-layout),
  `src/hydra_umc_cognitive_node/__init__.py` + `main.py` (real entry
  point - prints identity/version/role, exits 0).
- `bump_version.py` - version bump applied to
  `pyproject.toml` and mirrored into `__init__.py`.
- `build.sh` / `build.bat` - create/activate a venv, install the package
  editable, verify it compiles and imports.
- `run.sh` / `run.bat` - run the entry point.
- `docker-compose.yml` - integration map wiring this node (the parent)
  to its four children (VLA-Engine, Voice-UI, Semantic-Planner, Docs-QA)
  as sibling services on the same Hailo-10 + CM5 hardware, including
  `/dev/hailo0` passthrough and the shared `models/`/`os/` mounts.
