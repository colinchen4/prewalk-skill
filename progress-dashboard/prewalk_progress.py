#!/usr/bin/env python3
"""Prewalk Builder progress viewer.

Reads one prewalk run directory (state.json, progress.jsonl, commands.jsonl,
validation/*.json, builder-review.json) and emits a single self-contained
HTML page showing whether the Builder is working, idle, finished — or
possibly stuck.

Stdlib only. No model tokens are spent generating it. Read-only on the run
directory: nothing is ever written there; the HTML goes to --out (default:
progress.html next to this script).

Usage:
    # one-shot render of a live run
    python3 prewalk_progress.py /tmp/prewalk-run --out progress.html

    # keep regenerating every 5 s until the run reaches a terminal status;
    # open progress.html in a browser and it auto-reloads
    python3 prewalk_progress.py /tmp/prewalk-run --watch --out progress.html

    # demo with the bundled synthetic run (no real run needed)
    python3 prewalk_progress.py --sample --out sample-progress.html

The stuck signal: there is no heartbeat in the supervisor, so "possibly
stuck" means only "no state update for X minutes while the run is still
working". A long model call looks exactly the same as a wedged Builder.
The page says "possibly stuck", never "stuck".
"""

from __future__ import annotations

import argparse
import html
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

TERMINAL = {"approved", "discarded", "failed", "cancelled", "merge_conflict"}
WAITING = {"AWAITING_NAVIGATOR", "READY_FOR_REVIEW", "VALIDATION_FAILED"}

# --sample shifts the bundled run's updated_at this far back so the
# "possibly stuck" banner always demonstrates. Only in-memory; the file
# on disk is untouched.
SAMPLE_STUCK_MINUTES = 12


def _parse_time(value):
    """Parse an ISO timestamp (with Z or offset, or naive = UTC)."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _age_str(age_seconds: float) -> str:
    age = max(0, int(age_seconds))
    if age < 60:
        return f"{age} s"
    minutes, seconds = divmod(age, 60)
    if minutes < 60:
        return f"{minutes} min {seconds} s"
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes} min"


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _read_jsonl(path: Path):
    """Return (rows, bad_lines, existed)."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return [], 0, False
    rows, bad = [], 0
    for line in lines:
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            bad += 1
    return rows, bad, True


def _supervisor_alive(pid) -> bool | None:
    """True if the process exists, False if definitely gone, None if unknown
    (no pid recorded, or the check itself is unavailable)."""
    if pid is None:
        return None
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return None
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # exists, we just cannot signal it
    except OSError:
        return None
    return True


