"""
Modal Dialogs for GTA 6 True 100% Companion (v2.0):
  - ItemEditorDialog: Add or edit any checklist/database item (with Character Tags & Map Coords)
  - SettingsDialog: Theme Presets, Font Scaling, Audio Chimes & Custom Map Image
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from typing import Any, Callable

import customtkinter as ctk

from map_generator import REGION_ANCHORS, assign_pin_coords
from profile_manager import make_custom_item_id
from themes import FONT_SCALE_OPTIONS, THEME_NAMES, scale_font


CATEGORIES = [
    "Missable",
    "Encounter",
    "Non-Key Encounter",
    "WAiNK",
    "Social Media",
    "Story / Mission",
    "Finale",
    "Official 35-Item",
]

ITEM_TIME_VALUES = [
    "Anytime",
    "Day",
    "Evening",
    "Night",
    "Late Night (12–3 AM)",
    "Story",
]

ITEM_CHARACTER_VALUES = [
    "Any",
    "Jason Only",
    "Lucia Only",
    "Jason Preferred",
    "Lucia Preferred",
    "Both Together",
]


class ItemEditorDialog(ctk.CTkToplevel):
    """In-app Database Editor modal to create new entries or edit existing items."""

    def __init__(
        self,
        parent: Any,
        db: dict[str, Any],
        theme: dict[str, Any],
        font_scale: str,
        on_save: Callable[[dict[str, Any], str], None],
        on_delete: Callable[[str], None] | None = None,
        existing_item: dict[str, Any] | None = None,
        default_stage: int = 0,
    ):
        super().__init__(parent)
        self.db = db
        self.theme = theme
        self.font_scale = font_scale
        self.on_save = on_save
        self.on_delete = on_delete
        self.existing = existing_item

        is_edit = existing_item is not None
        self.title("Edit Database Item" if is_edit else "Add New Database Item")
        self.geometry("760x760")
        self.minsize(640, 620)
        self.configure(fg_color=theme["bg_dark"])
        self.transient(parent)
        self.grab_set()

        def fs(px: int) -> int:
            return scale_font(px, font_scale)

        scroll = ctk.CTkScrollableFrame(self, fg_color=theme["bg_panel"])
        scroll.pack(fill="both", expand=True, padx=14, pady=(12, 8))

        ctk.CTkLabel(
            scroll,
            text="EDIT DATABASE ENTRY" if is_edit else "ADD NEW GTA 6 TRACKER ENTRY",
            font=ctk.CTkFont(size=fs(16), weight="bold"),
            text_color=theme["accent_pink"],
        ).pack(anchor="w", padx=10, pady=(8, 2))
        ctk.CTkLabel(
            scroll,
            text="Edits save automatically to gta6_database.json beside GTA 6 100.exe without affecting your profile checkmarks.",
            font=ctk.CTkFont(size=fs(11)),
            text_color=theme["text_secondary"],
        ).pack(anchor="w", padx=10, pady=(0, 10))

        # Helpers
        def add_label(parent_f: Any, text: str) -> None:
            ctk.CTkLabel(
                parent_f, text=text, font=ctk.CTkFont(size=fs(11), weight="bold"), text_color=theme["text_secondary"]
            ).pack(anchor="w", pady=(6, 2))

        # Title
        add_label(scroll, "Item Title *")
        self.title_var = tk.StringVar(value=existing_item["title"] if is_edit else "")
        ctk.CTkEntry(scroll, textvariable=self.title_var, height=34, fg_color=theme["bg_card"], border_color=theme["border_subtle"]).pack(fill="x", padx=10)

        # Row: Category, Region, Time of Day
        row_a = ctk.CTkFrame(scroll, fg_color="transparent")
        row_a.pack(fill="x", padx=10, pady=4)

        col1 = ctk.CTkFrame(row_a, fg_color="transparent")
        col1.pack(side="left", fill="x", expand=True, padx=(0, 8))
        add_label(col1, "Category")
        self.cat_var = tk.StringVar(value=existing_item["category"] if is_edit else "Missable")
        ctk.CTkOptionMenu(col1, variable=self.cat_var, values=CATEGORIES, fg_color=theme["bg_card"], button_color=theme["btn_neutral"]).pack(fill="x")

        col2 = ctk.CTkFrame(row_a, fg_color="transparent")
        col2.pack(side="left", fill="x", expand=True, padx=(0, 8))
        add_label(col2, "Region")
        all_regions = sorted(set(REGION_ANCHORS.keys()) | {it["region"] for it in db["checklist_items"]})
        self.region_var = tk.StringVar(value=existing_item["region"] if is_edit else "Key Lento")
        ctk.CTkComboBox(col2, variable=self.region_var, values=all_regions, fg_color=theme["bg_card"], button_color=theme["btn_neutral"]).pack(fill="x")

        col3 = ctk.CTkFrame(row_a, fg_color="transparent")
        col3.pack(side="left", fill="x", expand=True)
        add_label(col3, "Time of Day")
        self.time_var = tk.StringVar(value=existing_item["time_of_day"] if is_edit else "Anytime")
        ctk.CTkOptionMenu(col3, variable=self.time_var, values=ITEM_TIME_VALUES, fg_color=theme["bg_card"], button_color=theme["btn_neutral"]).pack(fill="x")

        # Row: Start Mission Stage & End Mission Stage (Cutoff)
        mission_choices = [f"{m['stage']}: {m['mission_name']} (Ch. {m['chapter_num']})" for m in db["missions"]]
        s_idx = existing_item["start_stage"] if is_edit else default_stage
        e_idx = existing_item["end_stage"] if is_edit else len(db["missions"]) - 1

        row_b = ctk.CTkFrame(scroll, fg_color="transparent")
        row_b.pack(fill="x", padx=10, pady=4)

        b1 = ctk.CTkFrame(row_b, fg_color="transparent")
        b1.pack(side="left", fill="x", expand=True, padx=(0, 8))
        add_label(b1, "Available Starting After Mission")
        self.start_var = tk.StringVar(value=mission_choices[min(s_idx, len(mission_choices) - 1)])
        ctk.CTkOptionMenu(b1, variable=self.start_var, values=mission_choices, fg_color=theme["bg_card"], button_color=theme["btn_neutral"]).pack(fill="x")

        b2 = ctk.CTkFrame(row_b, fg_color="transparent")
        b2.pack(side="left", fill="x", expand=True)
        add_label(b2, "Available Through (Last Valid Stage)")
        self.end_var = tk.StringVar(value=mission_choices[min(e_idx, len(mission_choices) - 1)])
        ctk.CTkOptionMenu(b2, variable=self.end_var, values=mission_choices, fg_color=theme["bg_card"], button_color=theme["btn_neutral"]).pack(fill="x")

        # Row: Missable checkbox + Cutoff text
        row_c = ctk.CTkFrame(scroll, fg_color="transparent")
        row_c.pack(fill="x", padx=10, pady=4)
        self.missable_var = tk.BooleanVar(value=bool(existing_item["is_missable"]) if is_edit else False)
        ctk.CTkCheckBox(
            row_c, text="Missable Item", variable=self.missable_var,
            fg_color=theme["accent_pink"], font=ctk.CTkFont(size=fs(12), weight="bold"),
        ).pack(side="left", padx=(0, 12), pady=(18, 0))

        c2 = ctk.CTkFrame(row_c, fg_color="transparent")
        c2.pack(side="left", fill="x", expand=True)
        add_label(c2, "Cutoff Warning Text (e.g. Before Coming Home)")
        self.cutoff_var = tk.StringVar(value=existing_item.get("cutoff_text", "") if is_edit else "")
        ctk.CTkEntry(c2, textvariable=self.cutoff_var, height=30, fg_color=theme["bg_card"], border_color=theme["border_subtle"]).pack(fill="x")

        # Row: Character Tag + Character Note (Jason Only / Lucia Only / Preferred / Both)
        row_ch = ctk.CTkFrame(scroll, fg_color="transparent")
        row_ch.pack(fill="x", padx=10, pady=4)

        ch1 = ctk.CTkFrame(row_ch, fg_color="transparent")
        ch1.pack(side="left", padx=(0, 10))
        add_label(ch1, "Protagonist Tag")
        cur_ctag = (existing_item.get("character_tag") or "Any") if is_edit else "Any"
        if cur_ctag not in ITEM_CHARACTER_VALUES:
            cur_ctag = "Any"
        self.char_tag_var = tk.StringVar(value=cur_ctag)
        ctk.CTkOptionMenu(ch1, variable=self.char_tag_var, values=ITEM_CHARACTER_VALUES, width=165, fg_color=theme["bg_card"], button_color=theme["btn_neutral"]).pack()

        ch2 = ctk.CTkFrame(row_ch, fg_color="transparent")
        ch2.pack(side="left", fill="x", expand=True)
        add_label(ch2, "Character Dialogue / Reward Note")
        self.char_note_var = tk.StringVar(value=existing_item.get("character_note", "") if is_edit else "")
        ctk.CTkEntry(ch2, textvariable=self.char_note_var, height=30, fg_color=theme["bg_card"], border_color=theme["border_subtle"]).pack(fill="x")

        # Description
        add_label(scroll, "Location & Description")
        self.desc_box = ctk.CTkTextbox(scroll, height=66, fg_color=theme["bg_card"], border_width=1, border_color=theme["border_subtle"])
        self.desc_box.pack(fill="x", padx=10)
        if is_edit and existing_item.get("description"):
            self.desc_box.insert("1.0", existing_item["description"])

        # Pro & Psycho Outcomes
        add_label(scroll, "Professional Outcome (Clean Run)")
        self.pro_var = tk.StringVar(value=existing_item.get("pro_outcome", "") if is_edit else "")
        ctk.CTkEntry(scroll, textvariable=self.pro_var, height=30, fg_color=theme["bg_card"], border_color=theme["border_subtle"]).pack(fill="x", padx=10)

        row_psy = ctk.CTkFrame(scroll, fg_color="transparent")
        row_psy.pack(fill="x", padx=10, pady=4)
        p1 = ctk.CTkFrame(row_psy, fg_color="transparent")
        p1.pack(side="left", padx=(0, 10))
        add_label(p1, "Psycho Rating")
        pr_choices = ["0 (N/A)", "1 / 5", "2 / 5", "3 / 5", "4 / 5", "5 / 5"]
        pr_init = int(existing_item.get("psycho_rating", 0)) if is_edit else 0
        self.psycho_rating_var = tk.StringVar(value=pr_choices[max(0, min(5, pr_init))])
        ctk.CTkOptionMenu(p1, variable=self.psycho_rating_var, values=pr_choices, width=110, fg_color=theme["bg_card"], button_color=theme["btn_neutral"]).pack()

        p2 = ctk.CTkFrame(row_psy, fg_color="transparent")
        p2.pack(side="left", fill="x", expand=True)
        add_label(p2, "Psycho Outcome")
        self.psycho_var = tk.StringVar(value=existing_item.get("psycho_outcome", "") if is_edit else "")
        ctk.CTkEntry(p2, textvariable=self.psycho_var, height=30, fg_color=theme["bg_card"], border_color=theme["border_subtle"]).pack(fill="x")

        # Reward, Progress Max, Map X/Y
        row_d = ctk.CTkFrame(scroll, fg_color="transparent")
        row_d.pack(fill="x", padx=10, pady=4)

        d1 = ctk.CTkFrame(row_d, fg_color="transparent")
        d1.pack(side="left", fill="x", expand=True, padx=(0, 8))
        add_label(d1, "Reward / Unlock Highlight")
        self.reward_var = tk.StringVar(value=existing_item.get("reward", "") if is_edit else "")
        ctk.CTkEntry(d1, textvariable=self.reward_var, height=30, fg_color=theme["bg_card"], border_color=theme["border_subtle"]).pack(fill="x")

        d2 = ctk.CTkFrame(row_d, fg_color="transparent")
        d2.pack(side="left", padx=(0, 8))
        add_label(d2, "Max Counter (0=None)")
        self.pmax_var = tk.StringVar(value=str(existing_item.get("progress_max", 0)) if is_edit else "0")
        ctk.CTkEntry(d2, textvariable=self.pmax_var, width=90, height=30, fg_color=theme["bg_card"], border_color=theme["border_subtle"]).pack()

        d3 = ctk.CTkFrame(row_d, fg_color="transparent")
        d3.pack(side="left", padx=(0, 6))
        add_label(d3, "Map X (0–1)")
        self.mx_var = tk.StringVar(value=f"{existing_item.get('map_x', 0.5):.3f}" if is_edit and existing_item.get("map_x") is not None else "")
        ctk.CTkEntry(d3, textvariable=self.mx_var, width=78, height=30, placeholder_text="Auto", fg_color=theme["bg_card"], border_color=theme["border_subtle"]).pack()

        d4 = ctk.CTkFrame(row_d, fg_color="transparent")
        d4.pack(side="left")
        add_label(d4, "Map Y (0–1)")
        self.my_var = tk.StringVar(value=f"{existing_item.get('map_y', 0.5):.3f}" if is_edit and existing_item.get("map_y") is not None else "")
        ctk.CTkEntry(d4, textvariable=self.my_var, width=78, height=30, placeholder_text="Auto", fg_color=theme["bg_card"], border_color=theme["border_subtle"]).pack()

        # Footer action buttons
        foot = ctk.CTkFrame(self, fg_color="transparent")
        foot.pack(fill="x", padx=14, pady=(4, 12))

        if is_edit and on_delete is not None:
            ctk.CTkButton(
                foot,
                text="Delete Item",
                width=110,
                fg_color="#591522",
                hover_color=theme["accent_red"],
                font=ctk.CTkFont(size=fs(12), weight="bold"),
                command=self._handle_delete,
            ).pack(side="left")

        ctk.CTkButton(
            foot,
            text="Cancel",
            width=100,
            fg_color=theme["btn_neutral"],
            hover_color=theme["btn_neutral_hover"],
            font=ctk.CTkFont(size=fs(12), weight="bold"),
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            foot,
            text="Save Item to Database",
            width=180,
            fg_color=theme["btn_save"],
            hover_color=theme["accent_teal"],
            font=ctk.CTkFont(size=fs(12), weight="bold"),
            command=self._handle_save,
        ).pack(side="right")

    def _handle_delete(self) -> None:
        if not self.existing or not self.on_delete:
            return
        if messagebox.askyesno("Delete Database Item", f"Delete '{self.existing['title']}' from your database?", parent=self):
            self.on_delete(self.existing["id"])
            self.destroy()

    def _handle_save(self) -> None:
        title = self.title_var.get().strip()
        if not title:
            messagebox.showwarning("Missing Title", "Please enter an Item Title.", parent=self)
            return

        start_stage = int(self.start_var.get().split(":")[0])
        end_stage = int(self.end_var.get().split(":")[0])
        if end_stage < start_stage:
            end_stage = start_stage

        try:
            pmax = max(0, int(self.pmax_var.get().strip() or "0"))
        except ValueError:
            pmax = 0

        region = self.region_var.get().strip() or "Statewide"
        try:
            mx = float(self.mx_var.get().strip())
            my = float(self.my_var.get().strip())
            mx = max(0.01, min(0.99, mx))
            my = max(0.01, min(0.99, my))
        except ValueError:
            mx, my = assign_pin_coords(region, 0, 1)

        pr_val = int(self.psycho_rating_var.get()[0])
        ctag = self.char_tag_var.get()
        if ctag == "Any":
            ctag = ""

        item_id = self.existing["id"] if self.existing else make_custom_item_id(title, self.db)
        chapter_num = self.db["missions"][start_stage]["chapter_num"]
        category = self.cat_var.get()
        bucket = "official_35_items" if category == "Official 35-Item" else "checklist_items"

        payload = {
            "id": item_id,
            "title": title,
            "category": category,
            "chapter_num": chapter_num,
            "region": region,
            "time_of_day": self.time_var.get(),
            "start_stage": start_stage,
            "end_stage": end_stage,
            "is_missable": bool(self.missable_var.get()),
            "cutoff_text": self.cutoff_var.get().strip(),
            "description": self.desc_box.get("1.0", "end").strip(),
            "pro_outcome": self.pro_var.get().strip(),
            "psycho_rating": pr_val,
            "psycho_outcome": self.psycho_var.get().strip(),
            "reward": self.reward_var.get().strip(),
            "progress_max": pmax,
            "source_section": self.existing.get("source_section", "Custom Entry") if self.existing else "Custom Entry",
            "unavailable_stages": self.existing.get("unavailable_stages", []) if self.existing else [],
            "character_tag": ctag,
            "character_note": self.char_note_var.get().strip(),
            "map_x": round(mx, 4),
            "map_y": round(my, 4),
            "is_custom": True,
        }
        self.on_save(payload, bucket)
        self.destroy()


class SettingsDialog(ctk.CTkToplevel):
    """Themes, Accessibility Font Scaling, Audio Chimes & Custom Map Image settings."""

    def __init__(
        self,
        parent: Any,
        ui_settings: dict[str, Any],
        theme: dict[str, Any],
        on_apply: Callable[[dict[str, Any]], None],
        on_test_sound: Callable[[str], None],
    ):
        super().__init__(parent)
        self.on_apply = on_apply
        self.on_test_sound = on_test_sound
        self.settings = dict(ui_settings)

        self.title("Appearance, Accessibility & Audio Settings")
        self.geometry("540x480")
        self.resizable(False, False)
        self.configure(fg_color=theme["bg_dark"])
        self.transient(parent)
        self.grab_set()

        panel = ctk.CTkFrame(self, fg_color=theme["bg_panel"], corner_radius=10)
        panel.pack(fill="both", expand=True, padx=16, pady=16)

        ctk.CTkLabel(
            panel,
            text="THEMES, ACCESSIBILITY & AUDIO",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=theme["accent_pink"],
        ).pack(anchor="w", padx=16, pady=(14, 10))

        # Theme Preset
        ctk.CTkLabel(panel, text="Theme Preset", font=ctk.CTkFont(size=12, weight="bold"), text_color=theme["text_secondary"]).pack(anchor="w", padx=16, pady=(4, 2))
        self.theme_var = tk.StringVar(value=self.settings.get("theme_name", THEME_NAMES[0]))
        ctk.CTkOptionMenu(
            panel, variable=self.theme_var, values=THEME_NAMES,
            height=34, fg_color=theme["bg_card"], button_color=theme["accent_pink"],
        ).pack(fill="x", padx=16, pady=(0, 10))

        # Font Scaling
        ctk.CTkLabel(panel, text="Font Scaling (Accessibility)", font=ctk.CTkFont(size=12, weight="bold"), text_color=theme["text_secondary"]).pack(anchor="w", padx=16, pady=(4, 2))
        self.font_var = tk.StringVar(value=self.settings.get("font_scale", "Normal (100%)"))
        ctk.CTkOptionMenu(
            panel, variable=self.font_var, values=list(FONT_SCALE_OPTIONS.keys()),
            height=34, fg_color=theme["bg_card"], button_color=theme["accent_teal"],
        ).pack(fill="x", padx=16, pady=(0, 12))

        # Audio Notifications
        self.sound_var = tk.BooleanVar(value=bool(self.settings.get("sound_enabled", True)))
        ctk.CTkCheckBox(
            panel,
            text="Enable Audio Chimes (Checkoff, Missable Secured & Cutoff Cleared)",
            variable=self.sound_var,
            fg_color=theme["accent_teal"],
            font=ctk.CTkFont(size=12, weight="bold"),
        ).pack(anchor="w", padx=16, pady=(4, 6))

        snd_row = ctk.CTkFrame(panel, fg_color="transparent")
        snd_row.pack(fill="x", padx=16, pady=(0, 12))
        ctk.CTkButton(
            snd_row, text="Test Missable Chime", width=150, height=28,
            fg_color=theme["btn_neutral"], hover_color=theme["accent_pink"],
            command=lambda: self.on_test_sound("missable"),
        ).pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            snd_row, text="Test Cutoff Fanfare", width=150, height=28,
            fg_color=theme["btn_neutral"], hover_color=theme["accent_teal"],
            command=lambda: self.on_test_sound("cutoff_clear"),
        ).pack(side="left")

        # Custom Map Image
        ctk.CTkLabel(panel, text="Interactive Map Background Image", font=ctk.CTkFont(size=12, weight="bold"), text_color=theme["text_secondary"]).pack(anchor="w", padx=16, pady=(4, 2))
        self.map_path_var = tk.StringVar(value=self.settings.get("custom_map_path", ""))
        m_row = ctk.CTkFrame(panel, fg_color="transparent")
        m_row.pack(fill="x", padx=16, pady=(0, 6))
        ctk.CTkEntry(
            m_row, textvariable=self.map_path_var,
            placeholder_text="Default Built-In Leonida Atlas",
            height=30, fg_color=theme["bg_card"], border_color=theme["border_subtle"],
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))
        ctk.CTkButton(m_row, text="Browse", width=74, height=30, fg_color=theme["btn_neutral"], command=self._browse_map).pack(side="left", padx=(0, 4))
        ctk.CTkButton(m_row, text="Reset", width=62, height=30, fg_color="#591522", command=lambda: self.map_path_var.set("")).pack(side="left")

        # Apply / Cancel
        foot = ctk.CTkFrame(panel, fg_color="transparent")
        foot.pack(fill="x", side="bottom", padx=16, pady=14)
        ctk.CTkButton(foot, text="Cancel", width=95, fg_color=theme["btn_neutral"], command=self.destroy).pack(side="right", padx=(8, 0))
        ctk.CTkButton(
            foot, text="Apply & Save Settings", width=175,
            fg_color=theme["btn_save"], hover_color=theme["accent_teal"],
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._apply,
        ).pack(side="right")

    def _browse_map(self) -> None:
        fp = filedialog.askopenfilename(
            title="Select Custom Leonida Map Image",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.webp *.bmp"), ("All Files", "*.*")],
            parent=self,
        )
        if fp:
            self.map_path_var.set(fp)

    def _apply(self) -> None:
        new_settings = {
            "theme_name": self.theme_var.get(),
            "font_scale": self.font_var.get(),
            "sound_enabled": bool(self.sound_var.get()),
            "custom_map_path": self.map_path_var.get().strip(),
        }
        self.on_apply(new_settings)
        self.destroy()
