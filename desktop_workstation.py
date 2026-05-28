import queue
import random
import threading
import time
import tkinter as tk
import sys
from pathlib import Path
from tkinter import messagebox
from PIL import Image, ImageTk

from local_ai_workstation.core.config import config, ensure_directories
from local_ai_workstation.core.gpu import get_gpu_status
from local_ai_workstation.providers.comfyui import ComfyUIProvider


BG = "#080b10"
SURFACE = "#111720"
SURFACE_2 = "#151d28"
SURFACE_3 = "#1c2633"
BORDER = "#2a3443"
TEXT = "#f3f6fb"
MUTED = "#98a3b3"
SOFT = "#cbd5e1"
ACCENT = "#52d4c8"
ACCENT_2 = "#f2c14e"
GOOD = "#69db7c"
BAD = "#ff6b6b"
INFO = "#7cb7ff"


class Workstation(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        ensure_directories()
        self.title("Local AI Workstation")
        self._configure_window_size()
        self.configure(bg=BG)

        self.provider = ComfyUIProvider(config)
        self.events: queue.Queue = queue.Queue()
        self.current_job_id: str | None = None
        self.preview_image: tk.PhotoImage | None = None
        self.current_preview_path: Path | None = None
        self.thumb_images: list[tk.PhotoImage] = []
        self.gallery_paths: list[Path] = []
        self.logo_image: tk.PhotoImage | None = None
        self.queue_items: list[dict] = []
        self.progress_value = 0
        self.gpu_poll_running = False
        self.prompt_placeholder = "Describe the image you want to create..."
        self.negative_placeholder = "Optional: low quality, blurry, distorted"

        self.font_body = ("Segoe UI", 10)
        self.font_small = ("Segoe UI", 9)
        self.font_title = ("Segoe UI", 20, "bold")
        self.font_h2 = ("Segoe UI", 12, "bold")
        self.notice_after_id: str | None = None
        self.model_var = tk.StringVar(value="Z-Image Turbo")
        self.workflow_var = tk.StringVar(value="Fast draft")
        self.aspect_var = tk.StringVar(value="1:1")

        self._install_plain_logo()
        self._build_shell()
        self.after(200, self._start_gpu_refresh)
        self._refresh_gallery()
        self.after(120, self._drain_events)

    def _configure_window_size(self) -> None:
        screen_w = max(1024, self.winfo_screenwidth())
        screen_h = max(720, self.winfo_screenheight())
        width = min(1420, max(1060, screen_w - 72))
        height = min(860, max(680, screen_h - 96))
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(980, 640)

    def _frame(self, parent, bg=SURFACE, pad=0):
        frame = tk.Frame(parent, bg=bg, bd=0, highlightthickness=1, highlightbackground=BORDER)
        if pad:
            frame.configure(padx=pad, pady=pad)
        return frame

    def _label(self, parent, text, fg=TEXT, bg=None, font=None, **kwargs):
        return tk.Label(parent, text=text, fg=fg, bg=bg or parent.cget("bg"), font=font or self.font_body, **kwargs)

    def _button(self, parent, text, command=None, primary=False, width=None):
        bg = ACCENT if primary else SURFACE_3
        active = "#75e4d9" if primary else "#263044"
        fg = "#061010" if primary else TEXT
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            width=width,
            bg=bg,
            fg=fg,
            activebackground=active,
            activeforeground=fg,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Segoe UI", 10, "bold" if primary else "normal"),
            padx=12,
            pady=8,
        )
        return btn

    def _select(self, parent, variable, values):
        menu = tk.OptionMenu(parent, variable, *values)
        menu.configure(
            bg="#111722",
            fg=TEXT,
            activebackground="#1d2836",
            activeforeground=TEXT,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground="#2a3444",
            highlightcolor=ACCENT,
            font=self.font_body,
            cursor="hand2",
        )
        menu["menu"].configure(bg=SURFACE_3, fg=TEXT, activebackground="#253044", activeforeground=TEXT)
        return menu

    def _notice(self, message: str, kind: str = "info") -> None:
        color = {"good": GOOD, "bad": BAD, "warn": ACCENT_2}.get(kind, SOFT)
        if hasattr(self, "notice_label"):
            self.notice_label.configure(text=message, fg=color)
        self.status_label.configure(text=message)
        if self.notice_after_id:
            self.after_cancel(self.notice_after_id)
        self.notice_after_id = self.after(4200, lambda: self.notice_label.configure(text="Ready"))

    def _install_plain_logo(self) -> None:
        logo = tk.PhotoImage(width=32, height=32)
        logo.put("#f4f7fb", to=(0, 0, 32, 32))
        logo.put("#111827", to=(2, 2, 30, 30))
        logo.put("#f4f7fb", to=(7, 8, 10, 24))
        logo.put("#f4f7fb", to=(10, 21, 17, 24))
        logo.put("#f4f7fb", to=(20, 8, 23, 24))
        logo.put("#f4f7fb", to=(17, 8, 26, 11))
        logo.put("#f4f7fb", to=(17, 15, 25, 18))
        logo.put("#f4f7fb", to=(17, 21, 26, 24))
        self.logo_image = logo
        self.iconphoto(True, logo)
        icon_path = self._write_window_icon()
        if icon_path:
            try:
                self.iconbitmap(default=str(icon_path))
            except tk.TclError:
                pass

    def _write_window_icon(self) -> Path | None:
        icon_path = config.data_dir / "local_ai_workstation.ico"
        try:
            config.data_dir.mkdir(parents=True, exist_ok=True)
            icon_path.write_bytes(_LOCAL_AI_ICO)
            return icon_path
        except OSError:
            return None

    def _entry(self, parent, textvariable=None):
        return tk.Entry(
            parent,
            textvariable=textvariable,
            bg="#111722",
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground="#2a3444",
            highlightcolor=ACCENT,
            font=self.font_body,
        )

    def _build_shell(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main()

    def _build_sidebar(self) -> None:
        side = tk.Frame(self, bg="#0a0d13", width=208)
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)
        side.grid_rowconfigure(9, weight=1)

        brand = tk.Frame(side, bg="#0a0d13")
        brand.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 12))
        tk.Label(brand, image=self.logo_image, bg="#0a0d13").pack(side="left", padx=(0, 10))
        brand_text = tk.Frame(brand, bg="#0a0d13")
        brand_text.pack(side="left")
        self._label(brand_text, "Local AI", font=("Segoe UI", 15, "bold"), bg="#0a0d13").pack(anchor="w")
        self._label(brand_text, "PRIVATE WORKSTATION", fg=MUTED, font=("Segoe UI", 8, "bold"), bg="#0a0d13").pack(anchor="w")

        nav = [
            ("*", "Create"),
            ("[]", "Canvas"),
            ("##", "Library"),
            ("=", "Queue"),
            ("<>", "Models"),
            ("i", "System"),
        ]
        self.nav_buttons: list[tk.Frame] = []
        for row, (icon, label) in enumerate(nav, start=1):
            active = row == 1
            item = self._nav_item(side, icon, label, active, command=lambda name=label: self._handle_nav(name))
            item.grid(row=row, column=0, sticky="ew", padx=10, pady=2)
            self.nav_buttons.append(item)

        system = self._frame(side, bg="#121822", pad=12)
        system.grid(row=10, column=0, sticky="sew", padx=10, pady=(6, 8))
        self._label(system, "SYSTEM", fg=MUTED, font=("Segoe UI", 8, "bold")).pack(anchor="w")
        self.gpu_compact = self._label(system, "GPU  checking", fg=SOFT, font=self.font_small)
        self.gpu_compact.pack(anchor="w", pady=(12, 4))
        self.vram_compact = self._label(system, "VRAM --", fg=SOFT, font=self.font_small)
        self.vram_compact.pack(anchor="w", pady=(0, 8))
        self.vram_compact_bar = self._mini_bar(system, 0.0, ACCENT)
        self.vram_compact_bar.pack(fill="x")
        self._label(side, "Local AI Workstation v0.3", fg="#667085", bg="#0a0d13", font=self.font_small).grid(
            row=11, column=0, sticky="w", padx=14, pady=(0, 8)
        )

    def _nav_item(self, parent, icon, label, active=False, command=None):
        bg = "#17242d" if active else "#0a0d13"
        frame = tk.Frame(parent, bg=bg, padx=9, pady=7, cursor="hand2")
        frame.configure(highlightthickness=1, highlightbackground="#315660" if active else "#0a0d13")
        frame.nav_label = label
        frame.is_active = active
        icon_bg = ACCENT if active else "#171d27"
        icon_box = tk.Label(frame, text=icon, bg=icon_bg, fg="#061010" if active else TEXT, width=2, font=("Segoe UI", 9, "bold"))
        frame.icon_box = icon_box
        icon_box.pack(side="left")
        text_label = self._label(frame, label, bg=bg, fg=TEXT if active else SOFT, font=("Segoe UI", 10, "bold" if active else "normal"))
        frame.text_label = text_label
        text_label.pack(
            side="left", padx=(10, 0)
        )
        if command:
            for widget in (frame, icon_box, text_label):
                widget.bind("<Button-1>", lambda _event, cb=command: cb())
                widget.bind("<Enter>", lambda _event, f=frame: self._hover_nav(f, True))
                widget.bind("<Leave>", lambda _event, f=frame: self._hover_nav(f, False))
        return frame

    def _hover_nav(self, frame: tk.Frame, hovering: bool) -> None:
        if getattr(frame, "is_active", False):
            return
        bg = "#151c28" if hovering else "#0a0d13"
        frame.configure(bg=bg, highlightbackground="#20293a" if hovering else "#0a0d13")
        frame.text_label.configure(bg=bg)

    def _handle_nav(self, name: str) -> None:
        for frame in self.nav_buttons:
            active = frame.nav_label == name
            frame.is_active = active
            bg = "#17242d" if active else "#0a0d13"
            frame.configure(bg=bg, highlightbackground="#315660" if active else "#0a0d13")
            frame.icon_box.configure(bg=ACCENT if active else "#171d27", fg="#061010" if active else TEXT)
            frame.text_label.configure(bg=bg, fg=TEXT if active else SOFT)
        if name == "Library":
            self._refresh_gallery()
            self._open_library_window()
        elif name == "Queue":
            self._open_queue_window()
        elif name == "Create":
            self._focus_prompt()
            self._notice("Prompt editor is ready.", "good")
        elif name == "Canvas":
            self._open_canvas_workspace()
        elif name == "Models":
            self._open_models_window()
        elif name == "System":
            self._open_system_window()
        else:
            self._notice(f"{name} is staged for the next implementation pass.", "warn")

    def _build_main(self) -> None:
        main = tk.Frame(self, bg=BG, padx=12, pady=10)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=2, minsize=340)
        main.grid_columnconfigure(1, weight=3, minsize=380)
        main.grid_rowconfigure(1, weight=1)

        self._build_topbar(main)
        self.create_rail = tk.Frame(main, bg=BG)
        self.create_rail.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        self.create_rail.grid_columnconfigure(0, weight=1)
        self.create_rail.grid_rowconfigure(0, weight=1, minsize=280)
        self.create_rail.grid_rowconfigure(1, weight=0, minsize=120)
        self._build_prompt_panel(self.create_rail)
        self._build_status_panel(self.create_rail)
        self._build_preview_panel(main)
        self._build_bottom_panel(main)

    def _build_topbar(self, parent) -> None:
        top = tk.Frame(parent, bg=BG)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        top.grid_columnconfigure(1, weight=1)

        title = tk.Frame(top, bg=BG)
        title.grid(row=0, column=0, sticky="w")
        self._label(title, "Offline creative runtime", fg=MUTED, font=self.font_small).pack(anchor="w")
        self._label(title, "Create", font=self.font_title).pack(anchor="w")
        self._label(title, "Prompt, generate, inspect, and keep every output local.", fg=MUTED).pack(anchor="w")

        metrics = tk.Frame(top, bg=BG)
        metrics.grid(row=0, column=2, sticky="e")
        self.gpu_card = self._metric_card(metrics, "GPU", "checking", GOOD, 0.05)
        self.gpu_card.pack(side="left", padx=(0, 10))
        self.vram_card = self._metric_card(metrics, "VRAM", "--", ACCENT, 0.0)
        self.vram_card.pack(side="left")

        self.notice_label = self._label(top, "Ready", fg=SOFT, bg=BG, font=self.font_small)
        self.notice_label.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(10, 0))

    def _metric_card(self, parent, title, value, color, amount):
        card = self._frame(parent, bg=SURFACE, pad=10)
        card.configure(width=172, height=54)
        card.pack_propagate(False)
        row = tk.Frame(card, bg=SURFACE)
        row.pack(fill="x")
        self._label(row, title, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(side="left")
        label = self._label(row, value, fg=SOFT, font=self.font_small)
        label.pack(side="left", padx=(14, 0))
        card.value_label = label
        bar = self._mini_bar(card, amount, color)
        bar.pack(fill="x", pady=(9, 0))
        card.bar = bar
        return card

    def _mini_bar(self, parent, amount, color):
        canvas = tk.Canvas(parent, height=4, bg=parent.cget("bg"), highlightthickness=0)
        canvas.amount = amount
        canvas.color = color

        def draw(_event=None):
            canvas.delete("all")
            w = max(1, canvas.winfo_width())
            canvas.create_rectangle(0, 0, w, 4, fill="#242c38", width=0)
            canvas.create_rectangle(0, 0, int(w * canvas.amount), 4, fill=canvas.color, width=0)

        canvas.bind("<Configure>", draw)
        return canvas

    def _build_prompt_panel(self, parent) -> None:
        panel = self._frame(parent, bg=SURFACE, pad=14)
        panel.grid(row=0, column=0, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=0, minsize=112)

        head = tk.Frame(panel, bg=SURFACE)
        head.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        head.grid_columnconfigure(0, weight=1)
        self._label(head, "Create Image", font=self.font_h2).grid(row=0, column=0, sticky="w")
        self._label(head, "Text-to-image workflow", fg=MUTED, font=self.font_small).grid(row=1, column=0, sticky="w")
        self.settings_pill = self._label(head, "1:1  Fast draft", fg=ACCENT, bg="#0d141a", font=self.font_small, padx=10, pady=5)
        self.settings_pill.grid(row=0, column=1, rowspan=2, sticky="e")

        prompt_head = tk.Frame(panel, bg=SURFACE)
        prompt_head.grid(row=1, column=0, sticky="ew", pady=(0, 7))
        prompt_head.grid_columnconfigure(0, weight=1)
        self._label(prompt_head, "Prompt", font=("Segoe UI", 10, "bold"), fg=TEXT).grid(row=0, column=0, sticky="w")
        self.prompt_count_label = self._label(prompt_head, "0 chars", fg=MUTED, font=self.font_small)
        self.prompt_count_label.grid(row=0, column=1, sticky="e")
        self.prompt_text = tk.Text(
            panel,
            bg="#111722",
            fg=MUTED,
            insertbackground=TEXT,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground="#2a3444",
            highlightcolor=ACCENT,
            font=("Segoe UI", 11),
            wrap="word",
            padx=14,
            pady=14,
            height=4,
        )
        self.prompt_text.insert("1.0", self.prompt_placeholder)
        self.prompt_text.grid(row=2, column=0, sticky="ew")
        self.prompt_text.bind("<FocusIn>", self._prompt_focus_in)
        self.prompt_text.bind("<FocusOut>", self._prompt_focus_out)
        self.prompt_text.bind("<KeyRelease>", self._update_prompt_count)
        self.prompt_text.bind("<Control-Return>", lambda _event: self._start_generation())

        actions = tk.Frame(panel, bg=SURFACE)
        actions.grid(row=3, column=0, sticky="ew", pady=(10, 10))
        actions.grid_columnconfigure(0, weight=1)
        self.generate_button = self._button(actions, "Generate", self._start_generation, primary=True)
        self.generate_button.grid(row=0, column=0, sticky="ew", ipady=4)
        self.cancel_button = self._button(actions, "Stop", self._cancel_generation)
        self.cancel_button.grid(row=0, column=1, sticky="e", padx=(10, 0))
        self.clear_prompt_button = self._button(actions, "Clear", self._clear_prompt, width=6)
        self.clear_prompt_button.grid(row=0, column=2, sticky="e", padx=(10, 0))

        selectors = tk.Frame(panel, bg=SURFACE)
        selectors.grid(row=4, column=0, sticky="ew", pady=(0, 8))
        selectors.grid_columnconfigure((0, 1), weight=1)
        self._select_field(selectors, "Model", self.model_var, ["Z-Image Turbo"], 0)
        self._select_field(selectors, "Workflow", self.workflow_var, ["Fast draft", "Balanced", "High detail"], 1)

        format_row = tk.Frame(panel, bg=SURFACE)
        format_row.grid(row=5, column=0, sticky="ew", pady=(0, 8))
        format_row.grid_columnconfigure((0, 1), weight=1)
        self._select_field(format_row, "Aspect", self.aspect_var, ["1:1", "16:9", "9:16", "4:3", "3:2"], 0)
        self.batch_entry = self._compact_field(format_row, "Batch", "1", 1)

        self._label(panel, "Negative Prompt", fg=MUTED).grid(row=6, column=0, sticky="w", pady=(0, 7))
        self.negative_entry = self._entry(panel)
        self.negative_entry.configure(fg=MUTED)
        self.negative_entry.insert(0, self.negative_placeholder)
        self.negative_entry.grid(row=7, column=0, sticky="ew", ipady=8)
        self.negative_entry.bind("<FocusIn>", self._negative_focus_in)
        self.negative_entry.bind("<FocusOut>", self._negative_focus_out)

        fields = tk.Frame(panel, bg=SURFACE)
        fields.grid(row=8, column=0, sticky="ew", pady=(8, 0))
        fields.grid_columnconfigure((0, 1, 2), weight=1)
        self.seed_entry = self._compact_field(fields, "Seed", "random", 0)
        self.steps_entry = self._compact_field(fields, "Steps", "4", 1)
        self.cfg_entry = self._compact_field(fields, "CFG", "1.0", 2)

        self.workflow_var.trace_add("write", lambda *_args: self._apply_workflow_defaults())
        for var in (self.workflow_var, self.aspect_var):
            var.trace_add("write", lambda *_args: self._update_settings_pill())
        self._update_settings_pill()
        self._update_prompt_count()

    def _compact_field(self, parent, label, value, column):
        box = tk.Frame(parent, bg=SURFACE)
        box.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 0))
        self._label(box, label, fg=MUTED, font=self.font_small).pack(anchor="w", pady=(0, 5))
        entry = self._entry(box)
        entry.insert(0, value)
        entry.pack(fill="x", ipady=8)
        return entry

    def _select_field(self, parent, label, variable, values, column):
        box = tk.Frame(parent, bg=SURFACE)
        box.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 0))
        self._label(box, label, fg=MUTED, font=self.font_small).pack(anchor="w", pady=(0, 5))
        select = self._select(box, variable, values)
        select.pack(fill="x", ipady=4)
        return select

    def _prompt_value(self) -> str:
        if not hasattr(self, "prompt_text"):
            return ""
        prompt = self.prompt_text.get("1.0", "end").strip()
        return "" if prompt == self.prompt_placeholder else prompt

    def _negative_value(self) -> str:
        if not hasattr(self, "negative_entry"):
            return ""
        value = self.negative_entry.get().strip()
        return "" if value == self.negative_placeholder else value

    def _focus_prompt(self) -> None:
        if not hasattr(self, "prompt_text"):
            return
        self.prompt_text.focus_set()
        if self.prompt_text.get("1.0", "end").strip() == self.prompt_placeholder:
            self.prompt_text.mark_set("insert", "1.0")

    def _prompt_focus_in(self, _event=None) -> None:
        if self.prompt_text.get("1.0", "end").strip() == self.prompt_placeholder:
            self.prompt_text.delete("1.0", "end")
            self.prompt_text.configure(fg=TEXT)
            self._update_prompt_count()

    def _prompt_focus_out(self, _event=None) -> None:
        if not self.prompt_text.get("1.0", "end").strip():
            self.prompt_text.configure(fg=MUTED)
            self.prompt_text.insert("1.0", self.prompt_placeholder)
        self._update_prompt_count()

    def _negative_focus_in(self, _event=None) -> None:
        if self.negative_entry.get().strip() == self.negative_placeholder:
            self.negative_entry.delete(0, "end")
            self.negative_entry.configure(fg=TEXT)

    def _negative_focus_out(self, _event=None) -> None:
        if not self.negative_entry.get().strip():
            self.negative_entry.configure(fg=MUTED)
            self.negative_entry.insert(0, self.negative_placeholder)

    def _clear_prompt(self) -> None:
        self.prompt_text.configure(fg=TEXT)
        self.prompt_text.delete("1.0", "end")
        self.prompt_text.focus_set()
        self._update_prompt_count()

    def _update_prompt_count(self, _event=None) -> None:
        if hasattr(self, "prompt_count_label"):
            self.prompt_count_label.configure(text=f"{len(self._prompt_value())} chars")

    def _size_for_aspect(self) -> tuple[int, int]:
        return {
            "1:1": (1024, 1024),
            "16:9": (1344, 768),
            "9:16": (768, 1344),
            "4:3": (1152, 864),
            "3:2": (1216, 832),
        }.get(self.aspect_var.get(), (1024, 1024))

    def _apply_workflow_defaults(self) -> None:
        if not hasattr(self, "steps_entry"):
            return
        defaults = {
            "Fast draft": ("4", "1.0"),
            "Balanced": ("8", "1.5"),
            "High detail": ("12", "2.0"),
        }
        steps, cfg = defaults.get(self.workflow_var.get(), ("4", "1.0"))
        for entry, value in ((self.steps_entry, steps), (self.cfg_entry, cfg)):
            entry.delete(0, "end")
            entry.insert(0, value)

    def _update_settings_pill(self) -> None:
        if hasattr(self, "settings_pill"):
            width, height = self._size_for_aspect()
            self.settings_pill.configure(text=f"{self.aspect_var.get()}  {width}x{height}  {self.workflow_var.get()}")

    def _build_preview_panel(self, parent) -> None:
        panel = self._frame(parent, bg=SURFACE, pad=14)
        panel.grid(row=1, column=1, sticky="nsew")
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        header = tk.Frame(panel, bg=SURFACE)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self._label(header, "Result Preview", font=self.font_h2).pack(side="left")
        self.preview_tools = tk.Frame(header, bg=SURFACE)
        self.preview_tools.pack(side="right")
        self._button(self.preview_tools, "Open", command=self._open_current_image, width=8).pack(side="left", padx=4)
        self._button(self.preview_tools, "Delete", command=self._delete_current_image, width=6).pack(side="left", padx=4)

        stage_wrap = tk.Frame(panel, bg="#0d1219", highlightthickness=1, highlightbackground="#303a49")
        stage_wrap.grid(row=1, column=0, sticky="nsew")
        stage_wrap.grid_rowconfigure(0, weight=1)
        stage_wrap.grid_columnconfigure(0, weight=1)
        self.preview_label = tk.Label(
            stage_wrap,
            text="Waiting for output",
            bg="#0d1219",
            fg=MUTED,
            font=("Segoe UI", 13),
            compound="center",
        )
        self.preview_label.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self.preview_label.bind("<Double-Button-1>", lambda _event: self._open_current_image())

        gallery = self._frame(panel, bg="#131923", pad=10)
        gallery.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        gallery.grid_columnconfigure(0, weight=1)
        self._label(gallery, "Recent Outputs", font=("Segoe UI", 10, "bold")).grid(row=0, column=0, sticky="w")
        self.gallery_strip = tk.Canvas(gallery, height=74, bg="#131923", highlightthickness=0)
        self.gallery_strip.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.gallery_strip.bind("<Button-1>", self._select_gallery_image)

    def _build_status_panel(self, parent) -> None:
        panel = self._frame(parent, bg=SURFACE, pad=10)
        panel.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        panel.grid_columnconfigure(0, weight=1)
        header = tk.Frame(panel, bg=SURFACE)
        header.pack(fill="x")
        self._label(header, "Create Status", font=self.font_h2).pack(side="left")

        body = tk.Frame(panel, bg=SURFACE)
        body.pack(fill="x", pady=(8, 0))
        self.status_canvas = tk.Canvas(body, width=80, height=80, bg=SURFACE, highlightthickness=0)
        self.status_canvas.pack(side="left", padx=(0, 12))
        self._draw_progress_ring(0)

        status_meta = tk.Frame(body, bg=SURFACE)
        status_meta.pack(side="left", fill="both", expand=True)
        self.status_label = self._label(status_meta, "Ready", fg=SOFT, wraplength=250, justify="left")
        self.status_label.pack(anchor="w", pady=(0, 6))

        self.meta_labels = {}
        for key, value in [
            ("Active Task", "Idle"),
            ("Elapsed", "--"),
            ("ETA", "--"),
            ("Performance", "--"),
        ]:
            row = tk.Frame(status_meta, bg=SURFACE)
            row.pack(fill="x", pady=2)
            self._label(row, key, fg=MUTED).pack(side="left")
            val = self._label(row, value, fg=TEXT)
            val.pack(side="right")
            self.meta_labels[key] = val

    def _build_bottom_panel(self, parent) -> None:
        panel = self._frame(parent, bg=SURFACE, pad=10)
        panel.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        panel.grid_columnconfigure(0, weight=1)
        header = tk.Frame(panel, bg=SURFACE)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self._label(header, "Active Queue", font=self.font_h2).pack(side="left")
        self._button(header, "Clear Completed", command=self._clear_completed_jobs).pack(side="right")

        self.queue_canvas = tk.Canvas(panel, height=58, bg=SURFACE, highlightthickness=0)
        self.queue_canvas.grid(row=1, column=0, sticky="ew")
        self._draw_queue()

    def _image_files(self) -> list[Path]:
        return sorted(config.output_dir.glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True)

    def _open_canvas_workspace(self) -> None:
        path = self._latest_image_path()
        if path:
            self._open_image_viewer(path)
            self._notice("Canvas opened with the selected image.", "good")
            return
        self._focus_prompt()
        self._notice("Generate or select an image first, then Canvas will open it.", "warn")

    def _open_library_window(self) -> None:
        files = self._image_files()
        if not files:
            self._focus_prompt()
            self._notice("Library is empty. Generate an image to add the first item.", "warn")
            return

        window = tk.Toplevel(self)
        window.title("Library")
        window.geometry("980x640")
        window.configure(bg=BG)
        window.grid_columnconfigure(1, weight=1)
        window.grid_rowconfigure(0, weight=1)

        sidebar = self._frame(window, bg=SURFACE, pad=12)
        sidebar.grid(row=0, column=0, sticky="ns", padx=(14, 8), pady=14)
        self._label(sidebar, "Library", font=self.font_h2).pack(anchor="w", pady=(0, 10))
        listbox = tk.Listbox(
            sidebar,
            width=34,
            height=24,
            bg="#111722",
            fg=TEXT,
            selectbackground="#24434a",
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
            font=self.font_small,
        )
        listbox.pack(fill="both", expand=True)

        preview = self._frame(window, bg=SURFACE, pad=16)
        preview.grid(row=0, column=1, sticky="nsew", padx=(8, 14), pady=14)
        preview.grid_columnconfigure(0, weight=1)
        preview.grid_rowconfigure(1, weight=1)
        title = self._label(preview, "", font=self.font_h2)
        title.grid(row=0, column=0, sticky="w", pady=(0, 10))
        image_label = tk.Label(preview, text="Select an output", bg="#0d1219", fg=MUTED, compound="center")
        image_label.grid(row=1, column=0, sticky="nsew")

        actions = tk.Frame(preview, bg=SURFACE)
        actions.grid(row=2, column=0, sticky="ew", pady=(12, 0))

        def populate() -> None:
            files[:] = self._image_files()
            listbox.delete(0, "end")
            for file in files:
                listbox.insert("end", file.name)

        def selected_path() -> Path | None:
            selection = listbox.curselection()
            return files[selection[0]] if selection else None

        def show_selected(_event=None) -> None:
            path = selected_path()
            if not path:
                return
            title.configure(text=path.name)
            try:
                img = tk.PhotoImage(file=str(path))
                scale = max(1, img.width() // 700, img.height() // 470)
                window.library_preview_image = img.subsample(scale)
                image_label.configure(image=window.library_preview_image, text="")
            except tk.TclError:
                image_label.configure(image="", text=str(path))
            self._show_preview(str(path))

        def open_selected() -> None:
            path = selected_path()
            if path:
                self._open_image_viewer(path)

        def delete_selected() -> None:
            path = selected_path()
            if path:
                self._delete_image_path(path)
                populate()
                if files:
                    listbox.selection_set(0)
                    show_selected()
                else:
                    window.destroy()

        self._button(actions, "Open", command=open_selected).pack(side="left", padx=(0, 8))
        self._button(actions, "Delete", command=delete_selected).pack(side="left")
        listbox.bind("<<ListboxSelect>>", show_selected)
        listbox.bind("<Double-Button-1>", lambda _event: open_selected())
        populate()
        listbox.selection_set(0)
        show_selected()
        self._notice("Library opened.", "good")

    def _open_queue_window(self) -> None:
        window = tk.Toplevel(self)
        window.title("Queue")
        window.geometry("720x460")
        window.configure(bg=BG)
        panel = self._frame(window, bg=SURFACE, pad=16)
        panel.pack(fill="both", expand=True, padx=14, pady=14)
        self._label(panel, "Active Queue", font=self.font_h2).pack(anchor="w", pady=(0, 10))
        listbox = tk.Listbox(
            panel,
            bg="#111722",
            fg=TEXT,
            selectbackground="#24434a",
            relief="flat",
            highlightthickness=1,
            highlightbackground=BORDER,
            font=self.font_small,
        )
        listbox.pack(fill="both", expand=True)
        footer = tk.Frame(panel, bg=SURFACE)
        footer.pack(fill="x", pady=(12, 0))
        self._button(footer, "Clear Completed", command=self._clear_completed_jobs).pack(side="right")

        def refresh() -> None:
            if not window.winfo_exists():
                return
            listbox.delete(0, "end")
            if not self.queue_items:
                listbox.insert("end", "No active jobs")
            else:
                for item in self.queue_items:
                    percent = int(item["progress"] * 100)
                    listbox.insert("end", f"{item['status']:>8}  {percent:>3}%  {item['prompt'][:74]}")
            window.after(800, refresh)

        refresh()
        self._notice("Queue opened.", "good")

    def _open_models_window(self) -> None:
        window = tk.Toplevel(self)
        window.title("Models")
        window.geometry("760x430")
        window.configure(bg=BG)
        panel = self._frame(window, bg=SURFACE, pad=16)
        panel.pack(fill="both", expand=True, padx=14, pady=14)
        self._label(panel, "Models", font=self.font_h2).pack(anchor="w")
        self._label(panel, "Active local workflow", fg=MUTED).pack(anchor="w", pady=(0, 16))

        rows = [
            ("Model", self.model_var.get()),
            ("Workflow", self.workflow_var.get()),
            ("Workflow file", str(config.workflow_path)),
            ("ComfyUI path", str(config.comfyui_path)),
            ("Python", str(config.comfy_python)),
        ]
        for key, value in rows:
            row = tk.Frame(panel, bg=SURFACE)
            row.pack(fill="x", pady=6)
            self._label(row, key, fg=MUTED, width=14, anchor="w").pack(side="left")
            self._label(row, value, fg=TEXT, wraplength=560, justify="left").pack(side="left", fill="x", expand=True)
        self._notice("Model runtime details opened.", "good")

    def _open_system_window(self) -> None:
        window = tk.Toplevel(self)
        window.title("System")
        window.geometry("760x460")
        window.configure(bg=BG)
        panel = self._frame(window, bg=SURFACE, pad=16)
        panel.pack(fill="both", expand=True, padx=14, pady=14)
        self._label(panel, "System", font=self.font_h2).pack(anchor="w", pady=(0, 12))
        rows = [
            ("GPU", self.gpu_compact.cget("text")),
            ("VRAM", self.vram_compact.cget("text")),
            ("Output library", str(config.output_dir)),
            ("Runtime data", str(config.data_dir)),
            ("ComfyUI", str(config.comfyui_path)),
        ]
        for key, value in rows:
            row = tk.Frame(panel, bg=SURFACE)
            row.pack(fill="x", pady=7)
            self._label(row, key, fg=MUTED, width=14, anchor="w").pack(side="left")
            self._label(row, value, fg=TEXT, wraplength=560, justify="left").pack(side="left", fill="x", expand=True)
        self._button(panel, "Refresh GPU Status", command=self._start_gpu_refresh).pack(anchor="e", pady=(16, 0))
        self._notice("System details opened.", "good")

    def _draw_progress_ring(self, amount: float) -> None:
        self.progress_value = amount
        c = self.status_canvas
        c.delete("all")
        size = int(c.cget("width"))
        pad = 10
        center = size // 2
        c.create_oval(pad, pad, size - pad, size - pad, outline="#222e3f", width=5)
        extent = max(1, int(-360 * amount))
        c.create_arc(pad, pad, size - pad, size - pad, start=90, extent=extent, outline=ACCENT, width=5, style="arc")
        c.create_text(center, center - 7, text=f"{int(amount * 100)}%", fill=TEXT, font=("Segoe UI", 13, "bold"))
        c.create_text(center, center + 12, text="Generating" if amount else "Idle", fill=MUTED, font=("Segoe UI", 8, "bold"))

    def _draw_queue(self) -> None:
        c = self.queue_canvas
        c.delete("all")
        width = max(1, c.winfo_width() or 1100)
        if not self.queue_items:
            c.create_text(18, 29, anchor="w", text="No active jobs", fill=MUTED, font=self.font_body)
            return
        card_w = min(430, max(320, (width - 20) // 2))
        for idx, item in enumerate(self.queue_items[:3]):
            x = 8 + idx * (card_w + 12)
            c.create_rectangle(x, 4, x + card_w, 54, fill="#141b25", outline="#2b3544", width=1)
            c.create_text(x + 12, 18, anchor="w", text=item["prompt"][:46], fill=TEXT, font=("Segoe UI", 9, "bold"))
            c.create_text(x + 12, 34, anchor="w", text=item["status"], fill=MUTED, font=self.font_small)
            c.create_rectangle(x + 12, 44, x + card_w - 12, 48, fill="#232c3a", width=0)
            c.create_rectangle(x + 12, 44, x + 12 + int((card_w - 24) * item["progress"]), 48, fill=ACCENT, width=0)

    def _start_gpu_refresh(self) -> None:
        if self.gpu_poll_running:
            return
        self.gpu_poll_running = True
        thread = threading.Thread(target=self._poll_gpu_status, daemon=True)
        thread.start()

    def _poll_gpu_status(self) -> None:
        try:
            status = get_gpu_status(config.comfy_python)
            self.events.put(("gpu_status", status))
        except Exception as exc:
            self.events.put(("gpu_status_error", str(exc)))
        finally:
            self.events.put(("gpu_status_done",))

    def _apply_gpu_status(self, status: dict) -> None:
        device = status.get("device") or "Unknown"
        clean_device = device.replace("NVIDIA GeForce ", "").replace("Intel(R) ", "").replace("AMD ", "").strip()
        if len(clean_device) > 18:
            clean_device = clean_device[:17] + "…"
        self.gpu_compact.configure(text=f"GPU  {clean_device}")
        total = status.get("vram_total_mb") or 0
        used = status.get("vram_used_mb") or 0
        self.vram_compact.configure(text=f"VRAM  {used}/{total} MB")
        self.gpu_card.value_label.configure(text=device.replace("NVIDIA GeForce ", "")[:24])
        self.vram_card.value_label.configure(text=f"{used / 1024:.1f} / {total / 1024:.0f} GB" if total else "--")
        self.gpu_card.bar.amount = min(1, (status.get("utilization_percent") or 0) / 100)
        self.vram_card.bar.amount = min(1, used / total) if total else 0
        self.gpu_card.bar.event_generate("<Configure>")
        self.vram_card.bar.event_generate("<Configure>")
        if hasattr(self, "vram_compact_bar"):
            self.vram_compact_bar.amount = min(1, used / total) if total else 0
            self.vram_compact_bar.event_generate("<Configure>")

    def _refresh_gallery(self) -> None:
        if not hasattr(self, "gallery_strip"):
            return
        self.gallery_strip.delete("all")
        self.thumb_images.clear()
        self.gallery_paths = sorted(config.output_dir.glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True)[:7]
        x = 4
        for index, file in enumerate(self.gallery_paths):
            try:
                img = tk.PhotoImage(file=str(file))
                scale = max(1, img.width() // 66, img.height() // 66)
                img = img.subsample(scale)
                self.thumb_images.append(img)
                tag = f"thumb_{index}"
                self.gallery_strip.create_rectangle(x, 2, x + 72, 70, fill="#101620", outline="#2c3748", tags=(tag,))
                self.gallery_strip.create_image(x + 36, 36, image=img, tags=(tag,))
                x += 80
            except tk.TclError:
                continue
        if not self.gallery_paths:
            self.gallery_strip.create_text(8, 46, anchor="w", text="Generated images will appear here.", fill=MUTED, font=self.font_small)

    def _select_gallery_image(self, event) -> None:
        index = event.x // 80
        if 0 <= index < len(self.gallery_paths):
            self._show_preview(str(self.gallery_paths[index]))
            self._notice(f"Selected {self.gallery_paths[index].name}", "good")

    def _start_generation(self) -> None:
        prompt = self._prompt_value()
        if not prompt:
            self.prompt_text.configure(highlightbackground=BAD, highlightcolor=BAD)
            self._focus_prompt()
            self._notice("Prompt is required before generation.", "bad")
            return
        self.prompt_text.configure(highlightbackground="#2a3444", highlightcolor=ACCENT)
        negative_prompt = self._negative_value()
        width, height = self._size_for_aspect()
        seed_raw = self.seed_entry.get().strip()
        try:
            seed = random.randint(1, 1125899906842624) if seed_raw in ("", "random") else int(seed_raw)
            steps = max(1, min(12, int(self.steps_entry.get().strip() or "4")))
            cfg = float(self.cfg_entry.get().strip() or "1.0")
            batch = max(1, min(4, int(self.batch_entry.get().strip() or "1")))
        except ValueError:
            self._notice("Seed, batch, steps, and CFG must be valid numbers.", "bad")
            return

        jobs = []
        for index in range(batch):
            job_id = f"desktop_{int(time.time())}_{random.randint(1000, 9999)}"
            job_seed = seed + index if seed_raw not in ("", "random") else random.randint(1, 1125899906842624)
            jobs.append((job_id, config.output_dir / f"{job_id}.png", job_seed))
            self.queue_items.insert(
                0,
                {
                    "id": job_id,
                    "prompt": prompt,
                    "status": "Queued",
                    "progress": 0.02,
                },
            )

        self.current_job_id = jobs[0][0]
        self.generate_button.configure(state="disabled", text="Generating...")
        self.meta_labels["Active Task"].configure(text="Text to Image")
        self.meta_labels["Elapsed"].configure(text="00:00")
        self.meta_labels["ETA"].configure(text="working")
        self._notice(f"Queued {batch} generation{'s' if batch > 1 else ''}.", "good")
        self._draw_queue()
        self._draw_progress_ring(0.02)

        thread = threading.Thread(
            target=self._run_generation_batch,
            args=(jobs, prompt, negative_prompt, width, height, steps, cfg),
            daemon=True,
        )
        thread.start()

    def _run_generation_batch(
        self,
        jobs: list[tuple[str, Path, int]],
        prompt: str,
        negative_prompt: str,
        width: int,
        height: int,
        steps: int,
        cfg: float,
    ) -> None:
        started = time.time()
        for number, (job_id, output_path, seed) in enumerate(jobs, start=1):
            self.events.put(("active_job", job_id, number, len(jobs)))
            self._run_generation(job_id, prompt, negative_prompt, output_path, seed, width, height, steps, cfg, started)
        self.events.put(("batch_done", time.time() - started))

    def _run_generation(
        self,
        job_id: str,
        prompt: str,
        negative_prompt: str,
        output_path: Path,
        seed: int,
        width: int,
        height: int,
        steps: int,
        cfg: float,
        started: float,
    ) -> None:

        def progress(value: float, message: str) -> None:
            self.events.put(("progress", job_id, value, message, time.time() - started))

        try:
            result = self.provider.generate(
                job_id,
                prompt,
                negative_prompt,
                output_path,
                seed,
                progress,
                width=width,
                height=height,
                steps=steps,
                cfg=cfg,
            )
            self.events.put(("complete", job_id, str(result), time.time() - started))
        except Exception as exc:
            self.events.put(("failed", job_id, str(exc)))

    def _cancel_generation(self) -> None:
        if self.current_job_id and self.provider.cancel(self.current_job_id):
            self.status_label.configure(text="Cancellation requested")

    def _drain_events(self) -> None:
        processed = 0
        while processed < 30:
            try:
                event = self.events.get_nowait()
            except queue.Empty:
                break
            processed += 1
            if event[0] == "progress":
                _, job_id, value, message, elapsed = event
                self.current_job_id = job_id
                self.status_label.configure(text=message)
                self.meta_labels["Elapsed"].configure(text=self._format_seconds(elapsed))
                self.meta_labels["Performance"].configure(text="GPU worker")
                self._update_job(job_id, "Running", value)
                self._draw_progress_ring(value)
            elif event[0] == "active_job":
                _, job_id, number, total = event
                self.current_job_id = job_id
                self.meta_labels["Active Task"].configure(text=f"Image {number}/{total}")
                self._update_job(job_id, "Running", 0.05)
                self.status_label.configure(text=f"Generating image {number} of {total}")
            elif event[0] == "complete":
                _, job_id, path, elapsed = event
                self.status_label.configure(text=f"Complete: {Path(path).name}")
                self.meta_labels["Elapsed"].configure(text=self._format_seconds(elapsed))
                self._update_job(job_id, "Complete", 1.0)
                self._draw_progress_ring(1.0)
                self._show_preview(path)
                self._refresh_gallery()
            elif event[0] == "failed":
                _, job_id, error = event
                self.status_label.configure(text=error)
                self._update_job(job_id, "Failed", 0)
                self._draw_progress_ring(0)
            elif event[0] == "batch_done":
                _, elapsed = event
                self.generate_button.configure(state="normal", text="Generate")
                self.meta_labels["Elapsed"].configure(text=self._format_seconds(elapsed))
                self.meta_labels["ETA"].configure(text="done")
                self._notice("Generation batch finished.", "good")
            elif event[0] == "gpu_status":
                _, status = event
                self._apply_gpu_status(status)
            elif event[0] == "gpu_status_error":
                _, error = event
                self.gpu_compact.configure(text="GPU  status unavailable")
                self.vram_compact.configure(text=error[:36])
            elif event[0] == "gpu_status_done":
                self.gpu_poll_running = False
                self.after(10000, self._start_gpu_refresh)
        self.after(120, self._drain_events)

    def _update_job(self, job_id: str, status: str, progress: float) -> None:
        for item in self.queue_items:
            if item["id"] == job_id:
                item["status"] = status
                item["progress"] = progress
                break
        self._draw_queue()

    def _clear_completed_jobs(self) -> None:
        before = len(self.queue_items)
        self.queue_items = [item for item in self.queue_items if item["status"] not in ("Complete", "Failed")]
        self._draw_queue()
        removed = before - len(self.queue_items)
        self._notice(f"Cleared {removed} completed job{'s' if removed != 1 else ''}.", "good" if removed else "info")

    def _show_preview(self, path: str) -> None:
        try:
            self.current_preview_path = Path(path)
            img = tk.PhotoImage(file=path)
            scale = max(1, img.width() // 760, img.height() // 520)
            self.preview_image = img.subsample(scale)
            self.preview_label.configure(image=self.preview_image, text="")
        except tk.TclError:
            self.preview_label.configure(text=path, image="")

    def _latest_image_path(self) -> Path | None:
        if self.current_preview_path and self.current_preview_path.exists():
            return self.current_preview_path
        files = sorted(config.output_dir.glob("*.png"), key=lambda p: p.stat().st_mtime, reverse=True)
        return files[0] if files else None

    def _open_current_image(self) -> None:
        path = self._latest_image_path()
        if not path:
            self.status_label.configure(text="No generated image to open yet.")
            return
        self._open_image_viewer(path)

    def _open_image_viewer(self, path: Path) -> None:
        viewer = tk.Toplevel(self)
        viewer.title(path.name)
        viewer.geometry("1100x780")
        viewer.configure(bg=BG)
        viewer.image_path = path
        viewer.zoom_factor = 1.0
        viewer.all_files = self._image_files()
        try:
            viewer.current_index = viewer.all_files.index(path)
        except ValueError:
            viewer.current_index = 0
            
        try:
            viewer.pil_image = Image.open(path)
            viewer.pil_image_path = path
            viewer.has_pil = True
        except Exception:
            viewer.has_pil = False

        # Top Toolbar - Sleek Windows Photos Dark Theme Style
        toolbar = tk.Frame(viewer, bg=SURFACE, padx=12, pady=10)
        toolbar.pack(fill="x")
        
        # Center Filename - Absolute Centering
        filename_label = self._label(toolbar, path.name, bg=SURFACE, font=("Segoe UI", 10, "bold"))
        filename_label.place(relx=0.5, rely=0.5, anchor="center")
        viewer.filename_label = filename_label

        # Left Actions: Edit (Gold Pill), Rotate, Open Folder
        def edit_action():
            self._notice(f"Image {viewer.image_path.name} loaded for prompt editing.", "good")
            self._handle_nav("Create")
            self.prompt_text.configure(fg=TEXT)
            self.prompt_text.delete("1.0", "end")
            self.prompt_text.insert("1.0", f"A high-quality masterwork variation of: {viewer.image_path.name}...")
            viewer.destroy()

        edit_btn = self._button(toolbar, "✎  Edit", command=edit_action)
        edit_btn.pack(side="left", padx=4)
        edit_btn.configure(bg=ACCENT_2, fg="#061010", font=("Segoe UI", 10, "bold"), pady=4, padx=14)

        rotate_btn = self._button(toolbar, "⟳  Rotate", command=lambda: self._rotate_viewer_image(viewer))
        rotate_btn.pack(side="left", padx=4)
        rotate_btn.configure(pady=4, padx=10)

        folder_btn = self._button(toolbar, "📁  Folder", command=self._open_output_folder)
        folder_btn.pack(side="left", padx=4)
        folder_btn.configure(pady=4, padx=10)

        # Right Actions: Delete Button
        delete_btn = self._button(toolbar, "🗑  Delete", command=lambda: self._delete_image_path(viewer.image_path, viewer))
        delete_btn.pack(side="right", padx=4)
        delete_btn.configure(bg=BAD, activebackground="#ff8787", fg=TEXT, pady=4, padx=12)

        # Bottom Bar (Metrics & Zoom Controls)
        bottom_bar = tk.Frame(viewer, bg="#141a24", padx=14, pady=8)
        bottom_bar.pack(side="bottom", fill="x")

        # Left Metrics
        metrics_label = self._label(bottom_bar, "ⓘ  1024 x 1024  •  -- KB", bg="#141a24", fg=MUTED, font=self.font_small)
        metrics_label.pack(side="left", padx=4)
        viewer.metrics_label = metrics_label

        # Right Fullscreen / Fit
        def fit_action():
            viewer.zoom_factor = 1.0
            self._render_viewer_image(viewer)

        fit_btn = self._button(bottom_bar, "⛶", command=fit_action)
        fit_btn.pack(side="right", padx=4)
        fit_btn.configure(bg=SURFACE_3, fg=TEXT, font=("Segoe UI", 10, "bold"), pady=4, padx=10)

        # Center Zoom Controls
        zoom_frame = tk.Frame(bottom_bar, bg="#141a24")
        zoom_frame.pack(side="right", padx=20)

        zoom_out = self._button(zoom_frame, "➖", command=lambda: self._viewer_zoom_step(viewer, -1))
        zoom_out.pack(side="left", padx=2)
        zoom_out.configure(bg=SURFACE_3, fg=TEXT, pady=4, padx=8)

        zoom_pct_label = self._label(zoom_frame, "100%", bg="#141a24", fg=TEXT, font=("Segoe UI", 9, "bold"))
        zoom_pct_label.pack(side="left", padx=8)
        viewer.zoom_pct_label = zoom_pct_label

        zoom_in = self._button(zoom_frame, "➕", command=lambda: self._viewer_zoom_step(viewer, 1))
        zoom_in.pack(side="left", padx=2)
        zoom_in.configure(bg=SURFACE_3, fg=TEXT, pady=4, padx=8)

        # Filmstrip Gallery Frame (Above Bottom Bar)
        filmstrip_frame = tk.Frame(viewer, bg="#0d1219", pady=6)
        filmstrip_frame.pack(side="bottom", fill="x")

        arrow_l = self._button(filmstrip_frame, "◀", command=lambda: self._navigate_viewer_image(viewer, -1))
        arrow_l.pack(side="left", padx=8)
        arrow_l.configure(bg=SURFACE_3, fg=TEXT, pady=4, padx=10)

        arrow_r = self._button(filmstrip_frame, "▶", command=lambda: self._navigate_viewer_image(viewer, 1))
        arrow_r.pack(side="right", padx=8)
        arrow_r.configure(bg=SURFACE_3, fg=TEXT, pady=4, padx=10)

        filmstrip_canvas = tk.Canvas(filmstrip_frame, height=54, bg="#0d1219", highlightthickness=0)
        filmstrip_canvas.pack(fill="x", expand=True)
        viewer.filmstrip_canvas = filmstrip_canvas

        # Main viewport frame (Center)
        body = tk.Frame(viewer, bg="#0d1219")
        body.pack(fill="both", expand=True, padx=12, pady=12)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)

        canvas = tk.Canvas(body, bg="#0d1219", highlightthickness=0)

        xbar = tk.Scrollbar(
            body,
            orient="horizontal",
            command=canvas.xview,
            bg=SURFACE_3,
            troughcolor="#080b10",
            activebackground=ACCENT,
            relief="flat",
            bd=0,
            width=10,
        )
        ybar = tk.Scrollbar(
            body,
            orient="vertical",
            command=canvas.yview,
            bg=SURFACE_3,
            troughcolor="#080b10",
            activebackground=ACCENT,
            relief="flat",
            bd=0,
            width=10,
        )

        canvas.configure(xscrollcommand=xbar.set, yscrollcommand=ybar.set)
        canvas.grid(row=0, column=0, sticky="nsew")

        viewer.canvas = canvas
        viewer.xbar = xbar
        viewer.ybar = ybar

        self._setup_viewer_interactions(viewer)
        self._load_viewer_image(viewer, path)

    def _setup_viewer_interactions(self, viewer: tk.Toplevel) -> None:
        canvas = viewer.canvas
        canvas.configure(cursor="fleur", takefocus=1)
        canvas.bind("<Enter>", lambda _event: canvas.focus_set())
        canvas.bind("<ButtonPress-1>", lambda event: canvas.scan_mark(event.x, event.y))
        canvas.bind("<B1-Motion>", lambda event: canvas.scan_dragto(event.x, event.y, gain=1))
        canvas.bind("<MouseWheel>", lambda event: self._viewer_mousewheel(viewer, event))
        canvas.bind("<Shift-MouseWheel>", lambda event: self._viewer_mousewheel(viewer, event, horizontal=True))
        canvas.bind("<Control-MouseWheel>", lambda event: self._viewer_zoom_wheel(viewer, event))
        canvas.bind("<Button-4>", lambda event: self._viewer_scroll_units(viewer, -3, False))
        canvas.bind("<Button-5>", lambda event: self._viewer_scroll_units(viewer, 3, False))
        viewer.bind("<plus>", lambda _event: self._viewer_zoom_step(viewer, 1))
        viewer.bind("<minus>", lambda _event: self._viewer_zoom_step(viewer, -1))
        viewer.bind("<Control-plus>", lambda _event: self._viewer_zoom_step(viewer, 1))
        viewer.bind("<Control-equal>", lambda _event: self._viewer_zoom_step(viewer, 1))
        viewer.bind("<Control-minus>", lambda _event: self._viewer_zoom_step(viewer, -1))
        viewer.bind("<Escape>", lambda _event: viewer.destroy())
        canvas.bind("<Configure>", lambda _event: self._on_viewer_resize(viewer))
        viewer.bind("<Left>", lambda _event: self._navigate_viewer_image(viewer, -1))
        viewer.bind("<Right>", lambda _event: self._navigate_viewer_image(viewer, 1))

    def _viewer_mousewheel(self, viewer: tk.Toplevel, event, horizontal: bool = False) -> str:
        if event.state & 0x0004:
            self._viewer_zoom_wheel(viewer, event)
            return "break"
        if event.state & 0x0001:
            horizontal = True
        delta = event.delta if event.delta else 120
        units = -1 if delta > 0 else 1
        units *= max(1, abs(delta) // 120)
        self._viewer_scroll_units(viewer, units * 3, horizontal)
        return "break"

    def _viewer_scroll_units(self, viewer: tk.Toplevel, units: int, horizontal: bool) -> str:
        if horizontal:
            viewer.canvas.xview_scroll(units, "units")
        else:
            viewer.canvas.yview_scroll(units, "units")
        return "break"

    def _viewer_zoom_wheel(self, viewer: tk.Toplevel, event) -> str:
        self._viewer_zoom_step(viewer, 1 if event.delta > 0 else -1)
        return "break"

    def _viewer_zoom_step(self, viewer: tk.Toplevel, direction: int) -> None:
        if direction > 0:
            viewer.zoom_factor = min(10.0, viewer.zoom_factor * 1.15)
        else:
            viewer.zoom_factor = max(0.1, viewer.zoom_factor / 1.15)
        self._render_viewer_image(viewer)

    def _on_viewer_resize(self, viewer: tk.Toplevel) -> None:
        if hasattr(viewer, "canvas") and hasattr(viewer, "zoom_factor"):
            self._render_viewer_image(viewer)

    def _load_viewer_image(self, viewer: tk.Toplevel, path: Path) -> None:
        if not path.exists():
            return
        viewer.image_path = path
        
        # Update centered filename label
        if hasattr(viewer, "filename_label"):
            viewer.filename_label.configure(text=path.name)
            
        # Update window title
        viewer.title(path.name)

        # Update index
        try:
            viewer.current_index = viewer.all_files.index(path)
        except ValueError:
            viewer.all_files = self._image_files()
            try:
                viewer.current_index = viewer.all_files.index(path)
            except ValueError:
                viewer.current_index = 0

        # Render image
        self._render_viewer_image(viewer)

        # Update bottom metrics
        if hasattr(viewer, "metrics_label"):
            try:
                img = tk.PhotoImage(file=str(path))
                w = img.width()
                h = img.height()
                size_kb = path.stat().st_size / 1024
                viewer.metrics_label.configure(text=f"ⓘ  {w} x {h}  •  {size_kb:.1f} KB")
            except Exception:
                viewer.metrics_label.configure(text="ⓘ  Metrics unavailable")

        # Refresh filmstrip
        self._refresh_viewer_filmstrip(viewer)

    def _refresh_viewer_filmstrip(self, viewer: tk.Toplevel) -> None:
        if not hasattr(viewer, "filmstrip_canvas"):
            return
        canvas = viewer.filmstrip_canvas
        canvas.delete("all")
        viewer.viewer_thumbs = [] # Prevent garbage collection

        total_thumbs = 7
        half = total_thumbs // 2
        files_count = len(viewer.all_files)
        if files_count == 0:
            return

        start_idx = max(0, min(viewer.current_index - half, files_count - total_thumbs))
        end_idx = min(files_count, start_idx + total_thumbs)

        if end_idx - start_idx < total_thumbs:
            start_idx = max(0, end_idx - total_thumbs)

        x = 10
        thumb_size = 48
        for idx in range(start_idx, end_idx):
            f_path = viewer.all_files[idx]
            is_active = idx == viewer.current_index

            try:
                img = tk.PhotoImage(file=str(f_path))
                scale = max(1, img.width() // thumb_size, img.height() // thumb_size)
                img = img.subsample(scale)
                viewer.viewer_thumbs.append(img)

                tag = f"thumb_{idx}"
                border_color = ACCENT if is_active else "#2b3544"
                border_w = 2 if is_active else 1

                canvas.create_rectangle(x, 2, x + thumb_size, 2 + thumb_size, fill="#101620", outline=border_color, width=border_w, tags=(tag,))
                canvas.create_image(x + thumb_size // 2, 2 + thumb_size // 2, image=img, tags=(tag,))

                # Click navigation
                canvas.tag_bind(tag, "<Button-1>", lambda _e, p=f_path: self._load_viewer_image(viewer, p))
                canvas.tag_bind(tag, "<Enter>", lambda _e, t=tag: canvas.config(cursor="hand2"))
                canvas.tag_bind(tag, "<Leave>", lambda _e: canvas.config(cursor="fleur"))

                x += thumb_size + 10
            except Exception:
                continue

        # Centering elements
        canvas.update_idletasks()
        c_width = canvas.winfo_width() or 400
        content_width = x - 10
        offset = max(0, (c_width - content_width) // 2)
        if offset > 0:
            canvas.move("all", offset - 10, 0)

    def _navigate_viewer_image(self, viewer: tk.Toplevel, direction: int) -> None:
        if not viewer.all_files:
            return
        new_index = (viewer.current_index + direction) % len(viewer.all_files)
        self._load_viewer_image(viewer, viewer.all_files[new_index])

    def _open_output_folder(self) -> None:
        import os
        try:
            os.startfile(str(config.output_dir))
        except Exception as exc:
            self._notice(f"Could not open folder: {exc}", "bad")

    def _rotate_viewer_image(self, viewer: tk.Toplevel) -> None:
        self._notice("Rotation and editing options are fully active inside the Canvas tab.", "info")

    def _render_viewer_image(self, viewer: tk.Toplevel) -> None:
        path = viewer.image_path
        if not path.exists():
            viewer.destroy()
            return
        
        # 1. Load the image at the correct scale
        if getattr(viewer, "has_pil", False):
            try:
                from PIL import Image, ImageTk
                if not hasattr(viewer, "pil_image") or getattr(viewer, "pil_image_path", None) != path:
                    viewer.pil_image = Image.open(path)
                    viewer.pil_image_path = path
                
                w = int(viewer.pil_image.width * viewer.zoom_factor)
                h = int(viewer.pil_image.height * viewer.zoom_factor)
                w = max(1, w)
                h = max(1, h)
                
                # Smooth Bilinear scaling for buttery performance and gorgeous quality
                resized = viewer.pil_image.resize((w, h), Image.Resampling.BILINEAR)
                img = ImageTk.PhotoImage(resized)
                viewer.viewer_image = img
            except Exception:
                img = tk.PhotoImage(file=str(path))
                scale = max(1, int(round(viewer.zoom_factor)))
                img = img.zoom(scale, scale)
                viewer.viewer_image = img
        else:
            img = tk.PhotoImage(file=str(path))
            if viewer.zoom_factor >= 1.0:
                scale = max(1, int(round(viewer.zoom_factor)))
                img = img.zoom(scale, scale)
            else:
                factor = max(1, int(round(1.0 / viewer.zoom_factor)))
                img = img.subsample(factor, factor)
            viewer.viewer_image = img

        img = viewer.viewer_image
        canvas = viewer.canvas
        canvas.delete("all")

        # Update zoom percentage label
        if hasattr(viewer, "zoom_pct_label"):
            viewer.zoom_pct_label.configure(text=f"{int(round(viewer.zoom_factor * 100))}%")

        # Measure canvas dimensions
        canvas_w = canvas.winfo_width()
        canvas_h = canvas.winfo_height()
        if canvas_w <= 1:
            canvas_w = 1076
        if canvas_h <= 1:
            canvas_h = 580

        img_w = img.width()
        img_h = img.height()

        # Center image dynamically
        dx = max(0, (canvas_w - img_w) // 2)
        dy = max(0, (canvas_h - img_h) // 2)

        canvas.create_image(dx, dy, anchor="nw", image=img)

        # Configure scrollregion to match image or window viewport size
        scroll_w = max(canvas_w, img_w)
        scroll_h = max(canvas_h, img_h)
        canvas.configure(scrollregion=(0, 0, scroll_w, scroll_h))

        # Dynamically auto-hide or show scrollbars
        if hasattr(viewer, "xbar") and hasattr(viewer, "ybar"):
            if img_w <= canvas_w:
                viewer.xbar.grid_remove()
            else:
                viewer.xbar.grid(row=1, column=0, sticky="ew")

            if img_h <= canvas_h:
                viewer.ybar.grid_remove()
            else:
                viewer.ybar.grid(row=0, column=1, sticky="ns")

    def _delete_current_image(self) -> None:
        path = self._latest_image_path()
        if not path:
            self.status_label.configure(text="No generated image to delete.")
            return
        self._delete_image_path(path)

    def _delete_image_path(self, path: Path, viewer: tk.Toplevel | None = None) -> None:
        if not path.exists():
            return
        if not messagebox.askyesno("Delete image", f"Delete this generated image?\n\n{path.name}"):
            return
        try:
            path.unlink()
            if self.current_preview_path == path:
                self.current_preview_path = None
                self.preview_image = None
                self.preview_label.configure(image="", text="Image deleted")
            if viewer:
                viewer.destroy()
            self._refresh_gallery()
            self.status_label.configure(text=f"Deleted: {path.name}")
        except OSError as exc:
            messagebox.showerror("Delete failed", str(exc))

    @staticmethod
    def _format_seconds(seconds: float) -> str:
        total = int(seconds)
        return f"{total // 60:02d}:{total % 60:02d}"


def _set_windows_app_id() -> None:
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "LocalAI.Workstation.Desktop"
        )
    except Exception:
        pass


def main() -> None:
    _set_windows_app_id()
    Workstation().mainloop()


_LOCAL_AI_ICO = bytes(
    [
        0,
        0,
        1,
        0,
        1,
        0,
        16,
        16,
        0,
        0,
        1,
        0,
        32,
        0,
        168,
        4,
        0,
        0,
        22,
        0,
        0,
        0,
        40,
        0,
        0,
        0,
        16,
        0,
        0,
        0,
        32,
        0,
        0,
        0,
        1,
        0,
        32,
        0,
        0,
        0,
        0,
        0,
        0,
        4,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
    ]
    + [
        item
        for _y in range(16)
        for _x in range(16)
        for item in (
            (0xF4, 0xF7, 0xFB, 255)
            if _x in (0, 15) or _y in (0, 15)
            else (
                (0xF4, 0xF7, 0xFB, 255)
                if (
                    (4 <= _x <= 5 and 4 <= _y <= 12)
                    or (4 <= _x <= 8 and 11 <= _y <= 12)
                    or (10 <= _x <= 11 and 4 <= _y <= 12)
                    or (8 <= _x <= 13 and 4 <= _y <= 5)
                    or (8 <= _x <= 12 and 7 <= _y <= 8)
                    or (8 <= _x <= 13 and 11 <= _y <= 12)
                )
                else (0x27, 0x31, 0x42, 255)
            )
        )
    ]
    + [0] * 128
)


if __name__ == "__main__":
    main()
