# PDF Anomaly Detector

## Overview

PDF Anomaly Detector is a tool for document forensics, fraud prevention and data analysis. It checks every PDF in a folder and flags the ones whose first page has **no real embedded text** – a common sign of a scanned document or of a page that was turned into an image after being edited.

It is meant for forensic specialists, document examiners, anti-fraud professionals and security teams who need to triage large sets of PDFs quickly.

Since version 2.0 it has a **graphical window** and a **ready-to-use Windows program (.exe)**. The original command-line mode still works.

![Window](docs/screenshot.png)

## Features

- **Embedded text analysis**: reads the text stored in the first page of each PDF.
- **OCR comparison**: when a page has almost no embedded text, the page is rendered as an image and read with Tesseract OCR.
- **Classification** of every PDF into one of these results:

  | Result (in the JSON report) | Meaning |
  |---|---|
  | `Consistent embedded text` | Normal digital PDF (50+ characters of embedded text). |
  | `Image only (possibly scanned or edited)` | No embedded text, but OCR reads more than 100 characters: the page is an image. **Suspicious.** |
  | `Inconsistent OCR vs embedded text` | No embedded text and almost nothing readable by OCR. **Suspicious.** |
  | `Processing error: ...` | The file could not be read (damaged, protected, Tesseract missing...). |

- **JSON report**: `pdf_anomalies_report.json` is saved inside the analysed folder.
- **Isolation of suspicious PDFs**: copies are placed in `Suspicious_PDFs/` with the result as a prefix (`image_...pdf`, `inconsistent_...pdf`).
- **Organisation by result**: every PDF is also copied into a folder named after its result (e.g. `Consistent_embedded_text/`).
- Original files are never moved or changed: the tool only makes copies.

## Using the program (Windows)

1. Download or build `PDFAnomalyDetector.exe` (see [Building the .exe](#building-the-exe)).
2. Optional but recommended: install **Tesseract OCR** (needed only for PDFs that have no embedded text). Use the Windows installer from [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki). The program finds it automatically in `C:\Program Files\Tesseract-OCR`; the bottom-right corner of the window says whether it was found.
3. Double-click `PDFAnomalyDetector.exe`.
4. Click **Browse...** and choose the folder with the PDFs (sub-folders are included).
5. Keep or untick the two copy options, then click **Analyze PDFs**.
6. Results appear in the table. Use **Open report (JSON)** and **Open suspicious folder** to see the files.

> The `.exe` is a single file and does not need Python. Windows SmartScreen may warn the first time because the program is not digitally signed: click *More info → Run anyway*.

### Como usar (português)

1. Dê dois cliques em `PDFAnomalyDetector.exe`.
2. Clique em **Browse...** e escolha a pasta com os PDFs (as subpastas também entram).
3. Clique em **Analyze PDFs**. O resultado aparece na tabela.
4. **Open report (JSON)** abre o relatório; **Open suspicious folder** abre a pasta com as cópias dos PDFs suspeitos.
5. Para analisar PDFs escaneados (sem texto), instale o Tesseract OCR pelo instalador da UB Mannheim (link acima).

## Running from the source code

Requires Python 3.10 or newer.

```bash
git clone https://github.com/Vinyovoy95/pdf_anomaly_detector.git
cd pdf_anomaly_detector
python -m venv .venv
.venv\Scripts\activate
pip install -e .
```

- Graphical window: `pdf-anomaly-gui` (or `python -m pdf_anomaly`)
- Original command-line prompts: `python pdf_anomaly_detector.py` (or `pdf-anomaly`)

Conda users can use `conda env create -f environment.yml`.

## Building the .exe

On Windows, from the repository folder:

```powershell
powershell -ExecutionPolicy Bypass -File build_exe.ps1
```

The script creates a `.venv`, installs the dependencies, runs the tests and calls PyInstaller. The result is `dist\PDFAnomalyDetector.exe` (about 140 MB, because OpenCV and PyMuPDF are bundled inside).

To check that a build works without clicking anything:

```powershell
dist\PDFAnomalyDetector.exe --smoke-test                         # opens the window and closes it
dist\PDFAnomalyDetector.exe --smoke-test --folder C:\some\pdfs   # also runs a full analysis
```

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests create small PDFs on the fly and replace OCR with a fake, so they do not need Tesseract.

## Project structure (modular monolith)

```
src/pdf_anomaly/
├── core/classification.py   # rules only: thresholds, labels, file/folder names
├── adapters/                # input and output
│   ├── pdf_reader.py        #   PDF text and page image (PyMuPDF)
│   ├── ocr.py               #   Tesseract: locate the program and read an image
│   └── files.py             #   find PDFs, save the JSON report, copy files
├── services.py              # the analysis steps, shared by the window and the CLI
└── ui/
    ├── gui.py               # graphical window (CustomTkinter)
    ├── theme.py             # colours and shared widgets
    └── cli.py               # original command-line prompts
```

Each layer only depends on the layers below it: `ui` → `services` → `adapters` → `core`.

## Changes in version 2.0

- Code reorganised into the package above; the results and the JSON format are unchanged.
- New graphical window and Windows `.exe`.
- Page images are now rendered with PyMuPDF instead of `pdf2image`, so **Poppler is no longer needed**.
- Tesseract is found automatically in its usual install folders.
- Fixed: suspicious PDFs inside sub-folders were not copied to `Suspicious_PDFs`.
- Fixed: running the tool twice analysed its own copies again; its output folders are now skipped.
- Fixed: when two PDFs in different sub-folders had the same name, the wrong one could be copied.
- `requirements.txt` now lists only what the tool needs.

## Technologies

- **PyMuPDF**: reading text and rendering pages.
- **Tesseract OCR** (via `pytesseract`): reading text from images.
- **OpenCV**: image conversion before OCR.
- **CustomTkinter**: graphical window.
- **PyInstaller**: Windows executable.

## Author

Carlos Fermino – Fingerprint Specialist | Document Examination | Forensic Data Extraction and Analysis
GitHub: [https://github.com/Vinyovoy95](https://github.com/Vinyovoy95)

## License

This project is licensed under the MIT License.
Feel free to use, modify, and improve this script. Contributions and enhancements are welcome!
