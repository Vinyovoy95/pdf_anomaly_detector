"""Use cases: the steps of an analysis, shared by the window and the CLI.

Readers and OCR are passed in as functions so tests can replace them.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Callable, Optional

from .adapters import files
from .core.classification import (
    REPORT_FILE,
    classify_text,
    error_status,
    is_suspicious,
)

TextReader = Callable[[str], str]
ImageReader = Callable[[str], object]
Ocr = Callable[[object], str]
Progress = Callable[[int, int, str], None]   # (done, total, current file)


@dataclass
class PdfResult:
    path: str
    status: str

    @property
    def file(self) -> str:
        return os.path.basename(self.path)

    @property
    def suspicious(self) -> bool:
        return is_suspicious(self.status)

    def report_row(self) -> dict:
        return {"file": self.file, "text_status": self.status}


@dataclass
class AnalysisResult:
    directory: str
    results: list[PdfResult] = field(default_factory=list)
    report_path: str = ""
    suspects_folder: str = ""

    @property
    def suspects(self) -> list[PdfResult]:
        return [r for r in self.results if r.suspicious]


def _default_readers():
    from .adapters import ocr, pdf_reader
    return pdf_reader.first_page_text, pdf_reader.first_page_image, ocr.image_to_text


def classify_pdf(path: str, read_text: TextReader | None = None,
                 read_image: ImageReader | None = None, run_ocr: Ocr | None = None) -> str:
    """Classify one PDF. Errors become a ``Processing error: ...`` label."""
    if read_text is None or read_image is None or run_ocr is None:
        d_text, d_image, d_ocr = _default_readers()
        read_text, read_image, run_ocr = read_text or d_text, read_image or d_image, run_ocr or d_ocr
    try:
        embedded = read_text(path)
        return classify_text(embedded, lambda: run_ocr(read_image(path)))
    except Exception as e:
        return error_status(e)


def analyze_directory(directory: str, progress: Optional[Progress] = None,
                      classify: Callable[[str], str] = classify_pdf) -> list[PdfResult]:
    paths = list(files.find_pdfs(directory))
    results = []
    for i, path in enumerate(paths):
        if progress:
            progress(i, len(paths), os.path.basename(path))
        results.append(PdfResult(path, classify(path)))
    if progress:
        progress(len(paths), len(paths), "")
    return results


def run(directory: str, progress: Optional[Progress] = None, log=print,
        copy_suspects: bool = True, organize: bool = True,
        classify: Callable[[str], str] = classify_pdf) -> AnalysisResult:
    """Full pipeline of the original script.

    1. classify every PDF, 2. save ``pdf_anomalies_report.json``,
    3. copy suspicious PDFs to ``Suspicious_PDFs``, 4. copy every PDF into a
    folder named after its classification.
    """
    directory = os.path.abspath(directory)
    outcome = AnalysisResult(directory)
    outcome.results = analyze_directory(directory, progress, classify)

    outcome.report_path = os.path.join(directory, REPORT_FILE)
    files.save_report([r.report_row() for r in outcome.results], outcome.report_path)

    pairs = [(r.path, r.status) for r in outcome.suspects]
    if copy_suspects:
        outcome.suspects_folder = files.copy_suspects(pairs, directory, log)
        log(f"{len(pairs)} suspicious files were copied to {outcome.suspects_folder}")
    if organize:
        files.organize_by_status([(r.path, r.status) for r in outcome.results], directory, log)
    return outcome
