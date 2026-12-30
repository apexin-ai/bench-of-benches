"""Upstream Terminal-Bench-Science v0.1.0 (f81afac4) environment state.

Upstream ships the container data directories unmodified (no pre-agent
de-leakage transform applied).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

UPSTREAM_BASE_COMMIT = "f81afac4f11048e77a15dfc8fb1dbfb897fea0ce"


def apply_env_transform(task_id: str, data_dir: Path, **kwargs: Any) -> dict[str, Any]:
    """Upstream no-op: container data is left unmodified."""
    return {"task_id": task_id, "applied": False}
