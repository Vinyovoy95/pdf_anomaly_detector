"""Graphical window (CustomTkinter) for the PDF Anomaly Detector."""

from __future__ import annotations

import os
import sys
from tkinter import messagebox

import customtkinter as ctk

from .. import __version__, services
from ..adapters.ocr import configure_tesseract
from ..core.classification import STATUS_CONSISTENT, is_suspicious
from . import theme

SHORT = {
    STATUS_CONSISTENT: "OK - embedded text",
    "Image only (possibly scanned or edited)": "Suspicious - image only",
    "Inconsistent OCR vs embedded text": "Suspicious - no readable text",
}


def short_status(status: str) -> str:
    """Text shown in the table (the JSON report keeps the full label)."""
    if "tesseract is not installed" in status:
        return "Error - Tesseract OCR is not installed"
    return SHORT.get(status, status)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        theme.setup()
        self.title(f"PDF Anomaly Detector {__version__}")
        self.geometry("900x660")
        self.minsize(760, 560)
        self.configure(fg_color=theme.BG)
        self.result: services.AnalysisResult | None = None
        self.quiet = False   # True during the automatic build check (no pop-ups)
        self.tesseract = configure_tesseract()
        self._build()

    # ---------- layout ----------
    def _build(self) -> None:
        pad = {"padx": 24}
        theme.header(self, "PDF Anomaly Detector",
                     "Checks the first page of every PDF in a folder. PDFs without real "
                     "embedded text (scanned or possibly edited) are flagged as suspicious."
                     ).pack(fill="x", pady=(20, 12), **pad)

        box = theme.card(self)
        box.pack(fill="x", **pad)
        inner = ctk.CTkFrame(box, fg_color="transparent")
        inner.pack(fill="x", padx=18, pady=16)
        self.folder = theme.FolderPicker(inner, "Folder with the PDFs",
                                         "Select the directory containing the PDFs")
        self.folder.pack(fill="x")

        opts = ctk.CTkFrame(inner, fg_color="transparent")
        opts.pack(fill="x", pady=(12, 0))
        self.copy_var = ctk.BooleanVar(value=True)
        self.org_var = ctk.BooleanVar(value=True)
        self.copy_check = ctk.CTkCheckBox(opts, text="Copy suspicious PDFs to \"Suspicious_PDFs\"",
                                          variable=self.copy_var)
        self.copy_check.pack(side="left")
        self.org_check = ctk.CTkCheckBox(opts, text="Copy every PDF into a folder per result",
                                         variable=self.org_var)
        self.org_check.pack(side="left", padx=(18, 0))

        run_row = ctk.CTkFrame(inner, fg_color="transparent")
        run_row.pack(fill="x", pady=(14, 0))
        self.run_button = ctk.CTkButton(run_row, text="Analyze PDFs", height=40, width=170,
                                        font=theme.font(14, "bold"), command=self.start)
        self.run_button.pack(side="left")
        self.progress = ctk.CTkProgressBar(run_row, height=10)
        self.progress.set(0)
        self.progress.pack(side="left", fill="x", expand=True, padx=(16, 0))

        self.status = ctk.CTkLabel(self, text="Choose a folder and click \"Analyze PDFs\".",
                                   anchor="w", text_color=theme.MUTED, font=theme.font(12))
        self.status.pack(fill="x", pady=(10, 4), **pad)

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", pady=(10, 16), **pad)

        table_card = theme.card(self)
        table_card.pack(fill="both", expand=True, **pad)
        self.table = theme.results_table(table_card, [("file", "File", 420),
                                                      ("status", "Result", 320)])
        self.table.frame.pack(fill="both", expand=True, padx=10, pady=10)
        self.open_report = ctk.CTkButton(bottom, text="Open report (JSON)", state="disabled",
                                         fg_color="transparent", border_width=1,
                                         text_color=("#111827", "#e5e7eb"),
                                         command=lambda: theme.open_path(self.result.report_path))
        self.open_report.pack(side="left")
        self.open_suspects = ctk.CTkButton(bottom, text="Open suspicious folder", state="disabled",
                                           fg_color="transparent", border_width=1,
                                           text_color=("#111827", "#e5e7eb"),
                                           command=lambda: theme.open_path(self.result.suspects_folder))
        self.open_suspects.pack(side="left", padx=(8, 0))
        ocr_text = ("Tesseract OCR: found" if self.tesseract else
                    "Tesseract OCR: not found (only needed for PDFs without text)")
        ctk.CTkLabel(bottom, text=ocr_text, font=theme.font(11),
                     text_color=theme.OK if self.tesseract else theme.WARN).pack(side="right")

    # ---------- actions ----------
    def set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.run_button.configure(state=state, text="Analyzing..." if busy else "Analyze PDFs")
        self.copy_check.configure(state=state)
        self.org_check.configure(state=state)
        self.folder.set_enabled(not busy)

    def start(self) -> None:
        directory = self.folder.get()
        if not os.path.isdir(directory):
            messagebox.showwarning("Folder not found", f"The directory {directory or '(empty)'} "
                                   "does not exist. Please choose a valid folder.")
            return
        self.table.delete(*self.table.get_children())
        self.progress.set(0)
        self.set_busy(True)
        self.log_lines: list[str] = []
        copy, organize = self.copy_var.get(), self.org_var.get()

        def work(post):
            return services.run(directory, copy_suspects=copy, organize=organize,
                                progress=lambda d, t, n: post("progress", (d, t, n)),
                                log=lambda line: post("log", line))

        theme.BackgroundTask(self, work, self.on_message).start()

    def on_message(self, kind: str, payload) -> None:
        if kind == "progress":
            done, total, name = payload
            self.progress.set(done / total if total else 1)
            self.status.configure(text=f"Analyzing {done + 1} of {total}: {name}" if name
                                  else f"Analyzed {total} PDF(s). Saving results...")
        elif kind == "log":
            self.log_lines.append(payload)
        elif kind == "error":
            self.set_busy(False)
            self.status.configure(text=f"Error: {payload}")
            if not self.quiet:
                messagebox.showerror("Error", str(payload))
        elif kind == "done":
            self.show_result(payload)

    def show_result(self, result: services.AnalysisResult) -> None:
        self.result = result
        self.set_busy(False)
        self.progress.set(1)
        for r in result.results:
            tag = "warn" if is_suspicious(r.status) else ("ok" if r.status == STATUS_CONSISTENT else "bad")
            self.table.insert("", "end", values=(os.path.relpath(r.path, result.directory),
                                                 short_status(r.status)), tags=(tag,))
        total, bad = len(result.results), len(result.suspects)
        self.status.configure(text=f"Done: {total} PDF(s) analyzed, {bad} suspicious. "
                              f"Report saved to {result.report_path}")
        self.open_report.configure(state="normal")
        self.open_suspects.configure(state="normal" if result.suspects_folder else "disabled")
        if total == 0 and not self.quiet:
            messagebox.showinfo("No PDFs", "No PDF files were found in this folder.")


def main(argv=None) -> int:
    """Open the window.

    ``--folder PATH`` fills in the folder. ``--smoke-test`` is used by the
    build check: it opens the window and closes it again; together with
    ``--folder`` it also runs the analysis and closes when it is finished.
    """
    argv = sys.argv[1:] if argv is None else list(argv)
    app = App()
    exit_code = 0
    if "--folder" in argv:
        app.folder.var.set(argv[argv.index("--folder") + 1])
    if "--smoke-test" in argv:
        app.quiet = True
        if "--folder" in argv:
            def wait_for_result():
                nonlocal exit_code
                if app.result is not None:
                    app.after(500, app.destroy)
                elif str(app.run_button.cget("state")) == "normal" and app.status.cget("text").startswith("Error"):
                    exit_code = 1
                    app.destroy()
                else:
                    app.after(200, wait_for_result)
            app.after(500, app.start)
            app.after(800, wait_for_result)
        else:
            app.after(1500, app.destroy)
    app.mainloop()
    return exit_code
