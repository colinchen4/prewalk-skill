"""Persistent JSON-RPC Builder processes used by the Prewalk supervisor."""

from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import prewalk_hash
import prewalk_runtime
from builder_backends.acp_generic import resolve_acp_argv
from builder_backends.base import CANONICAL_EFFORTS, BackendError, child_env, win_wrap
from builder_backends.devin_sub import (DevinSub, effective_model_slug, find_devin_binary,
                                        resolve_acp_model_option)
from builder_backends.process import popen_group_kwargs

ACP_HOST_ENV_REMOVE = (
    "ACP_BACKEND", "ACP_HOST", "ACP_CLIENT", "ACP_SESSION_ID",
    "ANTIGRAVITY_*", "DEVIN_MODEL", "DEVIN_PERMISSION_MODE", "DEVIN_REFUSAL_FALLBACK",
    "DEVIN_VERBOSITY", "WINDSURF_API_KEY", "WINDSURF_IDE_TYPE", "WINDSURF_EXT_HOST_PID",
)

BUILDER_ENV_REMOVE = (
    "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "ANTHROPIC_MODEL",
    "ANTHROPIC_DEFAULT_*", "CLAUDE_CODE_EFFORT_LEVEL", "OPENAI_API_KEY", "OPENAI_BASE_URL",
    "OPENAI_MODEL", "CODEX_API_KEY", "DEEPSEEK_API_KEY", "KIMI_API_KEY", "KIMI_CODE_API_KEY",
    "KIMI_MODEL", "KIMI_DEFAULT_MODEL", "KIMI_CODE_MODEL", "KIMI_CODE_DEFAULT_MODEL",
    *ACP_HOST_ENV_REMOVE,
)

ACP_GENERIC_ENV_REMOVE = ACP_HOST_ENV_REMOVE


class PersistentError(RuntimeError):
    pass


class RpcError(PersistentError):
    """JSON-RPC error returned by the Builder process."""

    def __init__(self, method: str, error: Any):
        self.method = method
        self.error = error
        self.code = error.get("code") if isinstance(error, dict) else None
        super().__init__(f"{method}: {error}")


class CancelledError(PersistentError):
    pass


def _env_seconds(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "") or default)
    except ValueError:
        return default


def binary_integrity(path: str) -> dict[str, Any]:
    target = Path(path).resolve()
    if not target.is_file():
        raise PersistentError(f"Builder executable is missing: {target}")
    return {"path": str(target), "sha256": prewalk_hash.sha256_file(target),
            "size": target.stat().st_size}


def _select_permission_option(options: Any) -> str | None:
    """Choose the least-interactive allow option for an isolated worktree Builder."""
    if not isinstance(options, list):
        return None
    valid = [opt for opt in options if isinstance(opt, dict) and isinstance(opt.get("optionId"), str)]
    for target_kind in ("allow_always", "allow_once"):
        for opt in valid:
            if opt.get("kind") == target_kind:
                return opt["optionId"]
    for opt in valid:
        kind = opt.get("kind")
        if isinstance(kind, str) and kind.lower().startswith("allow"):
            return opt["optionId"]
    for opt in valid:
        ident = opt["optionId"].lower()
        name = str(opt.get("name") or "").lower()
        if "allow" in ident or "allow" in name:
            return opt["optionId"]
    return None


def _resolve_option_effort(effort: str, option: dict[str, Any] | None) -> str | None:
    """Resolve a requested effort against an ACP config option's advertised values."""
    if not option or not isinstance(option.get("options"), list):
        return effort
    values = [item["value"] for item in option["options"]
              if isinstance(item, dict) and isinstance(item.get("value"), str)]
    if not values:
        return effort
    if effort in values:
        return effort
    lower_map = {v.lower(): v for v in values}
    if effort.lower() in lower_map:
        return lower_map[effort.lower()]
    if effort in CANONICAL_EFFORTS:
        req_idx = CANONICAL_EFFORTS.index(effort)
        canonical_avail = [(CANONICAL_EFFORTS.index(v.lower()), v)
                           for v in values if v.lower() in CANONICAL_EFFORTS]
        below = [v for idx, v in sorted(canonical_avail) if idx <= req_idx]
        if below:
            return below[-1]
        if canonical_avail:
            lowest = min(canonical_avail)[1]
            raise PersistentError(f"effort {effort!r} is below ACP option minimum {lowest!r}")
    return effort


