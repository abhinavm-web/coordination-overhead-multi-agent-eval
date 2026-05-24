from __future__ import annotations

import json
import platform
from pathlib import Path


def create_bundle_manifest(root: Path, output_path: Path) -> dict:
    files = sorted(
        str(path.relative_to(root)).replace("\\", "/")
        for path in root.rglob("*")
        if path.is_file() and ".venv" not in path.parts
    )
    manifest = {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "files": files,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest

