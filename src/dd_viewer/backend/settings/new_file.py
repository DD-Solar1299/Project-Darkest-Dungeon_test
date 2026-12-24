"""Write one new file into a folder the user picked. Never overwrites, never into game, save or source folders."""
from datetime import datetime
import os
from pathlib import Path
import re
from uuid import uuid4
from dd_viewer.backend.settings.workspace_export import refuse_reason


def refused_folder(folder, *, guard=(), sources=()):
    """Reason text or None. One new file changes nothing in the folders below, so a folder above a source, game, Save or
    program folder is allowed (Downloads often holds them); a folder inside one is not."""
    reason = refuse_reason(Path(folder).absolute(), guard, below=False)
    real = Path(folder).resolve()
    if any(real.is_relative_to(Path(root).resolve()) for root in sources):
        return "source_or_program_folder"
    return reason


def write_new(folder, title, suffix, content, *, clock=datetime.now):
    """Path of the new file ``<title>_<time><suffix>``; nothing is left behind when writing fails."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    stem = re.sub(r'[<>:"/\\|?*]', " ", title).strip(" .")[:60] or "document"
    stem += clock().strftime("_%Y%m%d-%H%M%S")
    path, n = folder / f"{stem}{suffix}", 2
    temporary = folder / f".tmp-{uuid4().hex}"
    try:
        with open(temporary, "xb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        while path.exists():
            path, n = folder / f"{stem}_{n}{suffix}", n + 1
        os.rename(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return path
