"""Read an explicit JSONL export of measured per-call usage, never estimate.

Normalised format: {"call_id":"unique-id","input_tokens":100,"output_tokens":20}
The input count includes cached input tokens, if any. Duplicate call IDs are
deduplicated (last record wins). A provider transcript requires explicit
conversion to this format; no automatic access to private ChatGPT transcripts.
"""
import argparse
import json
from pathlib import Path

def report(path: Path) -> dict:
    calls, unknown = {}, 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            key = row["call_id"]
            inp, out = row["input_tokens"], row["output_tokens"]
            if not isinstance(key, str) or not key or any(
                type(n) is not int or n < 0 for n in (inp, out)
            ):
                raise ValueError("invalid measured usage")
            calls[key] = (inp, out)
        except (ValueError, KeyError, TypeError):
            unknown += 1
    return {"calls": len(calls), "input_tokens": sum(x[0] for x in calls.values()),
            "output_tokens": sum(x[1] for x in calls.values()),
            "main_session_tokens": (sum(sum(x) for x in calls.values())
                                    if calls and not unknown else "unmeasured"),
            "unmeasured_records": unknown}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    print(json.dumps(report(args.export), indent=2))

if __name__ == "__main__":
    main()