class JsonRpcBackend:
    effort_config_id = "thinking"
    auto_mode_id = "auto"
    include_additional_dirs = True
    auto_approve_permissions = True

    def __init__(self, argv: list[str], cwd: Path, run_dir: Path,
                 env: dict[str, str] | None = None, integrity: dict[str, Any] | None = None):
        self.cwd = Path(cwd)
        self.run_dir = Path(run_dir)
        self.integrity = integrity or {}
        self.events_path = self.run_dir / "builder-events.jsonl"
        self.err_path = self.run_dir / "builder.err"
        self.events_path.parent.mkdir(parents=True, exist_ok=True)
        self._events = self.events_path.open("a", encoding="utf-8")
        self._err = self.err_path.open("ab")
        self._messages: queue.Queue[dict[str, Any]] = queue.Queue()
        self._write_lock = threading.Lock()
        self._next_id = 0
        self.session_id: str | None = None
        self.last_text = ""
        self.config_options: list[dict[str, Any]] = []
        self.available_modes: list[dict[str, Any]] = []
        self.current_mode_id: str | None = None
        self.available_models: list[dict[str, Any]] = []
        self.current_model_id: str | None = None
        self.permission_decisions: list[dict[str, Any]] = []
        self.proc = subprocess.Popen(argv, cwd=str(self.cwd), stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=self._err,
                                     text=True, encoding="utf-8", errors="replace", bufsize=1,
                                     env=env, **popen_group_kwargs())
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()

    @property
    def pid(self) -> int:
        return self.proc.pid

    def _read_loop(self) -> None:
        assert self.proc.stdout is not None
        try:
            for line in self.proc.stdout:
                try:
                    message = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(message, dict):
                    continue
                with self._write_lock:
                    self._events.write(json.dumps({"direction": "agent", "message": message},
                                                   ensure_ascii=False) + "\n")
                    self._events.flush()
                self._messages.put(message)
        finally:
            self._events.close()
            self._messages.put({"type": "prewalk.process_closed", "returncode": self.proc.poll()})

    def _send(self, message: dict[str, Any]) -> None:
        with self._write_lock:
            self._events.write(json.dumps({"direction": "navigator", "message": message},
                                           ensure_ascii=False) + "\n")
            self._events.flush()
            assert self.proc.stdin is not None
            try:
                self.proc.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
                self.proc.stdin.flush()
            except (BrokenPipeError, OSError) as exc:
                raise PersistentError(f"Builder stdin is closed: {exc}") from exc

    def notify(self, method: str, params: dict[str, Any]) -> None:
        self._send({"jsonrpc": "2.0", "method": method, "params": params})

    def _update_text(self, message: dict[str, Any]) -> str | None:
        if message.get("method") != "session/update":
            return None
        params = message.get("params") or {}
        if self.session_id and params.get("sessionId") not in (None, self.session_id):
            return None
        update = params.get("update") or {}
        if update.get("sessionUpdate") == "agent_message_chunk":
            content = update.get("content") or {}
            text = content.get("text")
        elif update.get("type") == "agent_message_chunk":
            text = update.get("text")
        else:
            text = None
        return text if isinstance(text, str) else None

    def _handle_client_request(self, message: dict[str, Any]) -> None:
        method = message.get("method")
        req_id = message.get("id")
        if method == "session/request_permission":
            params = message.get("params") or {}
            chosen = (_select_permission_option(params.get("options"))
                      if self.auto_approve_permissions else None)
            if chosen is not None:
                outcome: dict[str, Any] = {"outcome": "selected", "optionId": chosen}
            else:
                outcome = {"outcome": "cancelled"}
            self.permission_decisions.append({
                "method": method,
                "outcome": outcome["outcome"],
                "optionId": outcome.get("optionId"),
            })
            self._send({"jsonrpc": "2.0", "id": req_id, "result": {"outcome": outcome}})
            return
        self._send({"jsonrpc": "2.0", "id": req_id,
                    "error": {"code": -32601,
                              "message": f"unsupported client method: {method}"}})

    def _cancel_request(self, method: str, request_id: int) -> None:
        try:
            self.notify("session/cancel", {"sessionId": self.session_id})
        except PersistentError:
            pass
        grace = _env_seconds("PREWALK_CANCEL_GRACE", 15.0)
        deadline = time.monotonic() + grace
        while time.monotonic() < deadline:
            try:
                message = self._messages.get(timeout=min(0.5, deadline - time.monotonic()))
            except queue.Empty:
                continue
            if message.get("type") == "prewalk.process_closed" or message.get("id") == request_id:
                break
        if self.proc.poll() is None:
            self.proc.kill()
        raise CancelledError(f"{method} cancelled by Navigator")

    def call(self, method: str, params: dict[str, Any], timeout: float = 600,
             idle_timeout: float | None = None,
             cancel_check: Any = None) -> dict[str, Any]:
        with self._write_lock:
            self._next_id += 1
            request_id = self._next_id
        request = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
        self._send(request)
        effective = idle_timeout if idle_timeout is not None else timeout
        deadline = time.monotonic() + effective
        self.last_text = ""
        chunks: list[str] = []
        while True:
            if cancel_check is not None and cancel_check():
                self._cancel_request(method, request_id)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise PersistentError(f"Builder request timed out: {method}")
            try:
                message = self._messages.get(timeout=min(0.5, remaining))
            except queue.Empty:
                continue
            deadline = time.monotonic() + effective
            self._handle_notification(message)
            if ("method" in message and "id" in message
                    and "result" not in message and "error" not in message):
                self._handle_client_request(message)
                continue
            text = self._update_text(message)
            if text:
                chunks.append(text)
            if message.get("type") == "prewalk.process_closed":
                self.last_text = "".join(chunks)
                raise PersistentError(f"Builder exited during {method}: {message.get('returncode')}")
            if message.get("id") != request_id:
                continue
            if "error" in message:
                self.last_text = "".join(chunks)
                raise RpcError(method, message["error"])
            self.last_text = "".join(chunks)
            return message.get("result") or {}

    def _handle_notification(self, message: dict[str, Any]) -> None:
        if message.get("method") != "session/update":
            return
        params = message.get("params") or {}
        if self.session_id and params.get("sessionId") not in (None, self.session_id):
            return
        update = params.get("update") or {}
        kind = update.get("sessionUpdate")
        if kind == "config_option_update":
            options = update.get("configOptions")
            if isinstance(options, list) and options:
                self.config_options = options
        elif kind == "current_mode_update":
            mode_id = update.get("currentModeId")
            if isinstance(mode_id, str) and mode_id:
                self.current_mode_id = mode_id

    def _option(self, *config_ids: str, category: str | None = None) -> dict[str, Any] | None:
        for cid in config_ids:
            found = next((opt for opt in self.config_options if opt.get("id") == cid), None)
            if found is not None:
                return found
        if category:
            return next((opt for opt in self.config_options if opt.get("category") == category), None)
        return None

    def _new_session(self) -> dict[str, Any]:
        params: dict[str, Any] = {"cwd": str(self.cwd), "mcpServers": []}
        if self.include_additional_dirs:
            params["additionalDirectories"] = [str(self.run_dir)]
        try:
            result = self.call("session/new", params)
        except RpcError as exc:
            if self.include_additional_dirs and exc.code == -32602:
                result = self.call("session/new", {"cwd": str(self.cwd), "mcpServers": []})
            else:
                raise
        self.session_id = result.get("sessionId")
        if not self.session_id:
            raise PersistentError("session/new returned no sessionId")
        if isinstance(result.get("configOptions"), list):
            self.config_options = result["configOptions"]
        modes = result.get("modes")
        if isinstance(modes, dict):
            avail = modes.get("availableModes")
            if isinstance(avail, list):
                self.available_modes = [m for m in avail if isinstance(m, dict)]
            cur = modes.get("currentModeId")
            if isinstance(cur, str) and cur:
                self.current_mode_id = cur
        models = result.get("models")
        if isinstance(models, dict):
            avail = models.get("availableModels")
            if isinstance(avail, list):
                self.available_models = [m for m in avail if isinstance(m, dict)]
            cur = models.get("currentModelId")
            if isinstance(cur, str) and cur:
                self.current_model_id = cur
        return result

    def start(self, model: str | None = None, effort: str | None = None) -> str:
        self.call("initialize", {"protocolVersion": 1, "clientCapabilities": {}})
        self._new_session()
        self.configure(model, effort)
        self.call("session/set_mode", {"sessionId": self.session_id, "modeId": self.auto_mode_id})
        self.current_mode_id = self.auto_mode_id
        return self.session_id

    def configure(self, model: str | None = None, effort: str | None = None) -> None:
        if not self.session_id:
            raise PersistentError("Builder session has not started")
        if model:
            result = self.call("session/set_config_option", {"sessionId": self.session_id,
                                                             "configId": "model", "value": model})
            self.config_options = result.get("configOptions") or self.config_options
        if effort:
            result = self.call("session/set_config_option", {"sessionId": self.session_id,
                                                             "configId": self.effort_config_id,
                                                             "value": effort})
            self.config_options = result.get("configOptions") or self.config_options

    def current_config(self) -> dict[str, Any]:
        cfg = {option.get("id"): option.get("currentValue")
               for option in self.config_options if option.get("id")}
        if "model" not in cfg:
            model_opt = self._option("model", category="model")
            if model_opt and model_opt.get("currentValue"):
                cfg["model"] = model_opt["currentValue"]
            elif self.current_model_id:
                cfg["model"] = self.current_model_id
        if "mode" not in cfg:
            mode_opt = self._option("mode", category="mode")
            if mode_opt and mode_opt.get("currentValue"):
                cfg["mode"] = mode_opt["currentValue"]
            elif self.current_mode_id:
                cfg["mode"] = self.current_mode_id
        return cfg

    def verify_integrity(self) -> None:
        if not self.integrity:
            raise PersistentError("Builder executable integrity is unavailable")
        current = binary_integrity(self.integrity["path"])
        if current["sha256"] != self.integrity["sha256"] or current["size"] != self.integrity["size"]:
            raise PersistentError("Builder executable changed during the run")

    def prompt(self, text: str, cancel_check: Any = None) -> dict[str, Any]:
        if not self.session_id:
            raise PersistentError("Builder session has not started")
        result = self.call("session/prompt",
                           {"sessionId": self.session_id,
                            "prompt": [{"type": "text", "text": text}]},
                           idle_timeout=_env_seconds("PREWALK_BUILDER_IDLE_TIMEOUT", 1800.0),
                           cancel_check=cancel_check)
        return {"result": result, "text": self.last_text}

    def close(self) -> None:
        if self.session_id and self.proc.poll() is None:
            try:
                self.call("session/close", {"sessionId": self.session_id}, timeout=5)
            except PersistentError:
                pass
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=5)
        self._reader.join(timeout=2)
        self._err.close()
        if self.proc.stdin:
            self.proc.stdin.close()
        if self.proc.stdout:
            self.proc.stdout.close()


