#!/usr/bin/env python3
"""
Open Source Universal Converter (OSUC) - GUI
Offline, privacy-first file converter and background remover.
"""

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from osuc_cli import (
    AUDIO_FORMATS,
    DATA_FORMATS,
    IMAGE_FORMATS,
    VIDEO_FORMATS,
    convert_file,
)

ALL_FORMATS = sorted(IMAGE_FORMATS | AUDIO_FORMATS | VIDEO_FORMATS | DATA_FORMATS)


class OSUCApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Open Source Universal Converter (OSUC)")
        self.geometry("620x420")
        self.resizable(False, False)

        self.selected_files: list[Path] = []
        self._build_ui()

    def _build_ui(self) -> None:
        pad = {"padx": 14, "pady": 8}

        header = ttk.Label(
            self,
            text="Open Source Universal Converter (Offline)",
            font=("Helvetica", 15, "bold"),
        )
        header.pack(pady=(14, 4))

        sub = ttk.Label(
            self,
            text="100% local processing — images, audio, video, data & background removal",
        )
        sub.pack(pady=(0, 10))

        # File selection frame
        file_frame = ttk.LabelFrame(self, text="1. Select Input File(s)")
        file_frame.pack(fill="x", **pad)

        self.files_label = ttk.Label(file_frame, text="No files selected", width=55)
        self.files_label.pack(side="left", padx=10, pady=10)

        browse_btn = ttk.Button(file_frame, text="Browse...", command=self._browse_files)
        browse_btn.pack(side="right", padx=10, pady=10)

        # Options frame
        opts_frame = ttk.LabelFrame(self, text="2. Conversion Options")
        opts_frame.pack(fill="x", **pad)

        row1 = ttk.Frame(opts_frame)
        row1.pack(fill="x", padx=10, pady=6)

        ttk.Label(row1, text="Target Format:").pack(side="left")
        self.format_var = tk.StringVar(value="png")
        self.format_combo = ttk.Combobox(
            row1,
            textvariable=self.format_var,
            values=ALL_FORMATS,
            state="readonly",
            width=12,
        )
        self.format_combo.pack(side="left", padx=(8, 20))

        ttk.Label(row1, text="Image Quality:").pack(side="left")
        self.quality_var = tk.IntVar(value=90)
        quality_spin = ttk.Spinbox(row1, from_=1, to=100, textvariable=self.quality_var, width=6)
        quality_spin.pack(side="left", padx=8)

        row2 = ttk.Frame(opts_frame)
        row2.pack(fill="x", padx=10, pady=(2, 8))

        self.remove_bg_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            row2,
            text="Remove Background (uses local rembg)",
            variable=self.remove_bg_var,
        ).pack(side="left")

        # Action button
        self.convert_btn = ttk.Button(self, text="Convert", command=self._start_conversion)
        self.convert_btn.pack(pady=10)

        # Log output
        log_frame = ttk.LabelFrame(self, text="Status")
        log_frame.pack(fill="both", expand=True, **pad)

        self.log_text = tk.Text(log_frame, height=7, state="disabled", wrap="word")
        self.log_text.pack(fill="both", expand=True, padx=8, pady=8)

    def _browse_files(self) -> None:
        paths = filedialog.askopenfilenames(title="Select file(s) to convert")
        if paths:
            self.selected_files = [Path(p) for p in paths]
            if len(self.selected_files) == 1:
                self.files_label.config(text=self.selected_files[0].name)
            else:
                self.files_label.config(text=f"{len(self.selected_files)} files selected")

    def _log(self, message: str) -> None:
        self.log_text.config(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _start_conversion(self) -> None:
        if not self.selected_files:
            messagebox.showwarning("No Files", "Please select at least one file first.")
            return

        self.convert_btn.config(state="disabled")
        self._log("Starting offline conversion...")

        thread = threading.Thread(target=self._run_conversions, daemon=True)
        thread.start()

    def _run_conversions(self) -> None:
        target_fmt = self.format_var.get()
        quality = self.quality_var.get()
        remove_bg = self.remove_bg_var.get()

        for path in self.selected_files:
            try:
                out = convert_file(
                    path,
                    target_format=target_fmt,
                    quality=quality,
                    remove_bg=remove_bg,
                )
                self.after(0, self._log, f"[OK] {path.name} -> {out.name}")
            except Exception as exc:
                self.after(0, self._log, f"[ERROR] {path.name}: {exc}")

        self.after(0, lambda: self.convert_btn.config(state="normal"))
        self.after(0, self._log, "Done.")


def main() -> None:
    app = OSUCApp()
    app.mainloop()


if __name__ == "__main__":
    main()
