from __future__ import annotations

import ctypes
import ctypes.wintypes
import os
import re
import subprocess
import time
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from src.exporter import build_docx_bytes, build_pdf_bytes

try:
    from src.storage import load_profile
except Exception:
    load_profile = None


class FloatingCoverLetterApp:
    HOTKEY_ID = 1
    MOD_CONTROL = 0x0002
    MOD_SHIFT = 0x0004
    VK_L = 0x4C

    def __init__(self) -> None:
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.root = ctk.CTk()
        self.root.title("Cover Letter Export")
        self.root.geometry("620x760")
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.output_dir = Path(r"C:\Users\nithi\OneDrive\Documents\Resume and all")
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self._build_main_ui()
        self.root.withdraw()

        self.bubble = ctk.CTkToplevel(self.root)
        self.bubble.overrideredirect(True)
        self.bubble.attributes("-topmost", True)
        self.bubble.geometry("72x72+1240+640")
        self.bubble.configure(fg_color="#111827")
        self.bubble.wm_attributes("-alpha", 0.96)
        self._build_bubble_ui()

        self._drag_start_x = 0
        self._drag_start_y = 0
        self._last_toggle_at = 0.0
        self._register_hotkey()
        self._poll_hotkey()

    def _build_main_ui(self) -> None:
        self.container = ctk.CTkFrame(self.root, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=16, pady=16)

        title = ctk.CTkLabel(
            self.container, text="Quick Cover Letter Export", font=ctk.CTkFont(size=20, weight="bold")
        )
        title.pack(anchor="w", pady=(2, 10))

        hint = ctk.CTkLabel(
            self.container,
            text="Paste content from ChatGPT and export instantly.\nHotkey: Ctrl+Shift+L | Saved to exports folder",
            justify="left",
            text_color="#9CA3AF",
        )
        hint.pack(anchor="w", pady=(0, 12))

        self.company_var = ctk.StringVar()
        company_entry = ctk.CTkEntry(
            self.container,
            textvariable=self.company_var,
            placeholder_text="Company name (example: Microsoft)",
            height=38,
        )
        company_entry.pack(fill="x", pady=(0, 8))

        self.letter_box = ctk.CTkTextbox(self.container, height=300, wrap="word")
        self.letter_box.pack(fill="both", expand=True, pady=(0, 10))
        self.letter_box.insert("1.0", "Paste your final cover letter here...")

        button_row = ctk.CTkFrame(self.container, fg_color="transparent")
        button_row.pack(fill="x")

        self.export_pdf_btn = ctk.CTkButton(button_row, text="Export PDF", command=self._export_pdf)
        self.export_pdf_btn.pack(side="left", expand=True, fill="x", padx=(0, 6))

        self.export_docx_btn = ctk.CTkButton(button_row, text="Export DOCX", command=self._export_docx)
        self.export_docx_btn.pack(side="left", expand=True, fill="x", padx=(6, 6))

        self.minimize_btn = ctk.CTkButton(button_row, text="Back to Bubble", command=self.hide_main_window)
        self.minimize_btn.pack(side="left", expand=True, fill="x", padx=(6, 0))

        library_title = ctk.CTkLabel(
            self.container, text="Saved Library", font=ctk.CTkFont(size=16, weight="bold")
        )
        library_title.pack(anchor="w", pady=(14, 6))

        library_actions = ctk.CTkFrame(self.container, fg_color="transparent")
        library_actions.pack(fill="x", pady=(0, 6))
        ctk.CTkButton(
            library_actions, text="Open Exports Folder", command=self._open_exports_folder
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(library_actions, text="Refresh", command=self._refresh_library).pack(side="left")

        self.library_frame = ctk.CTkScrollableFrame(self.container, height=190)
        self.library_frame.pack(fill="x", expand=False)
        self._refresh_library()

    def _build_bubble_ui(self) -> None:
        self.bubble_button = ctk.CTkButton(
            self.bubble,
            text="CL",
            width=72,
            height=72,
            corner_radius=36,
            font=ctk.CTkFont(size=18, weight="bold"),
        )
        self.bubble_button.pack(fill="both", expand=True)

        self.bubble.bind("<ButtonRelease-1>", self._on_bubble_left_click)
        self.bubble_button.bind("<ButtonRelease-1>", self._on_bubble_left_click)

        self.bubble.bind("<ButtonPress-3>", self._on_bubble_drag_start)
        self.bubble.bind("<ButtonRelease-3>", self._on_bubble_drag_end)
        self.bubble.bind("<ButtonPress-2>", self._on_bubble_drag_start)
        self.bubble.bind("<ButtonRelease-2>", self._on_bubble_drag_end)

        self.bubble_button.bind("<ButtonPress-3>", self._on_bubble_drag_start)
        self.bubble_button.bind("<ButtonRelease-3>", self._on_bubble_drag_end)
        self.bubble_button.bind("<ButtonPress-2>", self._on_bubble_drag_start)
        self.bubble_button.bind("<ButtonRelease-2>", self._on_bubble_drag_end)

    def _on_bubble_drag_start(self, event) -> None:
        self._drag_start_x = event.x_root
        self._drag_start_y = event.y_root
        self.root.bind_all("<B3-Motion>", self._on_bubble_drag)
        self.root.bind_all("<B2-Motion>", self._on_bubble_drag)

    def _on_bubble_drag(self, event) -> None:
        dx = event.x_root - self._drag_start_x
        dy = event.y_root - self._drag_start_y
        x = self.bubble.winfo_x() + dx
        y = self.bubble.winfo_y() + dy
        self.bubble.geometry(f"+{x}+{y}")
        self._drag_start_x = event.x_root
        self._drag_start_y = event.y_root

    def _on_bubble_drag_end(self, _event) -> None:
        self.root.unbind_all("<B3-Motion>")
        self.root.unbind_all("<B2-Motion>")

    def _on_bubble_left_click(self, _event) -> None:
        now = time.monotonic()
        if now - self._last_toggle_at < 0.2:
            return "break"
        self._last_toggle_at = now
        self.toggle_main_window()
        return "break"

    def toggle_main_window(self) -> None:
        if self.root.state() == "withdrawn":
            self.show_main_window()
        else:
            self.hide_main_window()

    def show_main_window(self) -> None:
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide_main_window(self) -> None:
        self.root.withdraw()

    def _export_pdf(self) -> None:
        content = self._get_letter_content()
        if not content:
            messagebox.showwarning("Missing content", "Paste cover letter content first.")
            return
        output_path = self.output_dir / f"{self._base_file_name()}.pdf"
        output_path.write_bytes(build_pdf_bytes(content))
        self._refresh_library()
        messagebox.showinfo("Done", f"PDF saved:\n{output_path}")

    def _export_docx(self) -> None:
        content = self._get_letter_content()
        if not content:
            messagebox.showwarning("Missing content", "Paste cover letter content first.")
            return
        full_name = self._get_profile_name()
        output_path = self.output_dir / f"{self._base_file_name()}.docx"
        output_path.write_bytes(build_docx_bytes(content, full_name))
        self._refresh_library()
        messagebox.showinfo("Done", f"DOCX saved:\n{output_path}")

    def _base_file_name(self) -> str:
        company = self.company_var.get().strip()
        slug = _slugify(company or "company")
        return f"{slug}_cover_letter"

    def _get_letter_content(self) -> str:
        content = self.letter_box.get("1.0", "end").strip()
        if content == "Paste your final cover letter here...":
            return ""
        return content

    def _get_profile_name(self) -> str:
        if load_profile is None:
            return "Cover Letter"
        try:
            return load_profile().get("full_name", "Cover Letter")
        except Exception:
            return "Cover Letter"

    def _register_hotkey(self) -> None:
        if not hasattr(ctypes, "windll"):
            return
        ok = ctypes.windll.user32.RegisterHotKey(None, self.HOTKEY_ID, self.MOD_CONTROL | self.MOD_SHIFT, self.VK_L)
        if not ok:
            messagebox.showwarning(
                "Hotkey unavailable",
                "Could not register Ctrl+Shift+L. It may already be in use.",
            )

    def _poll_hotkey(self) -> None:
        if hasattr(ctypes, "windll"):
            msg = ctypes.wintypes.MSG()
            PM_REMOVE = 0x0001
            WM_HOTKEY = 0x0312
            while ctypes.windll.user32.PeekMessageW(ctypes.byref(msg), None, WM_HOTKEY, WM_HOTKEY, PM_REMOVE):
                self.toggle_main_window()
        self.root.after(120, self._poll_hotkey)

    def _on_close(self) -> None:
        if hasattr(ctypes, "windll"):
            ctypes.windll.user32.UnregisterHotKey(None, self.HOTKEY_ID)
        self.bubble.destroy()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()

    def _refresh_library(self) -> None:
        for child in self.library_frame.winfo_children():
            child.destroy()

        files = sorted(
            [p for p in self.output_dir.glob("*") if p.suffix.lower() in {".pdf", ".docx"}],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if not files:
            ctk.CTkLabel(self.library_frame, text="No saved files yet.").pack(anchor="w", pady=4)
            return

        for file_path in files[:50]:
            row = ctk.CTkFrame(self.library_frame)
            row.pack(fill="x", pady=4)
            ctk.CTkLabel(row, text=file_path.name, anchor="w").pack(side="left", fill="x", expand=True, padx=8, pady=6)
            ctk.CTkButton(
                row,
                text="Open",
                width=60,
                command=lambda p=file_path: self._open_file_location(p),
            ).pack(side="left", padx=(0, 6), pady=4)
            ctk.CTkButton(
                row,
                text="Delete",
                width=70,
                fg_color="#7f1d1d",
                hover_color="#991b1b",
                command=lambda p=file_path: self._delete_file(p),
            ).pack(side="left", padx=(0, 8), pady=4)

    def _open_exports_folder(self) -> None:
        self._open_file_location(self.output_dir)

    def _open_file_location(self, path: Path) -> None:
        try:
            if os.name == "nt":
                if path.is_file():
                    subprocess.run(["explorer", "/select,", str(path)], check=False)
                else:
                    os.startfile(str(path))
            else:
                os.system(f'xdg-open "{path}"')
        except Exception as exc:
            messagebox.showerror("Open failed", f"Could not open path:\n{path}\n\n{exc}")

    def _delete_file(self, path: Path) -> None:
        if not path.exists():
            self._refresh_library()
            return
        confirmed = messagebox.askyesno("Delete file", f"Delete this file?\n\n{path.name}")
        if not confirmed:
            return
        try:
            path.unlink()
            self._refresh_library()
        except Exception as exc:
            messagebox.showerror("Delete failed", f"Could not delete file:\n{path}\n\n{exc}")


def _slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    value = re.sub(r"_+", "_", value).strip("_")
    return value or "company"


if __name__ == "__main__":
    app = FloatingCoverLetterApp()
    app.run()
