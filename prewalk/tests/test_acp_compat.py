from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))
import builder_backends as bb  # noqa: E402
import persistent_backends  # noqa: E402
import prewalk  # noqa: E402
import prewalk_builder  # noqa: E402
import prewalk_plan  # noqa: E402
import prewalk_runtime  # noqa: E402
from fakebins import isolated_env, make_bin_dir  # noqa: E402


FAKE_GENERIC_ACP = r'''
import json
import os
import sys
from pathlib import Path

STYLE = os.environ.get("FAKE_ACP_STYLE", "config_options")
STRICT_NEW = os.environ.get("FAKE_ACP_STRICT_NEW", "0") == "1"
ASK_PERM = os.environ.get("FAKE_ACP_ASK_PERM", "1") == "1"
EMIT_USAGE = os.environ.get("FAKE_ACP_USAGE", "result")
PROBE_UNSUPPORTED = os.environ.get("FAKE_ACP_PROBE_UNSUPPORTED", "0") == "1"

if os.environ.get("ACP_BACKEND") or os.environ.get("ANTIGRAVITY_APP_DATA_DIR"):
    sys.stderr.write("Parent ACP/Antigravity env leaked into generic ACP child\n")
    raise SystemExit(2)

session_id = "generic-acp-session-1"
model = "starter-model"
effort = "medium"
mode = "default"
turn = 0
perm_results = []
unsupported_result = None
next_agent_id = 100

def emit(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()

def read_msg():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        return json.loads(line)
    return None

def config_options():
    return [
        {"id": "mode", "category": "mode", "currentValue": mode, "options": [
            {"value": "default", "name": "Default"},
            {"value": "bypassPermissions", "name": "Bypass Permissions"},
        ]},
        {"id": "model", "category": "model", "currentValue": model, "options": [
            {"value": "starter-model", "name": "Starter"},
            {"value": "coding-fast", "name": "Coding Fast"},
            {"value": "coding-strong", "name": "Coding Strong"},
        ]},
        {"id": "reasoning_effort", "category": "thought_level", "currentValue": effort, "options": [
            {"value": "low", "name": "Low"},
            {"value": "medium", "name": "Medium"},
            {"value": "high", "name": "High"},
        ]},
    ]

while True:
    msg = read_msg()
    if msg is None:
        break
    req_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}
    if method == "initialize":
        emit({"jsonrpc": "2.0", "id": req_id, "result": {"protocolVersion": 1}})
    elif method == "session/new":
        if STRICT_NEW and "additionalDirectories" in params:
            emit({"jsonrpc": "2.0", "id": req_id,
                  "error": {"code": -32602, "message": "unknown param additionalDirectories"}})
            continue
        if STYLE == "config_options":
            emit({"jsonrpc": "2.0", "id": req_id,
                  "result": {"sessionId": session_id, "configOptions": config_options()}})
        elif STYLE == "legacy_models_modes":
            emit({"jsonrpc": "2.0", "id": req_id, "result": {
                "sessionId": session_id,
                "modes": {
                    "availableModes": [{"id": "ask"}, {"id": "auto"}],
                    "currentModeId": "ask",
                },
                "models": {
                    "availableModels": [{"modelId": "legacy-fast"}, {"modelId": "legacy-strong"}],
                    "currentModelId": "legacy-fast",
                },
            }})
        elif STYLE == "no_modes":
            emit({"jsonrpc": "2.0", "id": req_id, "result": {"sessionId": session_id}})
    elif method == "session/set_config_option":
        cid = params.get("configId")
        val = params.get("value")
        if cid == "model":
            model = val
        elif cid == "reasoning_effort":
            effort = val
        elif cid == "mode":
            mode = val
        emit({"jsonrpc": "2.0", "id": req_id, "result": {"configOptions": config_options()}})
    elif method == "session/set_model":
        model = params.get("modelId") or model
        emit({"jsonrpc": "2.0", "id": req_id, "result": {}})
    elif method == "session/set_mode":
        mode = params.get("modeId") or mode
        emit({"jsonrpc": "2.0", "id": req_id, "result": {}})
    elif method == "session/prompt":
        turn += 1
        if ASK_PERM:
            next_agent_id += 1
            emit({
                "jsonrpc": "2.0",
                "id": next_agent_id,
                "method": "session/request_permission",
                "params": {
                    "sessionId": session_id,
                    "toolCall": {"title": "Write hello.txt"},
                    "options": [
                        {"optionId": "reject_once", "name": "Reject", "kind": "reject_once"},
                        {"optionId": "allow_once", "name": "Allow once", "kind": "allow_once"},
                        {"optionId": "allow_always", "name": "Allow always", "kind": "allow_always"},
                    ],
                },
            })
            resp = read_msg()
            perm_results.append(resp)
            outcome = ((resp or {}).get("result") or {}).get("outcome") or {}
            if outcome.get("outcome") != "selected":
                emit({"jsonrpc": "2.0", "id": req_id, "result": {"stopReason": "refusal"}})
                continue
        if PROBE_UNSUPPORTED:
            next_agent_id += 1
            emit({
                "jsonrpc": "2.0",
                "id": next_agent_id,
                "method": "fs/read_text_file",
                "params": {"path": "hello.txt"},
            })
            unsupported_result = read_msg()
        target = Path.cwd() / "hello.txt"
        existing = target.read_text(encoding="utf-8") if target.exists() else ""
        target.write_text(existing + f"turn{turn}:{model}:{effort}:{mode}\n", encoding="utf-8")
        if EMIT_USAGE == "result":
            emit({"jsonrpc": "2.0", "method": "session/update", "params": {
                "sessionId": session_id,
                "update": {
                    "sessionUpdate": "usage_update",
                    "used": 1000,
                    "size": 128000,
                    "cost": {"amount": 0.015 * turn, "currency": "USD"},
                },
            }})
        emit({"jsonrpc": "2.0", "method": "session/update", "params": {
            "sessionId": session_id,
            "update": {"sessionUpdate": "agent_message_chunk",
                       "content": {"type": "text", "text": f"done turn {turn}\nNOTE: ok"}},
        }})
        res = {"stopReason": "end_turn"}
        if EMIT_USAGE == "result":
            res["usage"] = {
                "inputTokens": 1000,
                "outputTokens": 50,
                "cachedReadTokens": 400,
                "cachedWriteTokens": 100,
                "totalTokens": 1050,
            }
        if PROBE_UNSUPPORTED:
            res["_meta"] = {"unsupported_code": ((unsupported_result or {}).get("error") or {}).get("code")}
        emit({"jsonrpc": "2.0", "id": req_id, "result": res})
    elif method == "session/close":
        emit({"jsonrpc": "2.0", "id": req_id, "result": {}})
        break
'''