class DevinJsonRpcBackend(JsonRpcBackend):
    """Devin CLI ACP backend (`devin acp`) using `thought_level` and `bypass` mode."""

    effort_config_id = "thought_level"
    auto_mode_id = "bypass"

    def start(self, model: str | None = None, effort: str | None = None) -> str:
        spec = DevinSub()
        chosen_model = model or spec.weak_model
        chosen_effort = effort if (model or effort) else spec.weak_effort
        self.call("initialize", {"protocolVersion": 1, "clientCapabilities": {}})
        self._new_session()
        self.configure(chosen_model, chosen_effort)
        if self._option("mode", category="mode") is not None:
            mode_opt = self._option("mode", category="mode")
            assert mode_opt is not None
            mode_res = self.call("session/set_config_option",
                                 {"sessionId": self.session_id, "configId": mode_opt["id"],
                                  "value": self.auto_mode_id})
            self.config_options = mode_res.get("configOptions") or self.config_options
        else:
            self.call("session/set_mode", {"sessionId": self.session_id, "modeId": self.auto_mode_id})
            self.current_mode_id = self.auto_mode_id
        return self.session_id

    def configure(self, model: str | None = None, effort: str | None = None) -> None:
        if not self.session_id:
            raise PersistentError("Builder session has not started")
        spec = DevinSub()
        target_model = model
        target_effort = effort
        if target_model:
            try:
                target_model = spec.check_model(target_model)
            except BackendError as exc:
                raise PersistentError(str(exc)) from exc
            model_opt = self._option("model", category="model") or {}
            options = model_opt.get("options") if isinstance(model_opt.get("options"), list) else []
            target_model, target_effort = resolve_acp_model_option(target_model, options, target_effort)
            result = self.call("session/set_config_option", {"sessionId": self.session_id,
                                                             "configId": model_opt.get("id", "model"),
                                                             "value": target_model})
            self.config_options = result.get("configOptions") or self.config_options
        if target_effort:
            try:
                resolved_effort = spec.resolve_effort(target_effort, target_model)
            except BackendError as exc:
                raise PersistentError(str(exc)) from exc
            effort_opt = self._option(self.effort_config_id, category="thought_level")
            if resolved_effort and effort_opt is not None:
                resolved_effort = _resolve_option_effort(resolved_effort, effort_opt)
                result = self.call("session/set_config_option", {"sessionId": self.session_id,
                                                                 "configId": effort_opt["id"],
                                                                 "value": resolved_effort})
                self.config_options = result.get("configOptions") or self.config_options

    def current_config(self) -> dict[str, Any]:
        cfg = super().current_config()
        effective = effective_model_slug(cfg.get("model"), cfg.get(self.effort_config_id))
        if effective:
            cfg["effective_model"] = effective
        return cfg


