"""Tesseract OCR: finding the program and reading text from an image."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import cv2
import numpy as np
import pytesseract


def find_tesseract() -> str | None:
    """Path to tesseract.exe, or None if it is not installed."""
    candidates = [os.environ.get("TESSERACT_CMD"), shutil.which("tesseract")]
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        if base:
            candidates.append(os.path.join(base, "Tesseract-OCR", "tesseract.exe"))
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def configure_tesseract(path: str | None = None) -> str | None:
    """Point pytesseract at Tesseract. Returns the path used (or None)."""
    path = path or find_tesseract()
    if path:
        pytesseract.pytesseract.tesseract_cmd = path
    return path


def image_to_text(image_rgb: np.ndarray) -> str:
    # Same conversion as the original script (it used COLOR_BGR2GRAY).
    gray = cv2.cvtColor(image_rgb, cv2.COLOR_BGR2GRAY)
    return pytesseract.image_to_string(gray)
