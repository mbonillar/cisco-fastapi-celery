"""Store one text file per task; write atomically to avoid half-written outputs."""
from pathlib import Path
from uuid import uuid4

from app.config import get_settings


def save_output(job_id: str, device_name: str, command_name: str, content: str) -> str:
    # All fields are server-controlled UUIDs / inventory names / enum values.
    target_dir = get_settings().results_dir / job_id
    target_dir.mkdir(parents=True, exist_ok=True)
    suffix = command_name.replace(" ", "_")
    dest = target_dir / f"{device_name}_{suffix}.txt"
    temp = target_dir / f".{dest.name}.{uuid4().hex}.tmp"
    try:
        temp.write_text(content, encoding="utf-8")
        temp.replace(dest)
    finally:
        temp.unlink(missing_ok=True)
    return str(dest.relative_to(get_settings().results_dir))