class GenericAcpJsonRpcBackend(JsonRpcBackend):
    """Generic persistent ACP client with dynamic configOptions/modes/permission negotiation."""

    include_additional_dirs = False
    auto_mode_candidates = ("bypass", "auto", "bypassPermissions", "dontAsk", "full-access", "yolo")
    effort_config_candidates = ("thinking", "thought_level", "reasoning_effort", "effort")

    def _pick_auto_mode(self) -> tuple[str | None, str | None, str | None]:
        mode_opt = self._option("mode", category="mode")
        if mode_opt and isinstance(mode_opt.get("options"), list):
            opt_values = {str(o["value"]).lower(): str(o["value"])
                          for o in mode_opt["options"]
                          if isinstance(o, dict) and isinstance(o.get("value"), str)}
            for candidate in self.auto_mode_candidates:
                if candidate.lower() in opt_values:
                    return "config_option", mode_opt["id"], opt_values[candidate.lower()]
        if self.available_modes:
            mode_ids = {str(m["id"]).lower(): str(m["id"])
                        for m in self.available_modes
                        if isinstance(m.get("id"), str)}
            for candidate in self.auto_mode_candidates:
                if candidate.lower() in mode_ids:
                    return "set_mode", None, mode_ids[candidate.lower()]
        return None, None, None

    def start(self, model: str | None = None, effort: str | None = None) -> str:
        self.call("initialize", {"protocolVersion": 1, "clientCapabilities": {}})
        self._new_session()
        self.configure(model, effort)
        via, config_id, mode_id = self._pick_auto_mode()
        if via == "config_option" and config_id and mode_id:
            res = self.call("session/set_config_option",
                            {"sessionId": self.session_id, "configId": config_id, "value": mode_id})
            self.config_options = res.get("configOptions") or self.config_options
            self.current_mode_id = mode_id
        elif via == "set_mode" and mode_id:
            try:
                self.call("session/set_mode", {"sessionId": self.session_id, "modeId": mode_id})
                self.current_mode_id = mode_id
            except RpcError as exc:
                if exc.code != -32601:
                    raise
        return self.session_id

    def configure(self, model: str | None = None, effort: str | None = None) -> None:
        if not self.session_id:
            raise PersistentError("Builder session has not started")
        if model:
            model_opt = self._option("model", category="model")
            if model_opt is not None:
                res = self.call("session/set_config_option",
                                {"sessionId": self.session_id, "configId": model_opt["id"],
                                 "value": model})
                self.config_options = res.get("configOptions") or self.config_options
                self.current_model_id = model
            elif self.available_models or self.current_model_id is not None:
                self.call("session/set_model", {"sessionId": self.session_id, "modelId": model})
                self.current_model_id = model
            else:
                try:
                    res = self.call("session/set_config_option",
                                    {"sessionId": self.session_id, "configId": "model",
                                     "value": model})
                    self.config_options = res.get("configOptions") or self.config_options
                    self.current_model_id = model
                except RpcError as exc:
                    if exc.code in (-32601, -32602):
                        self.call("session/set_model",
                                  {"sessionId": self.session_id, "modelId": model})
                        self.current_model_id = model
                    else:
                        raise
        if effort:
            effort_opt = self._option(*self.effort_config_candidates, category="thought_level")
            if effort_opt is not None:
                resolved = _resolve_option_effort(effort, effort_opt)
                if resolved:
                    res = self.call("session/set_config_option",
                                    {"sessionId": self.session_id, "configId": effort_opt["id"],
                                     "value": resolved})
                    self.config_options = res.get("configOptions") or self.config_options


