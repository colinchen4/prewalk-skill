"""acp: optional generic persistent ACP Builder backend.

Allows any ACP-compatible CLI agent (e.g. `opencode acp`, `claude-agent-acp`,
`codex-acp`, or a custom ACP server) to run inside Prewalk's isolated persistent
worktree supervisor without altering core non-ACP workflows.

Explicit-only (`listed = False`, `in_default_chain = False`): never auto-selected
by `prewalk doctor` or `prewalk models`. Configure via `--acp-command`,
`plan.json["acp_command"]`, or `PREWALK_ACP_COMMAND`.
"""

from __future__ import annotations

import os
import shlex
import shutil
from pathlib import Path
from typing import Any

from .base import CANONICAL_EFFORTS, Auth, Backend, BackendError, Detection


def parse_acp_command(raw: Any) -> list[str]:
    """Parse an ACP server command from argv list, shell string, or PREWALK_ACP_COMMAND."""
    if raw is None:
        env_cmd = os.environ.get("PREWALK_ACP_COMMAND", "").strip()
        if not env_cmd:
            return []
        raw = env_cmd
    if isinstance(raw, str):
        parts = shlex.split(raw, posix=(os.name != "nt"))
    elif isinstance(raw, (list, tuple)):
        if not all(isinstance(part, str) and part.strip() for part in raw):
            raise BackendError("acp_command must be a list of non-empty strings")
        parts = [str(part) for part in raw]
    else:
        raise BackendError("acp_command must be a string or list of strings")
    return [p for p in parts if p]


def resolve_acp_argv(raw: Any = None) -> tuple[list[str], str]:
    """Resolve an ACP command into (argv, executable_path) or raise BackendError."""
    argv = parse_acp_command(raw)
    if not argv:
        raise BackendError(
            "acp backend requires an ACP command (--acp-command, plan.acp_command, "
            "or PREWALK_ACP_COMMAND)"
        )
    exe = argv[0]
    candidate = Path(exe)
    if candidate.is_file():
        resolved = str(candidate.resolve())
    else:
        found = shutil.which(exe)
        if not found:
            raise BackendError(f"acp executable not found: {exe}")
        resolved = str(Path(found).resolve())
    return [resolved, *argv[1:]], resolved


class AcpGeneric(Backend):
    id, track, family, binary, runtime_host = "acp", "B", "acp", "", "generic"
    weak_model, weak_effort = None, None
    supported_efforts = CANONICAL_EFFORTS
    persistent = True
    listed = False
    in_default_chain = False
    env_remove = (
        "ACP_BACKEND", "ACP_HOST", "ACP_CLIENT", "ACP_SESSION_ID",
        "ANTIGRAVITY_*", "DEVIN_MODEL", "DEVIN_PERMISSION_MODE",
        "DEVIN_REFUSAL_FALLBACK", "DEVIN_VERBOSITY",
        "WINDSURF_API_KEY", "WINDSURF_IDE_TYPE", "WINDSURF_EXT_HOST_PID",
    )
    validation = "fixture-tested generic ACP persistent client (explicit-only)"
    login_hint = "set PREWALK_ACP_COMMAND or pass --acp-command '<agent> acp'"

    def detect(self) -> Detection:
        try:
            _, exe = resolve_acp_argv()
        except BackendError:
            return Detection(False)
        return Detection(True, exe, None)

    def auth_check(self, detection: Detection | None = None) -> Auth:
        if detection and detection.installed:
            return Auth("ready", "unknown", f"configured via ACP command ({detection.path})")
        return Auth("not_installed", "unknown", self.login_hint)

    def check_model(self, model: str | None) -> str:
        chosen = (model or "").strip()
        if not chosen:
            return ""
        return super().check_model(chosen)