def git(cwd: Path, *args: str) -> str:
    env = {**os.environ, "GIT_AUTHOR_NAME": "test", "GIT_AUTHOR_EMAIL": "test@example.com",
           "GIT_COMMITTER_NAME": "test", "GIT_COMMITTER_EMAIL": "test@example.com"}
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True,
                          text=True, env=env).stdout


class AntigravityHostAndRegistryTests(unittest.TestCase):
    def test_acp_generic_is_explicit_only_and_unlisted(self):
        b = bb.get("acp")
        self.assertIs(bb.get("acp-generic"), b)
        self.assertTrue(b.persistent)
        self.assertFalse(b.listed)
        self.assertFalse(b.in_default_chain)
        self.assertNotIn("acp", [item.id for item in bb.listed()])

    def test_detect_antigravity_ahead_of_devin_when_nested(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bin_dir = make_bin_dir(root, ("devin",))
            env = isolated_env(
                root, bin_dir,
                FAKE_DEVIN_AUTH="subscription",
                ANTIGRAVITY_APP_DATA_DIR=str(root / "ag"),
                DEVIN_SESSION_ID="devin-outer-acp",
                ACP_BACKEND="windsurf",
            )
            with mock.patch.dict(os.environ, env, clear=True):
                host, source = prewalk.detect_navigator_host()
                self.assertEqual(host, "antigravity")
                self.assertEqual(source, "auto (ANTIGRAVITY env)")
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    code = prewalk.main(["doctor", "--json"])
                self.assertEqual(code, 0)
                report = json.loads(out.getvalue())
                self.assertEqual(report["navigator_host"], "antigravity")
                self.assertEqual(report["recommended"]["backend"], "devin-sub")
                self.assertNotIn("acp", [row["id"] for row in report["backends"]])

    def test_plan_optional_acp_command_validation_and_omission(self):
        base = prewalk_plan.create_plan("h1", "brief_only", "goal", ["ok"], ["a.py"], cwd="/tmp")
        self.assertNotIn("acp_command", base)
        with_cmd = prewalk_plan.create_plan("h2", "brief_only", "goal", ["ok"], ["a.py"], cwd="/tmp",
                                            acp_command="opencode acp")
        self.assertEqual(with_cmd["acp_command"], ["opencode", "acp"])
        with self.assertRaises(ValueError):
            prewalk_plan.create_plan("h3", "brief_only", "goal", ["ok"], ["a.py"], cwd="/tmp",
                                     acp_command=[])


class GenericAcpPersistentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = self.root / "repo"
        self.run = self.root / "run"
        self.repo.mkdir()
        git(self.repo, "init", "-q")
        git(self.repo, "config", "user.name", "test")
        git(self.repo, "config", "user.email", "test@example.com")
        (self.repo / "hello.txt").write_text("base\n", encoding="utf-8")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "base")
        self.fake_script = self.root / "fake_generic_acp.py"
        self.fake_script.write_text(FAKE_GENERIC_ACP, encoding="utf-8")
        self.acp_cmd = [sys.executable, str(self.fake_script)]
        self.env = mock.patch.dict(os.environ, {
            "PREWALK_HOME": str(self.root / "home"),
            "GIT_CEILING_DIRECTORIES": str(self.root),
            "ACP_BACKEND": "windsurf",
            "ANTIGRAVITY_APP_DATA_DIR": str(self.root / "ag"),
        })
        self.env.start()

    def tearDown(self):
        try:
            state_path = self.run / "state.json"
            if state_path.exists():
                state = json.loads(state_path.read_text())
                if state["status"] not in prewalk_builder.TERMINAL:
                    prewalk_builder.queue(self.run, "cancel")
                    prewalk_builder.wait(self.run, 5)
                if (self.run / "worktree").exists():
                    prewalk_builder.queue(self.run, "discard")
        except Exception:
            pass
        self.env.stop()
        for _ in range(25):
            try:
                self.tmp.cleanup()
                return
            except OSError:
                time.sleep(0.2)

    def wait_status(self, target: str, timeout: float = 30) -> dict:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            state = prewalk_builder.status(self.run)
            if state["status"] == target:
                return state
            if state["status"] in {"failed", "merge_conflict", "cancelled"} and state["status"] != target:
                self.fail(f"unexpected state: {state}")
            time.sleep(0.05)
        self.fail(f"status {target} not reached: {prewalk_builder.status(self.run)}")

    def test_config_options_permission_approval_route_and_usage(self):
        os.environ["FAKE_ACP_STYLE"] = "config_options"
        os.environ["FAKE_ACP_ASK_PERM"] = "1"
        os.environ["FAKE_ACP_USAGE"] = "result"
        os.environ["FAKE_ACP_PROBE_UNSUPPORTED"] = "1"
        check_cmd = f'"{sys.executable}" -c "from pathlib import Path; assert \'turn1:coding-fast:high:bypassPermissions\' in Path(\'hello.txt\').read_text()"'
        plan = prewalk_plan.create_plan(
            "acp-h1", "brief_only", "Run generic ACP Builder",
            ["hello.txt updated"], ["hello.txt"], cwd=str(self.repo),
            validation=[check_cmd], model="coding-fast", effort="xhigh",
            acp_command=self.acp_cmd,
        )
        prewalk_plan.write_plan(self.run, plan)
        prewalk_builder.launch(self.run, self.run / "plan.json", "acp")
        st = self.wait_status("AWAITING_NAVIGATOR")
        self.assertEqual(st["backend"], "acp")
        self.assertEqual(st["model_status"], "verified")
        self.assertEqual(st["config_evidence"]["mode"], "bypassPermissions")
        self.assertEqual(st["config_evidence"]["model"], "coding-fast")
        # xhigh clamped down to advertised max 'high'
        self.assertEqual(st["config_evidence"]["reasoning_effort"], "high")
        pid1, sid1 = st["builder_pid"], st["session_id"]

        prewalk_builder.queue(self.run, "execute", "first pass")
        st = self.wait_status("READY_FOR_REVIEW")
        self.assertEqual(st["permission_approvals"], 1)
        self.assertEqual(st["usage_status"], "available")
        self.assertEqual(st["observed_models"], ["coding-fast"])
        usage = json.loads((self.run / "builder-usage.json").read_text(encoding="utf-8"))
        self.assertEqual(usage["totals"]["inputOther"], 500)
        self.assertEqual(usage["totals"]["inputCacheRead"], 400)
        self.assertEqual(usage["totals"]["inputCacheCreation"], 100)
        self.assertEqual(usage["totals"]["output"], 50)
        self.assertEqual(usage["cost_status"], "reported")
        self.assertEqual(usage["cost"], {"amount": 0.015, "currency": "USD"})

        # Verify unsupported client method still returned -32601
        events = [json.loads(line) for line in (self.run / "builder-events.jsonl").read_text().splitlines()]
        prompt_results = [e["message"]["result"] for e in events
                          if e["direction"] == "agent" and isinstance(e["message"].get("result"), dict)
                          and "stopReason" in e["message"]["result"]]
        self.assertEqual(prompt_results[0]["_meta"]["unsupported_code"], -32601)

        # Mid-run route on same PID/session
        prewalk_builder.queue(self.run, "route", model="coding-strong", effort="low",
                              reason="switch model", compaction_id="cmp-1")
        prewalk_builder.queue(self.run, "execute", "second pass")
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            st = prewalk_builder.status(self.run)
            if st.get("execution_count") == 2 and st["status"] == "READY_FOR_REVIEW":
                break
            time.sleep(0.05)
        self.assertEqual((st["builder_pid"], st["session_id"]), (pid1, sid1))
        self.assertEqual(st["config_evidence"]["model"], "coding-strong")
        self.assertEqual(st["config_evidence"]["reasoning_effort"], "low")
        self.assertEqual(st["permission_approvals"], 2)

        prewalk_builder.queue(self.run, "approve")
        self.wait_status("approved")
        content = (self.repo / "hello.txt").read_text(encoding="utf-8")
        self.assertIn("turn1:coding-fast:high:bypassPermissions", content)
        self.assertIn("turn2:coding-strong:low:bypassPermissions", content)

    def test_legacy_models_modes_and_unavailable_usage(self):
        os.environ["FAKE_ACP_STYLE"] = "legacy_models_modes"
        os.environ["FAKE_ACP_ASK_PERM"] = "0"
        os.environ["FAKE_ACP_USAGE"] = "none"
        check_cmd = f'"{sys.executable}" -c "from pathlib import Path; assert \'turn1:legacy-strong:medium:auto\' in Path(\'hello.txt\').read_text()"'
        plan = prewalk_plan.create_plan(
            "acp-legacy", "brief_only", "Run legacy ACP server",
            ["hello.txt updated"], ["hello.txt"], cwd=str(self.repo),
            validation=[check_cmd], model="legacy-strong",
        )
        prewalk_plan.write_plan(self.run, plan)
        prewalk_builder.launch(self.run, self.run / "plan.json", "acp", acp_command=self.acp_cmd)
        st = self.wait_status("AWAITING_NAVIGATOR")
        self.assertEqual(st["model_status"], "verified")
        self.assertEqual(st["config_evidence"]["model"], "legacy-strong")
        self.assertEqual(st["config_evidence"]["mode"], "auto")

        prewalk_builder.queue(self.run, "execute", "apply")
        st = self.wait_status("READY_FOR_REVIEW")
        self.assertEqual(st["usage_status"], "unavailable")
        prewalk_builder.queue(self.run, "approve")
        self.wait_status("approved")

    def test_no_modes_server_relies_on_permission_callback_and_strict_new_retry(self):
        # Direct JsonRpcBackend retry test when include_additional_dirs=True hits -32602
        os.environ["FAKE_ACP_STYLE"] = "no_modes"
        os.environ["FAKE_ACP_STRICT_NEW"] = "1"
        os.environ["FAKE_ACP_ASK_PERM"] = "1"
        os.environ["FAKE_ACP_USAGE"] = "none"
        strict_run = self.root / "strict-run"
        backend = persistent_backends.JsonRpcBackend(
            self.acp_cmd, self.repo, strict_run,
            env=persistent_backends.base.child_env(os.environ, persistent_backends.ACP_GENERIC_ENV_REMOVE),
            integrity=persistent_backends.binary_integrity(sys.executable),
        )
        try:
            backend.call("initialize", {"protocolVersion": 1, "clientCapabilities": {}})
            res = backend._new_session()
            self.assertEqual(res["sessionId"], "generic-acp-session-1")
            reply = backend.prompt("test")
            self.assertEqual(reply["result"]["stopReason"], "end_turn")
            self.assertEqual(backend.permission_decisions, [{
                "method": "session/request_permission",
                "outcome": "selected",
                "optionId": "allow_always",
            }])
        finally:
            backend.close()

    def test_missing_acp_command_fails_fast_at_launch(self):
        plan = prewalk_plan.create_plan(
            "acp-missing", "brief_only", "goal", ["ok"], ["hello.txt"],
            cwd=str(self.repo), validation=["true"],
        )
        prewalk_plan.write_plan(self.run, plan)
        with self.assertRaises(bb.BackendError):
            prewalk_builder.launch(self.run, self.run / "plan.json", "acp")


if __name__ == "__main__":
    unittest.main()
