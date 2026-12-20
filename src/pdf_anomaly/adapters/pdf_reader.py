"""Reading PDFs with PyMuPDF.

The original script used pdf2image (which needs the separate Poppler
program) to turn the first page into an image. PyMuPDF can do the same at
the same resolution, so the executable does not need Poppler any more.
"""

from __future__ import annotations

import numpy as np
import pymupdf

OCR_DPI = 300


def first_page_text(pdf_path: str) -> str:
    with pymupdf.open(pdf_path) as doc:
        return doc[0].get_text()


def first_page_image(pdf_path: str, dpi: int = OCR_DPI) -> np.ndarray:
    """First page as an RGB array (height x width x 3)."""
    with pymupdf.open(pdf_path) as doc:
        pix = doc[0].get_pixmap(dpi=dpi, alpha=False)
        image = np.frombuffer(pix.samples, dtype=np.uint8)
        return image.reshape(pix.height, pix.width, pix.n).copy()
