"""Checksum-based scheduled distribution of sample media to local endpoints."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import time


def checksum(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def inside(path: Path, root: Path) -> bool:
    return path.resolve().is_relative_to(root.resolve())


@dataclass(frozen=True)
class Transfer:
    source: Path
    destination: Path
    sha256: str
    previous_sha256: str | None


def load_plan(config: Path, now: datetime | None = None, due_only: bool = False) -> list[Transfer]:
    data = json.loads(config.read_text(encoding="utf-8"))
    base = config.resolve().parent
    source_root = (base / data["source"]).resolve()
    if not source_root.is_dir():
        raise ValueError("Source directory is missing.")
    now = now or datetime.now(timezone.utc)
    planned = []
    targets = set()
    for endpoint in data["endpoints"]:
        root = (base / endpoint["directory"]).resolve()
        if root == source_root or inside(root, source_root) or inside(source_root, root):
            raise ValueError("Source and destination must be separate directory trees.")
        if root in targets:
            raise ValueError("Duplicate endpoint directory.")
        targets.add(root)
        schedule = endpoint.get("run_at_utc", "00:00")
        datetime.strptime(schedule, "%H:%M")
        if due_only and now.astimezone(timezone.utc).strftime("%H:%M") != schedule:
            continue
        for f in sorted(source_root.rglob("*")):
            if f.is_symlink():
                raise ValueError("Symbolic links are excluded from media plans.")
            if not f.is_file():
                continue
            dest = root / f.relative_to(source_root)
            if not inside(dest, root) or dest.is_symlink():
                raise ValueError("Destination escapes endpoint directory.")
            current = checksum(dest) if dest.is_file() else None
            expected = checksum(f)
            if current != expected:
                planned.append(Transfer(f, dest, expected, current))
    return planned


def apply_transfer(item: Transfer) -> None:
    dest = item.destination
    if dest.is_symlink() or (dest.exists() and not dest.is_file()):
        raise ValueError("Unsafe destination.")
    if checksum(item.source) != item.sha256:
        raise ValueError("Source changed after planning.")
    actual = checksum(dest) if dest.exists() else None
    if actual != item.previous_sha256:
        raise ValueError("Destination changed after planning.")
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=dest.parent, prefix=".media-")
    os.close(fd)
    tmp = Path(name)
    try:
        shutil.copyfile(item.source, tmp)
        if checksum(tmp) != item.sha256:
            raise ValueError("Copied file failed verification.")
        if (checksum(dest) if dest.exists() else None) != actual:
            raise ValueError("Destination changed during copy.")
        os.replace(tmp, dest)
    finally:
        tmp.unlink(missing_ok=True)


def run(config: Path, apply: bool = False, due_only: bool = False) -> list[dict]:
    report = []
    for item in load_plan(config, due_only=due_only):
        record = {"source": str(item.source), "destination": str(item.destination), "sha256": item.sha256}
        try:
            if apply:
                apply_transfer(item)
            record["status"] = "copied" if apply else "planned"
        except (OSError, ValueError) as exc:
            record.update(status="failed", error=str(exc))
        report.append(record)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("config", type=Path)
    p.add_argument("--apply", action="store_true", help="Actually copy planned files (default dry-run).")
    p.add_argument("--due-only", action="store_true", help="Only include endpoints scheduled for the current UTC minute.")
    p.add_argument("--watch", action="store_true", help="Check the configured schedule every 15 seconds.")
    args = p.parse_args()
    while True:
        report = run(args.config, apply=args.apply, due_only=args.due_only or args.watch)
        print(json.dumps(report, indent=2))
        if not args.watch:
            break
        try:
            time.sleep(15)
        except KeyboardInterrupt:
            break


if __name__ == "__main__":
    main()
