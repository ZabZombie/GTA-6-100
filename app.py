"""
GTA 6 — True 100% Master Completion Companion (v2.0)
Desktop Application built with CustomTkinter.

v2.0 Features:
  - Chronological Mission Cutoff Dropdown (17 stages across Ch. 1–5 + Post-Credits)
  - Expanded Time-of-Day Dropdown (All Times, Day, Evening ~6 PM, Night, Late Night 12–3 AM, Story, Anytime)
  - Protagonist Character Tags & Filter (Jason Only, Lucia Only, Jason Preferred, Lucia Preferred, Both Together)
  - Interactive Leonida Map & Pin Overlay (Zoom/Pan, Sweep Route Optimizer, Pin Reposition, Custom Map Loader)
  - Built-In Database Editor & Community Pack Import/Export (.json)
  - Custom Theme Presets (Vice Sunset Dark, Leonida Keys Light, High-Contrast Mode, Midnight Stealth)
  - Adjustable Font Scaling (90%–130%) & Optional Synthesized Audio Chimes
  - Persistent Checkable Checklists & Portable Save/Load Profile System
"""

from __future__ import annotations

import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox
from pathlib import Path
from typing import Any

import customtkinter as ctk

from editor_dialogs import ItemEditorDialog, SettingsDialog
from map_view import LeonidaMapPanel
from profile_manager import (
    ProfileManager,
    compute_stats,
    delete_database_item,
    export_database_pack,
    get_available_regions_for_stage,
    get_mission_by_id,
    get_mission_by_label,
    get_missables_audit,
    get_resource_path,
    get_window_items,
    import_database_pack,
    load_database,
    reset_database_to_bundled,
    update_item_coords,
    upsert_database_item,
)
from sound_fx import SoundFX
from themes import (
    CHARACTER_BADGE_COLORS,
    CHARACTER_BADGE_COLORS_LIGHT,
    get_theme,
    scale_font,
)

TIME_BADGE_COLORS_DARK = {
    "Anytime": ("#2C364B", "#C5D0E6"),
    "Day": ("#4A350E", "#FFD166"),
    "Evening": ("#4E2613", "#FF8C5A"),
    "Night": ("#1E2450", "#9EA8FF"),
    "Late Night (12–3 AM)": ("#361B54", "#D0A3FF"),
    "Story": ("#11364A", "#56CCF2"),
}

TIME_BADGE_COLORS_LIGHT = {
    "Anytime": ("#E2E8F0", "#334155"),
    "Day": ("#FEF3C7", "#92400E"),
    "Evening": ("#FFEDD5", "#9A3412"),
    "Night": ("#E0E7FF", "#3730A3"),
    "Late Night (12–3 AM)": ("#F3E8FF", "#6B21A8"),
    "Story": ("#E0F2FE", "#075985"),
}

PSYCHO_COLORS = {
    1: ("#253B1C", "#9BE564"),
    2: ("#473812", "#FFD166"),
    3: ("#4A2C12", "#FF9F43"),
    4: ("#4C1B1E", "#FF5E5B"),
    5: ("#590D22", "#FF2E63"),
}

APP_WINDOW_TITLE = (
    "GTA 6 — True 100% Master Completion Companion v2.0 "
    "by Aaron Rick Turner and Antigravity (Google DeepMind)"
)

PAYPAL_DONATE_URL = (
    "https://www.paypal.com/donate/?business=HXK9RREJFV7JQ&no_recurring=0"
    "&item_name=I+have+used+my+experience+with+AI+to+create+an+ultimate+guide+to+GTA+6+"
    "which+tries+to+match+the+games+organic+and+dynamic+flow.&currency_code=USD"
)

ALL_TAB_NAMES = (
    "Welcome & Guide",
    "Free Roam Checklist",
    "Interactive Leonida Map",
    "Official 35-Item Index",
    "15-Slot Save Architecture",
    "Master Database & Missables Audit",
)


