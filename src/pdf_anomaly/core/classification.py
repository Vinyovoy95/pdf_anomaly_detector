"""Business rules: how a PDF is classified and what counts as suspicious.

This module has no I/O. It only knows the rules that were in the original
``pdf_anomaly_detector.py`` script, so it can be tested without real PDFs,
Tesseract or the file system.
"""

from __future__ import annotations

import re
from typing import Callable

# Thresholds from the original script.
MIN_EMBEDDED_CHARS = 50   # below this, the first page is treated as "no text"
MIN_OCR_CHARS = 100       # above this, OCR found real content in the image

# Classification labels (kept identical to the original JSON output).
STATUS_CONSISTENT = "Consistent embedded text"
STATUS_IMAGE_ONLY = "Image only (possibly scanned or edited)"
STATUS_INCONSISTENT = "Inconsistent OCR vs embedded text"
ERROR_PREFIX = "Processing error: "

SUSPICIOUS_STATUSES = (STATUS_IMAGE_ONLY, STATUS_INCONSISTENT)

# Folder created inside the analysed directory for copies of suspicious files.
SUSPECTS_FOLDER = "Suspicious_PDFs"
REPORT_FILE = "pdf_anomalies_report.json"


def classify_text(embedded_text: str, run_ocr: Callable[[], str]) -> str:
    """Return the classification label for a PDF.

    ``embedded_text`` is the text stored in the first page of the PDF.
    ``run_ocr`` is only called when that text is too short, and must return
    the text Tesseract reads from an image of the same page.
    """
    if len(embedded_text.strip()) >= MIN_EMBEDDED_CHARS:
        return STATUS_CONSISTENT
    ocr_text = run_ocr()
    if len(ocr_text.strip()) > MIN_OCR_CHARS:
        return STATUS_IMAGE_ONLY
    return STATUS_INCONSISTENT


def error_status(error: BaseException) -> str:
    return f"{ERROR_PREFIX}{error}"


def is_suspicious(status: str) -> bool:
    return status in SUSPICIOUS_STATUSES


def suspect_copy_name(status: str, file_name: str) -> str:
    """Name used for the copy in ``Suspicious_PDFs`` (e.g. ``image_a.pdf``)."""
    return f"{status.split(' ')[0].lower()}_{file_name}"


def sanitize_path(path: str) -> str:
    """Remove or replace characters that Windows does not allow in names."""
    return re.sub(r'[<>:"/\\|?*\n\r]', "_", path)


def status_folder_name(status: str) -> str:
    """Folder name used when files are organised by classification."""
    return sanitize_path((status or "unknown").strip().replace(" ", "_"))


def is_output_folder(name: str) -> bool:
    """True for folders this tool creates itself inside the analysed folder.

    They are skipped when scanning, so running the tool twice does not
    analyse its own copies again.
    """
    known = {SUSPECTS_FOLDER} | {status_folder_name(s) for s in
                                 (STATUS_CONSISTENT, *SUSPICIOUS_STATUSES)}
    return name in known or name.startswith(status_folder_name(ERROR_PREFIX).rstrip("_"))
