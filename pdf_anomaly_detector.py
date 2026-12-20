"""Old entry point, kept so ``python pdf_anomaly_detector.py`` still works.

The code now lives in the ``src/pdf_anomaly`` package. This runs the same
command-line prompts as before; use ``python -m pdf_anomaly`` (or the .exe)
for the graphical window.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from pdf_anomaly.ui.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
