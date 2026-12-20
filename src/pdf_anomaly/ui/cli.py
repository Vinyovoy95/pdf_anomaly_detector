"""Command line interface: same prompts and messages as the original script."""

from __future__ import annotations

import os

from tqdm import tqdm

from .. import services
from ..adapters.ocr import configure_tesseract


def get_valid_directory(prompt: str, ask=input) -> str:
    while True:
        directory = ask(prompt)
        if os.path.isdir(directory):
            return directory
        print(f"The directory {directory} does not exist. Please try again.")


def main() -> int:
    configure_tesseract()
    directory = get_valid_directory("Enter the directory containing the PDFs: ")
    bar = tqdm(desc="Analyzing PDFs", unit="pdf")

    def progress(done, total, _name):
        bar.total = total
        bar.n = done
        bar.refresh()

    services.run(directory, progress=progress)
    bar.close()
    print("Finished.")
    return 0
