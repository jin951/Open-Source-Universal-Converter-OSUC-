#!/usr/bin/env python3
"""
Open Source Universal Converter (OSUC) - Sleek Desktop GUI
Offline, privacy-first file converter and background remover for Windows, macOS, and Linux.
"""

import os
import platform
import random
import shutil
import subprocess
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable, Optional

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
        "bg": "#090D16",
        "card": "#111726",
        "card_border": "#26314A",
        "fg": "#F8FAFC",
        "muted": "#8B9BB4",
        "accent": "#3B82F6",
        "accent_hover": "#2563EB",
        "accent_fg": "#FFFFFF",
        "pill_bg": "#1A2236",
        "pill_hover": "#24304A",
        "particle": "#38BDF8",
    },
    "light": {
        "bg": "#E9EEF5",
        "card": "#FFFFFF",
        "card_border": "#CBD5E1",
        "fg": "#0F172A",
        "muted": "#64748B",
        "accent": "#2563EB",
        "accent_hover": "#1D4ED8",
        "accent_fg": "#FFFFFF",
        "pill_bg": "#F1F5F9",
        "pill_hover": "#E2E8F0",
        "particle": "#60A5FA",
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
            return "dark"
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


def draw_rounded_rect(canvas: tk.Canvas, x1, y1, x2, y2, r, **kwargs):
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


class RoundedButton(tk.Canvas):
    """Custom rounded button rendered on Canvas so macOS/Windows/Linux all look sleek."""

    def __init__(
        self,
        parent,
        text: str,
        command: Callable[[], None],
        width: int = 180,
        height: int = 40,
        radius: int = 12,
        bg_color: str = "#3B82F6",
        hover_color: str = "#2563EB",
        fg_color: str = "#FFFFFF",
        font=("Helvetica", 11, "bold"),
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
            bg=parent.cget("bg"),
            cursor="hand2",
        )
        self.command = command
        self.radius = radius
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.fg_color = fg_color
        self.text_str = text
        self.font = font
        self.enabled = True

        self._draw(self.bg_color)
        self.bind("<Enter>", lambda _e: self._on_hover(True))
        self.bind("<Leave>", lambda _e: self._on_hover(False))
        self.bind("<Button-1>", lambda _e: self._on_click())

    def _draw(self, fill_color: str) -> None:
        self.delete("all")
        w = int(self.cget("width"))
        h = int(self.cget("height"))
        draw_rounded_rect(self, 1, 1, w - 1, h - 1, self.radius, fill=fill_color, outline="")
        self.create_text(w // 2, h // 2, text=self.text_str, fill=self.fg_color, font=self.font)

    def _on_hover(self, entering: bool) -> None:
        if not self.enabled:
            return
        self._draw(self.hover_color if entering else self.bg_color)

    def _on_click(self) -> None:
        if self.enabled and self.command:
            self.command()

    def set_text(self, text: str) -> None:
        self.text_str = text
        self._draw(self.bg_color if self.enabled else "#475569")

    def set_colors(self, parent_bg: str, bg_color: str, hover_color: str, fg_color: str) -> None:
        self.configure(bg=parent_bg)
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.fg_color = fg_color
        self._draw(self.bg_color if self.enabled else "#475569")

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self._draw(self.bg_color if enabled else "#475569")


class OSUCApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("OSUC — Open Source Universal Converter")
        self.geometry("820x680")
        self.minsize(740, 620)
        try:
            self.attributes("-alpha", 0.96)
        except Exception:
            pass

        self.selected_files: list[Path] = []
        self.available_formats: list[str] = ALL_FORMATS
        self.output_dir: Optional[Path] = None
        self.last_input: Optional[Path] = None
        self.last_output: Optional[Path] = None
        self._preview_photo = None
        self.particles: list[dict] = []

        self.theme_mode = tk.StringVar(value="System")
        self._build_ui()
        self._apply_theme()
        self._init_particles()
        self._animate_particles()

    def _build_ui(self) -> None:
        # Full-window animated backdrop canvas
        self.bg_canvas = tk.Canvas(self, highlightthickness=0, bd=0)
        self.bg_canvas.pack(fill="both", expand=True)
        self.bg_canvas.bind("<Configure>", self._on_resize)

        # Theme selector floating top-right (sleek rounded pill)
        self.top_bar = tk.Frame(self.bg_canvas)
        self.theme_btn = RoundedButton(
            self.top_bar, text="Theme: System ▾", command=self._show_theme_menu, width=130, height=28, radius=10, font=("Helvetica", 9, "bold")
        )
        self.theme_btn.pack(side="right")
        self.top_bar_win = self.bg_canvas.create_window(790, 20, anchor="ne", window=self.top_bar)

        # Inner card content frame (placed inside the rounded rectangle on bg_canvas)
        self.card = tk.Frame(self.bg_canvas, bd=0)
        self.card_win = self.bg_canvas.create_window(410, 345, anchor="center", window=self.card)

        self.badge_lbl = tk.Label(self.card, text="◆  OSUC", font=("Helvetica", 11, "bold"))
        self.badge_lbl.pack(pady=(18, 4))

        self.title_lbl = tk.Label(self.card, text="Universal Converter", font=("Helvetica", 22, "bold"))
        self.title_lbl.pack(pady=(0, 4))

        self.sub_lbl = tk.Label(
            self.card,
            text="100% offline • Images, SVG, Audio, Video, Data & rembg",
            font=("Helvetica", 10),
        )
        self.sub_lbl.pack(pady=(0, 18))

        # File selection row
        self.file_row = tk.Frame(self.card)
        self.file_row.pack(fill="x", padx=28, pady=6)

        self.files_lbl = tk.Label(self.file_row, text="No file selected", anchor="w", font=("Helvetica", 11))
        self.files_lbl.pack(side="left", fill="x", expand=True)

        self.browse_btn = RoundedButton(
            self.file_row, text="Select File(s)", command=self._browse_files, width=130, height=34, radius=10, font=("Helvetica", 10, "bold")
        )
        self.browse_btn.pack(side="right", padx=(10, 0))

        # Output folder row
        self.dir_row = tk.Frame(self.card)
        self.dir_row.pack(fill="x", padx=28, pady=(2, 14))

        self.dir_lbl = tk.Label(self.dir_row, text="Output: Same folder as original", anchor="w", font=("Helvetica", 10))
        self.dir_lbl.pack(side="left", fill="x", expand=True)

        self.dir_btn = RoundedButton(
            self.dir_row, text="Output Folder", command=self._browse_dir, width=130, height=30, radius=10, font=("Helvetica", 9, "bold")
        )
        self.dir_btn.pack(side="right", padx=(10, 0))

        # Options row (sleek rounded pills)
        self.opts_row = tk.Frame(self.card)
        self.opts_row.pack(fill="x", padx=28, pady=6)

        self.fmt_lbl = tk.Label(self.opts_row, text="Convert to:", font=("Helvetica", 10, "bold"))
        self.fmt_lbl.pack(side="left")

        self.format_var = tk.StringVar(value="png")
        self.format_btn = RoundedButton(
            self.opts_row, text="png ▾", command=self._show_format_menu, width=96, height=30, radius=10, font=("Helvetica", 10, "bold")
        )
        self.format_btn.pack(side="left", padx=(8, 0))

        # Toggles row
        self.toggles_row = tk.Frame(self.card)
        self.toggles_row.pack(fill="x", padx=28, pady=(4, 14))

        self.remove_bg_var = tk.BooleanVar(value=False)
        self.rembg_chk = tk.Checkbutton(
            self.toggles_row, text="Remove Background (rembg)", variable=self.remove_bg_var, font=("Helvetica", 10)
        )
        self.rembg_chk.pack(side="left", padx=(0, 20))

        self.replace_var = tk.BooleanVar(value=False)
        self.replace_chk = tk.Checkbutton(
            self.toggles_row, text="Replace Original", variable=self.replace_var, font=("Helvetica", 10)
        )
        self.replace_chk.pack(side="left")

        # Primary CTA button
        self.convert_btn = RoundedButton(
            self.card,
            text="CONVERT NOW  →",
            command=self._start_conversion,
            width=220,
            height=44,
            radius=12,
            font=("Helvetica", 11, "bold"),
        )
        self.convert_btn.pack(pady=(4, 14))

        # Preview area
        self.preview_area = tk.Label(
            self.card,
            text="Converted output preview will appear here.",
            font=("Helvetica", 10),
            justify="center",
            height=7,
        )
        self.preview_area.pack(fill="x", padx=28, pady=(4, 8))

        self.status_lbl = tk.Label(self.card, text="Ready", font=("Helvetica", 9))
        self.status_lbl.pack(pady=(0, 14))

    def _on_resize(self, event) -> None:
        w, h = event.width, event.height
        self.bg_canvas.coords(self.top_bar_win, w - 24, 18)
        self.bg_canvas.coords(self.card_win, w // 2, h // 2 + 12)
        self._draw_card_bg(w, h)

    def _draw_card_bg(self, w: int, h: int) -> None:
        mode = self.theme_mode.get().lower()
        if mode == "system":
            mode = detect_system_theme()
        c = THEMES[mode]

        self.bg_canvas.delete("card_bg")
        cw, ch = 640, 560
        x1 = (w - cw) // 2
        y1 = (h - ch) // 2 + 12
        x2 = x1 + cw
        y2 = y1 + ch
        draw_rounded_rect(
            self.bg_canvas,
            x1, y1, x2, y2, 22,
            fill=c["card"],
            outline=c["card_border"],
            width=1,
            tags="card_bg",
        )
        self.bg_canvas.tag_lower("card_bg")
        self.bg_canvas.tag_lower("particle")

    def _init_particles(self) -> None:
        self.particles = []
        for _ in range(32):
            self.particles.append({
                "x": random.uniform(0, 820),
                "y": random.uniform(0, 680),
                "vx": random.uniform(-0.18, 0.18),
                "vy": random.uniform(-0.25, -0.05),
                "r": random.uniform(1.0, 2.2),
            })

    def _animate_particles(self) -> None:
        mode = self.theme_mode.get().lower()
        if mode == "system":
            mode = detect_system_theme()
        p_color = THEMES[mode]["particle"]

        w = max(self.bg_canvas.winfo_width(), 820)
        h = max(self.bg_canvas.winfo_height(), 680)
        self.bg_canvas.delete("particle")
        for p in self.particles:
            p["x"] = (p["x"] + p["vx"]) % w
            p["y"] = (p["y"] + p["vy"]) % h
            r = p["r"]
            self.bg_canvas.create_oval(
                p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r,
                fill=p_color, outline="", tags="particle",
            )
        self.bg_canvas.tag_lower("particle")
        self.after(33, self._animate_particles)

    def _apply_theme(self) -> None:
        mode = self.theme_mode.get().lower()
        if mode == "system":
            mode = detect_system_theme()
        c = THEMES[mode]

        self.bg_canvas.configure(bg=c["bg"])
        self.top_bar.configure(bg=c["bg"])
        self.theme_btn.set_colors(c["bg"], c["pill_bg"], c["pill_hover"], c["fg"])

        self.card.configure(bg=c["card"])
        for frame in (self.file_row, self.dir_row, self.opts_row, self.toggles_row):
            frame.configure(bg=c["card"])

        for lbl in (self.title_lbl, self.files_lbl, self.fmt_lbl):
            lbl.configure(bg=c["card"], fg=c["fg"])

        self.badge_lbl.configure(bg=c["card"], fg=c["accent"])

        for lbl in (self.sub_lbl, self.dir_lbl, self.preview_area, self.status_lbl):
            lbl.configure(bg=c["card"], fg=c["muted"])

        for chk in (self.rembg_chk, self.replace_chk):
            chk.configure(bg=c["card"], fg=c["fg"], selectcolor=c["pill_bg"], activebackground=c["card"])

        self.convert_btn.set_colors(c["card"], c["accent"], c["accent_hover"], c["accent_fg"])
        for btn in (self.browse_btn, self.dir_btn, self.format_btn):
            btn.set_colors(c["card"], c["pill_bg"], c["pill_hover"], c["fg"])

        w = max(self.bg_canvas.winfo_width(), 820)
        h = max(self.bg_canvas.winfo_height(), 680)
        self._draw_card_bg(w, h)

    def _show_theme_menu(self) -> None:
        menu = tk.Menu(self, tearoff=0)
        for m in ("System", "Dark", "Light"):
            menu.add_command(label=m, command=lambda val=m: self._set_theme(val))
        x = self.theme_btn.winfo_rootx()
        y = self.theme_btn.winfo_rooty() + self.theme_btn.winfo_height()
        menu.tk_popup(x, y)

    def _set_theme(self, mode: str) -> None:
        self.theme_mode.set(mode)
        self.theme_btn.set_text(f"Theme: {mode} ▾")
        self._apply_theme()

    def _show_format_menu(self) -> None:
        menu = tk.Menu(self, tearoff=0)
        for fmt in self.available_formats:
            menu.add_command(label=fmt, command=lambda val=fmt: self._set_format(val))
        x = self.format_btn.winfo_rootx()
        y = self.format_btn.winfo_rooty() + self.format_btn.winfo_height()
        menu.tk_popup(x, y)

    def _set_format(self, fmt: str) -> None:
        self.format_var.set(fmt)
        self.format_btn.set_text(f"{fmt} ▾")

    def _step_quality(self, delta: int) -> None:
        val = max(5, min(100, self.quality_var.get() + delta))
        self.quality_var.set(val)
        self.qual_val_lbl.config(text=f"{val}%")

    def _browse_files(self) -> None:
        paths = filedialog.askopenfilenames(title="Select file(s) to convert")
        if paths:
            self.selected_files = [Path(p) for p in paths]
            if len(self.selected_files) == 1:
                self.files_lbl.config(text=f"Selected: {self.selected_files[0].name}")
            else:
                self.files_lbl.config(text=f"Selected: {len(self.selected_files)} files")

            # Filter target formats to match the selected file's category
            cat = get_category(self.selected_files[0].suffix)
            if cat == "image":
                self.available_formats = sorted(IMAGE_FORMATS)
            elif cat in {"audio", "video"}:
                self.available_formats = sorted(AUDIO_FORMATS | VIDEO_FORMATS)
            elif cat == "data":
                self.available_formats = sorted(DATA_FORMATS)
            else:
                self.available_formats = ALL_FORMATS

            if self.format_var.get() not in self.available_formats and self.available_formats:
                self._set_format(self.available_formats[0])

    def _browse_dir(self) -> None:
        folder = filedialog.askdirectory(title="Select Output Folder")
        if folder:
            self.output_dir = Path(folder)
            self.dir_lbl.config(text=f"Output: {self.output_dir}")

    def _start_conversion(self) -> None:
        if not self.selected_files:
            messagebox.showwarning("No Files", "Please select at least one file first.")
            return

        self.convert_btn.set_enabled(False)
        self.status_lbl.config(text="Converting offline...")
        threading.Thread(target=self._run_conversions, daemon=True).start()

    def _run_conversions(self) -> None:
        target_fmt = self.format_var.get()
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
                    remove_bg=remove_bg,
                    replace_original=replace_orig,
                )
                last_in = path
                last_out = out
            except Exception as exc:
                errors.append(f"{path.name}: {exc}")

        self.after(0, self._on_conversion_done, last_in, last_out, errors)

    def _on_conversion_done(self, last_in: Optional[Path], last_out: Optional[Path], errors: list[str]) -> None:
        self.convert_btn.set_enabled(True)
        self.last_input = last_in
        self.last_output = last_out

        if errors:
            self.status_lbl.config(text=f"Completed with {len(errors)} error(s).")
            messagebox.showerror("Conversion Error", "\n".join(errors))
        elif last_out:
            self.status_lbl.config(text=f"Saved: {last_out}")
            self._render_preview(last_out)

    def _render_preview(self, out_path: Path) -> None:
        cat = get_category(out_path.suffix)
        if cat == "image" and out_path.suffix.lower() != ".svg":
            try:
                from PIL import Image, ImageTk
                with Image.open(out_path) as img:
                    img.thumbnail((340, 150))
                    self._preview_photo = ImageTk.PhotoImage(img)
                    self.preview_area.config(image=self._preview_photo, text="", height=0)
                    return
            except Exception:
                pass

        self._preview_photo = None
        self.preview_area.config(image="", height=7)
        if cat == "data" or out_path.suffix.lower() == ".svg":
            try:
                snippet = out_path.read_text(encoding="utf-8", errors="replace")[:360]
                self.preview_area.config(text=snippet)
                return
            except Exception:
                pass

        size_kb = out_path.stat().st_size / 1024
        self.preview_area.config(text=f"Output ready: {out_path.name} ({size_kb:.1f} KB)")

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
            self.replace_after_btn.set_enabled(False)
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
