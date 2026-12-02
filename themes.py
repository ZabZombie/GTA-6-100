"""
Theme Presets & Accessibility Font Scaling for GTA 6 True 100% Companion (v2.0).
Supports:
  - Vice Sunset Dark (default Neon-Noir)
  - Leonida Keys Light (bright coastal daylight)
  - High-Contrast Mode (accessibility ultra-contrast)
  - Midnight Stealth (low-glare second-monitor dark)
"""

from __future__ import annotations

from typing import Any

THEME_NAMES = [
    "Vice Sunset Dark",
    "Leonida Keys Light",
    "High-Contrast Mode",
    "Midnight Stealth",
]

FONT_SCALE_OPTIONS = {
    "Small (90%)": 0.90,
    "Normal (100%)": 1.00,
    "Large (115%)": 1.15,
    "Extra Large (130%)": 1.30,
}

THEMES: dict[str, dict[str, Any]] = {
    "Vice Sunset Dark": {
        "appearance": "dark",
        "bg_dark": "#0D1017",
        "bg_panel": "#151A25",
        "bg_card": "#1B2231",
        "bg_card_done": "#121822",
        "bg_card_lc": "#231727",
        "bg_elevated": "#222B3E",
        "bg_banner": "#1A1525",
        "border_subtle": "#2B364D",
        "border_done": "#1F4F3E",
        "border_missable": "#8C2C5E",
        "text_primary": "#F3F6FC",
        "text_secondary": "#A9B4C7",
        "text_muted": "#6B7890",
        "text_body": "#D0D9E8",
        "accent_pink": "#FF2E88",
        "accent_pink_dark": "#4A1530",
        "accent_teal": "#00D9C0",
        "accent_teal_dark": "#0E3D3A",
        "accent_amber": "#FFB020",
        "accent_amber_dark": "#47310D",
        "accent_red": "#FF4D5E",
        "accent_green": "#2ECC71",
        "accent_indigo": "#818CF8",
        "pro_text": "#4CEAD8",
        "psycho_text": "#FF7B89",
        "cutoff_text": "#FF85BA",
        "btn_neutral": "#222B3E",
        "btn_neutral_hover": "#2F3C56",
        "btn_save": "#125C54",
    },
    "Leonida Keys Light": {
        "appearance": "light",
        "bg_dark": "#EEF3F8",
        "bg_panel": "#FFFFFF",
        "bg_card": "#F8FAFD",
        "bg_card_done": "#EBF5F0",
        "bg_card_lc": "#FFF0F6",
        "bg_elevated": "#E1E8F2",
        "bg_banner": "#FFF3F8",
        "border_subtle": "#CBD6E4",
        "border_done": "#79C9A3",
        "border_missable": "#E05297",
        "text_primary": "#111827",
        "text_secondary": "#475569",
        "text_muted": "#7C8BA1",
        "text_body": "#1E293B",
        "accent_pink": "#D81B60",
        "accent_pink_dark": "#FDE2EC",
        "accent_teal": "#00897B",
        "accent_teal_dark": "#D9F5F1",
        "accent_amber": "#C97A00",
        "accent_amber_dark": "#FEF0D6",
        "accent_red": "#D32F2F",
        "accent_green": "#1E8E5A",
        "accent_indigo": "#4F46E5",
        "pro_text": "#00695C",
        "psycho_text": "#C62828",
        "cutoff_text": "#AD1457",
        "btn_neutral": "#DCE5F0",
        "btn_neutral_hover": "#C9D7E8",
        "btn_save": "#00796B",
    },
    "High-Contrast Mode": {
        "appearance": "dark",
        "bg_dark": "#000000",
        "bg_panel": "#0A0A0A",
        "bg_card": "#121212",
        "bg_card_done": "#08140C",
        "bg_card_lc": "#260015",
        "bg_elevated": "#1F1F1F",
        "bg_banner": "#1C0012",
        "border_subtle": "#6E7A8A",
        "border_done": "#00FF88",
        "border_missable": "#FF4DA6",
        "text_primary": "#FFFFFF",
        "text_secondary": "#E2E8F0",
        "text_muted": "#9CA3AF",
        "text_body": "#FFFFFF",
        "accent_pink": "#FF2A9D",
        "accent_pink_dark": "#4D002B",
        "accent_teal": "#00FFEA",
        "accent_teal_dark": "#003B36",
        "accent_amber": "#FFD400",
        "accent_amber_dark": "#473B00",
        "accent_red": "#FF3B3B",
        "accent_green": "#00FF88",
        "accent_indigo": "#A5B4FC",
        "pro_text": "#00FFEA",
        "psycho_text": "#FF6B6B",
        "cutoff_text": "#FF70C0",
        "btn_neutral": "#262626",
        "btn_neutral_hover": "#404040",
        "btn_save": "#007A6E",
    },
    "Midnight Stealth": {
        "appearance": "dark",
        "bg_dark": "#0B0E12",
        "bg_panel": "#11161D",
        "bg_card": "#161C25",
        "bg_card_done": "#10151B",
        "bg_card_lc": "#201720",
        "bg_elevated": "#1D2531",
        "bg_banner": "#161922",
        "border_subtle": "#242D3B",
        "border_done": "#224438",
        "border_missable": "#7D3559",
        "text_primary": "#DCE3EE",
        "text_secondary": "#8B98AB",
        "text_muted": "#596578",
        "text_body": "#BAC5D6",
        "accent_pink": "#D94A8C",
        "accent_pink_dark": "#3A1728",
        "accent_teal": "#2BB3A3",
        "accent_teal_dark": "#103230",
        "accent_amber": "#D49B35",
        "accent_amber_dark": "#382910",
        "accent_red": "#D9535F",
        "accent_green": "#3FA86B",
        "accent_indigo": "#7A84D6",
        "pro_text": "#4DC0B3",
        "psycho_text": "#E07782",
        "cutoff_text": "#E37BAA",
        "btn_neutral": "#1D2531",
        "btn_neutral_hover": "#2A3546",
        "btn_save": "#18524B",
    },
}

CHARACTER_BADGE_COLORS = {
    "Jason Only": ("#153D63", "#66C2FF"),
    "Lucia Only": ("#59194A", "#FF85D0"),
    "Jason Preferred": ("#12324A", "#8AD8FF"),
    "Lucia Preferred": ("#47193A", "#F9A8D4"),
    "Both Together": ("#143D38", "#5EEAD4"),
}

CHARACTER_BADGE_COLORS_LIGHT = {
    "Jason Only": ("#D8ECFF", "#0D47A1"),
    "Lucia Only": ("#FCE0F2", "#880E4F"),
    "Jason Preferred": ("#E3F3FF", "#1565C0"),
    "Lucia Preferred": ("#FDE8F5", "#AD1457"),
    "Both Together": ("#D7F5F0", "#00695C"),
}


def get_theme(name: str) -> dict[str, Any]:
    return THEMES.get(name, THEMES["Vice Sunset Dark"])


def scale_font(base_size: int, scale_label: str) -> int:
    factor = FONT_SCALE_OPTIONS.get(scale_label, 1.0)
    return max(8, int(round(base_size * factor)))
