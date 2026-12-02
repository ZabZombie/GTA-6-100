"""
Interactive Leonida Map & Pin Overlay Panel (Item #1) for GTA 6 True 100% Companion.
Supports:
  - Zoomable (mouse wheel & buttons) and click-drag pannable State of Leonida Atlas
  - Color-coded pins synced live with Last Completed Mission + Time of Day + Character/Category filters
  - Character tag letter badges on pins (J / L / B)
  - Nearest-Neighbor Sweep Route Optimizer overlay
  - Click-to-inspect side panel with direct Check/Uncheck, Edit Item, and Pin Reposition Mode
  - Load Custom Map Image (.png/.jpg) anytime
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from typing import Any, Callable

import customtkinter as ctk
from PIL import Image, ImageTk

from profile_manager import compute_sweep_route, get_resource_path
from themes import CHARACTER_BADGE_COLORS, CHARACTER_BADGE_COLORS_LIGHT, scale_font


PIN_COLORS = {
    "last_chance": ("#FF2E88", "#FFD166"),   # Pink fill, Gold halo
    "missable": ("#FF2E88", "#FFFFFF"),
    "waink": ("#00D9C0", "#0D1017"),
    "day": ("#FFB020", "#0D1017"),
    "evening": ("#FF7A45", "#FFFFFF"),
    "night": ("#818CF8", "#FFFFFF"),
    "late_night": ("#B47BFF", "#FFFFFF"),
    "story": ("#38BDF8", "#0D1017"),
    "anytime": ("#64748B", "#FFFFFF"),
    "done": ("#1E8E5A", "#A7F3D0"),
}


class LeonidaMapPanel(ctk.CTkFrame):
    def __init__(
        self,
        parent: Any,
        theme: dict[str, Any],
        font_scale: str,
        custom_map_path: str,
        on_toggle_check: Callable[[str, bool], None],
        on_edit_item: Callable[[dict[str, Any]], None],
        on_move_pin: Callable[[str, float, float], None],
        on_change_custom_map: Callable[[str], None],
    ):
        super().__init__(parent, fg_color=theme["bg_dark"])
        self.theme = theme
        self.font_scale = font_scale
        self.custom_map_path = custom_map_path
        self.on_toggle_check = on_toggle_check
        self.on_edit_item = on_edit_item
        self.on_move_pin = on_move_pin
        self.on_change_custom_map = on_change_custom_map

        # State
        self._items: list[dict[str, Any]] = []
        self._checked: dict[str, bool] = {}
        self._stage: int = 0
        self._selected_id: str | None = None
        self._reposition_mode: bool = False

        # Map transform state
        self._base_img: Image.Image = self._load_map_image(custom_map_path)
        self._tk_img: ImageTk.PhotoImage | None = None
        self._zoom: float = 0.65
        self._pan_x: float = 0.0
        self._pan_y: float = 0.0
        self._drag_start: tuple[int, int] | None = None
        self._pin_screen_coords: list[tuple[float, float, dict[str, Any]]] = []

        self.show_done_var = tk.BooleanVar(value=True)
        self.show_route_var = tk.BooleanVar(value=False)
        self.show_labels_var = tk.BooleanVar(value=False)

        self._build_ui()

    def _fs(self, px: int) -> int:
        return scale_font(px, self.font_scale)

    def _load_map_image(self, custom_path: str) -> Image.Image:
        if custom_path and Path(custom_path).exists():
            try:
                return Image.open(custom_path).convert("RGB")
            except Exception:
                pass
        default_path = get_resource_path("leonida_map.png")
        if default_path.exists():
            return Image.open(default_path).convert("RGB")
        # Emergency fallback solid canvas
        return Image.new("RGB", (1600, 1200), (14, 24, 38))

    def reload_map_image(self, custom_path: str) -> None:
        self.custom_map_path = custom_path
        self._base_img = self._load_map_image(custom_path)
        self.fit_to_view()

    def apply_theme(self, theme: dict[str, Any], font_scale: str) -> None:
        self.theme = theme
        self.font_scale = font_scale
        self.configure(fg_color=theme["bg_dark"])
        self.toolbar.configure(fg_color=theme["bg_panel"], border_color=theme["border_subtle"])
        self.inspector.configure(fg_color=theme["bg_panel"], border_color=theme["border_subtle"])
        self._render_inspector()
        self.redraw_canvas()

    def _build_ui(self) -> None:
        t = self.theme
        # Top Map Toolbar
        self.toolbar = ctk.CTkFrame(self, fg_color=t["bg_panel"], corner_radius=8, border_width=1, border_color=t["border_subtle"])
        self.toolbar.pack(fill="x", padx=6, pady=(6, 6))

        tb = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        tb.pack(fill="x", padx=10, pady=7)

        ctk.CTkLabel(
            tb,
            text="LEONIDA INTERACTIVE MAP",
            font=ctk.CTkFont(size=self._fs(13), weight="bold"),
            text_color=t["accent_teal"],
        ).pack(side="left", padx=(0, 12))

        ctk.CTkButton(tb, text="＋", width=32, height=26, fg_color=t["btn_neutral"], command=lambda: self.zoom_by(1.25)).pack(side="left", padx=2)
        ctk.CTkButton(tb, text="−", width=32, height=26, fg_color=t["btn_neutral"], command=lambda: self.zoom_by(0.80)).pack(side="left", padx=2)
        ctk.CTkButton(tb, text="Fit Map", width=68, height=26, fg_color=t["btn_neutral"], font=ctk.CTkFont(size=self._fs(11)), command=self.fit_to_view).pack(side="left", padx=(2, 12))

        ctk.CTkCheckBox(
            tb, text="Show Sweep Route", variable=self.show_route_var, command=self.redraw_canvas,
            checkbox_width=16, checkbox_height=16, fg_color=t["accent_teal"], font=ctk.CTkFont(size=self._fs(11), weight="bold"),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkCheckBox(
            tb, text="Show Done Pins", variable=self.show_done_var, command=self.redraw_canvas,
            checkbox_width=16, checkbox_height=16, fg_color=t["accent_green"], font=ctk.CTkFont(size=self._fs(11)),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkCheckBox(
            tb, text="Pin Titles", variable=self.show_labels_var, command=self.redraw_canvas,
            checkbox_width=16, checkbox_height=16, fg_color=t["accent_amber"], font=ctk.CTkFont(size=self._fs(11)),
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            tb, text="Load Custom Map...", width=132, height=26,
            fg_color="#3B234A", hover_color=t["accent_pink"],
            font=ctk.CTkFont(size=self._fs(11), weight="bold"),
            command=self._choose_custom_map,
        ).pack(side="right", padx=(6, 0))

        self.map_count_label = ctk.CTkLabel(tb, text="", font=ctk.CTkFont(size=self._fs(11), weight="bold"), text_color=t["text_secondary"])
        self.map_count_label.pack(side="right", padx=8)

        # Split Body: Left Map Canvas + Right Pin Inspector
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=6, pady=(0, 6))

        canvas_wrap = ctk.CTkFrame(body, fg_color="#08121E", corner_radius=8, border_width=1, border_color=t["border_subtle"])
        canvas_wrap.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self.canvas = tk.Canvas(canvas_wrap, bg="#08121E", highlightthickness=0, cursor="hand2")
        self.canvas.pack(fill="both", expand=True, padx=2, pady=2)

        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_down)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_up)
        self.canvas.bind("<Motion>", self._on_mouse_move)

        # Right Inspector Sidebar
        self.inspector = ctk.CTkScrollableFrame(
            body, width=335, fg_color=t["bg_panel"], corner_radius=8, border_width=1, border_color=t["border_subtle"]
        )
        self.inspector.pack(side="right", fill="y")

        # Legend Bar under Map
        legend = ctk.CTkFrame(self, fg_color=t["bg_panel"], corner_radius=6)
        legend.pack(fill="x", padx=6, pady=(0, 4))
        legend_items = [
            ("● Last Chance", "#FF2E88"),
            ("● Missable", "#FF69B4"),
            ("● WAiNK/Social", "#00D9C0"),
            ("● Day", "#FFB020"),
            ("● Evening", "#FF7A45"),
            ("● Night/12-3AM", "#9EA8FF"),
            ("● Story", "#38BDF8"),
            ("● Done", "#2ECC71"),
            ("   Badges: [J]=Jason  [L]=Lucia  [B]=Both Together   |   Scroll=Zoom  Drag=Pan  Click Pin=Inspect", t["text_secondary"]),
        ]
        for txt, col in legend_items:
            ctk.CTkLabel(legend, text=txt, font=ctk.CTkFont(size=10, weight="bold"), text_color=col).pack(side="left", padx=6, pady=4)

        self._initial_fit_done = False

    def set_data(self, items: list[dict[str, Any]], checked_items: dict[str, bool], current_stage: int) -> None:
        self._items = items
        self._checked = checked_items
        self._stage = current_stage
        # Keep selection if still present
        if self._selected_id and not any(it["id"] == self._selected_id for it in items):
            self._selected_id = None
            self._reposition_mode = False
        self.redraw_canvas()
        self._render_inspector()

    def _choose_custom_map(self) -> None:
        fp = filedialog.askopenfilename(
            title="Load Custom Leonida Map Image",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.webp *.bmp"), ("All Files", "*.*")],
        )
        if fp:
            self.on_change_custom_map(fp)

    def _on_canvas_resize(self, _event: Any) -> None:
        if not self._initial_fit_done and self.canvas.winfo_width() > 60:
            self._initial_fit_done = True
            self.fit_to_view()
        else:
            self.redraw_canvas()

    def fit_to_view(self) -> None:
        cw = max(100, self.canvas.winfo_width())
        ch = max(100, self.canvas.winfo_height())
        iw, ih = self._base_img.size
        self._zoom = min(cw / iw, ch / ih) * 0.98
        self._pan_x = (cw - iw * self._zoom) / 2.0
        self._pan_y = (ch - ih * self._zoom) / 2.0
        self.redraw_canvas()

    def zoom_by(self, factor: float, pivot_x: float | None = None, pivot_y: float | None = None) -> None:
        old_z = self._zoom
        new_z = max(0.35, min(3.2, old_z * factor))
        if abs(new_z - old_z) < 1e-4:
            return
        if pivot_x is None:
            pivot_x = self.canvas.winfo_width() / 2.0
        if pivot_y is None:
            pivot_y = self.canvas.winfo_height() / 2.0
        self._pan_x = pivot_x - (pivot_x - self._pan_x) * (new_z / old_z)
        self._pan_y = pivot_y - (pivot_y - self._pan_y) * (new_z / old_z)
        self._zoom = new_z
        self.redraw_canvas()

    def _on_mousewheel(self, event: Any) -> None:
        factor = 1.15 if event.delta > 0 else 0.87
        self.zoom_by(factor, event.x, event.y)

    def _norm_to_screen(self, nx: float, ny: float) -> tuple[float, float]:
        iw, ih = self._base_img.size
        return self._pan_x + nx * iw * self._zoom, self._pan_y + ny * ih * self._zoom

    def _screen_to_norm(self, sx: float, sy: float) -> tuple[float, float]:
        iw, ih = self._base_img.size
        nx = (sx - self._pan_x) / (iw * self._zoom)
        ny = (sy - self._pan_y) / (ih * self._zoom)
        return max(0.01, min(0.99, nx)), max(0.01, min(0.99, ny))

    def _pin_style(self, it: dict[str, Any]) -> tuple[str, str, int]:
        if self._checked.get(it["id"], False):
            return PIN_COLORS["done"][0], PIN_COLORS["done"][1], 7
        if it["is_missable"] and it["end_stage"] == self._stage:
            return PIN_COLORS["last_chance"][0], PIN_COLORS["last_chance"][1], 11
        if it["is_missable"]:
            return PIN_COLORS["missable"][0], PIN_COLORS["missable"][1], 9
        if it["category"] in ("WAiNK", "Social Media"):
            return PIN_COLORS["waink"][0], PIN_COLORS["waink"][1], 8
        tod = it["time_of_day"]
        if tod == "Day":
            return PIN_COLORS["day"][0], PIN_COLORS["day"][1], 8
        if tod == "Evening":
            return PIN_COLORS["evening"][0], PIN_COLORS["evening"][1], 9
        if tod == "Night":
            return PIN_COLORS["night"][0], PIN_COLORS["night"][1], 8
        if tod == "Late Night (12–3 AM)":
            return PIN_COLORS["late_night"][0], PIN_COLORS["late_night"][1], 9
        if tod == "Story":
            return PIN_COLORS["story"][0], PIN_COLORS["story"][1], 8
        return PIN_COLORS["anytime"][0], PIN_COLORS["anytime"][1], 7

    def redraw_canvas(self) -> None:
        self.canvas.delete("all")
        iw, ih = self._base_img.size
        rw = max(16, int(iw * self._zoom))
        rh = max(16, int(ih * self._zoom))
        resized = self._base_img.resize((rw, rh), Image.Resampling.BILINEAR)
        self._tk_img = ImageTk.PhotoImage(resized)
        self.canvas.create_image(self._pan_x, self._pan_y, image=self._tk_img, anchor="nw")

        visible_items = [
            it for it in self._items
            if self.show_done_var.get() or not self._checked.get(it["id"], False)
        ]

        # Optional Sweep Route Overlay
        if self.show_route_var.get():
            route = compute_sweep_route(visible_items, self._checked, self._stage)
            if len(route) >= 2:
                pts: list[float] = []
                for it in route:
                    sx, sy = self._norm_to_screen(float(it.get("map_x", 0.5)), float(it.get("map_y", 0.5)))
                    pts.extend([sx, sy])
                self.canvas.create_line(*pts, fill="#00F5D4", width=2.5, dash=(8, 5))
                for step_idx, it in enumerate(route, start=1):
                    sx, sy = self._norm_to_screen(float(it.get("map_x", 0.5)), float(it.get("map_y", 0.5)))
                    self.canvas.create_oval(sx + 6, sy - 16, sx + 22, sy, fill="#00D9C0", outline="#0D1017", width=1)
                    self.canvas.create_text(sx + 14, sy - 8, text=str(step_idx), fill="#0D1017", font=("Segoe UI", 8, "bold"))

        # Draw Pins
        self._pin_screen_coords = []
        show_labels = bool(self.show_labels_var.get())
        for it in visible_items:
            sx, sy = self._norm_to_screen(float(it.get("map_x", 0.5)), float(it.get("map_y", 0.5)))
            fill, outline, r = self._pin_style(it)
            is_sel = it["id"] == self._selected_id
            is_lc = it["is_missable"] and it["end_stage"] == self._stage and not self._checked.get(it["id"], False)

            if is_sel:
                self.canvas.create_oval(sx - r - 6, sy - r - 6, sx + r + 6, sy + r + 6, outline="#FFFFFF", width=3)
            elif is_lc:
                self.canvas.create_oval(sx - r - 4, sy - r - 4, sx + r + 4, sy + r + 4, outline="#FFD166", width=2)

            self.canvas.create_oval(sx - r, sy - r, sx + r, sy + r, fill=fill, outline=outline, width=2)

            # Inner marker: Checkmark if done, else J/L/B if character-tagged
            if self._checked.get(it["id"], False):
                self.canvas.create_text(sx, sy, text="✓", fill="#FFFFFF", font=("Segoe UI", 9, "bold"))
            else:
                ctag = it.get("character_tag", "")
                glyph = ""
                if ctag.startswith("Jason"):
                    glyph = "J"
                elif ctag.startswith("Lucia"):
                    glyph = "L"
                elif ctag == "Both Together":
                    glyph = "B"
                if glyph:
                    self.canvas.create_text(sx, sy, text=glyph, fill=outline, font=("Segoe UI", 8, "bold"))

            if show_labels:
                short = it["title"][:28] + ("…" if len(it["title"]) > 28 else "")
                self.canvas.create_text(sx + 1, sy + r + 10, text=short, fill="#000000", font=("Segoe UI", 8, "bold"))
                self.canvas.create_text(sx, sy + r + 9, text=short, fill="#FFFFFF", font=("Segoe UI", 8, "bold"))

            self._pin_screen_coords.append((sx, sy, it))

        done_cnt = sum(1 for it in self._items if self._checked.get(it["id"], False))
        mode_txt = "  |  [CLICK MAP TO PLACE PIN!]" if self._reposition_mode else ""
        self.map_count_label.configure(text=f"Pins: {len(visible_items)} shown ({done_cnt}/{len(self._items)} done){mode_txt}")

    def _find_pin_at(self, x: float, y: float, radius: float = 15.0) -> dict[str, Any] | None:
        best = None
        best_dist = radius
        for sx, sy, it in reversed(self._pin_screen_coords):
            d = ((sx - x) ** 2 + (sy - y) ** 2) ** 0.5
            if d <= best_dist:
                best_dist = d
                best = it
        return best

    def _on_mouse_down(self, event: Any) -> None:
        self._drag_start = (event.x, event.y)
        self._drag_moved = False

    def _on_mouse_drag(self, event: Any) -> None:
        if self._drag_start is None:
            return
        dx = event.x - self._drag_start[0]
        dy = event.y - self._drag_start[1]
        if abs(dx) > 3 or abs(dy) > 3:
            self._drag_moved = True
        if self._drag_moved and not self._reposition_mode:
            self._pan_x += dx
            self._pan_y += dy
            self._drag_start = (event.x, event.y)
            self.redraw_canvas()

    def _on_mouse_up(self, event: Any) -> None:
        was_drag = getattr(self, "_drag_moved", False)
        self._drag_start = None
        if was_drag:
            return

        # Reposition Pin Mode: click anywhere to move selected pin!
        if self._reposition_mode and self._selected_id:
            nx, ny = self._screen_to_norm(event.x, event.y)
            self._reposition_mode = False
            self.canvas.configure(cursor="hand2")
            self.on_move_pin(self._selected_id, nx, ny)
            return

        hit = self._find_pin_at(event.x, event.y)
        if hit:
            self._selected_id = hit["id"]
            self.redraw_canvas()
            self._render_inspector()

    def _on_mouse_move(self, event: Any) -> None:
        self.canvas.delete("hover_tip")
        if self._reposition_mode:
            return
        hit = self._find_pin_at(event.x, event.y)
        if not hit:
            return
        ctag = f" • {hit['character_tag']}" if hit.get("character_tag") else ""
        mtag = " [MISSABLE]" if hit["is_missable"] else ""
        label = f"{hit['title']}{mtag}\n{hit['region']} • {hit['time_of_day']}{ctag}"
        tx = min(event.x + 16, max(10, self.canvas.winfo_width() - 260))
        ty = max(16, event.y - 38)
        tid = self.canvas.create_text(tx, ty, text=label, anchor="nw", fill="#FFFFFF", font=("Segoe UI", 9, "bold"), tags="hover_tip")
        bbox = self.canvas.bbox(tid)
        if bbox:
            pad = 5
            rid = self.canvas.create_rectangle(
                bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad,
                fill="#111827", outline="#FF2E88" if hit["is_missable"] else "#00D9C0", width=1, tags="hover_tip"
            )
            self.canvas.tag_lower(rid, tid)

    def _toggle_reposition(self) -> None:
        if not self._selected_id:
            return
        self._reposition_mode = not self._reposition_mode
        self.canvas.configure(cursor="crosshair" if self._reposition_mode else "hand2")
        self.redraw_canvas()
        self._render_inspector()

    def _render_inspector(self) -> None:
        for child in self.inspector.winfo_children():
            child.destroy()

        t = self.theme
        sel = next((it for it in self._items if it["id"] == self._selected_id), None)

        if sel is None:
            ctk.CTkLabel(
                self.inspector,
                text="PIN INSPECTOR",
                font=ctk.CTkFont(size=self._fs(14), weight="bold"),
                text_color=t["accent_pink"],
            ).pack(anchor="w", padx=10, pady=(10, 6))
            ctk.CTkLabel(
                self.inspector,
                text=(
                    "Click any pin on the Leonida map to view full details, "
                    "dual-lens Professional/Psycho outcomes, character notes, "
                    "and check it off directly.\n\n"
                    "• Synced live with your Mission & Time-of-Day dropdowns.\n"
                    "• Toggle 'Show Sweep Route' for a clean nearest-neighbor path.\n"
                    "• Use 'Move Pin on Map' to customize coordinates for any custom map image!"
                ),
                font=ctk.CTkFont(size=self._fs(12)),
                text_color=t["text_secondary"],
                wraplength=295,
                justify="left",
            ).pack(anchor="w", padx=10, pady=6)
            return

        is_done = bool(self._checked.get(sel["id"], False))
        ctk.CTkLabel(
            self.inspector,
            text=sel["title"],
            font=ctk.CTkFont(size=self._fs(14), weight="bold"),
            text_color=t["accent_green"] if is_done else t["text_primary"],
            wraplength=295,
            justify="left",
        ).pack(anchor="w", padx=10, pady=(10, 4))

        # Status & Check Button
        ctk.CTkButton(
            self.inspector,
            text="✓ Completed (Click to Uncheck)" if is_done else "☐ Mark as Completed",
            height=34,
            fg_color=t["accent_green"] if is_done else t["accent_pink"],
            hover_color="#239B56" if is_done else "#D92373",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=self._fs(12), weight="bold"),
            command=lambda iid=sel["id"], d=is_done: self.on_toggle_check(iid, not d),
        ).pack(fill="x", padx=10, pady=(4, 8))

        # Metadata pills
        meta = f"Region: {sel['region']}\nTime of Day: {sel['time_of_day']}\nCategory: {sel['category']}"
        if sel["is_missable"]:
            meta += f"\nMISSABLE — Cutoff: {sel.get('cutoff_text') or 'Chapter Cutoff'}"
        if sel.get("reward"):
            meta += f"\nReward: {sel['reward']}"
        ctk.CTkLabel(
            self.inspector,
            text=meta,
            font=ctk.CTkFont(size=self._fs(11), weight="bold"),
            text_color=t["cutoff_text"] if sel["is_missable"] else t["accent_teal"],
            wraplength=295,
            justify="left",
        ).pack(anchor="w", padx=10, pady=(0, 6))

        # Character tag highlight
        if sel.get("character_tag"):
            c_map = CHARACTER_BADGE_COLORS_LIGHT if t["appearance"] == "light" else CHARACTER_BADGE_COLORS
            cbg, cfg = c_map.get(sel["character_tag"], (t["bg_elevated"], t["text_primary"]))
            cbox = ctk.CTkFrame(self.inspector, fg_color=cbg, corner_radius=6)
            cbox.pack(fill="x", padx=10, pady=(0, 6))
            ctk.CTkLabel(
                cbox,
                text=f"★ {sel['character_tag'].upper()}",
                font=ctk.CTkFont(size=self._fs(11), weight="bold"),
                text_color=cfg,
            ).pack(anchor="w", padx=8, pady=(4, 1))
            if sel.get("character_note"):
                ctk.CTkLabel(
                    cbox,
                    text=sel["character_note"],
                    font=ctk.CTkFont(size=self._fs(10)),
                    text_color=cfg,
                    wraplength=280,
                    justify="left",
                ).pack(anchor="w", padx=8, pady=(0, 5))

        if sel.get("description"):
            ctk.CTkLabel(
                self.inspector,
                text=sel["description"],
                font=ctk.CTkFont(size=self._fs(11)),
                text_color=t["text_body"],
                wraplength=295,
                justify="left",
            ).pack(anchor="w", padx=10, pady=(0, 6))

        if sel.get("pro_outcome"):
            ctk.CTkLabel(
                self.inspector,
                text=f"Professional: {sel['pro_outcome']}",
                font=ctk.CTkFont(size=self._fs(11)),
                text_color=t["pro_text"],
                wraplength=295,
                justify="left",
            ).pack(anchor="w", padx=10, pady=(0, 4))

        if sel.get("psycho_outcome"):
            pr = int(sel.get("psycho_rating", 0))
            r_str = f" ({pr}/5)" if pr else ""
            ctk.CTkLabel(
                self.inspector,
                text=f"Psycho{r_str}: {sel['psycho_outcome']}",
                font=ctk.CTkFont(size=self._fs(11)),
                text_color=t["psycho_text"],
                wraplength=295,
                justify="left",
            ).pack(anchor="w", padx=10, pady=(0, 8))

        # Action Buttons: Edit & Move Pin
        btn_row = ctk.CTkFrame(self.inspector, fg_color="transparent")
        btn_row.pack(fill="x", padx=10, pady=(6, 10))
        ctk.CTkButton(
            btn_row,
            text="Edit Item",
            width=110,
            height=28,
            fg_color=t["btn_neutral"],
            hover_color=t["btn_neutral_hover"],
            font=ctk.CTkFont(size=self._fs(11), weight="bold"),
            command=lambda item_obj=sel: self.on_edit_item(item_obj),
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_row,
            text="Cancel Move" if self._reposition_mode else "Move Pin on Map",
            height=28,
            fg_color=t["accent_amber"] if self._reposition_mode else t["btn_neutral"],
            text_color="#000000" if self._reposition_mode else t["text_primary"],
            font=ctk.CTkFont(size=self._fs(11), weight="bold"),
            command=self._toggle_reposition,
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            self.inspector,
            text=f"Coords: ({sel.get('map_x', 0.5):.3f}, {sel.get('map_y', 0.5):.3f})",
            font=ctk.CTkFont(size=10),
            text_color=t["text_muted"],
        ).pack(anchor="w", padx=10, pady=(0, 8))
