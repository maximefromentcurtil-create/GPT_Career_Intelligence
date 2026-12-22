"""Reject personalisable file changes and extra data files before a public release."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def check(root: Path, manifest: dict[str, str]) -> list[str]:
    reasons = []
    actual = {p.relative_to(root).as_posix() for p in (root / "data").rglob("*")
              if p.is_file() or p.is_symlink()}
    expected = {p for p in manifest if p.startswith("data/")}
    for rel in sorted(actual - expected):
        reasons.append(f"unexpected data file: {rel}")
    for rel, digest in manifest.items():
        path = root / rel
        if path.is_symlink() or not path.is_file():
            reasons.append(f"missing or unsafe template asset: {rel}")
        elif sha256(path.read_bytes()).hexdigest() != digest:
            reasons.append(f"changed template asset: {rel}")
    return reasons

def main() -> int:
    manifest = json.loads((ROOT / "docs/public-template-assets.json").read_text())
    reasons = check(ROOT, manifest)
    if reasons:
        print("PUBLIC RELEASE BLOCKED:")
        for reason in reasons:
            print(" -", reason)
        return 1
    print("Public template assets unchanged. Inspect the remaining diff and history manually.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
