#!/usr/bin/env python3
"""
Open Source Universal Converter (OSUC) - Sleek Desktop GUI
Offline, privacy-first file converter and background remover for Windows, macOS, and Linux.
"""

import os
import platform
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Optional

from osuc_cli import (
    AUDIO_FORMATS,
    DATA_FORMATS,
    IMAGE_FORMATS,
    VIDEO_FORMATS,
    convert_file,
    get_category,
)

ALL_FORMATS = sorted(IMAGE_FORMATS | AUDIO_FORMATS | VIDEO_FORMATS | DATA_FORMATS)

THEMES = {
    "dark": {
        "bg": "#111318",
        "card": "#1A1D24",
        "fg": "#F1F5F9",
        "muted": "#94A3B8",
        "accent": "#3B82F6",
        "accent_fg": "#FFFFFF",
        "border": "#2A2F3A",
        "input_bg": "#222630",
    },
    "light": {
        "bg": "#F4F6F9",
        "card": "#FFFFFF",
        "fg": "#0F172A",
        "muted": "#64748B",
        "accent": "#2563EB",
        "accent_fg": "#FFFFFF",
        "border": "#E2E8F0",
        "input_bg": "#F8FAFC",
    },
}


def detect_system_theme() -> str:
    """Detect OS dark/light mode on macOS and Windows; default to dark on Linux."""
    system = platform.system()
    if system == "Darwin":
        try:
            res = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True,
                text=True,
            )
            return "dark" if "Dark" in res.stdout else "light"
        except Exception:
            return "light"
    elif system == "Windows":
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            )
            val, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return "light" if val == 1 else "dark"
        except Exception:
            return "light"
    return "dark"


class OSUCApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("OSUC — Open Source Universal Converter")
        self.geometry("760x620")
        self.minsize(700, 560)

        self.selected_files: list[Path] = []
        self.output_dir: Optional[Path] = None
        self.last_input: Optional[Path] = None
        self.last_output: Optional[Path] = None
        self._preview_photo = None

        self.theme_mode = tk.StringVar(value="System")
        self._build_ui()
        self._apply_theme()

    def _build_ui(self) -> None:
        # Top bar
        self.top_bar = tk.Frame(self)
        self.top_bar.pack(fill="x", padx=20, pady=(16, 8))

        title_col = tk.Frame(self.top_bar)
        title_col.pack(side="left")

        self.title_lbl = tk.Label(
            title_col,
            text="Universal Converter",
            font=("Helvetica", 18, "bold"),
        )
        self.title_lbl.pack(anchor="w")

        self.sub_lbl = tk.Label(
            title_col,
            text="100% offline • Images, SVG, Audio, Video, Data & rembg",
            font=("Helvetica", 10),
        )
        self.sub_lbl.pack(anchor="w")

        theme_col = tk.Frame(self.top_bar)
        theme_col.pack(side="right")

        self.theme_lbl = tk.Label(theme_col, text="Theme:", font=("Helvetica", 10))
        self.theme_lbl.pack(side="left", padx=(0, 6))

        self.theme_combo = ttk.Combobox(
            theme_col,
            textvariable=self.theme_mode,
            values=["System", "Dark", "Light"],
            state="readonly",
            width=8,
        )
        self.theme_combo.pack(side="left")
        self.theme_combo.bind("<<ComboboxSelected>>", lambda _e: self._apply_theme())

        # Main container
        self.main_frame = tk.Frame(self)
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=8)

        # Card 1: Input & Output Folder
        self.io_card = tk.Frame(self.main_frame, bd=1, relief="solid")
        self.io_card.pack(fill="x", pady=(0, 10))

        row_in = tk.Frame(self.io_card)
        row_in.pack(fill="x", padx=14, pady=(12, 6))

        self.files_lbl = tk.Label(row_in, text="No file(s) selected", anchor="w", font=("Helvetica", 11))
        self.files_lbl.pack(side="left", fill="x", expand=True)

        self.browse_btn = tk.Button(row_in, text="Upload / Select File(s)", command=self._browse_files, padx=12, pady=4)
        self.browse_btn.pack(side="right")

        row_dir = tk.Frame(self.io_card)
        row_dir.pack(fill="x", padx=14, pady=(4, 12))

        self.dir_lbl = tk.Label(row_dir, text="Output folder: Same as original", anchor="w", font=("Helvetica", 10))
        self.dir_lbl.pack(side="left", fill="x", expand=True)

        self.dir_btn = tk.Button(row_dir, text="Choose Folder...", command=self._browse_dir, padx=10, pady=2)
        self.dir_btn.pack(side="right")

        # Card 2: Conversion Options
        self.opts_card = tk.Frame(self.main_frame, bd=1, relief="solid")
        self.opts_card.pack(fill="x", pady=(0, 10))

        opts_row1 = tk.Frame(self.opts_card)
        opts_row1.pack(fill="x", padx=14, pady=(12, 6))

        self.fmt_lbl = tk.Label(opts_row1, text="Target Format:", font=("Helvetica", 10, "bold"))
        self.fmt_lbl.pack(side="left")

        self.format_var = tk.StringVar(value="png")
        self.format_combo = ttk.Combobox(
            opts_row1,
            textvariable=self.format_var,
            values=ALL_FORMATS,
            state="readonly",
            width=10,
        )
        self.format_combo.pack(side="left", padx=(8, 24))

        self.qual_lbl = tk.Label(opts_row1, text="Quality:", font=("Helvetica", 10, "bold"))
        self.qual_lbl.pack(side="left")

        self.quality_var = tk.IntVar(value=90)
        self.quality_spin = ttk.Spinbox(opts_row1, from_=1, to=100, textvariable=self.quality_var, width=5)
        self.quality_spin.pack(side="left", padx=8)

        opts_row2 = tk.Frame(self.opts_card)
        opts_row2.pack(fill="x", padx=14, pady=(4, 12))

        self.remove_bg_var = tk.BooleanVar(value=False)
        self.rembg_chk = tk.Checkbutton(
            opts_row2,
            text="Remove Background (rembg)",
            variable=self.remove_bg_var,
            font=("Helvetica", 10),
        )
        self.rembg_chk.pack(side="left", padx=(0, 20))

        self.replace_var = tk.BooleanVar(value=False)
        self.replace_chk = tk.Checkbutton(
            opts_row2,
            text="Replace Original File",
            variable=self.replace_var,
            font=("Helvetica", 10),
        )
        self.replace_chk.pack(side="left")

        self.convert_btn = tk.Button(
            opts_row2,
            text="Convert Now",
            command=self._start_conversion,
            font=("Helvetica", 11, "bold"),
            padx=18,
            pady=6,
        )
        self.convert_btn.pack(side="right")

        # Card 3: Preview & Post-Conversion Actions
        self.preview_card = tk.Frame(self.main_frame, bd=1, relief="solid")
        self.preview_card.pack(fill="both", expand=True)

        preview_header = tk.Frame(self.preview_card)
        preview_header.pack(fill="x", padx=14, pady=(10, 4))

        self.prev_title = tk.Label(preview_header, text="Output Preview & Actions", font=("Helvetica", 10, "bold"))
        self.prev_title.pack(side="left")

        self.move_btn = tk.Button(preview_header, text="Move To...", command=self._move_output, state="disabled", padx=8)
        self.move_btn.pack(side="right", padx=(6, 0))

        self.replace_after_btn = tk.Button(
            preview_header, text="Replace Original", command=self._replace_after, state="disabled", padx=8
        )
        self.replace_after_btn.pack(side="right", padx=(6, 0))

        self.open_dir_btn = tk.Button(preview_header, text="Open Folder", command=self._open_output_dir, state="disabled", padx=8)
        self.open_dir_btn.pack(side="right")

        self.preview_area = tk.Label(
            self.preview_card,
            text="Converted output preview will appear here.",
            font=("Helvetica", 10),
            justify="center",
        )
        self.preview_area.pack(fill="both", expand=True, padx=14, pady=8)

        self.status_lbl = tk.Label(self, text="Ready", anchor="w", font=("Helvetica", 9))
        self.status_lbl.pack(fill="x", padx=20, pady=(0, 10))

    def _apply_theme(self) -> None:
        mode = self.theme_mode.get().lower()
        if mode == "system":
            mode = detect_system_theme()
        c = THEMES[mode]

        self.configure(bg=c["bg"])
        for frame in (self.top_bar, self.main_frame):
            frame.configure(bg=c["bg"])
        for child in self.top_bar.winfo_children():
            child.configure(bg=c["bg"])

        for card in (self.io_card, self.opts_card, self.preview_card):
            card.configure(bg=c["card"], highlightbackground=c["border"], highlightthickness=1, bd=0)
            for sub in card.winfo_children():
                if isinstance(sub, tk.Frame):
                    sub.configure(bg=c["card"])

        for lbl in (self.title_lbl, self.files_lbl, self.fmt_lbl, self.qual_lbl, self.prev_title):
            lbl.configure(bg=lbl.master.cget("bg"), fg=c["fg"])

        for lbl in (self.sub_lbl, self.theme_lbl, self.dir_lbl, self.preview_area, self.status_lbl):
            lbl.configure(bg=lbl.master.cget("bg"), fg=c["muted"])

        for chk in (self.rembg_chk, self.replace_chk):
            chk.configure(bg=c["card"], fg=c["fg"], selectcolor=c["input_bg"], activebackground=c["card"])

        for btn in (self.browse_btn, self.dir_btn, self.move_btn, self.replace_after_btn, self.open_dir_btn):
            btn.configure(bg=c["input_bg"], fg=c["fg"], relief="flat", activebackground=c["border"])

        self.convert_btn.configure(bg=c["accent"], fg=c["accent_fg"], relief="flat")

    def _browse_files(self) -> None:
        paths = filedialog.askopenfilenames(title="Select file(s) to convert")
        if paths:
            self.selected_files = [Path(p) for p in paths]
            if len(self.selected_files) == 1:
                self.files_lbl.config(text=f"Selected: {self.selected_files[0].name}")
            else:
                self.files_lbl.config(text=f"Selected: {len(self.selected_files)} files")

    def _browse_dir(self) -> None:
        folder = filedialog.askdirectory(title="Select Output Folder")
        if folder:
            self.output_dir = Path(folder)
            self.dir_lbl.config(text=f"Output folder: {self.output_dir}")

    def _start_conversion(self) -> None:
        if not self.selected_files:
            messagebox.showwarning("No Files", "Please select at least one file first.")
            return

        self.convert_btn.config(state="disabled")
        self.status_lbl.config(text="Converting offline...")
        threading.Thread(target=self._run_conversions, daemon=True).start()

    def _run_conversions(self) -> None:
        target_fmt = self.format_var.get()
        quality = self.quality_var.get()
        remove_bg = self.remove_bg_var.get()
        replace_orig = self.replace_var.get()

        last_in = None
        last_out = None
        errors = []

        for path in self.selected_files:
            try:
                out = convert_file(
                    path,
                    target_format=target_fmt,
                    output_dir=self.output_dir,
                    quality=quality,
                    remove_bg=remove_bg,
                    replace_original=replace_orig,
                )
                last_in = path
                last_out = out
            except Exception as exc:
                errors.append(f"{path.name}: {exc}")

        self.after(0, self._on_conversion_done, last_in, last_out, errors)

    def _on_conversion_done(self, last_in: Optional[Path], last_out: Optional[Path], errors: list[str]) -> None:
        self.convert_btn.config(state="normal")
        self.last_input = last_in
        self.last_output = last_out

        if errors:
            self.status_lbl.config(text=f"Completed with {len(errors)} error(s).")
            messagebox.showerror("Conversion Error", "\n".join(errors))
        elif last_out:
            self.status_lbl.config(text=f"Saved: {last_out}")
            self.move_btn.config(state="normal")
            self.open_dir_btn.config(state="normal")
            if last_in and last_in.exists() and last_in.resolve() != last_out.resolve():
                self.replace_after_btn.config(state="normal")
            else:
                self.replace_after_btn.config(state="disabled")
            self._render_preview(last_out)

    def _render_preview(self, out_path: Path) -> None:
        cat = get_category(out_path.suffix)
        if cat == "image" and out_path.suffix.lower() != ".svg":
            try:
                from PIL import Image, ImageTk
                with Image.open(out_path) as img:
                    img.thumbnail((360, 220))
                    self._preview_photo = ImageTk.PhotoImage(img)
                    self.preview_area.config(image=self._preview_photo, text="")
                    return
            except Exception:
                pass

        self._preview_photo = None
        self.preview_area.config(image="")
        if cat == "data" or out_path.suffix.lower() == ".svg":
            try:
                snippet = out_path.read_text(encoding="utf-8", errors="replace")[:500]
                self.preview_area.config(text=snippet)
                return
            except Exception:
                pass

        size_kb = out_path.stat().st_size / 1024
        self.preview_area.config(text=f"Output ready:\n{out_path.name} ({size_kb:.1f} KB)")

    def _move_output(self) -> None:
        if not self.last_output or not self.last_output.exists():
            return
        dest_dir = filedialog.askdirectory(title="Move Output File To...")
        if dest_dir:
            new_path = Path(dest_dir) / self.last_output.name
            shutil.move(str(self.last_output), str(new_path))
            self.last_output = new_path
            self.status_lbl.config(text=f"Moved to: {new_path}")

    def _replace_after(self) -> None:
        if not self.last_input or not self.last_output:
            return
        if self.last_input.exists() and self.last_output.exists():
            self.last_input.unlink(missing_ok=True)
            self.replace_after_btn.config(state="disabled")
            self.status_lbl.config(text=f"Replaced original ({self.last_input.name}) with {self.last_output.name}")

    def _open_output_dir(self) -> None:
        if not self.last_output:
            return
        folder = self.last_output.parent
        system = platform.system()
        if system == "Darwin":
            subprocess.Popen(["open", str(folder)])
        elif system == "Windows":
            os.startfile(str(folder))
        else:
            subprocess.Popen(["xdg-open", str(folder)])


def main() -> None:
    app = OSUCApp()
    app.mainloop()


if __name__ == "__main__":
    main()
