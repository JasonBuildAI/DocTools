import os
import sys
from pathlib import Path
from typing import List, Optional, Union
from datetime import datetime


def get_unique_path(path: Union[str, Path]) -> Path:
    path = Path(path)
    if not path.exists():
        return path
    
    counter = 1
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    
    while True:
        new_path = parent / f"{stem}_{counter}{suffix}"
        if not new_path.exists():
            return new_path
        counter += 1


def get_output_path(input_path: Union[str, Path], suffix: str = "", new_ext: Optional[str] = None) -> Path:
    input_path = Path(input_path)
    parent = input_path.parent
    stem = input_path.stem
    ext = new_ext if new_ext else input_path.suffix
    
    if suffix:
        output_path = parent / f"{stem}{suffix}{ext}"
    else:
        output_path = parent / f"{stem}{ext}"
    
    return get_unique_path(output_path)


def ensure_dir(path: Union[str, Path]) -> Path:
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def format_size(size_bytes: int) -> str:
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"


def is_valid_file(file_path: Union[str, Path], extensions: Optional[List[str]] = None) -> bool:
    file_path = Path(file_path)
    if not file_path.exists() or not file_path.is_file():
        return False
    if extensions:
        return file_path.suffix.lower() in [ext.lower() for ext in extensions]
    return True


def get_files_from_dir(dir_path: Union[str, Path], extensions: Optional[List[str]] = None) -> List[Path]:
    dir_path = Path(dir_path)
    if not dir_path.exists() or not dir_path.is_dir():
        return []
    
    files = []
    for item in dir_path.iterdir():
        if item.is_file():
            if extensions:
                if item.suffix.lower() in [ext.lower() for ext in extensions]:
                    files.append(item)
            else:
                files.append(item)
    return sorted(files)
