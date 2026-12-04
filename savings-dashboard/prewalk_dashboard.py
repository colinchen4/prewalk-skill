#!/usr/bin/env python3
"""Prewalk savings dashboard.

Reads one or more prewalk run directories (each with a savings.json written
by prewalk_savings.run_report) and/or a savings-history.jsonl file, and
emits a single self-contained HTML dashboard: totals, a per-run table and a
baseline-vs-actual bar chart.

Stdlib only. No model tokens are spent generating it.

Usage:
    python3 prewalk_dashboard.py run-dir-1 [run-dir-2 ...] --out dashboard.html
    python3 prewalk_dashboard.py --history ~/.prewalk/savings-history.jsonl --out dashboard.html
    python3 prewalk_dashboard.py --sample --out sample-dashboard.html

The sample mode builds three illustrative runs from the same price table
the repo's own savings tests use (Navigator $10/$30, Builder $1/$3 per 1M
tokens). It is clearly labelled SAMPLE: replace it with real run data
before publishing any number.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

# Same price table the repo's savings tests use ($ per 1M tokens).
SAMPLE_PRICES = {
    "navigator": {"input": 10, "cache_read": 1, "cache_write": 2, "output": 30},
    "builder": {"input": 1, "cache_read": 0.1, "cache_write": 0.2, "output": 3},
}

# SKILL.md is 16,354 bytes, roughly 4k input tokens. The load cost is part
# of the Navigator total already recorded in usage.json; it is shown as a
# line item for transparency, never deducted a second time.
SKILL_LOAD_TOKENS = 4000


def _cost(tokens: dict, price: dict) -> float:
    total = 0.0
    for key in ("input", "cache_read", "cache_write", "output"):
        total += tokens.get(key, 0.0) * price.get(key, 0)
    return total / 1_000_000.0


def _sample_runs() -> list[dict]:
    """Three illustrative runs. First one reuses the repo test fixture's
    exact numbers (actual $0.0232, baseline $0.0835, saved $0.0603, 72.2%)
    so the dashboard math can be checked against test_prewalk_savings.py.
    """
    raw = [
        {
            "handoff_id": "sample-1: add edge-case unit tests for services/",
            "date": "2026-12-01",
            "models": {"navigator": "nav/m", "builder": "b/m"},
            "nav_tokens": {"input": 1000, "cache_read": 500, "cache_write": 0, "output": 200},
            "builder_tokens": {"input": 5000, "cache_read": 0, "cache_write": 1000, "output": 500},
        },
        {
            "handoff_id": "sample-2: migrate handlers to the new error pattern",
            "date": "2026-12-02",
            "models": {"navigator": "nav/m", "builder": "b/m"},
            "nav_tokens": {"input": 18000, "cache_read": 6000, "cache_write": 0, "output": 4200},
            "builder_tokens": {"input": 210000, "cache_read": 40000, "cache_write": 12000, "output": 38000},
        },
        {
            "handoff_id": "sample-3: extend validation pattern across 15 endpoints",
            "date": "2026-12-03",
            "models": {"navigator": "nav/m", "builder": "b/m"},
            "nav_tokens": {"input": 31000, "cache_read": 9000, "cache_write": 0, "output": 6500},
            "builder_tokens": {"input": 420000, "cache_read": 80000, "cache_write": 25000, "output": 61000},
        },
    ]
    runs = []
    for item in raw:
        nav_cost = _cost(item["nav_tokens"], SAMPLE_PRICES["navigator"])
        builder_cost = _cost(item["builder_tokens"], SAMPLE_PRICES["builder"])
        builder_at_nav = _cost(item["builder_tokens"], SAMPLE_PRICES["navigator"])
        actual = nav_cost + builder_cost
        baseline = nav_cost + builder_at_nav
        runs.append({
            "handoff_id": item["handoff_id"],
            "date": item["date"],
            "models": item["models"],
            "mode": "full",
            "tokens": {"navigator": item["nav_tokens"], "builder": item["builder_tokens"]},
            "actual": actual, "baseline": baseline, "saved": baseline - actual,
            "savings_pct": round((1 - actual / baseline) * 100, 1) if baseline else 0.0,
        })
    return runs


def _normalise_report(report: dict) -> dict | None:
    """Reduce a savings.json report to the fields the dashboard needs."""
    mode = report.get("mode")
    tokens = report.get("tokens") or {}
    run = {
        "handoff_id": report.get("handoff_id") or Path(str(report.get("run_dir", ""))).name,
        "date": (report.get("generated_at") or "")[:10],
        "models": report.get("models") or {},
        "mode": mode,
        "tokens": tokens,
    }
    if mode == "full":
        run.update(actual=report.get("actual"), baseline=report.get("baseline"),
                   saved=report.get("saved"), savings_pct=report.get("savings_pct"))
    elif mode == "builder_only":
        run.update(actual=report.get("builder_cost"),
                   baseline=report.get("builder_at_nav_price"),
                   saved=(report.get("builder_at_nav_price") or 0) - (report.get("builder_cost") or 0),
                   savings_pct=report.get("builder_only_savings_pct"),
                   note="upper bound; excludes Navigator orchestration cost")
    else:
        run.update(actual=None, baseline=None, saved=None, savings_pct=None,
                   note="unpriced: tokens recorded, no prices available")
    return run


def _load_runs(run_dirs: list[str], history: str | None) -> tuple[list[dict], list[str]]:
    runs: list[dict] = []
    warnings: list[str] = []
    for raw in run_dirs:
        path = Path(raw) / "savings.json"
        if not path.exists():
            warnings.append(f"no savings.json in {raw} (run prewalk_builder.py report first)")
            continue
        try:
            runs.append(_normalise_report(json.loads(path.read_text(encoding="utf-8"))))
        except (OSError, json.JSONDecodeError) as exc:
            warnings.append(f"cannot read {path}: {exc}")
    if history:
        hpath = Path(history).expanduser()
        if not hpath.exists():
            warnings.append(f"history file not found: {hpath}")
        else:
            for line in hpath.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                runs.append({
                    "handoff_id": entry.get("handoff_id") or "",
                    "date": (entry.get("date") or "")[:10],
                    "models": entry.get("models") or {},
                    "mode": entry.get("mode"),
                    "tokens": {},
                    "actual": None, "baseline": None,
                    "saved": entry.get("saved"),
                    "savings_pct": entry.get("pct"),
                    "note": "from savings history (no per-run token detail)",
                })
    return runs, warnings


def _fmt_tokens(tokens: dict | None) -> str:
    if not tokens:
        return "—"
    total = sum(tokens.values())
    return f"{total:,.0f}"


def _fmt_money(value: float | None) -> str:
    if value is None:
        return "—"
    if abs(value) < 1:
        return f"${value:.4f}"
    return f"${value:,.2f}"


def _fmt_pct(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{value:.1f}%"


def _esc(value) -> str:
    return html.escape(str(value) if value is not None else "—")


def render(runs: list[dict], sample: bool, warnings: list[str]) -> str:
    priced = [r for r in runs if r.get("saved") is not None]
    total_saved = sum(r["saved"] for r in priced)
    total_baseline = sum(r["baseline"] for r in priced if r.get("baseline") is not None)
    total_actual = sum(r["actual"] for r in priced if r.get("actual") is not None)
    weighted_pct = (1 - total_actual / total_baseline) * 100 if total_baseline else None

    # Token accounting (from savings.json tokens.navigator / tokens.builder):
    # every Builder token is a token the strong model did not have to process,
    # so strong-model tokens saved == weak-model tokens consumed == Builder
    # token total. Navigator tokens are what the strong model actually used.
    def _tok_total(tokens: dict | None) -> int:
        return int(sum((tokens or {}).values())) if tokens else 0

    total_offloaded = sum(_tok_total((r.get("tokens") or {}).get("builder")) for r in runs)
    total_nav_used = sum(_tok_total((r.get("tokens") or {}).get("navigator")) for r in runs)

    rows = []
    for r in runs:
        note = f"<br><span class='note'>{_esc(r['note'])}</span>" if r.get("note") else ""
        rows.append(
            "<tr>"
            f"<td>{_esc(r['date'])}</td>"
            f"<td class='task'>{_esc(r['handoff_id'])}{note}</td>"
            f"<td>{_esc((r.get('models') or {}).get('navigator'))}<br>{_fmt_tokens((r.get('tokens') or {}).get('navigator'))} tok</td>"
            f"<td>{_esc((r.get('models') or {}).get('builder'))}<br>{_fmt_tokens((r.get('tokens') or {}).get('builder'))} tok</td>"
            f"<td>{_fmt_money(r.get('baseline'))}</td>"
            f"<td>{_fmt_money(r.get('actual'))}</td>"
            f"<td class='saved'>{_fmt_money(r.get('saved'))}</td>"
            f"<td class='saved'>{_fmt_pct(r.get('savings_pct'))}</td>"
            "</tr>"
        )

    # Baseline vs actual bar chart, inline SVG.
    chart = ""
    if priced:
        max_val = max(r["baseline"] for r in priced if r.get("baseline")) or 1
        bars = []
        for i, r in enumerate(priced):
            y = 10 + i * 52
            bw = max(2.0, (r["baseline"] / max_val) * 560)
            aw = max(2.0, ((r["actual"] or 0) / max_val) * 560)
            label = _esc((r["handoff_id"] or "")[:38])
            bars.append(
                f"<text x='0' y='{y + 11}' class='cl'>{label}</text>"
                f"<rect x='180' y='{y}' width='{bw:.0f}' height='14' class='bar-base'/>"
                f"<rect x='180' y='{y + 18}' width='{aw:.0f}' height='14' class='bar-actual'/>"
                f"<text x='{180 + bw + 6:.0f}' y='{y + 11}' class='cv'>{_fmt_money(r['baseline'])}</text>"
                f"<text x='{180 + aw + 6:.0f}' y='{y + 29}' class='cv'>{_fmt_money(r['actual'])}</text>"
            )
        height = 10 + len(priced) * 52 + 26
        chart = (
            "<h2>Baseline vs actual cost per run</h2>"
            "<p class='legend'><span class='sw base'></span> all-Navigator baseline"
            " &nbsp; <span class='sw actual'></span> actual (Navigator + Builder)</p>"
            f"<svg viewBox='0 0 860 {height}' class='chart'>{''.join(bars)}</svg>"
        )

    warn_html = "".join(f"<p class='warn'>⚠ {_esc(w)}</p>" for w in warnings)
    sample_banner = (
        "<p class='sample'>SAMPLE DATA — illustrative runs built from the repo's own "
        "savings-test prices. Replace with real run data before publishing any number.</p>"
        if sample else ""
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Prewalk savings dashboard</title>
<style>
body {{ font-family: -apple-system, "Segoe UI", Roboto, sans-serif; max-width: 960px; margin: 32px auto; padding: 0 20px; color: #1a1a1a; }}
h1 {{ font-size: 26px; margin-bottom: 4px; }}
.sub {{ color: #666; margin-top: 0; }}
.cards {{ display: flex; gap: 16px; margin: 20px 0; flex-wrap: wrap; }}
.card {{ flex: 1; min-width: 180px; border: 1px solid #ddd; border-radius: 10px; padding: 16px; }}
.card .big {{ font-size: 28px; font-weight: 700; }}
.card .lbl {{ color: #666; font-size: 13px; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 8px; }}
th, td {{ border-bottom: 1px solid #e5e5e5; padding: 8px 6px; text-align: left; font-size: 14px; vertical-align: top; }}
th {{ color: #666; font-weight: 600; }}
.saved {{ font-weight: 700; color: #0a7a2f; }}
.note {{ color: #888; font-size: 12px; }}
.task {{ max-width: 280px; }}
.sample {{ background: #fff3cd; border: 1px solid #e0c36a; padding: 10px 14px; border-radius: 8px; }}
.warn {{ color: #8a5a00; }}
.legend {{ color: #666; font-size: 13px; }}
.sw {{ display: inline-block; width: 12px; height: 12px; border-radius: 2px; vertical-align: middle; }}
.sw.base {{ background: #c9d6e8; }} .sw.actual {{ background: #2f7d4f; }}
.bar-base {{ fill: #c9d6e8; }} .bar-actual {{ fill: #2f7d4f; }}
.chart {{ width: 100%; height: auto; }}
.cl {{ font-size: 12px; fill: #333; }} .cv {{ font-size: 12px; fill: #666; }}
footer {{ color: #888; font-size: 12px; margin-top: 28px; border-top: 1px solid #eee; padding-top: 12px; }}
</style>
</head>
<body>
<h1>Prewalk savings</h1>
<p class="sub">Navigator plans and reviews, Builder implements — what did it actually save?</p>
{sample_banner}
{warn_html}
<div class="cards">
<div class="card"><div class="big">{_fmt_money(total_saved)}</div><div class="lbl">total saved across {len(priced)} priced run(s)</div></div>
<div class="card"><div class="big">{_fmt_pct(weighted_pct)}</div><div class="lbl">weighted savings vs all-Navigator baseline</div></div>
<div class="card"><div class="big">{_fmt_money(total_baseline)}</div><div class="lbl">baseline total &nbsp;→&nbsp; {_fmt_money(total_actual)} actual</div></div>
<div class="card"><div class="big">{total_offloaded:,}</div><div class="lbl">tokens offloaded from the strong model — saved from the Navigator, consumed by the Builder (one count, both framings)</div></div>
<div class="card"><div class="big">{total_nav_used:,}</div><div class="lbl">strong model (Navigator) tokens actually used</div></div>
<div class="card"><div class="big">~{SKILL_LOAD_TOKENS:,} tok</div><div class="lbl">skill load (SKILL.md) per run — already inside the Navigator total above, shown for transparency, not deducted twice</div></div>
</div>
{chart}
<h2>Runs</h2>
<table>
<tr><th>Date</th><th>Task</th><th>Navigator</th><th>Builder</th><th>Baseline</th><th>Actual</th><th>Saved</th><th>%</th></tr>
{''.join(rows) if rows else '<tr><td colspan="8">No runs found.</td></tr>'}
</table>
<footer>
Baseline = Navigator cost + Builder tokens repriced at Navigator rates.
Prices come from ~/.prewalk/prices.json as of its modification time; this is a
client-side estimate, not an invoice. Unpriced runs show tokens only.
</footer>
</body>
</html>
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a Prewalk savings dashboard (HTML).")
    parser.add_argument("run_dirs", nargs="*", help="run directories containing savings.json")
    parser.add_argument("--history", help="path to savings-history.jsonl")
    parser.add_argument("--sample", action="store_true", help="use illustrative sample runs")
    parser.add_argument("--out", default="dashboard.html", help="output HTML path")
    args = parser.parse_args(argv)

    if args.sample:
        runs, warnings = _sample_runs(), []
    else:
        runs, warnings = _load_runs(args.run_dirs, args.history)
    out = Path(args.out)
    out.write_text(render(runs, args.sample, warnings), encoding="utf-8")
    print(f"wrote {out} ({len(runs)} run(s){'; SAMPLE DATA' if args.sample else ''})")
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
