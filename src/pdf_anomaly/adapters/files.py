"""File system work: finding PDFs, saving the report and copying files."""

from __future__ import annotations

import json
import os
import shutil
from typing import Callable, Iterable, Iterator

from ..core.classification import (
    SUSPECTS_FOLDER,
    is_output_folder,
    status_folder_name,
    suspect_copy_name,
)

Log = Callable[[str], None]


def find_pdfs(directory: str) -> Iterator[str]:
    """Every .pdf in ``directory`` and its sub-folders.

    Folders created by this tool (``Suspicious_PDFs`` and the classification
    folders) are skipped so a second run does not analyse its own copies.
    """
    for root, dirs, files in os.walk(directory):
        if root == directory:
            dirs[:] = [d for d in dirs if not is_output_folder(d)]
        for file_name in files:
            if file_name.lower().endswith(".pdf"):
                yield os.path.join(root, file_name)


def save_report(rows: list[dict], path: str) -> None:
    with open(path, "w", encoding="utf-8") as json_file:
        json.dump(rows, json_file, ensure_ascii=False, indent=4)


def copy_suspects(items: Iterable[tuple[str, str]], directory: str, log: Log = print) -> str:
    """Copy each (path, status) to ``<directory>/Suspicious_PDFs``.

    Returns the destination folder.
    """
    destination = os.path.join(directory, SUSPECTS_FOLDER)
    os.makedirs(destination, exist_ok=True)
    for path, status in items:
        file_name = os.path.basename(path)
        target = os.path.join(destination, suspect_copy_name(status, file_name))
        try:
            shutil.copy2(path, target)
        except Exception as e:  # keep going, like the original script
            log(f"Error copying {file_name}: {e}")
    return destination


def organize_by_status(items: Iterable[tuple[str, str]], directory: str, log: Log = print) -> None:
    """Copy each (path, status) into ``<directory>/<Status_Name>/``."""
    for path, status in items:
        file_name = os.path.basename(path)
        if not os.path.isfile(path):
            log(f"File not found: {file_name}")
            continue
        target_dir = os.path.join(directory, status_folder_name(status))
        os.makedirs(target_dir, exist_ok=True)
        target = os.path.join(target_dir, file_name)
        try:
            shutil.copy2(path, target)
        except Exception as e:
            log(f"Failed to copy {path} → {target}: {e}")