def _load_run(run_dir: Path, stuck_after_minutes: float, sample: bool) -> dict:
    now = datetime.now(timezone.utc)
    data: dict = {"run_dir": str(run_dir), "warnings": [], "now": now}
    state = _read_json(run_dir / "state.json")
    if not isinstance(state, dict):
        raise FileNotFoundError(f"no readable state.json in {run_dir}")
    data["state"] = state

    if sample:
        # Shift updated_at back so the demo always shows the stuck banner.
        # In-memory only; the bundled file is never modified.
        state = dict(state)
        state["updated_at"] = datetime.fromtimestamp(
            now.timestamp() - SAMPLE_STUCK_MINUTES * 60, tz=timezone.utc
        ).isoformat()
        data["state"] = state

    status = str(state.get("status") or "")
    data["status"] = status
    data["is_terminal"] = status in TERMINAL
    data["is_waiting"] = status in WAITING

    updated_dt = _parse_time(state.get("updated_at"))
    data["updated_dt"] = updated_dt
    age = (now - updated_dt).total_seconds() if updated_dt else None
    data["age_seconds"] = max(0.0, age) if age is not None else None

    commands, bad_cmd, cmd_exists = _read_jsonl(run_dir / "commands.jsonl")
    if not cmd_exists:
        data["warnings"].append("no commands.jsonl yet — nothing queued so far")
    if bad_cmd:
        data["warnings"].append(f"{bad_cmd} unreadable line(s) in commands.jsonl")
    seqs = [c.get("seq") for c in commands if isinstance(c, dict)]
    seqs = [s for s in seqs if isinstance(s, int)]
    data["commands"] = commands
    data["max_seq"] = max(seqs) if seqs else 0
    handled = state.get("handled_command_seq")
    data["handled_seq"] = handled if isinstance(handled, int) else 0

    # Idle rule (from the supervisor contract): waiting or terminal, and
    # every queued command has been handled.
    data["is_idle"] = (data["is_waiting"] or data["is_terminal"]) and (
        data["handled_seq"] >= data["max_seq"]
    )
    data["is_working"] = not data["is_terminal"] and not data["is_idle"]

    data["stuck"] = (
        data["is_working"]
        and data["age_seconds"] is not None
        and data["age_seconds"] > stuck_after_minutes * 60
    )
    data["stuck_after_minutes"] = stuck_after_minutes

    data["supervisor_alive"] = _supervisor_alive(state.get("supervisor_pid"))
    data["supervisor_gone"] = (
        data["supervisor_alive"] is False and not data["is_terminal"]
    )

    events, bad_ev, ev_exists = _read_jsonl(run_dir / "progress.jsonl")
    if not ev_exists:
        data["warnings"].append("no progress.jsonl yet — no events recorded")
    if bad_ev:
        data["warnings"].append(f"{bad_ev} unreadable line(s) in progress.jsonl")
    data["events"] = events

    nav_calls, _, nav_exists = _read_jsonl(run_dir / "navigator-calls.jsonl")
    data["nav_calls"] = nav_calls if nav_exists else None

    validations = []
    val_dir = run_dir / "validation"
    if val_dir.is_dir():
        for path in sorted(val_dir.glob("*.json")):
            rec = _read_json(path)
            if isinstance(rec, dict):
                rec["_file"] = path.name
                validations.append(rec)
    data["validations"] = validations

    review = _read_json(run_dir / "builder-review.json")
    data["review"] = review if isinstance(review, dict) else None

    savings = _read_json(run_dir / "savings.json")
    data["savings"] = savings if isinstance(savings, dict) else None
    return data


def _esc(value) -> str:
    return html.escape(str(value) if value is not None else "—")


def _event_text(event: dict) -> str:
    for key in ("message", "text", "detail", "summary"):
        if event.get(key):
            return str(event[key])
    return json.dumps(event, ensure_ascii=False)[:200]


def _event_time(event: dict) -> str:
    for key in ("ts", "time", "timestamp", "started_at"):
        if event.get(key):
            return str(event[key])
    return "—"


def _event_kind(event: dict) -> str:
    for key in ("type", "event", "kind"):
        if event.get(key):
            return str(event[key])
    return "event"