class GTA6CompanionApp(ctk.CTk):
    def __init__(
        self,
        profiles_dir: Path | None = None,
        db_path: Path | None = None,
        db_save_path: Path | None = None,
    ):
        super().__init__()

        self._db_override_save_path = db_save_path
        self.db = load_database(db_path)
        self.profile_mgr = ProfileManager(profiles_dir)
        self.ui_settings = self.profile_mgr.load_ui_settings()
        self.profile, self.current_profile_path = self.profile_mgr.load_or_create_initial_profile()

        self.theme_name = self.ui_settings.get("theme_name", "Vice Sunset Dark")
        self.theme = get_theme(self.theme_name)
        self.font_scale = self.ui_settings.get("font_scale", "Normal (100%)")
        self.sfx = SoundFX(enabled=bool(self.ui_settings.get("sound_enabled", True)))

        ctk.set_appearance_mode(self.theme["appearance"])
        ctk.set_default_color_theme("blue")

        # Window setup
        self.title(APP_WINDOW_TITLE)
        self.geometry("1380x880")
        self.minsize(1100, 720)
        self.configure(fg_color=self.theme["bg_dark"])

        ico_path = get_resource_path("gta6_100.ico")
        if ico_path.exists():
            try:
                self.iconbitmap(default=str(ico_path))
            except Exception:
                pass

        # Internal state
        self._suppress_events = False
        self._search_after_id: str | None = None
        self._audit_filter = "last_chance"
        self._audit_search_var = tk.StringVar(value="")
        self._official_search_var = tk.StringVar(value="")
        self._official_group_var = tk.StringVar(value="All Groups")
        self._official_hide_done_var = tk.BooleanVar(value=False)
        self._last_freeroam_items: list[dict[str, Any]] = []
        self._dirty_tabs: set[str] = set(ALL_TAB_NAMES)

        self._build_root_shell()
        self._apply_profile_to_ui()
        self._refresh_all_views()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _fs(self, px: int) -> int:
        return scale_font(px, self.font_scale)

    def _build_root_shell(self) -> None:
        for child in self.winfo_children():
            child.destroy()
        ctk.set_appearance_mode(self.theme["appearance"])
        self.configure(fg_color=self.theme["bg_dark"])
        self._build_header()
        self._build_tabs()

    # =========================================================================
    # HEADER & PROFILE BAR
    # =========================================================================
    def _build_header(self) -> None:
        t = self.theme
        header = ctk.CTkFrame(self, fg_color=t["bg_panel"], corner_radius=0)
        header.pack(fill="x", side="top")

        top_row = ctk.CTkFrame(header, fg_color="transparent")
        top_row.pack(fill="x", padx=16, pady=(10, 6))

        # Left Brand
        brand_frame = ctk.CTkFrame(top_row, fg_color="transparent")
        brand_frame.pack(side="left", anchor="w")

        title_row = ctk.CTkFrame(brand_frame, fg_color="transparent")
        title_row.pack(anchor="w")
        ctk.CTkLabel(
            title_row,
            text="GTA VI",
            font=ctk.CTkFont(family="Segoe UI", size=self._fs(22), weight="bold"),
            text_color=t["accent_pink"],
        ).pack(side="left")
        ctk.CTkLabel(
            title_row,
            text="  TRUE 100% COMPANION",
            font=ctk.CTkFont(family="Segoe UI", size=self._fs(17), weight="bold"),
            text_color=t["text_primary"],
        ).pack(side="left")

        ctk.CTkLabel(
            brand_frame,
            text="Cutoffs • Interactive Leonida Map • Jason/Lucia Tags • Custom Database & Themes",
            font=ctk.CTkFont(size=self._fs(11)),
            text_color=t["text_secondary"],
        ).pack(anchor="w")

        # Right Controls
        prof_frame = ctk.CTkFrame(top_row, fg_color="transparent")
        prof_frame.pack(side="right", anchor="e")

        ctk.CTkLabel(prof_frame, text="Profile:", font=ctk.CTkFont(size=self._fs(11), weight="bold"), text_color=t["text_secondary"]).pack(side="left", padx=(0, 5))

        self.profile_dropdown_var = tk.StringVar(value=self.profile.get("profile_name", "Main Playthrough"))
        self.profile_dropdown = ctk.CTkOptionMenu(
            prof_frame,
            variable=self.profile_dropdown_var,
            values=[self.profile.get("profile_name", "Main Playthrough")],
            command=self._on_profile_selected,
            width=155,
            height=30,
            fg_color=t["bg_elevated"],
            button_color=t["btn_neutral_hover"],
            button_hover_color=t["accent_pink"],
            dropdown_fg_color=t["bg_card"],
            text_color=t["text_primary"],
            font=ctk.CTkFont(size=self._fs(11)),
        )
        self.profile_dropdown.pack(side="left", padx=(0, 5))

        btn_cfg = dict(height=30, corner_radius=6, font=ctk.CTkFont(size=self._fs(11), weight="bold"))
        ctk.CTkButton(prof_frame, text="New", width=50, fg_color=t["btn_neutral"], hover_color=t["btn_neutral_hover"], text_color=t["text_primary"], command=self._on_new_profile, **btn_cfg).pack(side="left", padx=2)
        ctk.CTkButton(prof_frame, text="Save", width=52, fg_color=t["btn_save"], hover_color=t["accent_teal"], text_color="#FFFFFF", command=self._on_save_profile, **btn_cfg).pack(side="left", padx=2)
        ctk.CTkButton(prof_frame, text="Save As", width=64, fg_color=t["btn_neutral"], hover_color=t["btn_neutral_hover"], text_color=t["text_primary"], command=self._on_save_as_profile, **btn_cfg).pack(side="left", padx=2)
        ctk.CTkButton(prof_frame, text="Load", width=52, fg_color=t["btn_neutral"], hover_color=t["btn_neutral_hover"], text_color=t["text_primary"], command=self._on_load_profile_file, **btn_cfg).pack(side="left", padx=2)
        ctk.CTkButton(prof_frame, text="Export .txt", width=76, fg_color=t["btn_neutral"], hover_color=t["accent_pink"], text_color=t["text_primary"], command=self._on_export_summary, **btn_cfg).pack(side="left", padx=2)
        ctk.CTkButton(prof_frame, text="+ Add Item", width=84, fg_color=t["accent_pink"], hover_color="#D92373", text_color="#FFFFFF", command=self._open_add_item_dialog, **btn_cfg).pack(side="left", padx=(4, 4))

        # Playstyle lens
        self.playstyle_var = tk.StringVar(value=self.profile.get("playstyle_mode", "Dual"))
        self.playstyle_menu = ctk.CTkOptionMenu(
            prof_frame,
            variable=self.playstyle_var,
            values=["Dual", "Professional", "Psycho"],
            command=self._on_playstyle_changed,
            width=108,
            height=30,
            fg_color=t["bg_elevated"],
            button_color=t["btn_neutral_hover"],
            button_hover_color=t["accent_teal"],
            dropdown_fg_color=t["bg_card"],
            text_color=t["text_primary"],
            font=ctk.CTkFont(size=self._fs(11)),
        )
        self.playstyle_menu.pack(side="left", padx=(2, 4))

        ctk.CTkButton(
            prof_frame,
            text="⚙ Settings",
            width=84,
            fg_color=t["btn_neutral"],
            hover_color=t["accent_teal"],
            text_color=t["text_primary"],
            command=self._open_settings_dialog,
            **btn_cfg,
        ).pack(side="left", padx=(2, 6))

        self.autosave_var = tk.BooleanVar(value=self.profile.get("auto_save", True))
        ctk.CTkCheckBox(
            prof_frame,
            text="Auto",
            variable=self.autosave_var,
            command=self._on_autosave_toggled,
            width=18,
            checkbox_width=16,
            checkbox_height=16,
            fg_color=t["accent_teal"],
            font=ctk.CTkFont(size=self._fs(11)),
            text_color=t["text_secondary"],
        ).pack(side="left")

        # Bottom progress strip
        prog_row = ctk.CTkFrame(header, fg_color=t["bg_dark"], corner_radius=8)
        prog_row.pack(fill="x", padx=16, pady=(0, 10))

        self.overall_progress_bar = ctk.CTkProgressBar(
            prog_row,
            height=10,
            progress_color=t["accent_teal"],
            fg_color=t["bg_elevated"],
            width=240,
        )
        self.overall_progress_bar.pack(side="left", padx=(12, 12), pady=8)
        self.overall_progress_bar.set(0)

        self.stats_label = ctk.CTkLabel(
            prog_row,
            text="Loading completion stats...",
            font=ctk.CTkFont(size=self._fs(12), weight="bold"),
            text_color=t["text_primary"],
        )
        self.stats_label.pack(side="left", pady=6)

        self.save_status_label = ctk.CTkLabel(
            prog_row,
            text="",
            font=ctk.CTkFont(size=self._fs(11)),
            text_color=t["accent_teal"],
        )
        self.save_status_label.pack(side="right", padx=12)

    # =========================================================================
    # TABS CONTAINER (5 TABS)
    # =========================================================================
    def _build_tabs(self) -> None:
        t = self.theme
        self.tabview = ctk.CTkTabview(
            self,
            fg_color=t["bg_dark"],
            segmented_button_fg_color=t["bg_panel"],
            segmented_button_selected_color=t["accent_pink"],
            segmented_button_selected_hover_color="#D92373",
            segmented_button_unselected_color=t["bg_panel"],
            segmented_button_unselected_hover_color=t["bg_elevated"],
            text_color=t["text_primary"],
            corner_radius=10,
            command=self._on_tab_changed,
        )
        self.tabview.pack(fill="both", expand=True, padx=14, pady=(2, 12))

        self.tab_welcome = self.tabview.add("Welcome & Guide")
        self.tab_freeroam = self.tabview.add("Free Roam Checklist")
        self.tab_map = self.tabview.add("Interactive Leonida Map")
        self.tab_official = self.tabview.add("Official 35-Item Index")
        self.tab_slots = self.tabview.add("15-Slot Save Architecture")
        self.tab_audit = self.tabview.add("Master Database & Missables Audit")

        self._build_welcome_tab()
        self._build_freeroam_tab()
        self._build_map_tab()
        self._build_official_tab()
        self._build_slots_tab()
        self._build_audit_tab()
        self.tabview.set("Welcome & Guide")

    # =========================================================================
    # TAB 0 (DEFAULT): WELCOME, SUPPORT & COMPLETE USER GUIDE
    # =========================================================================
    def _open_paypal_donate(self) -> None:
        try:
            webbrowser.open(PAYPAL_DONATE_URL)
            self.sfx.play("missable")
            self.save_status_label.configure(
                text="● Opened PayPal donation page in browser — thank you for your support!",
                text_color=self.theme["accent_amber"],
            )
        except Exception as exc:
            messagebox.showerror("Browser Error", f"Could not open link:\n{exc}")

    def _copy_paypal_link(self) -> None:
        try:
            self.clipboard_clear()
            self.clipboard_append(PAYPAL_DONATE_URL)
            self.update()
            self.sfx.play("save")
            self.save_status_label.configure(
                text="● PayPal donation link copied to clipboard!",
                text_color=self.theme["accent_teal"],
            )
        except Exception:
            pass

    def _jump_to_tab(self, tab_name: str) -> None:
        self.tabview.set(tab_name)
        self._on_tab_changed()

    def _build_welcome_tab(self) -> None:
        t = self.theme
        scroll = ctk.CTkScrollableFrame(
            self.tab_welcome,
            fg_color=t["bg_dark"],
            scrollbar_button_color=t["border_subtle"],
        )
        scroll.pack(fill="both", expand=True, padx=6, pady=6)

        # ---------------------------------------------------------------------
        # 1. TOP PAYPAL SUPPORT BANNER
        # ---------------------------------------------------------------------
        donate_card = ctk.CTkFrame(
            scroll,
            fg_color=t["bg_banner"],
            corner_radius=12,
            border_width=2,
            border_color=t["accent_amber"],
        )
        donate_card.pack(fill="x", padx=8, pady=(6, 10))

        d_inner = ctk.CTkFrame(donate_card, fg_color="transparent")
        d_inner.pack(fill="x", padx=18, pady=14)

        d_top = ctk.CTkFrame(d_inner, fg_color="transparent")
        d_top.pack(fill="x")

        ctk.CTkLabel(
            d_top,
            text="★ SUPPORT THE AUTHOR — KEEP THIS TRUE 100% COMPANION GROWING",
            font=ctk.CTkFont(size=self._fs(15), weight="bold"),
            text_color=t["accent_amber"],
        ).pack(side="left", anchor="w")

        ctk.CTkLabel(
            d_top,
            text="Created by Aaron Rick Turner & Antigravity (Google DeepMind)",
            font=ctk.CTkFont(size=self._fs(11), weight="bold"),
            text_color=t["text_secondary"],
        ).pack(side="right", anchor="e")

        ctk.CTkLabel(
            d_inner,
            text=(
                "Countless hours of research, spoiler-free route architecture, and AI-assisted craftsmanship went into "
                "building this free GTA 6 companion so it flows as organically and dynamically as the game itself. "
                "If this guide saves you from missing even one permanent trophy, unique weapon, secret encounter, or "
                "best-ending requirement in Leonida, please consider leaving a tip via PayPal — every contribution "
                "directly supports future PC-launch updates, expanded map pins, sub-checklists, and community packs!"
            ),
            font=ctk.CTkFont(size=self._fs(12)),
            text_color=t["text_body"],
            wraplength=1180,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(6, 10))

        btn_row = ctk.CTkFrame(d_inner, fg_color="transparent")
        btn_row.pack(fill="x")

        ctk.CTkButton(
            btn_row,
            text="Donate via PayPal (USD)  →",
            height=36,
            width=230,
            corner_radius=8,
            fg_color="#0070BA",
            hover_color="#005EA6",
            text_color="#FFFFFF",
            font=ctk.CTkFont(size=self._fs(13), weight="bold"),
            command=self._open_paypal_donate,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row,
            text="Copy Donation Link",
            height=36,
            width=155,
            corner_radius=8,
            fg_color=t["btn_neutral"],
            hover_color=t["btn_neutral_hover"],
            text_color=t["text_primary"],
            font=ctk.CTkFont(size=self._fs(12), weight="bold"),
            command=self._copy_paypal_link,
        ).pack(side="left", padx=(0, 12))

        link_lbl = ctk.CTkLabel(
            btn_row,
            text="paypal.com/donate/?business=HXK9RREJFV7JQ  (Click to open)",
            font=ctk.CTkFont(size=self._fs(11), underline=True),
            text_color=t["accent_teal"],
            cursor="hand2",
        )
        link_lbl.pack(side="left")
        link_lbl.bind("<Button-1>", lambda _e: self._open_paypal_donate())

        # ---------------------------------------------------------------------
        # 2. QUICK-START LAUNCHPAD BUTTONS
        # ---------------------------------------------------------------------
        launch_bar = ctk.CTkFrame(scroll, fg_color=t["bg_panel"], corner_radius=10, border_width=1, border_color=t["border_subtle"])
        launch_bar.pack(fill="x", padx=8, pady=(0, 12))

        lb_in = ctk.CTkFrame(launch_bar, fg_color="transparent")
        lb_in.pack(fill="x", padx=14, pady=10)
        ctk.CTkLabel(
            lb_in,
            text="READY TO PLAY?",
            font=ctk.CTkFont(size=self._fs(12), weight="bold"),
            text_color=t["accent_pink"],
        ).pack(side="left", padx=(0, 12))

        qbtn = dict(height=34, corner_radius=7, font=ctk.CTkFont(size=self._fs(12), weight="bold"))
        ctk.CTkButton(lb_in, text="▶ Open Free Roam Checklist", fg_color=t["accent_pink"], hover_color="#D92373", text_color="#FFFFFF", command=lambda: self._jump_to_tab("Free Roam Checklist"), **qbtn).pack(side="left", padx=4)
        ctk.CTkButton(lb_in, text="Explore Leonida Map", fg_color=t["btn_save"], hover_color=t["accent_teal"], text_color="#FFFFFF", command=lambda: self._jump_to_tab("Interactive Leonida Map"), **qbtn).pack(side="left", padx=4)
        ctk.CTkButton(lb_in, text="Official 35-Item Index", fg_color=t["btn_neutral"], hover_color=t["btn_neutral_hover"], text_color=t["text_primary"], command=lambda: self._jump_to_tab("Official 35-Item Index"), **qbtn).pack(side="left", padx=4)
        ctk.CTkButton(lb_in, text="15-Slot Save Architecture", fg_color=t["btn_neutral"], hover_color=t["btn_neutral_hover"], text_color=t["text_primary"], command=lambda: self._jump_to_tab("15-Slot Save Architecture"), **qbtn).pack(side="left", padx=4)
        ctk.CTkButton(lb_in, text="⚙ Theme & Font Settings", fg_color=t["btn_neutral"], hover_color=t["accent_teal"], text_color=t["text_primary"], command=self._open_settings_dialog, **qbtn).pack(side="right", padx=4)

        # Helper to build sleek instructional cards
        def add_guide_card(title: str, accent: str, paragraphs: list[tuple[str, str]]) -> ctk.CTkFrame:
            card = ctk.CTkFrame(scroll, fg_color=t["bg_panel"], corner_radius=10, border_width=1, border_color=t["border_subtle"])
            card.pack(fill="x", padx=8, pady=6)
            ctk.CTkLabel(
                card,
                text=title,
                font=ctk.CTkFont(size=self._fs(15), weight="bold"),
                text_color=accent,
            ).pack(anchor="w", padx=16, pady=(12, 6))
            for heading, body in paragraphs:
                row = ctk.CTkFrame(card, fg_color=t["bg_card"], corner_radius=7)
                row.pack(fill="x", padx=14, pady=3)
                if heading:
                    ctk.CTkLabel(
                        row,
                        text=heading,
                        font=ctk.CTkFont(size=self._fs(12), weight="bold"),
                        text_color=t["text_primary"],
                        anchor="w",
                    ).pack(fill="x", padx=12, pady=(7, 1))
                ctk.CTkLabel(
                    row,
                    text=body,
                    font=ctk.CTkFont(size=self._fs(12)),
                    text_color=t["text_body"],
                    wraplength=1140,
                    justify="left",
                    anchor="w",
                ).pack(fill="x", padx=12, pady=(2 if heading else 7, 8))
            ctk.CTkFrame(card, height=8, fg_color="transparent").pack()
            return card

        # ---------------------------------------------------------------------
        # 3. HOW TO USE THIS APP — THE 4-STEP DYNAMIC FREE ROAM LOOP
        # ---------------------------------------------------------------------
        add_guide_card(
            "1. HOW TO GET THE MOST OUT OF THIS COMPANION (4-STEP LOOP)",
            t["accent_teal"],
            [
                (
                    "Step 1 — Pick Your Last Completed Mission (Cutoff Timeline)",
                    "On the 'Free Roam Checklist' tab, open the top-left dropdown and select the last milestone mission you finished. "
                    "The app dynamically generates every encounter, collectible, WAiNK scan, Social Media post, and story pickup "
                    "available between that mission and the NEXT cutoff mission — keeping your playthrough completely spoiler-free.",
                ),
                (
                    "Step 2 — Match Your In-Game Time of Day & Sweep Region by Region",
                    "Use the Time of Day dropdown (All Times, Day, Evening ~6 PM, Night, Late Night 12–3 AM, Story / In-Mission, or Anytime Only). "
                    "Keep 'Include Anytime' checked so you can clear both time-locked events and anytime collectibles in one clean pass. "
                    "By default, items are sorted by Region first and Time of Day second — sweep one district at a time!",
                ),
                (
                    "Step 3 — Watch for MISSABLE, LAST CHANCE & Protagonist Character Badges",
                    "• MISSABLE (Pink): Permanently disappears after a story cutoff — always read the Cutoff line.\n"
                    "• LAST CHANCE — EXPIRES NEXT CUTOFF! (Glowing Pink Border): Drop everything and finish these before starting the next cutoff mission!\n"
                    "• Character Badges (★ JASON ONLY / LUCIA ONLY / JASON PREFERRED / LUCIA PREFERRED / BOTH TOGETHER): Alerts you when only one protagonist "
                    "can trigger an event, gets better dialogue/rewards, or when bringing BOTH together doubles payouts (e.g., Bank Vaults & Meditation Spots).",
                ),
                (
                    "Step 4 — Check Items Off & Let Your Profile Track Everything Automatically",
                    "Every checkbox is stored by unique item ID in your active profile (saved inside the 'profiles' folder beside the .exe). "
                    "Checked items stay permanently checked even when you advance to later mission windows, switch Time of Day, or close and reopen the app!",
                ),
            ],
        )

        # ---------------------------------------------------------------------
        # 4. UNDERSTANDING THE PSYCHO RATING SYSTEM (1/5 – 5/5) & DUAL-LENS PLAY
        # ---------------------------------------------------------------------
        psy_card = ctk.CTkFrame(scroll, fg_color=t["bg_panel"], corner_radius=10, border_width=1, border_color=t["border_subtle"])
        psy_card.pack(fill="x", padx=8, pady=6)

        ctk.CTkLabel(
            psy_card,
            text="2. THE PSYCHO RATING SYSTEM (1/5 – 5/5) & PROFESSIONAL VS. PSYCHO OUTCOMES",
            font=ctk.CTkFont(size=self._fs(15), weight="bold"),
            text_color=t["accent_pink"],
        ).pack(anchor="w", padx=16, pady=(12, 4))

        ctk.CTkLabel(
            psy_card,
            text=(
                "Every major encounter and mission in GTA 6 lets you play two very different ways: Professional (non-lethal Focus shots, "
                "low heat, protecting Jason & Lucia's Criminal Profiles for the best ending) or Psycho (maximum chaos, lethal ambushes, "
                "and higher immediate cash/weapon payouts). Use the top-bar Playstyle dropdown (Dual / Professional / Psycho) to focus "
                "on your preferred outcomes — and ALWAYS use Save Slot 14 (Psycho Sandbox Branch) if you want to test 4/5–5/5 chaos "
                "without tainting your clean True 100% run!"
            ),
            font=ctk.CTkFont(size=self._fs(12)),
            text_color=t["text_body"],
            wraplength=1160,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=16, pady=(0, 8))

        for tier in self.db["psycho_scale"]:
            p_bg, p_fg = PSYCHO_COLORS[tier["rating"]]
            trow = ctk.CTkFrame(psy_card, fg_color=t["bg_card"], corner_radius=7, border_width=1, border_color=p_fg)
            trow.pack(fill="x", padx=14, pady=3)
            hdr_r = ctk.CTkFrame(trow, fg_color="transparent")
            hdr_r.pack(fill="x", padx=10, pady=(6, 2))
            self._make_pill(hdr_r, f"PSYCHO {tier['label']}", p_bg, p_fg)
            ctk.CTkLabel(
                hdr_r, text=tier["classification"],
                font=ctk.CTkFont(size=self._fs(12), weight="bold"), text_color=p_fg,
            ).pack(side="left", padx=4)
            ctk.CTkLabel(
                trow, text=tier["impact"],
                font=ctk.CTkFont(size=self._fs(11)), text_color=t["text_body"],
                wraplength=1120, justify="left", anchor="w",
            ).pack(fill="x", padx=12, pady=(0, 7))

        ctk.CTkFrame(psy_card, height=8, fg_color="transparent").pack()

        # ---------------------------------------------------------------------
        # 5. GOLDEN RULES: 15-SLOT SAVE ARCHITECTURE & SNAPMATIC EXPLORE
        # ---------------------------------------------------------------------
        add_guide_card(
            "3. GOLDEN RULES: 15-SLOT SAVE ARCHITECTURE & SNAPMATIC EXPLORE",
            t["accent_amber"],
            [
                (
                    "Keep Slot 1 as Your Rolling Quick-Save — Lock Slots 2–13 as Permanent Cutoff Anchors",
                    "Overwrite Slot 1 immediately whenever you hear an audio cue for a random encounter, enter a choice event, or spot a Snapmatic raid. "
                    "Whenever the top banner on the Free Roam Checklist highlights a Save Anchor (e.g., Lock Slot 2 after Feng Shui, Lock Slot 3 before Swamped, "
                    "Lock Slot 4 after Recalibration), save into that permanent slot and check it off in the '15-Slot Save Architecture' tab. "
                    "If you ever spot a missed item in the 'Missables Audit' tab, it tells you the exact Anchor Slot to reload!",
                ),
                (
                    "Sweep Snapmatic Explore Before EVERY Main Mission!",
                    "Snapmatic Explore posts rotate out and expire permanently. Pin critical posts like '1010's Murals' (unlocks the '95 Grotti Cheetah + "
                    "Free Garage — hard cutoff at 54% Story!) and '@Dodorising' the moment they appear.",
                ),
                (
                    "Best-Ending Endgame Requirements (Before Sunset & Protective Custody)",
                    "Before starting Sunset (Slot 12) and Protective Custody (Slot 13), verify all three pillars: (1) 4/4 Jason & Lucia Relationship, "
                    "(2) Clean Criminal Profiles, and (3) $2,000,000+ in BuckMe Family Savings. Lock Slot 15 after credits for your Official 35-Item 100% endgame save.",
                ),
            ],
        )

        # ---------------------------------------------------------------------
        # 6. POWER FEATURES: MAP, PROFILES, DATABASE EDITOR & ACCESSIBILITY
        # ---------------------------------------------------------------------
        add_guide_card(
            "4. MASTERING THE POWER FEATURES",
            t["accent_indigo"],
            [
                (
                    "Interactive Leonida Map & Sweep Route Optimizer",
                    "Switch to the 'Interactive Leonida Map' tab to see every item in your current Mission + Time of Day window plotted across Leonida. "
                    "Scroll to zoom, drag to pan, click any pin to inspect & check it off directly, or toggle 'Show Sweep Route' for an optimal nearest-neighbor path. "
                    "You can even click 'Move Pin on Map' to fine-tune pin locations or click 'Load Custom Map...' to drop in an official hi-res map image once GTA 6 releases!",
                ),
                (
                    "Multi-Profile Tracking & Progress Reports",
                    "Run multiple playthroughs (e.g., 'Main Clean Pro Run' and 'Psycho Chaos Run') using the top-right Profile controls: New, Switch, Save, Save As, Load, "
                    "Auto-Save, and Export .txt Report. All profiles live portably in the 'profiles' folder right next to GTA 6 100.exe.",
                ),
                (
                    "Built-In Database Editor & Community Patch Packs (.json)",
                    "Discover a new secret after launch? Click '+ Add Item' or 'Edit' on any card/pin to add or update entries — saved automatically to gta6_database.json "
                    "without touching your checkmarks. In 'Master Database & Missables Audit', use 'Export Custom Pack' and 'Import Pack (.json)' to share updates with friends!",
                ),
                (
                    "Themes, Font Scaling & Audio Chimes (⚙ Settings)",
                    "Click '⚙ Settings' in the top bar anytime to switch between 4 themes (Vice Sunset Dark, Leonida Keys Light, High-Contrast Mode, Midnight Stealth), "
                    "scale fonts from 90% to 130%, and toggle subtle audio chimes when checking off items or clearing a cutoff window.",
                ),
            ],
        )

        # Footer credit strip
        ctk.CTkLabel(
            scroll,
            text="GTA 6 — True 100% Master Completion Companion v2.0  •  by Aaron Rick Turner and Antigravity (Google DeepMind)",
            font=ctk.CTkFont(size=self._fs(11)),
            text_color=t["text_muted"],
        ).pack(pady=(6, 14))

    # =========================================================================
    # TAB 1: FREE ROAM CHECKLIST
    # =========================================================================
    def _build_freeroam_tab(self) -> None:
        t = self.theme
        tab = self.tab_freeroam

        ctrl_panel = ctk.CTkFrame(tab, fg_color=t["bg_panel"], corner_radius=10, border_width=1, border_color=t["border_subtle"])
        ctrl_panel.pack(fill="x", padx=6, pady=(6, 6))

        row1 = ctk.CTkFrame(ctrl_panel, fg_color="transparent")
        row1.pack(fill="x", padx=12, pady=(10, 6))

        # Dropdown 1: Last Completed Mission
        m_box = ctk.CTkFrame(row1, fg_color="transparent")
        m_box.pack(side="left", fill="x", expand=True, padx=(0, 10))
        ctk.CTkLabel(
            m_box,
            text="LAST COMPLETED MISSION (CUTOFF TIMELINE)",
            font=ctk.CTkFont(size=self._fs(11), weight="bold"),
            text_color=t["accent_teal"],
        ).pack(anchor="w", pady=(0, 3))

        mission_labels = [m["dropdown_label"] for m in self.db["missions"]]
        self.mission_var = tk.StringVar(value=mission_labels[0])
        self.mission_dropdown = ctk.CTkOptionMenu(
            m_box,
            variable=self.mission_var,
            values=mission_labels,
            command=self._on_mission_or_filter_changed,
            height=36,
            fg_color=t["bg_elevated"],
            button_color=t["accent_pink"],
            button_hover_color="#D92373",
            dropdown_fg_color=t["bg_card"],
            text_color=t["text_primary"],
            font=ctk.CTkFont(size=self._fs(12), weight="bold"),
            dynamic_resizing=False,
        )
        self.mission_dropdown.pack(fill="x")

        # Dropdown 2: Time of Day
        t_box = ctk.CTkFrame(row1, fg_color="transparent")
        t_box.pack(side="left", padx=(0, 10))
        ctk.CTkLabel(
            t_box,
            text="TIME OF DAY",
            font=ctk.CTkFont(size=self._fs(11), weight="bold"),
            text_color=t["accent_amber"],
        ).pack(anchor="w", pady=(0, 3))

        self.time_var = tk.StringVar(value=self.db["time_options"][0])
        self.time_dropdown = ctk.CTkOptionMenu(
            t_box,
            variable=self.time_var,
            values=self.db["time_options"],
            command=self._on_mission_or_filter_changed,
            width=195,
            height=36,
            fg_color=t["bg_elevated"],
            button_color=t["accent_amber"],
            button_hover_color="#D99416",
            dropdown_fg_color=t["bg_card"],
            text_color=t["text_primary"],
            font=ctk.CTkFont(size=self._fs(12), weight="bold"),
        )
        self.time_dropdown.pack()

        # Include Anytime checkbox
        any_box = ctk.CTkFrame(row1, fg_color="transparent")
        any_box.pack(side="left", anchor="s", pady=(0, 4))
        self.include_anytime_var = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            any_box,
            text="Include 'Anytime'\nwith Time Filter",
            variable=self.include_anytime_var,
            command=self._on_mission_or_filter_changed,
            checkbox_width=18,
            checkbox_height=18,
            fg_color=t["accent_amber"],
            font=ctk.CTkFont(size=self._fs(11)),
            text_color=t["text_secondary"],
        ).pack()

        # Secondary Filter Row (includes Protagonist Character Filter!)
        row2 = ctk.CTkFrame(ctrl_panel, fg_color="transparent")
        row2.pack(fill="x", padx=12, pady=(2, 10))

        self.scope_var = tk.StringVar(value="All Open Regions")
        self.scope_menu = ctk.CTkOptionMenu(
            row2, variable=self.scope_var,
            values=["All Open Regions", "Current Chapter Focus"],
            command=self._on_mission_or_filter_changed,
            width=155, height=28, fg_color=t["bg_card"], button_color=t["btn_neutral"],
            dropdown_fg_color=t["bg_card"], text_color=t["text_primary"], font=ctk.CTkFont(size=self._fs(11)),
        )
        self.scope_menu.pack(side="left", padx=(0, 6))

        self.region_var = tk.StringVar(value="All Regions")
        self.region_menu = ctk.CTkOptionMenu(
            row2, variable=self.region_var, values=["All Regions"],
            command=self._on_mission_or_filter_changed,
            width=142, height=28, fg_color=t["bg_card"], button_color=t["btn_neutral"],
            dropdown_fg_color=t["bg_card"], text_color=t["text_primary"], font=ctk.CTkFont(size=self._fs(11)),
        )
        self.region_menu.pack(side="left", padx=(0, 6))

        self.category_var = tk.StringVar(value="All Categories")
        self.category_menu = ctk.CTkOptionMenu(
            row2, variable=self.category_var,
            values=[
                "All Categories",
                "Missables Only",
                "Last Chance Only",
                "Encounters (All)",
                "Non-Key Encounter",
                "WAiNK & Social Media",
                "Story / Finale",
                "Custom Items",
            ],
            command=self._on_mission_or_filter_changed,
            width=146, height=28, fg_color=t["bg_card"], button_color=t["btn_neutral"],
            dropdown_fg_color=t["bg_card"], text_color=t["text_primary"], font=ctk.CTkFont(size=self._fs(11)),
        )
        self.category_menu.pack(side="left", padx=(0, 6))

        # Character Filter Dropdown (Jason Only / Lucia Only / Preferred / Both)
        self.character_var = tk.StringVar(value="All Characters")
        self.character_menu = ctk.CTkOptionMenu(
            row2, variable=self.character_var,
            values=self.db.get("character_options", ["All Characters", "Jason Only", "Lucia Only", "Jason Preferred", "Lucia Preferred", "Both Together", "Any Character"]),
            command=self._on_mission_or_filter_changed,
            width=142, height=28, fg_color=t["bg_card"], button_color=t["accent_indigo"],
            dropdown_fg_color=t["bg_card"], text_color=t["text_primary"], font=ctk.CTkFont(size=self._fs(11)),
        )
        self.character_menu.pack(side="left", padx=(0, 6))

        self.sort_var = tk.StringVar(value="Region → Time of Day")
        self.sort_menu = ctk.CTkOptionMenu(
            row2, variable=self.sort_var,
            values=["Region → Time of Day", "Urgency First (Last Chance → Missable → Open)"],
            command=self._on_mission_or_filter_changed,
            width=152, height=28, fg_color=t["bg_card"], button_color=t["btn_neutral"],
            dropdown_fg_color=t["bg_card"], text_color=t["text_primary"], font=ctk.CTkFont(size=self._fs(11)),
        )
        self.sort_menu.pack(side="left", padx=(0, 6))

        self.search_var = tk.StringVar(value="")
        self.search_entry = ctk.CTkEntry(
            row2, textvariable=self.search_var, placeholder_text="Search items, Jason/Lucia, loot...",
            width=165, height=28, fg_color=t["bg_card"], border_color=t["border_subtle"],
            text_color=t["text_primary"], font=ctk.CTkFont(size=self._fs(11)),
        )
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.search_var.trace_add("write", self._on_search_typed)

        self.hide_completed_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            row2, text="Hide Done", variable=self.hide_completed_var,
            command=self._on_mission_or_filter_changed,
            checkbox_width=16, checkbox_height=16, fg_color=t["accent_teal"],
            font=ctk.CTkFont(size=self._fs(11)), text_color=t["text_secondary"],
        ).pack(side="left", padx=(0, 6))

        self.include_official_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            row2, text="+35 Index", variable=self.include_official_var,
            command=self._on_mission_or_filter_changed,
            checkbox_width=16, checkbox_height=16, fg_color=t["accent_indigo"],
            font=ctk.CTkFont(size=self._fs(11)), text_color=t["text_secondary"],
        ).pack(side="left")

        # Window Cutoff & Save Anchor Banner
        self.banner_frame = ctk.CTkFrame(tab, fg_color=t["bg_banner"], corner_radius=8, border_width=1, border_color=t["accent_pink"])
        self.banner_frame.pack(fill="x", padx=6, pady=(0, 6))

        banner_top = ctk.CTkFrame(self.banner_frame, fg_color="transparent")
        banner_top.pack(fill="x", padx=12, pady=(8, 3))

        self.window_title_label = ctk.CTkLabel(banner_top, text="", font=ctk.CTkFont(size=self._fs(13), weight="bold"), text_color=t["text_primary"])
        self.window_title_label.pack(side="left")

        self.window_count_label = ctk.CTkLabel(banner_top, text="", font=ctk.CTkFont(size=self._fs(12), weight="bold"), text_color=t["accent_teal"])
        self.window_count_label.pack(side="right")

        banner_mid = ctk.CTkFrame(self.banner_frame, fg_color="transparent")
        banner_mid.pack(fill="x", padx=12, pady=(0, 3))
        self.next_cutoff_label = ctk.CTkLabel(
            banner_mid, text="", font=ctk.CTkFont(size=self._fs(12), weight="bold"),
            text_color=t["accent_pink"], wraplength=980, justify="left",
        )
        self.next_cutoff_label.pack(side="left", anchor="w")

        self.missed_alert_btn = ctk.CTkButton(
            banner_mid, text="", height=24, corner_radius=6,
            fg_color="#591522", hover_color=t["accent_red"], text_color="#FFFFFF",
            font=ctk.CTkFont(size=self._fs(11), weight="bold"),
            command=self._jump_to_missed_audit,
        )

        banner_bot = ctk.CTkFrame(self.banner_frame, fg_color="transparent")
        banner_bot.pack(fill="x", padx=12, pady=(0, 8))

        self.anchor_checkbox_var = tk.BooleanVar(value=False)
        self.anchor_checkbox = ctk.CTkCheckBox(
            banner_bot, text="", variable=self.anchor_checkbox_var,
            command=self._on_banner_anchor_toggled,
            checkbox_width=18, checkbox_height=18, fg_color=t["accent_amber"],
            font=ctk.CTkFont(size=self._fs(11), weight="bold"), text_color=t["accent_amber"],
        )
        self.anchor_checkbox.pack(side="left")

        self.freeroam_scroll = ctk.CTkScrollableFrame(tab, fg_color=t["bg_dark"], scrollbar_button_color=t["border_subtle"])
        self.freeroam_scroll.pack(fill="both", expand=True, padx=4, pady=(0, 4))

    # =========================================================================
    # TAB 2: INTERACTIVE LEONIDA MAP
    # =========================================================================
    def _build_map_tab(self) -> None:
        self.map_panel = LeonidaMapPanel(
            self.tab_map,
            theme=self.theme,
            font_scale=self.font_scale,
            custom_map_path=self.ui_settings.get("custom_map_path", ""),
            on_toggle_check=lambda iid, checked: self._set_item_checked(iid, checked, source_tab="map"),
            on_edit_item=self._open_edit_item_dialog,
            on_move_pin=self._on_move_map_pin,
            on_change_custom_map=self._on_change_custom_map,
        )
        self.map_panel.pack(fill="both", expand=True)

    # =========================================================================
    # TAB 3: OFFICIAL 35-ITEM INDEX
    # =========================================================================
    def _build_official_tab(self) -> None:
        t = self.theme
        tab = self.tab_official

        top = ctk.CTkFrame(tab, fg_color=t["bg_panel"], corner_radius=10, border_width=1, border_color=t["border_subtle"])
        top.pack(fill="x", padx=6, pady=6)

        info_row = ctk.CTkFrame(top, fg_color="transparent")
        info_row.pack(fill="x", padx=12, pady=(10, 6))
        ctk.CTkLabel(info_row, text="OFFICIAL 35-ITEM 100% COMPLETION MASTER INDEX", font=ctk.CTkFont(size=self._fs(14), weight="bold"), text_color=t["accent_teal"]).pack(side="left")
        ctk.CTkLabel(info_row, text="Nothing on this list is missable • Track counts & character tips persistently", font=ctk.CTkFont(size=self._fs(11)), text_color=t["text_secondary"]).pack(side="right")

        f_row = ctk.CTkFrame(top, fg_color="transparent")
        f_row.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkLabel(f_row, text="Group:", font=ctk.CTkFont(size=self._fs(11)), text_color=t["text_secondary"]).pack(side="left", padx=(0, 6))
        ctk.CTkOptionMenu(
            f_row, variable=self._official_group_var,
            values=["All Groups", "Criminal", "Exploration", "Activities", "Discovery", "Story / Post-Credits"],
            command=lambda _v: self._render_official_tab(),
            width=180, height=28, fg_color=t["bg_card"], button_color=t["btn_neutral"],
            dropdown_fg_color=t["bg_card"], text_color=t["text_primary"], font=ctk.CTkFont(size=self._fs(11)),
        ).pack(side="left", padx=(0, 12))

        ctk.CTkEntry(
            f_row, textvariable=self._official_search_var, placeholder_text="Filter 35-item index...",
            width=240, height=28, fg_color=t["bg_card"], border_color=t["border_subtle"],
            text_color=t["text_primary"], font=ctk.CTkFont(size=self._fs(11)),
        ).pack(side="left", padx=(0, 12))
        self._official_search_var.trace_add("write", lambda *_: self._render_official_tab())

        ctk.CTkCheckBox(
            f_row, text="Hide Completed", variable=self._official_hide_done_var, command=self._render_official_tab,
            checkbox_width=16, checkbox_height=16, fg_color=t["accent_teal"],
            font=ctk.CTkFont(size=self._fs(11)), text_color=t["text_secondary"],
        ).pack(side="left")

        self.official_count_label = ctk.CTkLabel(f_row, text="", font=ctk.CTkFont(size=self._fs(12), weight="bold"), text_color=t["accent_teal"])
        self.official_count_label.pack(side="right")

        self.official_scroll = ctk.CTkScrollableFrame(tab, fg_color=t["bg_dark"], scrollbar_button_color=t["border_subtle"])
        self.official_scroll.pack(fill="both", expand=True, padx=4, pady=(0, 4))

    # =========================================================================
    # TAB 4: 15-SLOT SAVE ARCHITECTURE
    # =========================================================================
    def _build_slots_tab(self) -> None:
        t = self.theme
        tab = self.tab_slots

        top = ctk.CTkFrame(tab, fg_color=t["bg_panel"], corner_radius=10, border_width=1, border_color=t["border_subtle"])
        top.pack(fill="x", padx=6, pady=6)

        ctk.CTkLabel(top, text="15-SLOT SAVE FILE ARCHITECTURE (1 ROLLING + 14 PERMANENT ANCHORS)", font=ctk.CTkFont(size=self._fs(14), weight="bold"), text_color=t["accent_amber"]).pack(anchor="w", padx=12, pady=(10, 2))
        ctk.CTkLabel(top, text="Check off each permanent anchor as you lock it in-game, and record custom notes (cash balance, timestamp, or backup reminders).", font=ctk.CTkFont(size=self._fs(11)), text_color=t["text_secondary"]).pack(anchor="w", padx=12, pady=(0, 10))

        self.slots_scroll = ctk.CTkScrollableFrame(tab, fg_color=t["bg_dark"], scrollbar_button_color=t["border_subtle"])
        self.slots_scroll.pack(fill="both", expand=True, padx=4, pady=(0, 4))

    # =========================================================================
    # TAB 5: MASTER DATABASE, MISSABLES AUDIT & PACK IMPORT/EXPORT
    # =========================================================================
    def _build_audit_tab(self) -> None:
        t = self.theme
        tab = self.tab_audit

        top = ctk.CTkFrame(tab, fg_color=t["bg_panel"], corner_radius=10, border_width=1, border_color=t["border_subtle"])
        top.pack(fill="x", padx=6, pady=6)

        # Row 1: Audit Filters
        btn_row = ctk.CTkFrame(top, fg_color="transparent")
        btn_row.pack(fill="x", padx=12, pady=(10, 6))

        self._audit_buttons: dict[str, ctk.CTkButton] = {}
        audit_modes = [
            ("last_chance", "Last Chance Now", t["accent_pink"]),
            ("missed", "Missed / Past Cutoff", t["accent_red"]),
            ("active", "Active Missables", t["accent_amber"]),
            ("upcoming", "Upcoming Missables", t["accent_indigo"]),
            ("secured", "Secured", t["accent_green"]),
            ("all", "Full Database", t["accent_teal"]),
            ("psycho_scale", "Psycho Scale (1–5)", "#FF6B6B"),
        ]
        for key, label, color in audit_modes:
            btn = ctk.CTkButton(
                btn_row, text=label, height=28, corner_radius=6,
                fg_color=t["btn_neutral"], hover_color=color, text_color=t["text_primary"],
                font=ctk.CTkFont(size=self._fs(11), weight="bold"),
                command=lambda k=key: self._set_audit_filter(k),
            )
            btn.pack(side="left", padx=2)
            self._audit_buttons[key] = btn

        # Row 2: Database Editor & Community Pack Import/Export Toolbar
        db_row = ctk.CTkFrame(top, fg_color="transparent")
        db_row.pack(fill="x", padx=12, pady=(2, 6))

        ctk.CTkLabel(db_row, text="Database & Community Packs:", font=ctk.CTkFont(size=self._fs(11), weight="bold"), text_color=t["accent_teal"]).pack(side="left", padx=(0, 8))
        db_btn = dict(height=28, corner_radius=6, font=ctk.CTkFont(size=self._fs(11), weight="bold"))
        ctk.CTkButton(db_row, text="+ Add New Item", width=116, fg_color=t["accent_pink"], hover_color="#D92373", text_color="#FFFFFF", command=self._open_add_item_dialog, **db_btn).pack(side="left", padx=3)
        ctk.CTkButton(db_row, text="Import Pack (.json)", width=132, fg_color=t["btn_save"], hover_color=t["accent_teal"], text_color="#FFFFFF", command=self._on_import_pack, **db_btn).pack(side="left", padx=3)
        ctk.CTkButton(db_row, text="Export Custom Pack", width=136, fg_color=t["btn_neutral"], hover_color=t["btn_neutral_hover"], text_color=t["text_primary"], command=lambda: self._on_export_pack(True), **db_btn).pack(side="left", padx=3)
        ctk.CTkButton(db_row, text="Export Full DB", width=110, fg_color=t["btn_neutral"], hover_color=t["btn_neutral_hover"], text_color=t["text_primary"], command=lambda: self._on_export_pack(False), **db_btn).pack(side="left", padx=3)
        ctk.CTkButton(db_row, text="Reset to Default Guide", width=148, fg_color="#591522", hover_color=t["accent_red"], text_color="#FFFFFF", command=self._on_reset_database, **db_btn).pack(side="right", padx=3)

        # Row 3: Search
        search_row = ctk.CTkFrame(top, fg_color="transparent")
        search_row.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkEntry(
            search_row, textvariable=self._audit_search_var,
            placeholder_text="Search entire database (titles, Jason/Lucia tags, regions, rewards, cutoffs, outcomes)...",
            height=30, fg_color=t["bg_card"], border_color=t["border_subtle"],
            text_color=t["text_primary"], font=ctk.CTkFont(size=self._fs(12)),
        ).pack(side="left", fill="x", expand=True, padx=(0, 12))
        self._audit_search_var.trace_add("write", lambda *_: self._render_audit_tab())

        self.audit_summary_label = ctk.CTkLabel(search_row, text="", font=ctk.CTkFont(size=self._fs(12), weight="bold"), text_color=t["text_secondary"])
        self.audit_summary_label.pack(side="right")

        self.audit_scroll = ctk.CTkScrollableFrame(tab, fg_color=t["bg_dark"], scrollbar_button_color=t["border_subtle"])
        self.audit_scroll.pack(fill="both", expand=True, padx=4, pady=(0, 4))

    # =========================================================================
    # SETTINGS, THEMES & DATABASE EDITOR HANDLERS
    # =========================================================================
    def _open_settings_dialog(self) -> None:
        SettingsDialog(
            self,
            ui_settings=self.ui_settings,
            theme=self.theme,
            on_apply=self._apply_ui_settings,
            on_test_sound=self._test_sound_preview,
        )

    def _test_sound_preview(self, cue: str) -> None:
        prev = self.sfx.enabled
        self.sfx.enabled = True
        self.sfx.play(cue)
        self.sfx.enabled = prev

    def _apply_ui_settings(self, new_settings: dict[str, Any]) -> None:
        self._capture_ui_to_profile()
        active_tab = self.tabview.get()

        theme_changed = (
            new_settings["theme_name"] != self.theme_name
            or new_settings["font_scale"] != self.font_scale
        )
        map_changed = new_settings.get("custom_map_path", "") != self.ui_settings.get("custom_map_path", "")

        self.ui_settings = dict(new_settings)
        self.profile_mgr.save_ui_settings(self.ui_settings)
        self.theme_name = self.ui_settings["theme_name"]
        self.theme = get_theme(self.theme_name)
        self.font_scale = self.ui_settings["font_scale"]
        self.sfx.enabled = bool(self.ui_settings.get("sound_enabled", True))

        if theme_changed:
            self._build_root_shell()
            self._apply_profile_to_ui()
            self.tabview.set(active_tab)
            self._refresh_all_views()
        elif map_changed:
            self.map_panel.reload_map_image(self.ui_settings.get("custom_map_path", ""))

        self.sfx.play("save")
        self.save_status_label.configure(text=f"● Applied theme: {self.theme_name} ({self.font_scale})", text_color=self.theme["accent_teal"])

    def _on_change_custom_map(self, fp: str) -> None:
        self.ui_settings["custom_map_path"] = fp
        self.profile_mgr.save_ui_settings(self.ui_settings)
        self.map_panel.reload_map_image(fp)
        self.sfx.play("save")
        self.save_status_label.configure(text=f"● Loaded custom map: {Path(fp).name}", text_color=self.theme["accent_teal"])

    def _open_add_item_dialog(self) -> None:
        stage = self._current_mission()["stage"]
        ItemEditorDialog(
            self,
            db=self.db,
            theme=self.theme,
            font_scale=self.font_scale,
            on_save=self._on_database_item_saved,
            default_stage=stage,
        )

    def _open_edit_item_dialog(self, item_obj: dict[str, Any]) -> None:
        ItemEditorDialog(
            self,
            db=self.db,
            theme=self.theme,
            font_scale=self.font_scale,
            on_save=self._on_database_item_saved,
            on_delete=self._on_database_item_deleted,
            existing_item=item_obj,
        )

    def _on_database_item_saved(self, item_data: dict[str, Any], bucket: str) -> None:
        _, created = upsert_database_item(self.db, item_data, bucket=bucket, db_save_path=self._db_override_save_path)
        self.sfx.play("save")
        self._refresh_all_views()
        action = "Added" if created else "Updated"
        self.save_status_label.configure(text=f"● {action} database item: {item_data['title']}", text_color=self.theme["accent_green"])

    def _on_database_item_deleted(self, item_id: str) -> None:
        if delete_database_item(self.db, item_id, db_save_path=self._db_override_save_path):
            self.profile["checked_items"].pop(item_id, None)
            self._maybe_autosave("Deleted item")
            self._refresh_all_views()

    def _on_move_map_pin(self, item_id: str, nx: float, ny: float) -> None:
        if update_item_coords(self.db, item_id, nx, ny, db_save_path=self._db_override_save_path):
            self.sfx.play("save")
            self._render_map_tab()
            self.save_status_label.configure(text=f"● Saved new pin coords ({nx:.3f}, {ny:.3f})", text_color=self.theme["accent_teal"])

    def _on_import_pack(self) -> None:
        fp = filedialog.askopenfilename(
            title="Import GTA 6 Database / Community Patch Pack (.json)",
            filetypes=[("JSON Database Pack", "*.json"), ("All Files", "*.*")],
        )
        if not fp:
            return
        try:
            added, updated = import_database_pack(self.db, Path(fp), db_save_path=self._db_override_save_path)
            self.sfx.play("cutoff_clear" if (added or updated) else "save")
            self._refresh_all_views()
            messagebox.showinfo(
                "Pack Imported",
                f"Successfully merged {Path(fp).name}!\n\nNew items added: {added}\nExisting items updated: {updated}\n\nYour profile checkmarks were preserved.",
            )
        except Exception as exc:
            messagebox.showerror("Import Failed", f"Could not import JSON pack:\n{exc}")

    def _on_export_pack(self, custom_only: bool) -> None:
        default_name = "GTA6_Custom_Patch_Pack.json" if custom_only else "GTA6_Full_Database_Export.json"
        fp = filedialog.asksaveasfilename(
            title="Export Custom Patch Pack" if custom_only else "Export Full Database",
            initialfile=default_name,
            defaultextension=".json",
            filetypes=[("JSON Pack", "*.json")],
        )
        if not fp:
            return
        out, count = export_database_pack(self.db, Path(fp), custom_only=custom_only)
        self.sfx.play("save")
        messagebox.showinfo("Export Complete", f"Exported {count} item(s) to:\n{out}")

    def _on_reset_database(self) -> None:
        if not messagebox.askyesno(
            "Reset Database",
            "Restore the default built-in GTA 6 True 100% Guide database?\n\n(Your saved profiles and checkmarks will NOT be deleted, but custom database edits will be reset.)",
        ):
            return
        self.db = reset_database_to_bundled(self._db_override_save_path)
        self._refresh_all_views()
        self.sfx.play("save")
        self.save_status_label.configure(text="● Restored default guide database", text_color=self.theme["accent_amber"])

    # =========================================================================
    # PROFILE SYNC & PERSISTENCE
    # =========================================================================
    def _refresh_profile_dropdown(self) -> None:
        listed = self.profile_mgr.list_profiles()
        names = [name for name, _ in listed]
        cur_name = self.profile.get("profile_name", "Main Playthrough")
        if cur_name not in names:
            names.insert(0, cur_name)
        self.profile_dropdown.configure(values=names)
        self.profile_dropdown_var.set(cur_name)

    def _apply_profile_to_ui(self) -> None:
        self._suppress_events = True
        try:
            self._refresh_profile_dropdown()
            mission = get_mission_by_id(self.db, self.profile.get("current_mission_id", "m00_gone_fishing"))
            self.mission_var.set(mission["dropdown_label"])
            t_val = self.profile.get("current_time_filter", self.db["time_options"][0])
            if t_val not in self.db["time_options"]:
                t_val = self.db["time_options"][0]
            self.time_var.set(t_val)
            self.include_anytime_var.set(bool(self.profile.get("include_anytime", True)))
            self.scope_var.set(self.profile.get("chapter_scope", "All Open Regions"))
            self.category_var.set(self.profile.get("category_filter", "All Categories"))
            self.character_var.set(self.profile.get("character_filter", "All Characters"))
            self.sort_var.set(self.profile.get("sort_mode", "Region → Time of Day"))
            self.hide_completed_var.set(bool(self.profile.get("hide_completed", False)))
            self.include_official_var.set(bool(self.profile.get("include_official_35_in_freeroam", False)))
            self.playstyle_var.set(self.profile.get("playstyle_mode", "Dual"))
            self.autosave_var.set(bool(self.profile.get("auto_save", True)))
            self.region_var.set("All Regions")
        finally:
            self._suppress_events = False

    def _capture_ui_to_profile(self) -> None:
        mission = get_mission_by_label(self.db, self.mission_var.get())
        self.profile["current_mission_id"] = mission["id"]
        self.profile["current_time_filter"] = self.time_var.get()
        self.profile["include_anytime"] = bool(self.include_anytime_var.get())
        self.profile["chapter_scope"] = self.scope_var.get()
        self.profile["category_filter"] = self.category_var.get()
        self.profile["character_filter"] = self.character_var.get()
        self.profile["sort_mode"] = self.sort_var.get()
        self.profile["hide_completed"] = bool(self.hide_completed_var.get())
        self.profile["include_official_35_in_freeroam"] = bool(self.include_official_var.get())
        self.profile["playstyle_mode"] = self.playstyle_var.get()
        self.profile["auto_save"] = bool(self.autosave_var.get())

    def _maybe_autosave(self, status_msg: str = "Auto-saved") -> None:
        self._capture_ui_to_profile()
        if self.profile.get("auto_save", True):
            self.current_profile_path = self.profile_mgr.save_profile(self.profile, self.current_profile_path)
            self.save_status_label.configure(text=f"● {status_msg} ({self.current_profile_path.name})", text_color=self.theme["accent_teal"])
        else:
            self.save_status_label.configure(text="● Unsaved changes", text_color=self.theme["accent_amber"])

    def _on_profile_selected(self, selected_name: str) -> None:
        if self._suppress_events:
            return
        if self.profile.get("auto_save", True):
            self._maybe_autosave("Saved before switch")
        for name, path in self.profile_mgr.list_profiles():
            if name == selected_name:
                self.profile = self.profile_mgr.load_profile(path)
                self.current_profile_path = path
                self._apply_profile_to_ui()
                self._refresh_all_views()
                self.sfx.play("save")
                self.save_status_label.configure(text=f"● Loaded profile: {name}", text_color=self.theme["accent_teal"])
                return

    def _on_new_profile(self) -> None:
        dialog = ctk.CTkInputDialog(
            text="Enter a name for the new GTA 6 profile (e.g., Clean Pro Run, Psycho Sandbox):",
            title="New Profile",
        )
        name = dialog.get_input()
        if not name or not name.strip():
            return
        name = name.strip()
        new_prof = self.profile_mgr.create_default_profile(name)
        new_path = self.profile_mgr.save_profile(new_prof)
        self.profile = new_prof
        self.current_profile_path = new_path
        self._apply_profile_to_ui()
        self._refresh_all_views()
        self.sfx.play("save")
        self.save_status_label.configure(text=f"● Created profile: {name}", text_color=self.theme["accent_green"])

    def _on_save_profile(self) -> None:
        self._capture_ui_to_profile()
        self.current_profile_path = self.profile_mgr.save_profile(self.profile, self.current_profile_path)
        self._refresh_profile_dropdown()
        self.sfx.play("save")
        self.save_status_label.configure(text=f"● Saved to {self.current_profile_path.name}", text_color=self.theme["accent_green"])

    def _on_save_as_profile(self) -> None:
        self._capture_ui_to_profile()
        file_path = filedialog.asksaveasfilename(
            title="Save Profile As",
            initialdir=str(self.profile_mgr.profiles_dir),
            initialfile=self.current_profile_path.name,
            defaultextension=".json",
            filetypes=[("GTA 6 Profile JSON", "*.json"), ("All Files", "*.*")],
        )
        if not file_path:
            return
        p = Path(file_path)
        self.profile["profile_name"] = p.stem.replace("_", " ")
        self.current_profile_path = self.profile_mgr.save_profile(self.profile, p)
        self._refresh_profile_dropdown()
        self.sfx.play("save")
        self.save_status_label.configure(text=f"● Saved as {p.name}", text_color=self.theme["accent_green"])

    def _on_load_profile_file(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Load GTA 6 Profile",
            initialdir=str(self.profile_mgr.profiles_dir),
            filetypes=[("GTA 6 Profile JSON", "*.json"), ("All Files", "*.*")],
        )
        if not file_path:
            return
        try:
            p = Path(file_path)
            self.profile = self.profile_mgr.load_profile(p)
            self.current_profile_path = p
            self._apply_profile_to_ui()
            self._refresh_all_views()
            self.sfx.play("save")
            self.save_status_label.configure(text=f"● Loaded {p.name}", text_color=self.theme["accent_teal"])
        except Exception as exc:
            messagebox.showerror("Load Profile Error", f"Could not load profile:\n{exc}")

    def _on_export_summary(self) -> None:
        self._capture_ui_to_profile()
        default_name = f"{self.current_profile_path.stem}_Progress_Report.txt"
        file_path = filedialog.asksaveasfilename(
            title="Export Progress Report",
            initialdir=str(self.profile_mgr.profiles_dir.parent),
            initialfile=default_name,
            defaultextension=".txt",
            filetypes=[("Text Report", "*.txt")],
        )
        if not file_path:
            return
        out = self.profile_mgr.export_summary_text(self.db, self.profile, Path(file_path))
        self.sfx.play("save")
        self.save_status_label.configure(text=f"● Exported {out.name}", text_color=self.theme["accent_teal"])
        messagebox.showinfo("Report Exported", f"Completion report saved to:\n{out}")

    def _on_playstyle_changed(self, _value: str) -> None:
        if self._suppress_events:
            return
        self._maybe_autosave("Updated playstyle")
        self._mark_all_tabs_dirty_and_render_active()

    def _on_autosave_toggled(self) -> None:
        self.profile["auto_save"] = bool(self.autosave_var.get())
        if self.profile["auto_save"]:
            self._maybe_autosave("Auto-save enabled")

    def _on_close(self) -> None:
        try:
            self._capture_ui_to_profile()
            if self.profile.get("auto_save", True):
                self.profile_mgr.save_profile(self.profile, self.current_profile_path)
        except Exception:
            pass
        self.destroy()

    # =========================================================================
    # ITEM STATE MUTATION & LAZY TAB RENDERING
    # =========================================================================
    def _on_tab_changed(self) -> None:
        active = self.tabview.get()
        if active in self._dirty_tabs:
            self._render_tab_by_name(active)

    def _render_tab_by_name(self, tab_name: str) -> None:
        self._dirty_tabs.discard(tab_name)
        if tab_name == "Welcome & Guide":
            # Ensure banner/freeroam data stays primed
            self._last_freeroam_items = self._current_filtered_items()
            self._update_banner(self._last_freeroam_items)
        elif tab_name == "Free Roam Checklist":
            self._render_freeroam_tab()
        elif tab_name == "Interactive Leonida Map":
            self._render_map_tab()
        elif tab_name == "Official 35-Item Index":
            self._render_official_tab()
        elif tab_name == "15-Slot Save Architecture":
            self._render_slots_tab()
        elif tab_name == "Master Database & Missables Audit":
            self._render_audit_tab()

    def _mark_all_tabs_dirty_and_render_active(self) -> None:
        self._dirty_tabs.update(ALL_TAB_NAMES)
        self._render_tab_by_name(self.tabview.get())

    def _set_item_checked(self, item_id: str, is_checked: bool, source_tab: str = "freeroam") -> None:
        mission = self._current_mission()
        stage = mission["stage"]
        prev_lc = len(get_missables_audit(self.db, stage, self.profile["checked_items"])["last_chance"])

        checked = self.profile["checked_items"]
        if is_checked:
            checked[item_id] = True
        else:
            checked.pop(item_id, None)

        # Smart Audio Feedback (Item #9)
        if is_checked:
            new_lc = len(get_missables_audit(self.db, stage, checked)["last_chance"])
            item_obj = next((x for x in self.db["checklist_items"] if x["id"] == item_id), None)
            if prev_lc > 0 and new_lc == 0:
                self.sfx.play("cutoff_clear")
            elif item_obj and item_obj.get("is_missable"):
                self.sfx.play("missable")
            else:
                self.sfx.play("check")
        else:
            self.sfx.play("uncheck")

        self._maybe_autosave("Progress saved")
        self._update_header_stats()
        self._update_banner(self._last_freeroam_items)

        tab_map = {
            "freeroam": "Free Roam Checklist",
            "map": "Interactive Leonida Map",
            "official": "Official 35-Item Index",
            "slots": "15-Slot Save Architecture",
            "audit": "Master Database & Missables Audit",
        }
        src_name = tab_map.get(source_tab, "")
        for tn in ALL_TAB_NAMES:
            if tn != src_name:
                self._dirty_tabs.add(tn)

        if source_tab == "freeroam" and self.hide_completed_var.get():
            self._render_freeroam_tab()
        elif source_tab == "map":
            self._render_map_tab()
        elif source_tab == "official" and self._official_hide_done_var.get():
            self._render_official_tab()
        elif source_tab == "audit":
            self._render_audit_tab()
        elif source_tab == "banner" and self.tabview.get() == "15-Slot Save Architecture":
            self._render_slots_tab()

    def _set_item_counter(self, item_id: str, new_val: int, max_val: int, source_tab: str = "freeroam") -> None:
        clamped = max(0, min(new_val, max_val))
        self.profile["item_counters"][item_id] = clamped
        if max_val > 0 and clamped >= max_val:
            self.profile["checked_items"][item_id] = True
            self.sfx.play("missable")
        elif max_val > 0 and clamped < max_val and self.profile["checked_items"].get(item_id):
            self.profile["checked_items"].pop(item_id, None)
            self.sfx.play("uncheck")
        else:
            self.sfx.play("check")
        self._maybe_autosave("Counter saved")
        self._update_header_stats()
        self._mark_all_tabs_dirty_and_render_active()

    def _edit_item_note(self, item_id: str, title: str) -> None:
        existing = self.profile["item_notes"].get(item_id, "")
        dialog = ctk.CTkInputDialog(
            text=f"Personal note for:\n{title}\n\n(Current: {existing or 'None'})",
            title="Item Note",
        )
        val = dialog.get_input()
        if val is None:
            return
        val = val.strip()
        if val:
            self.profile["item_notes"][item_id] = val
        else:
            self.profile["item_notes"].pop(item_id, None)
        self._maybe_autosave("Note saved")
        self._mark_all_tabs_dirty_and_render_active()

    # =========================================================================
    # FILTER EVENTS & REFRESH ORCHESTRATION
    # =========================================================================
    def _current_mission(self) -> dict[str, Any]:
        return get_mission_by_label(self.db, self.mission_var.get())

    def _current_filtered_items(self) -> list[dict[str, Any]]:
        mission = self._current_mission()
        return get_window_items(
            self.db,
            stage=mission["stage"],
            time_filter=self.time_var.get(),
            include_anytime=bool(self.include_anytime_var.get()),
            region_filter=self.region_var.get(),
            chapter_scope=self.scope_var.get(),
            category_filter=self.category_var.get(),
            character_filter=self.character_var.get(),
            search_query=self.search_var.get(),
            hide_completed=bool(self.hide_completed_var.get()),
            checked_items=self.profile["checked_items"],
            include_official_35=bool(self.include_official_var.get()),
            sort_mode=self.sort_var.get(),
        )

    def _on_mission_or_filter_changed(self, _value: Any = None) -> None:
        if self._suppress_events:
            return
        mission = self._current_mission()
        regions = get_available_regions_for_stage(
            self.db, mission["stage"], include_official_35=bool(self.include_official_var.get())
        )
        self.region_menu.configure(values=regions)
        if self.region_var.get() not in regions:
            self.region_var.set("All Regions")

        self._maybe_autosave("Filter updated")
        self._update_header_stats()
        self._mark_all_tabs_dirty_and_render_active()

    def _on_search_typed(self, *_args: Any) -> None:
        if self._suppress_events:
            return
        if self._search_after_id:
            self.after_cancel(self._search_after_id)
        self._search_after_id = self.after(180, self._mark_all_tabs_dirty_and_render_active)

    def _on_banner_anchor_toggled(self) -> None:
        mission = self._current_mission()
        self._set_item_checked(mission["save_slot_id"], bool(self.anchor_checkbox_var.get()), source_tab="banner")

    def _jump_to_missed_audit(self) -> None:
        self.tabview.set("Master Database & Missables Audit")
        self._set_audit_filter("missed")

    def _refresh_all_views(self) -> None:
        mission = self._current_mission()
        regions = get_available_regions_for_stage(
            self.db, mission["stage"], include_official_35=bool(self.include_official_var.get())
        )
        self.region_menu.configure(values=regions)
        if self.region_var.get() not in regions:
            self.region_var.set("All Regions")
        self._update_header_stats()
        self._mark_all_tabs_dirty_and_render_active()

    # =========================================================================
    # HEADER & BANNER UPDATES
    # =========================================================================
    def _update_header_stats(self) -> None:
        mission = self._current_mission()
        stats = compute_stats(self.db, self.profile["checked_items"], mission["stage"])
        self.overall_progress_bar.set(stats["pct_all"] / 100.0)
        self.stats_label.configure(
            text=(
                f"True 100% Progress: {stats['done_all']} / {stats['total_all']} ({stats['pct_all']:.1f}%)   •   "
                f"Missables Secured: {stats['done_missables']} / {stats['total_missables']}   •   "
                f"Official 35: {stats['done_official']} / {stats['total_official']}   •   "
                f"Save Anchors: {stats['done_slots']} / {stats['total_slots']}"
            )
        )

    def _update_banner(self, shown_items: list[dict[str, Any]] | None = None) -> None:
        t = self.theme
        mission = self._current_mission()
        stage = mission["stage"]
        checked = self.profile["checked_items"]
        audit = get_missables_audit(self.db, stage, checked)

        self.window_title_label.configure(text=f"WINDOW: {mission['window_title']}")
        self.next_cutoff_label.configure(text=f"NEXT CUTOFF: {mission['next_cutoff']}")

        if shown_items is not None:
            done_in_view = sum(1 for it in shown_items if checked.get(it["id"], False))
            lc_in_view = sum(1 for it in shown_items if it["is_missable"] and it["end_stage"] == stage and not checked.get(it["id"], False))
            lc_txt = f"  |  {lc_in_view} LAST CHANCE!" if lc_in_view else ""
            self.window_count_label.configure(
                text=f"Showing {len(shown_items)} items ({done_in_view}/{len(shown_items)} done){lc_txt}",
                text_color=t["accent_pink"] if lc_in_view else t["accent_teal"],
            )

        slot_id = mission["save_slot_id"]
        self.anchor_checkbox_var.set(bool(checked.get(slot_id, False)))
        self.anchor_checkbox.configure(text=f"Save Anchor Tip: {mission['save_slot_tip']}")

        if audit["missed"]:
            self.missed_alert_btn.configure(text=f"⚠ {len(audit['missed'])} Missed Before Current Stage — Inspect")
            self.missed_alert_btn.pack(side="right", padx=(8, 0))
        else:
            self.missed_alert_btn.pack_forget()

    # =========================================================================
    # RENDER TAB 1: FREE ROAM CHECKLIST & TAB 2: MAP
    # =========================================================================
    def _clear_frame(self, frame: ctk.CTkBaseClass) -> None:
        for child in frame.winfo_children():
            child.destroy()

    def _render_freeroam_tab(self) -> None:
        self._clear_frame(self.freeroam_scroll)
        mission = self._current_mission()
        stage = mission["stage"]
        items = self._current_filtered_items()
        self._last_freeroam_items = items
        self._update_banner(items)

        t = self.theme
        if not items:
            empty = ctk.CTkFrame(self.freeroam_scroll, fg_color=t["bg_panel"], corner_radius=10)
            empty.pack(fill="x", padx=8, pady=20)
            ctk.CTkLabel(empty, text="No items match the current mission, time of day, character, and filter settings.", font=ctk.CTkFont(size=self._fs(14), weight="bold"), text_color=t["text_secondary"]).pack(pady=(18, 6))
            ctk.CTkLabel(empty, text="Tip: Try selecting 'All Times (Full Window)', 'All Characters', or clearing the search box.", font=ctk.CTkFont(size=self._fs(12)), text_color=t["text_muted"]).pack(pady=(0, 18))
            return

        group_by_region = self.sort_var.get() == "Region → Time of Day"
        last_region = None
        for it in items:
            if group_by_region and it["region"] != last_region:
                last_region = it["region"]
                self._add_section_divider(self.freeroam_scroll, f"REGION: {last_region.upper()}", t["accent_teal"])
            self._build_item_card(self.freeroam_scroll, it, stage, source_tab="freeroam")

    def _render_map_tab(self) -> None:
        mission = self._current_mission()
        items = self._current_filtered_items()
        self._last_freeroam_items = items
        self.map_panel.set_data(items, self.profile["checked_items"], mission["stage"])

    def _add_section_divider(self, parent: ctk.CTkBaseClass, text: str, color: str) -> None:
        hdr = ctk.CTkFrame(parent, fg_color="transparent")
        hdr.pack(fill="x", padx=6, pady=(10, 3))
        ctk.CTkLabel(hdr, text=text, font=ctk.CTkFont(size=self._fs(12), weight="bold"), text_color=color).pack(side="left")
        ctk.CTkFrame(hdr, height=1, fg_color=self.theme["border_subtle"]).pack(side="left", fill="x", expand=True, padx=(10, 0), pady=2)

    def _make_pill(self, parent: ctk.CTkBaseClass, text: str, bg: str, fg: str) -> ctk.CTkLabel:
        pill = ctk.CTkLabel(
            parent, text=f" {text} ", fg_color=bg, text_color=fg,
            corner_radius=5, font=ctk.CTkFont(size=self._fs(10), weight="bold"), height=20,
        )
        pill.pack(side="left", padx=(0, 5))
        return pill

    def _build_item_card(
        self,
        parent: ctk.CTkBaseClass,
        it: dict[str, Any],
        current_stage: int,
        source_tab: str = "freeroam",
        extra_badge: tuple[str, str, str] | None = None,
    ) -> None:
        t = self.theme
        item_id = it["id"]
        is_done = bool(self.profile["checked_items"].get(item_id, False))
        is_missable = bool(it["is_missable"])
        is_last_chance = is_missable and (it["end_stage"] == current_stage) and not is_done

        if is_done:
            card_bg, border_col, border_w = t["bg_card_done"], t["border_done"], 1
        elif is_last_chance:
            card_bg, border_col, border_w = t["bg_card_lc"], t["accent_pink"], 2
        elif is_missable:
            card_bg, border_col, border_w = t["bg_card"], t["border_missable"], 1
        else:
            card_bg, border_col, border_w = t["bg_card"], t["border_subtle"], 1

        card = ctk.CTkFrame(parent, fg_color=card_bg, corner_radius=8, border_width=border_w, border_color=border_col)
        card.pack(fill="x", padx=6, pady=4)

        top_row = ctk.CTkFrame(card, fg_color="transparent")
        top_row.pack(fill="x", padx=10, pady=(8, 4))

        chk_var = tk.BooleanVar(value=is_done)
        title_font = ctk.CTkFont(size=self._fs(13), weight="bold", overstrike=is_done)
        title_color = t["text_muted"] if is_done else t["text_primary"]

        cb_holder: list[ctk.CTkCheckBox] = []

        def on_toggle(iid: str = item_id, var: tk.BooleanVar = chk_var, frm: ctk.CTkFrame = card) -> None:
            checked_now = bool(var.get())
            if checked_now:
                frm.configure(fg_color=t["bg_card_done"], border_color=t["border_done"], border_width=1)
                if cb_holder:
                    cb_holder[0].configure(text_color=t["text_muted"], font=ctk.CTkFont(size=self._fs(13), weight="bold", overstrike=True))
            else:
                still_lc = is_missable and (it["end_stage"] == current_stage)
                frm.configure(
                    fg_color=t["bg_card_lc"] if still_lc else t["bg_card"],
                    border_color=t["accent_pink"] if still_lc else (t["border_missable"] if is_missable else t["border_subtle"]),
                    border_width=2 if still_lc else 1,
                )
                if cb_holder:
                    cb_holder[0].configure(text_color=t["text_primary"], font=ctk.CTkFont(size=self._fs(13), weight="bold", overstrike=False))
            self._set_item_checked(iid, checked_now, source_tab=source_tab)

        cb = ctk.CTkCheckBox(
            top_row, text=it["title"], variable=chk_var, command=on_toggle,
            checkbox_width=20, checkbox_height=20,
            fg_color=t["accent_teal"] if not is_missable else t["accent_pink"],
            hover_color="#00B8A3" if not is_missable else "#D92373",
            border_color=t["accent_pink"] if is_last_chance else t["border_subtle"],
            font=title_font, text_color=title_color,
        )
        cb_holder.append(cb)
        cb.pack(side="left", anchor="w")

        # Right side controls: Counter + Note + Edit
        right_ctrl = ctk.CTkFrame(top_row, fg_color="transparent")
        right_ctrl.pack(side="right", anchor="e")

        pmax = int(it.get("progress_max", 0))
        if pmax > 0:
            cur_cnt = int(self.profile["item_counters"].get(item_id, pmax if is_done else 0))
            cnt_frame = ctk.CTkFrame(right_ctrl, fg_color=t["bg_elevated"], corner_radius=6)
            cnt_frame.pack(side="left", padx=(0, 6))
            ctk.CTkButton(cnt_frame, text="−", width=24, height=22, fg_color="transparent", hover_color=t["btn_neutral_hover"], text_color=t["text_primary"], font=ctk.CTkFont(size=13, weight="bold"), command=lambda iid=item_id, c=cur_cnt, m=pmax: self._set_item_counter(iid, c - 1, m, source_tab)).pack(side="left", padx=2)
            ctk.CTkLabel(cnt_frame, text=f"{cur_cnt} / {pmax}", font=ctk.CTkFont(size=self._fs(11), weight="bold"), text_color=t["accent_green"] if cur_cnt >= pmax else t["accent_teal"], width=52).pack(side="left")
            ctk.CTkButton(cnt_frame, text="+", width=24, height=22, fg_color="transparent", hover_color=t["btn_neutral_hover"], text_color=t["text_primary"], font=ctk.CTkFont(size=13, weight="bold"), command=lambda iid=item_id, c=cur_cnt, m=pmax: self._set_item_counter(iid, c + 1, m, source_tab)).pack(side="left", padx=2)

        has_note = bool(self.profile["item_notes"].get(item_id))
        ctk.CTkButton(
            right_ctrl, text="Note ★" if has_note else "Note", width=52, height=22, corner_radius=5,
            fg_color=t["accent_amber_dark"] if has_note else t["btn_neutral"],
            hover_color=t["btn_neutral_hover"],
            text_color=t["accent_amber"] if has_note else t["text_secondary"],
            font=ctk.CTkFont(size=self._fs(10), weight="bold"),
            command=lambda iid=item_id, title_s=it["title"]: self._edit_item_note(iid, title_s),
        ).pack(side="left", padx=(0, 4))

        ctk.CTkButton(
            right_ctrl, text="Edit", width=44, height=22, corner_radius=5,
            fg_color=t["btn_neutral"], hover_color=t["btn_neutral_hover"],
            text_color=t["text_secondary"], font=ctk.CTkFont(size=self._fs(10), weight="bold"),
            command=lambda item_obj=it: self._open_edit_item_dialog(item_obj),
        ).pack(side="left")

        # Badges Row
        badge_row = ctk.CTkFrame(card, fg_color="transparent")
        badge_row.pack(fill="x", padx=36, pady=(0, 4))

        if extra_badge:
            self._make_pill(badge_row, extra_badge[0], extra_badge[1], extra_badge[2])

        if is_last_chance:
            self._make_pill(badge_row, "LAST CHANCE — EXPIRES NEXT CUTOFF!", t["accent_pink"], "#FFFFFF")
        if is_missable:
            self._make_pill(badge_row, "MISSABLE", t["accent_pink_dark"], t["accent_pink"] if t["appearance"] == "light" else "#FF75B5")

        # Protagonist Character Tag Pill (Jason Only / Lucia Only / Preferred / Both Together)
        ctag = it.get("character_tag", "")
        if ctag:
            c_palette = CHARACTER_BADGE_COLORS_LIGHT if t["appearance"] == "light" else CHARACTER_BADGE_COLORS
            c_bg, c_fg = c_palette.get(ctag, (t["bg_elevated"], t["text_primary"]))
            self._make_pill(badge_row, f"★ {ctag.upper()}", c_bg, c_fg)

        self._make_pill(badge_row, it["region"], t["accent_teal_dark"], t["accent_teal"])

        time_palette = TIME_BADGE_COLORS_LIGHT if t["appearance"] == "light" else TIME_BADGE_COLORS_DARK
        t_bg, t_fg = time_palette.get(it["time_of_day"], (t["bg_elevated"], t["text_secondary"]))
        self._make_pill(badge_row, f"Time: {it['time_of_day']}", t_bg, t_fg)

        self._make_pill(badge_row, it["category"], t["bg_elevated"], t["text_secondary"])

        if it.get("is_custom"):
            self._make_pill(badge_row, "CUSTOM", t["accent_amber_dark"], t["accent_amber"])

        pr = int(it.get("psycho_rating", 0))
        if pr > 0:
            p_bg, p_fg = PSYCHO_COLORS.get(pr, ("#4C1B1E", "#FF5E5B"))
            self._make_pill(badge_row, f"Psycho {pr}/5", p_bg, p_fg)

        if it.get("reward"):
            r_bg = "#D7F5E5" if t["appearance"] == "light" else "#1C2E24"
            r_fg = "#166534" if t["appearance"] == "light" else "#7BE495"
            self._make_pill(badge_row, f"Reward: {it['reward']}", r_bg, r_fg)

        # Cutoff line
        if it.get("cutoff_text"):
            ctk.CTkLabel(
                card, text=f"Cutoff: {it['cutoff_text']}",
                font=ctk.CTkFont(size=self._fs(11), weight="bold"),
                text_color=t["text_muted"] if is_done else t["cutoff_text"], anchor="w",
            ).pack(fill="x", padx=36, pady=(0, 2))

        # Character Note (if applicable)
        if it.get("character_note"):
            c_palette = CHARACTER_BADGE_COLORS_LIGHT if t["appearance"] == "light" else CHARACTER_BADGE_COLORS
            _, c_fg = c_palette.get(ctag, (t["bg_elevated"], t["accent_indigo"]))
            ctk.CTkLabel(
                card, text=f"{ctag}: {it['character_note']}",
                font=ctk.CTkFont(size=self._fs(11), weight="bold"),
                text_color=t["text_muted"] if is_done else c_fg,
                wraplength=1120, justify="left", anchor="w",
            ).pack(fill="x", padx=36, pady=(0, 2))

        if it.get("description"):
            ctk.CTkLabel(
                card, text=it["description"], font=ctk.CTkFont(size=self._fs(12)),
                text_color=t["text_muted"] if is_done else t["text_body"],
                wraplength=1120, justify="left", anchor="w",
            ).pack(fill="x", padx=36, pady=(0, 3))

        lens = self.playstyle_var.get()
        if it.get("pro_outcome") and lens in ("Dual", "Professional"):
            ctk.CTkLabel(
                card, text=f"Professional: {it['pro_outcome']}",
                font=ctk.CTkFont(size=self._fs(11), weight="bold" if lens == "Professional" else "normal"),
                text_color=t["text_muted"] if is_done else t["pro_text"],
                wraplength=1120, justify="left", anchor="w",
            ).pack(fill="x", padx=36, pady=(0, 2))

        if it.get("psycho_outcome") and lens in ("Dual", "Psycho"):
            rating_str = f" ({pr}/5)" if pr > 0 else ""
            ctk.CTkLabel(
                card, text=f"Psycho{rating_str}: {it['psycho_outcome']}",
                font=ctk.CTkFont(size=self._fs(11), weight="bold" if lens == "Psycho" else "normal"),
                text_color=t["text_muted"] if is_done else t["psycho_text"],
                wraplength=1120, justify="left", anchor="w",
            ).pack(fill="x", padx=36, pady=(0, 2))

        note_txt = self.profile["item_notes"].get(item_id, "").strip()
        if note_txt:
            ctk.CTkLabel(
                card, text=f"Note: {note_txt}", font=ctk.CTkFont(size=self._fs(11), slant="italic"),
                text_color=t["accent_amber"], wraplength=1120, justify="left", anchor="w",
            ).pack(fill="x", padx=36, pady=(0, 4))

        ctk.CTkFrame(card, height=4, fg_color="transparent").pack()

    # =========================================================================
    # RENDER TAB 3: OFFICIAL 35-ITEM INDEX
    # =========================================================================
    def _render_official_tab(self) -> None:
        self._clear_frame(self.official_scroll)
        mission = self._current_mission()
        stage = mission["stage"]
        checked = self.profile["checked_items"]
        t = self.theme

        group_filter = self._official_group_var.get()
        q = self._official_search_var.get().strip().lower()
        hide_done = bool(self._official_hide_done_var.get())

        items = self.db["official_35_items"]
        done_total = sum(1 for it in items if checked.get(it["id"], False))
        self.official_count_label.configure(text=f"Official Index: {done_total} / {len(items)} Completed")

        last_group = None
        shown = 0
        for it in items:
            grp = it["source_section"]
            if group_filter != "All Groups" and grp != group_filter:
                continue
            if hide_done and checked.get(it["id"], False):
                continue
            if q:
                blob = f"{it['title']} {it['region']} {it.get('character_tag', '')} {it['description']} {it['pro_outcome']} {it['psycho_outcome']}".lower()
                if q not in blob:
                    continue

            if grp != last_group:
                last_group = grp
                self._add_section_divider(self.official_scroll, f"COLLECTION: {grp.upper()}", t["accent_teal"])

            extra_badge = None
            if stage in it.get("unavailable_stages", []):
                extra_badge = ("UNAVAILABLE IN CURRENT CHAPTER", "#591522", "#FF8A95")
            elif stage < it["start_stage"]:
                unlock_m = self.db["missions"][it["start_stage"]]["mission_name"]
                extra_badge = (f"UNLOCKS LATER ({unlock_m})", "#28224A", "#B4A6FF")

            self._build_item_card(self.official_scroll, it, stage, source_tab="official", extra_badge=extra_badge)
            shown += 1

        if shown == 0:
            ctk.CTkLabel(self.official_scroll, text="No items match your filter.", font=ctk.CTkFont(size=self._fs(13)), text_color=t["text_muted"]).pack(pady=24)

    # =========================================================================
    # RENDER TAB 4: 15-SLOT SAVE ARCHITECTURE
    # =========================================================================
    def _render_slots_tab(self) -> None:
        self._clear_frame(self.slots_scroll)
        t = self.theme
        mission = self._current_mission()
        rec_slot_id = mission["save_slot_id"]
        checked = self.profile["checked_items"]

        for s in self.db["save_slots"]:
            sid = s["id"]
            is_done = bool(checked.get(sid, False))
            is_rec = sid == rec_slot_id

            card_bg = t["bg_card_done"] if is_done else (t["accent_amber_dark"] if is_rec else t["bg_card"])
            border_col = t["border_done"] if is_done else (t["accent_amber"] if is_rec else t["border_subtle"])

            card = ctk.CTkFrame(self.slots_scroll, fg_color=card_bg, corner_radius=8, border_width=2 if is_rec else 1, border_color=border_col)
            card.pack(fill="x", padx=6, pady=4)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=12, pady=(8, 4))

            var = tk.BooleanVar(value=is_done)
            ctk.CTkCheckBox(
                top, text=f"{s['slot']}  —  {s['phase']}", variable=var,
                command=lambda slot_id=sid, v=var: self._set_item_checked(slot_id, bool(v.get()), source_tab="slots"),
                checkbox_width=20, checkbox_height=20, fg_color=t["accent_amber"],
                font=ctk.CTkFont(size=self._fs(13), weight="bold"),
                text_color=t["text_muted"] if is_done else t["text_primary"],
            ).pack(side="left")

            if is_rec:
                self._make_pill(top, "★ RECOMMENDED FOR CURRENT MISSION", t["accent_amber_dark"], t["accent_amber"])

            ctk.CTkLabel(
                card, text=s["purpose"], font=ctk.CTkFont(size=self._fs(12)),
                text_color=t["text_muted"] if is_done else t["text_body"],
                wraplength=1080, justify="left", anchor="w",
            ).pack(fill="x", padx=38, pady=(0, 6))

            note_row = ctk.CTkFrame(card, fg_color="transparent")
            note_row.pack(fill="x", padx=38, pady=(0, 8))
            ctk.CTkLabel(note_row, text="Slot Note:", font=ctk.CTkFont(size=self._fs(11)), text_color=t["text_secondary"]).pack(side="left", padx=(0, 6))

            nvar = tk.StringVar(value=self.profile["slot_notes"].get(sid, ""))
            entry = ctk.CTkEntry(
                note_row, textvariable=nvar,
                placeholder_text="Optional note (e.g. $6,200 cash, 5/5 repairs done, backup date)...",
                height=26, fg_color=t["bg_dark"], border_color=t["border_subtle"],
                text_color=t["text_primary"], font=ctk.CTkFont(size=self._fs(11)),
            )
            entry.pack(side="left", fill="x", expand=True, padx=(0, 6))

            def save_slot_note(slot_id: str = sid, var_ref: tk.StringVar = nvar) -> None:
                val = var_ref.get().strip()
                if val:
                    self.profile["slot_notes"][slot_id] = val
                else:
                    self.profile["slot_notes"].pop(slot_id, None)
                self._maybe_autosave("Slot note saved")

            entry.bind("<FocusOut>", lambda _e, fn=save_slot_note: fn())
            entry.bind("<Return>", lambda _e, fn=save_slot_note: fn())

    # =========================================================================
    # RENDER TAB 5: MASTER DATABASE, MISSABLES AUDIT & PSYCHO SCALE
    # =========================================================================
    def _set_audit_filter(self, key: str) -> None:
        self._audit_filter = key
        self._render_audit_tab()

    def _render_audit_tab(self) -> None:
        self._clear_frame(self.audit_scroll)
        t = self.theme
        mission = self._current_mission()
        stage = mission["stage"]
        checked = self.profile["checked_items"]
        audit = get_missables_audit(self.db, stage, checked)

        total_db = len(self.db["checklist_items"]) + len(self.db["official_35_items"])
        labels = {
            "last_chance": f"Last Chance ({len(audit['last_chance'])})",
            "missed": f"Missed ({len(audit['missed'])})",
            "active": f"Active ({len(audit['active'])})",
            "upcoming": f"Upcoming ({len(audit['upcoming'])})",
            "secured": f"Secured ({len(audit['secured'])})",
            "all": f"All Items ({total_db})",
            "psycho_scale": "Psycho Scale (1–5)",
        }
        active_colors = {
            "last_chance": t["accent_pink"],
            "missed": t["accent_red"],
            "active": t["accent_amber"],
            "upcoming": t["accent_indigo"],
            "secured": t["accent_green"],
            "all": t["btn_save"],
            "psycho_scale": "#C0392B",
        }
        for k, btn in self._audit_buttons.items():
            is_act = k == self._audit_filter
            btn.configure(
                text=labels[k],
                fg_color=active_colors[k] if is_act else t["btn_neutral"],
                text_color="#FFFFFF" if is_act else t["text_primary"],
            )

        if self._audit_filter == "psycho_scale":
            self.audit_summary_label.configure(text="Criminal Profile Impact Legend (Page 1 of Guide)")
            self._render_psycho_scale()
            return

        q = self._audit_search_var.get().strip().lower()
        if self._audit_filter == "all":
            items = list(self.db["checklist_items"]) + list(self.db["official_35_items"])
        else:
            items = list(audit[self._audit_filter])

        if q:
            items = [
                it for it in items
                if q in " ".join([
                    it["title"], it["region"], it["category"],
                    it.get("character_tag", ""), it.get("character_note", ""),
                    it["description"], it["pro_outcome"], it["psycho_outcome"],
                    it["cutoff_text"], it["reward"],
                ]).lower()
            ]

        self.audit_summary_label.configure(text=f"Showing {len(items)} items")

        if not items:
            msg = "Awesome! Zero missed items from earlier cutoffs!" if self._audit_filter == "missed" else "All clear! No items in this audit category."
            ctk.CTkLabel(self.audit_scroll, text=msg, font=ctk.CTkFont(size=self._fs(14), weight="bold"), text_color=t["accent_green"] if self._audit_filter == "missed" else t["text_secondary"]).pack(pady=30)
            return

        for it in items:
            extra_badge = None
            if self._audit_filter == "missed":
                exp_stage = it["end_stage"]
                slot_id = self.db["missions"][exp_stage]["save_slot_id"]
                slot_obj = next((s for s in self.db["save_slots"] if s["id"] == slot_id), None)
                slot_lbl = slot_obj["slot"] if slot_obj else "Anchor Save"
                extra_badge = (f"EXPIRED — Reload {slot_lbl} if needed", "#591522", "#FF8A95")
            elif self._audit_filter == "upcoming":
                unlock_m = self.db["missions"][it["start_stage"]]["mission_name"]
                extra_badge = (f"UNLOCKS AT: {unlock_m}", "#24204A", "#B4A6FF")

            self._build_item_card(self.audit_scroll, it, stage, source_tab="audit", extra_badge=extra_badge)

    def _render_psycho_scale(self) -> None:
        t = self.theme
        intro = ctk.CTkFrame(self.audit_scroll, fg_color=t["bg_panel"], corner_radius=8, border_width=1, border_color=t["border_subtle"])
        intro.pack(fill="x", padx=6, pady=6)
        ctk.CTkLabel(intro, text="PSYCHO RATING SCALE — CRIMINAL PROFILE IMPACT LEGEND", font=ctk.CTkFont(size=self._fs(14), weight="bold"), text_color=t["accent_pink"]).pack(anchor="w", padx=12, pady=(10, 4))
        ctk.CTkLabel(
            intro,
            text="Every encounter in GTA 6 supports dual-lens outcomes: Professional (clean profile, best ending safe) vs. Psycho (1/5 to 5/5 chaos/payout). Use Save Slot 14 as your Psycho Sandbox Branch to test 4/5–5/5 options without tainting your clean run.",
            font=ctk.CTkFont(size=self._fs(12)), text_color=t["text_secondary"], wraplength=1120, justify="left",
        ).pack(anchor="w", padx=12, pady=(0, 10))

        for tier in self.db["psycho_scale"]:
            p_bg, p_fg = PSYCHO_COLORS[tier["rating"]]
            card = ctk.CTkFrame(self.audit_scroll, fg_color=t["bg_card"], corner_radius=8, border_width=1, border_color=p_fg)
            card.pack(fill="x", padx=6, pady=5)

            top = ctk.CTkFrame(card, fg_color="transparent")
            top.pack(fill="x", padx=12, pady=(10, 4))
            self._make_pill(top, f"PSYCHO {tier['label']}", p_bg, p_fg)
            ctk.CTkLabel(top, text=tier["classification"], font=ctk.CTkFont(size=self._fs(14), weight="bold"), text_color=p_fg).pack(side="left", padx=6)
            ctk.CTkLabel(card, text=tier["impact"], font=ctk.CTkFont(size=self._fs(12)), text_color=t["text_primary"], wraplength=1120, justify="left", anchor="w").pack(fill="x", padx=14, pady=(0, 10))


def main() -> None:
    app = GTA6CompanionApp()
    app.mainloop()


if __name__ == "__main__":
    main()
