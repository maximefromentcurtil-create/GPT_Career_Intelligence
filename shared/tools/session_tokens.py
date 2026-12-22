"""Measure what a Claude Code session cost in tokens, from its transcript.

Claude Code keeps one transcript per session under ~/.claude/projects/, and
one per subagent beside it. This script adds up the usage each model call
reported, so the main session's cost is a measurement and never an estimate
or a difference of two counters. It reads only the usage numbers and writes
nothing.

For each session it prints, for the main session and per subagent type:
    calls        model calls
    start        context of the first call: what a session carries before any work
    peak         largest context of any call
    fresh        input tokens read at full price
    write        tokens written to the prompt cache
    read         tokens re-read from the cache, the bulk of a long session
    out          output tokens

Usage, from the project root:
    python shared/tools/session_tokens.py                 the latest session
    python shared/tools/session_tokens.py --last 5        one line per recent session
    python shared/tools/session_tokens.py --session <id>  one session in full
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def project_dir(root: Path = ROOT, home: Path | None = None) -> Path | None:
    """The transcript folder Claude Code keeps for this project, if any."""
    base = (home or Path.home()) / ".claude" / "projects"
    wanted = re.sub(r"[^A-Za-z0-9]", "-", str(root)).casefold()
    if not base.is_dir():
        return None
    for folder in base.iterdir():
        if folder.is_dir() and folder.name.casefold() == wanted:
            return folder
    return None


def read_calls(path: Path) -> list[dict]:
    """One usage record per model call. A call is logged once per content
    block, so entries are grouped by message id and the last one kept."""
    calls: dict[str, dict] = {}
    order: list[str] = []
    try:
        handle = path.open(encoding="utf-8", errors="replace")
    except OSError:
        return []
    with handle:
        for line in handle:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if entry.get("type") != "assistant":
                continue
            message = entry.get("message") or {}
            usage = message.get("usage") or {}
            if not usage:
                continue
            key = message.get("id") or entry.get("uuid") or str(len(order))
            if key not in calls:
                order.append(key)
            calls[key] = dict(
                model=message.get("model", ""),
                fresh=usage.get("input_tokens", 0) or 0,
                write=usage.get("cache_creation_input_tokens", 0) or 0,
                read=usage.get("cache_read_input_tokens", 0) or 0,
                out=usage.get("output_tokens", 0) or 0,
                when=entry.get("timestamp", ""))
    return [calls[key] for key in order]


def summarise(calls: list[dict]) -> dict:
    if not calls:
        return dict(calls=0, start=0, peak=0, fresh=0, write=0, read=0, out=0,
                    models="", first="", last="")
    context = [c["fresh"] + c["write"] + c["read"] for c in calls]
    models = sorted({c["model"] for c in calls if c["model"] and c["model"] != "<synthetic>"})
    return dict(calls=len(calls), start=context[0], peak=max(context),
                fresh=sum(c["fresh"] for c in calls), write=sum(c["write"] for c in calls),
                read=sum(c["read"] for c in calls), out=sum(c["out"] for c in calls),
                models=",".join(models), first=calls[0]["when"][:16], last=calls[-1]["when"][:16])


def session(folder: Path, session_id: str) -> dict:
    """Main-session summary plus one summary per subagent, grouped by type."""
    main = summarise(read_calls(folder / (session_id + ".jsonl")))
    agents = defaultdict(list)
    for transcript in sorted((folder / session_id / "subagents").glob("agent-*.jsonl")):
        meta = transcript.with_suffix("").with_suffix(".meta.json")
        kind = "unknown"
        try:
            kind = json.loads(meta.read_text(encoding="utf-8")).get("agentType", "unknown")
        except (OSError, ValueError):
            pass
        summary = summarise(read_calls(transcript))
        if summary["calls"]:
            agents[kind].append(summary)
    return dict(id=session_id, main=main, agents=dict(agents))


def _k(n: int) -> str:
    return "{:.1f}M".format(n / 1e6) if n >= 1e6 else "{:.0f}k".format(n / 1e3)


def render(report: dict) -> str:
    m = report["main"]
    lines = ["session {}  {} to {}  {}".format(report["id"], m["first"], m["last"], m["models"]),
             "{:22} {:>5} {:>7} {:>7} {:>7} {:>7} {:>8} {:>7}".format(
                 "", "calls", "start", "peak", "fresh", "write", "read", "out"),
             "{:22} {:>5} {:>7} {:>7} {:>7} {:>7} {:>8} {:>7}".format(
                 "main session", m["calls"], _k(m["start"]), _k(m["peak"]), _k(m["fresh"]),
                 _k(m["write"]), _k(m["read"]), _k(m["out"]))]
    total = dict(fresh=m["fresh"], write=m["write"], read=m["read"], out=m["out"])
    for kind in sorted(report["agents"]):
        runs = report["agents"][kind]
        lines.append("{:22} {:>5} {:>7} {:>7} {:>7} {:>7} {:>8} {:>7}".format(
            "{} x{}".format(kind, len(runs))[:22], sum(r["calls"] for r in runs),
            _k(int(statistics.median(r["start"] for r in runs))),
            _k(max(r["peak"] for r in runs)), _k(sum(r["fresh"] for r in runs)),
            _k(sum(r["write"] for r in runs)), _k(sum(r["read"] for r in runs)),
            _k(sum(r["out"] for r in runs))))
        for key in total:
            total[key] += sum(r[key] for r in runs)
    lines.append("{:22} {:>5} {:>7} {:>7} {:>7} {:>7} {:>8} {:>7}".format(
        "total", "", "", "", _k(total["fresh"]), _k(total["write"]), _k(total["read"]),
        _k(total["out"])))
    lines.append("start for a subagent type is the median across its runs; peak is the largest.")
    return "\n".join(lines)


def one_line(report: dict) -> str:
    m = report["main"]
    agent_runs = sum(len(v) for v in report["agents"].values())
    return "{}  {}  calls={:<4} start={:<6} peak={:<6} read={:<7} out={:<6} subagents={}".format(
        report["id"][:8], m["first"], m["calls"], _k(m["start"]), _k(m["peak"]),
        _k(m["read"]), _k(m["out"]), agent_runs)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--session")
    parser.add_argument("--last", type=int)
    parser.add_argument("--dir", type=Path, help="transcript folder, if not the default")
    args = parser.parse_args(argv)
    folder = args.dir or project_dir()
    if folder is None or not folder.is_dir():
        print("error: no Claude Code transcript folder found for this project", file=sys.stderr)
        return 2
    transcripts = sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not transcripts:
        print("error: no session transcripts in {}".format(folder), file=sys.stderr)
        return 2
    if args.last:
        for transcript in transcripts[:args.last]:
            report = session(folder, transcript.stem)
            if report["main"]["calls"]:
                print(one_line(report))
        return 0
    session_id = args.session or transcripts[0].stem
    matches = [t.stem for t in transcripts if t.stem.startswith(session_id)]
    if not matches:
        print("error: no session starts with {}".format(session_id), file=sys.stderr)
        return 2
    print(render(session(folder, matches[0])))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    sys.exit(main())