def create_backend(backend_id: str, cwd: Path, run_dir: Path,
                   model: str | None, effort: str | None,
                   acp_command: Any = None) -> JsonRpcBackend:
    if backend_id == "mock":
        script = Path(__file__).resolve().with_name("mock_persistent_builder.py")
        env = child_env(os.environ, BUILDER_ENV_REMOVE,
                        {"PREWALK_MOCK_TRACE": str(run_dir / "mock-session.json")})
        return JsonRpcBackend([sys.executable, str(script)], cwd, run_dir, env,
                              integrity=binary_integrity(str(script)))
    if backend_id == "kimi-sub":
        import shutil

        executable = shutil.which("kimi") or "kimi"
        return JsonRpcBackend([executable, "acp"], cwd, run_dir,
                              child_env(os.environ, BUILDER_ENV_REMOVE),
                              integrity=binary_integrity(executable))
    if backend_id in ("devin-sub", "devin"):
        executable = find_devin_binary() or "devin"
        return DevinJsonRpcBackend([executable, "acp"], cwd, run_dir,
                                   child_env(os.environ, BUILDER_ENV_REMOVE),
                                   integrity=binary_integrity(executable))
    if backend_id in ("acp", "acp-generic"):
        try:
            argv, executable = resolve_acp_argv(acp_command)
        except BackendError as exc:
            raise PersistentError(str(exc)) from exc
        return GenericAcpJsonRpcBackend(win_wrap(argv), cwd, run_dir,
                                        child_env(os.environ, ACP_GENERIC_ENV_REMOVE),
                                        integrity=binary_integrity(executable))
    raise PersistentError(f"{backend_id}: persistent Builder is not implemented; use the legacy adapter")
