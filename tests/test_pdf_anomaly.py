import json
import os

import pymupdf
import pytest

from pdf_anomaly import services
from pdf_anomaly.adapters import files, pdf_reader
from pdf_anomaly.core import classification as c

LONG_TEXT = "This is a normal digital PDF with plenty of embedded text on page one. " * 2


def make_pdf(path, text=None, pages=1):
    doc = pymupdf.open()
    for _ in range(pages):
        page = doc.new_page()
        if text:
            page.insert_textbox(pymupdf.Rect(50, 50, 550, 800), text)
    doc.save(str(path))
    doc.close()


# ---------- core rules ----------

def test_long_embedded_text_is_consistent_and_ocr_not_called():
    def boom():
        raise AssertionError("OCR must not run")
    assert c.classify_text("x" * 50, boom) == c.STATUS_CONSISTENT


def test_short_text_with_rich_ocr_is_image_only():
    assert c.classify_text("  short ", lambda: "y" * 101) == c.STATUS_IMAGE_ONLY


def test_short_text_with_poor_ocr_is_inconsistent():
    assert c.classify_text("", lambda: "y" * 100) == c.STATUS_INCONSISTENT


def test_whitespace_does_not_count():
    assert c.classify_text(" " * 80 + "a" * 49, lambda: "") == c.STATUS_INCONSISTENT


def test_suspect_copy_name_matches_original_format():
    assert c.suspect_copy_name(c.STATUS_IMAGE_ONLY, "a.pdf") == "image_a.pdf"
    assert c.suspect_copy_name(c.STATUS_INCONSISTENT, "b.pdf") == "inconsistent_b.pdf"


def test_status_folder_name_is_safe():
    assert c.status_folder_name(c.STATUS_IMAGE_ONLY) == "Image_only_(possibly_scanned_or_edited)"
    assert c.status_folder_name("Processing error: bad: x/y") == "Processing_error__bad__x_y"
    assert c.status_folder_name("") == "unknown"


def test_output_folders_are_recognised():
    assert c.is_output_folder("Suspicious_PDFs")
    assert c.is_output_folder("Consistent_embedded_text")
    assert c.is_output_folder("Processing_error__whatever")
    assert not c.is_output_folder("invoices")


# ---------- adapters ----------

def test_pdf_reader_reads_text_and_renders_image(tmp_path):
    pdf = tmp_path / "t.pdf"
    make_pdf(pdf, LONG_TEXT)
    assert "normal digital PDF" in pdf_reader.first_page_text(str(pdf))
    img = pdf_reader.first_page_image(str(pdf), dpi=72)
    assert img.ndim == 3 and img.shape[2] == 3 and img.shape[0] > 700


def test_find_pdfs_recurses_and_skips_own_output(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "Suspicious_PDFs").mkdir()
    for p in ("a.pdf", "sub/B.PDF", "Suspicious_PDFs/image_a.pdf", "notes.txt"):
        (tmp_path / p).write_bytes(b"x")
    found = sorted(os.path.relpath(p, tmp_path) for p in files.find_pdfs(str(tmp_path)))
    assert found == ["a.pdf", os.path.join("sub", "B.PDF")]


# ---------- full pipeline ----------

@pytest.fixture
def sample_dir(tmp_path):
    make_pdf(tmp_path / "digital.pdf", LONG_TEXT)
    make_pdf(tmp_path / "scanned.pdf")                     # no text: OCR finds a lot
    (tmp_path / "sub").mkdir()
    make_pdf(tmp_path / "sub" / "blank.pdf")               # no text: OCR finds nothing
    (tmp_path / "broken.pdf").write_bytes(b"not a pdf")
    return tmp_path


def fake_ocr_classifier(path):
    ocr = {"scanned.pdf": "z" * 200}.get(os.path.basename(path), "")
    return services.classify_pdf(path, run_ocr=lambda _img: ocr,
                                 read_image=lambda p: None)


def test_run_produces_same_outputs_as_original(sample_dir):
    logs = []
    result = services.run(str(sample_dir), log=logs.append, classify=fake_ocr_classifier)

    report = json.loads((sample_dir / c.REPORT_FILE).read_text(encoding="utf-8"))
    by_file = {row["file"]: row["text_status"] for row in report}
    assert all(list(row) == ["file", "text_status"] for row in report)
    assert by_file["digital.pdf"] == c.STATUS_CONSISTENT
    assert by_file["scanned.pdf"] == c.STATUS_IMAGE_ONLY
    assert by_file["blank.pdf"] == c.STATUS_INCONSISTENT
    assert by_file["broken.pdf"].startswith(c.ERROR_PREFIX)

    suspects = sorted(os.listdir(sample_dir / "Suspicious_PDFs"))
    # blank.pdf lives in a sub-folder: the original script failed to copy it.
    assert suspects == ["image_scanned.pdf", "inconsistent_blank.pdf"]
    assert any("2 suspicious files were copied" in line for line in logs)

    assert (sample_dir / "Consistent_embedded_text" / "digital.pdf").is_file()
    assert (sample_dir / "Image_only_(possibly_scanned_or_edited)" / "scanned.pdf").is_file()
    assert (sample_dir / "Inconsistent_OCR_vs_embedded_text" / "blank.pdf").is_file()
    assert len(result.suspects) == 2


def test_running_twice_does_not_analyse_own_copies(sample_dir):
    services.run(str(sample_dir), classify=fake_ocr_classifier, log=lambda _: None)
    second = services.run(str(sample_dir), classify=fake_ocr_classifier, log=lambda _: None)
    assert len(second.results) == 4


def test_options_can_skip_copies(sample_dir):
    result = services.run(str(sample_dir), classify=fake_ocr_classifier, log=lambda _: None,
                          copy_suspects=False, organize=False)
    assert not (sample_dir / "Suspicious_PDFs").exists()
    assert not (sample_dir / "Consistent_embedded_text").exists()
    assert (sample_dir / c.REPORT_FILE).is_file() and result.suspects_folder == ""


def test_progress_is_reported(sample_dir):
    calls = []
    services.analyze_directory(str(sample_dir), progress=lambda *a: calls.append(a),
                               classify=lambda p: c.STATUS_CONSISTENT)
    assert calls[0][:2] == (0, 4) and calls[-1] == (4, 4, "")


def test_real_reader_on_digital_pdf_needs_no_ocr(tmp_path):
    make_pdf(tmp_path / "d.pdf", LONG_TEXT)
    def no_ocr(_):
        raise AssertionError("OCR must not run")
    assert services.classify_pdf(str(tmp_path / "d.pdf"), run_ocr=no_ocr) == c.STATUS_CONSISTENT


def test_gui_opens_and_closes():
    tk = pytest.importorskip("tkinter")
    try:
        from pdf_anomaly.ui.gui import App
        app = App()
    except tk.TclError as e:  # no display available
        pytest.skip(str(e))
    app.update()
    assert app.title().startswith("PDF Anomaly Detector")
    app.destroy()
