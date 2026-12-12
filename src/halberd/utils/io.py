"""Small IO helpers: run directories, JSON/CSV persistence."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd


def make_run_dir(root: str | Path, tag: str = "") -> Path:
    """Create ``<root>/<UTC timestamp>[_tag]`` and return it."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    name = f"{stamp}_{tag}" if tag else stamp
    path = Path(root) / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def git_revision(cwd: str | Path | None = None) -> str:
    """Best-effort current git commit hash; ``unknown`` outside a repo."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True,
        )
        return out.stdout.strip() or "unknown"
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def dump_json(obj: Any, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    return p


def dump_frame(df: pd.DataFrame, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.suffix.lower() == ".parquet":
        df.to_parquet(p)
    else:
        df.to_csv(p, index=True, encoding="utf-8-sig")
    return p
