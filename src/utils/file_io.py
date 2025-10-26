from __future__ import annotations
from pathlib import Path
import json
import shutil
import re
from typing import Any, Iterable

def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p

def read_text(path: str | Path, encoding: str = "utf-8") -> str:
    return Path(path).read_text(encoding=encoding)

def write_text(path: str | Path, content: str, encoding: str = "utf-8") -> Path:
    p = Path(path)
    ensure_dir(p.parent)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(content, encoding=encoding)
    tmp.replace(p)
    return p

def read_json(path: str | Path) -> Any:
    return json.loads(read_text(path))

def write_json(path: str | Path, obj: Any, indent: int = 2) -> Path:
    return write_text(path, json.dumps(obj, indent=indent, ensure_ascii=False))

_SAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")

def safe_filename(name: str, max_len: int = 120) -> str:
    name = name.strip().replace(" ", "_")
    name = _SAFE_RE.sub("", name)
    return name[:max_len] or "untitled"

def copy_file(src: str | Path, dst: str | Path) -> Path:
    src_p, dst_p = Path(src), Path(dst)
    ensure_dir(dst_p.parent)
    return Path(shutil.copy2(src_p, dst_p))

def list_files(folder: str | Path, patterns: Iterable[str] = ("*",)) -> list[Path]:
    root = Path(folder)
    files: list[Path] = []
    for pat in patterns:
        files.extend(root.glob(pat))
    return sorted([f for f in files if f.is_file()])