def render(data: dict, sample: bool, refresh_seconds: int | None) -> str:
    state = data["state"]
    status = data["status"]
    is_terminal = data["is_terminal"]
    is_idle = data["is_idle"]
    is_working = data["is_working"]

    if is_terminal:
        badge = f"<span class='badge done'>TERMINAL — { _esc(status) }</span>"
    elif is_idle:
        badge = "<span class='badge idle'>IDLE — waiting for Navigator</span>"
    else:
        badge = "<span class='badge working'>WORKING</span>"

    updated = data["updated_dt"]
    if updated is not None:
        last_update = (
            f"{_esc(updated.isoformat())} "
            f"({_age_str(data['age_seconds'])} ago)"
        )
    else:
        last_update = "unknown — no updated_at in state.json"

    stuck_banner = ""
    if data["stuck"]:
        stuck_banner = (
            "<div class='stuck'><strong>⚠ Possibly stuck</strong> — no state "
            f"update for {_age_str(data['age_seconds'])} while the run is still "
            f"working (threshold {data['stuck_after_minutes']:g} min). This is a "
            "signal, not proof: a long model call looks the same as a wedged "
            "Builder. Check the event tail below and the Builder session before "
            "killing anything.</div>"
        )
    sup_banner = ""
    if data["supervisor_gone"]:
        sup_banner = (
            "<div class='supwarn'><strong>⚠ Supervisor not running</strong> — "
            f"supervisor_pid {_esc(state.get('supervisor_pid'))} from state.json "
            "does not exist, but the run is not terminal. The supervisor may "
            "have died; the Builder session state is whatever state.json last "
            "recorded.</div>"
        )
    elif data["supervisor_alive"] is True:
        sup_banner = (
            "<div class='supok'>Supervisor process "
            f"(pid {_esc(state.get('supervisor_pid'))}) is alive.</div>"
        )

    sample_banner = (
        "<p class='sample'>SAMPLE DATA — a synthetic mid-run directory. "
        "updated_at is shifted to 12 minutes ago so the stuck banner shows. "
        "Replace with a real run directory before acting on anything here.</p>"
        if sample else ""
    )
    warn_html = "".join(f"<p class='warn'>⚠ {_esc(w)}</p>" for w in data["warnings"])

    review = data["review"]
    if review is None:
        review_html = "<p>Review not yet — no builder-review.json in the run dir.</p>"
    else:
        changed = review.get("changed") or []
        paths = []
        for item in changed[:10]:
            if isinstance(item, dict):
                paths.append(item.get("path", "?"))
            else:
                paths.append(str(item))
        more = f" (+{len(changed) - 10} more)" if len(changed) > 10 else ""
        review_html = (
            "<table>"
            f"<tr><th>Review ok</th><td>{_esc(review.get('ok'))}</td></tr>"
            f"<tr><th>Has diff</th><td>{_esc(review.get('has_diff'))}</td></tr>"
            f"<tr><th>Validation passed</th><td>{_esc(review.get('validation_passed'))}</td></tr>"
            f"<tr><th>Changed files</th><td>{len(changed)}{_esc(more)}<br>"
            + "<br>".join(_esc(p) for p in paths)
            + "</td></tr>"
            f"<tr><th>Patch SHA</th><td><code>{_esc((review.get('patch_sha256') or '')[:16])}</code></td></tr>"
            "</table>"
        )

    val_rows = []
    for rec in data["validations"]:
        started = _parse_time(rec.get("started_at"))
        ended = _parse_time(rec.get("ended_at"))
        dur = ""
        if started and ended:
            dur = f"{(ended - started).total_seconds():.1f} s"
        code = rec.get("exit_code")
        code_html = (
            f"<span class='pass'>✓ {code}</span>"
            if code == 0
            else f"<span class='fail'>✗ {code}</span>"
        )
        val_rows.append(
            "<tr>"
            f"<td><code>{_esc(rec.get('command'))}</code><br>"
            f"<span class='note'>{_esc(rec.get('_file'))}</span></td>"
            f"<td>{code_html}</td><td>{_esc(dur) or '—'}</td>"
            f"<td>{_esc(rec.get('ended_at'))}</td>"
            "</tr>"
        )
    validation_html = (
        "<table><tr><th>Command</th><th>Exit</th><th>Duration</th><th>Ended</th></tr>"
        + "".join(val_rows)
        + "</table>"
        if val_rows
        else "<p>No validation records yet — nothing in validation/.</p>"
    )

    events = data["events"][-20:]
    ev_rows = "".join(
        "<tr>"
        f"<td>{_esc(_event_time(e))}</td>"
        f"<td>{_esc(_event_kind(e))}</td>"
        f"<td>{_esc(_event_text(e))}</td>"
        "</tr>"
        for e in events
        if isinstance(e, dict)
    )
    events_html = (
        f"<p>Showing last {len(events)} of {len(data['events'])} event(s).</p>"
        "<table><tr><th>Time</th><th>Type</th><th>Event</th></tr>"
        + ev_rows
        + "</table>"
        if ev_rows
        else "<p>No events yet — progress.jsonl is empty or missing.</p>"
    )

    savings_line = ""
    savings = data["savings"]
    if isinstance(savings, dict):
        savings_line = (
            "<tr><th>Savings</th><td>"
            f"{_esc(savings.get('savings_pct'))}% saved "
            f"(${_esc(savings.get('saved'))} of ${_esc(savings.get('baseline'))})"
            " — see the savings dashboard for detail</td></tr>"
        )

    refresh = (
        f'<meta http-equiv="refresh" content="{refresh_seconds}">'
        if refresh_seconds
        else ""
    )
    generated = data["now"].astimezone(timezone.utc).isoformat()

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
{refresh}
<title>Prewalk Builder progress — {_esc(state.get('handoff_id') or 'run')}</title>
<style>
body {{ font-family: -apple-system, "Segoe UI", Roboto, sans-serif; max-width: 960px; margin: 32px auto; padding: 0 20px; color: #1a1a1a; }}
h1 {{ font-size: 24px; margin-bottom: 4px; }}
h2 {{ font-size: 18px; margin-top: 28px; }}
.sub {{ color: #666; margin-top: 0; }}
.badge {{ display: inline-block; padding: 4px 12px; border-radius: 20px; font-weight: 700; font-size: 14px; }}
.badge.working {{ background: #dbeafe; color: #1d4ed8; }}
.badge.idle {{ background: #fef3c7; color: #92400e; }}
.badge.done {{ background: #dcfce7; color: #166534; }}
.stuck {{ background: #fee2e2; border: 1px solid #ef4444; padding: 14px 16px; border-radius: 10px; margin: 16px 0; font-size: 15px; }}
.supwarn {{ background: #ffedd5; border: 1px solid #f97316; padding: 10px 14px; border-radius: 8px; margin: 12px 0; }}
.supok {{ color: #166534; font-size: 13px; }}
.sample {{ background: #fff3cd; border: 1px solid #e0c36a; padding: 10px 14px; border-radius: 8px; }}
.warn {{ color: #8a5a00; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 8px; }}
th, td {{ border-bottom: 1px solid #e5e5e5; padding: 8px 6px; text-align: left; font-size: 14px; vertical-align: top; }}
th {{ color: #666; font-weight: 600; }}
td code {{ font-size: 13px; }}
.note {{ color: #888; font-size: 12px; }}
.pass {{ color: #0a7a2f; font-weight: 700; }}
.fail {{ color: #b91c1c; font-weight: 700; }}
footer {{ color: #888; font-size: 12px; margin-top: 28px; border-top: 1px solid #eee; padding-top: 12px; }}
</style>
</head>
<body>
<h1>Builder progress</h1>
<p class="sub">{_esc(state.get('handoff_id') or 'prewalk run')}</p>
{sample_banner}
{warn_html}
<p>{badge}</p>
{stuck_banner}
{sup_banner}
<table>
<tr><th>Status</th><td>{_esc(status)} &nbsp;·&nbsp; phase {_esc(state.get('phase'))}</td></tr>
<tr><th>Backend / model / effort</th><td>{_esc(state.get('backend'))} &nbsp;·&nbsp; {_esc(state.get('model'))} &nbsp;·&nbsp; {_esc(state.get('effort'))}</td></tr>
<tr><th>Last state update</th><td>{last_update}</td></tr>
<tr><th>Execution count</th><td>{_esc(state.get('execution_count'))} &nbsp;·&nbsp; turns {_esc(state.get('turn_count'))} &nbsp;·&nbsp; cold starts {_esc(state.get('cold_starts'))}</td></tr>
<tr><th>Commands</th><td>handled {_esc(data['handled_seq'])} of {_esc(data['max_seq'])} queued &nbsp;·&nbsp; idle rule: status waiting/terminal and handled ≥ queued → <strong>{'idle' if is_idle else 'not idle'}</strong></td></tr>
<tr><th>Model status</th><td>{_esc(state.get('model_status'))}{f" — {_esc(state.get('model_warning'))}" if state.get('model_warning') else ''}</td></tr>
<tr><th>Route recommendation</th><td>{_esc(state.get('route_recommendation'))}</td></tr>
<tr><th>Error</th><td>{_esc(state.get('error')) if state.get('error') else 'none recorded'}</td></tr>
<tr><th>Builder note</th><td>{_esc(state.get('builder_note')) if state.get('builder_note') else 'none'}</td></tr>
<tr><th>Worktrees</th><td>source <code>{_esc(state.get('source_worktree'))}</code><br>builder <code>{_esc(state.get('builder_worktree'))}</code><br>base {_esc(state.get('base_layer'))} <code>{_esc((state.get('base_sha') or '')[:12])}</code></td></tr>
{savings_line}
</table>
<h2>Review</h2>
{review_html}
<h2>Validation</h2>
{validation_html}
<h2>Recent events</h2>
{events_html}
<footer>
Page generated {generated} from { _esc(data['run_dir']) }.
This page is read-only: it never writes into the run directory.
"Possibly stuck" means no state update while still working — a long model
call looks the same as a wedged Builder.
</footer>
</body>
</html>
"""


def _render_once(run_dir: Path, out: Path, stuck_after_minutes: float,
                 sample: bool, refresh_seconds: int | None) -> dict:
    data = _load_run(run_dir, stuck_after_minutes, sample)
    out.write_text(render(data, sample, refresh_seconds), encoding="utf-8")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Render a Prewalk Builder progress page (HTML) for one run directory.")
    parser.add_argument("run_dir", nargs="?", help="run directory (has state.json)")
    parser.add_argument("--out", help="output HTML path (default: progress.html next to this script)")
    parser.add_argument("--watch", nargs="?", const=5, type=int, default=None,
                        metavar="SECONDS",
                        help="regenerate every N seconds (default 5) until terminal")
    parser.add_argument("--stuck-after-minutes", type=float, default=10,
                        help="no state update for this long while working = possibly stuck (default 10)")
    parser.add_argument("--sample", action="store_true",
                        help="use the bundled synthetic run (no real run needed)")
    args = parser.parse_args(argv)

    script_dir = Path(__file__).resolve().parent
    if args.sample:
        run_dir = script_dir / "sample-run"
        out = Path(args.out) if args.out else script_dir / "sample-progress.html"
    else:
        if not args.run_dir:
            parser.error("give a run directory, or use --sample")
        run_dir = Path(args.run_dir)
        out = Path(args.out) if args.out else script_dir / "progress.html"
    if not run_dir.is_dir():
        print(f"error: run directory not found: {run_dir}", file=sys.stderr)
        return 2

    try:
        data = _render_once(run_dir, out, args.stuck_after_minutes,
                            args.sample, args.watch)
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    state = data["state"]
    print(f"wrote {out} — status {data['status']}, "
          f"{'idle' if data['is_idle'] else 'working' if data['is_working'] else 'terminal'}"
          f"{'; POSSIBLY STUCK' if data['stuck'] else ''}"
          f"{'; SUPERVISOR NOT RUNNING' if data['supervisor_gone'] else ''}"
          f"{'; SAMPLE DATA' if args.sample else ''}")
    for w in data["warnings"]:
        print(f"warning: {w}", file=sys.stderr)

    if args.watch is not None:
        interval = max(1, args.watch)
        print(f"watching {run_dir} every {interval}s — open {out} in a browser; "
              "Ctrl-C to stop.", flush=True)
        try:
            while not data["is_terminal"]:
                time.sleep(interval)
                data = _render_once(run_dir, out, args.stuck_after_minutes,
                                    args.sample, interval)
                age = data["age_seconds"]
                age_txt = _age_str(age) if age is not None else "?"
                print(f"[{datetime.now(timezone.utc).isoformat()}] "
                      f"status {data['status']}, last update {age_txt} ago"
                      f"{'; POSSIBLY STUCK' if data['stuck'] else ''}"
                      f"{'; SUPERVISOR NOT RUNNING' if data['supervisor_gone'] else ''}",
                      flush=True)
        except KeyboardInterrupt:
            print("stopped watching.")
        if data["is_terminal"]:
            print(f"run reached terminal status: {data['status']}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
