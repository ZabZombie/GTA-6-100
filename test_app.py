"""
Comprehensive v2.0 verification suite for GTA 6 True 100% Master Completion Companion.
Tests:
  - Database v2.0 schema, cutoff filtering, time-of-day filtering & Character Tags
  - Interactive Leonida Map coordinates & Sweep Route Optimizer
  - Built-in Database Editor (Add/Edit/Delete) & Community Patch Pack Import/Export
  - Theme Presets, Font Scaling, Audio Chimes & UI Settings Persistence
  - Full GUI smoke test across all 5 tabs & live theme switching
"""

import tempfile
from pathlib import Path

from profile_manager import (
    ProfileManager,
    compute_stats,
    compute_sweep_route,
    delete_database_item,
    export_database_pack,
    get_missables_audit,
    get_window_items,
    import_database_pack,
    load_database,
    update_item_coords,
    upsert_database_item,
)
from sound_fx import SoundFX
from themes import FONT_SCALE_OPTIONS, THEME_NAMES, get_theme, scale_font


def test_database_character_tags_and_route() -> None:
    db = load_database(Path(__file__).parent / "gta6_database.json")

    assert len(db["missions"]) == 17
    assert len(db["official_35_items"]) == 35
    assert len(db["save_slots"]) == 15
    assert len(db["checklist_items"]) == 99

    # Character Tag filtering tests
    s11_jason_only = {i["id"] for i in get_window_items(db, stage=11, character_filter="Jason Only")}
    assert "ch3_bret_vogel" in s11_jason_only
    assert "nk_little_cuba_carjacker" in s11_jason_only

    s2_lucia_only = {i["id"] for i in get_window_items(db, stage=2, character_filter="Lucia Only")}
    assert "ch1_m1_5_day_release" in s2_lucia_only

    s7_lucia_pref = {i["id"] for i in get_window_items(db, stage=7, character_filter="Lucia Preferred")}
    assert "ch2_m2_1_delights_vicki" in s7_lucia_pref

    s10_both = {i["id"] for i in get_window_items(db, stage=10, character_filter="Both Together", include_official_35=True)}
    assert "off_06" in s10_both and "off_16" in s10_both

    # Sweep Route Optimizer test
    s0_items = get_window_items(db, stage=0)
    route = compute_sweep_route(s0_items, checked_items={}, current_stage=0)
    assert len(route) >= 10
    assert route[0]["is_missable"] is True, "Route should prioritize missables/last-chance first!"

    # Cutoff & Time-of-Day regression checks
    assert "ch1_house_repairs" not in {i["id"] for i in get_window_items(db, stage=2)}
    assert "ch2_m2_1_delights_vicki" in {i["id"] for i in get_window_items(db, stage=7, time_filter="Evening (~6 PM)", include_anytime=False)}
    assert "ch2_enc_midnight_patrol" in {i["id"] for i in get_window_items(db, stage=6, time_filter="Late Night (12–3 AM)", include_anytime=False)}

    print("PASS: Database v2.0, Character Tags, Cutoffs & Route Optimizer tests passed!")


def test_database_editor_and_packs() -> None:
    src_db = Path(__file__).parent / "gta6_database.json"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        db_override = tmp / "gta6_database.json"
        db = load_database(src_db)

        # Add a new custom item with Lucia Preferred tag
        new_item = {
            "id": "custom_vice_secret_car",
            "title": "Hidden Vice Alley Supercar",
            "category": "Missable",
            "chapter_num": 3,
            "region": "Vice City",
            "time_of_day": "Night",
            "start_stage": 10,
            "end_stage": 12,
            "is_missable": True,
            "cutoff_text": "Before Ride or Die",
            "description": "Hidden alley supercar discovered post-launch.",
            "character_tag": "Lucia Preferred",
            "character_note": "Unique dialogue line when Lucia enters the alley.",
            "is_custom": True,
        }
        saved_item, created = upsert_database_item(db, new_item, db_save_path=db_override)
        assert created is True
        assert db_override.exists()
        assert 0.0 <= saved_item["map_x"] <= 1.0

        # Move its map pin
        assert update_item_coords(db, "custom_vice_secret_car", 0.725, 0.565, db_save_path=db_override) is True

        # Export custom patch pack
        pack_path, count = export_database_pack(db, tmp / "community_pack.json", custom_only=True)
        assert count == 1 and pack_path.exists()

        # Import into a fresh copy of the base DB
        fresh_db = load_database(src_db)
        fresh_override = tmp / "fresh_db.json"
        added, updated = import_database_pack(fresh_db, pack_path, db_save_path=fresh_override)
        assert added == 1 and updated == 0
        assert any(i["id"] == "custom_vice_secret_car" and i["map_x"] == 0.725 for i in fresh_db["checklist_items"])

        # Re-import updates existing entry instead of duplicating
        added2, updated2 = import_database_pack(fresh_db, pack_path, db_save_path=fresh_override)
        assert added2 == 0 and updated2 == 1

        # Delete custom item
        assert delete_database_item(fresh_db, "custom_vice_secret_car", db_save_path=fresh_override) is True
        assert not any(i["id"] == "custom_vice_secret_car" for i in fresh_db["checklist_items"])

        print("PASS: Database Editor & Community Pack Import/Export tests passed!")


def test_themes_audio_and_gui_v2() -> None:
    # Verify all themes & font scales
    for tname in THEME_NAMES:
        t = get_theme(tname)
        assert "bg_dark" in t and "accent_pink" in t
    assert scale_font(12, "Extra Large (130%)") == 16

    # Verify SoundFX initializes cleanly (keep muted during automated test)
    sfx = SoundFX(enabled=False)
    sfx.play("missable")
    sfx.play("cutoff_clear")

    from app import APP_WINDOW_TITLE, GTA6CompanionApp, PAYPAL_DONATE_URL

    expected_paypal = (
        "https://www.paypal.com/donate/?business=HXK9RREJFV7JQ&no_recurring=0"
        "&item_name=I+have+used+my+experience+with+AI+to+create+an+ultimate+guide+to+GTA+6+"
        "which+tries+to+match+the+games+organic+and+dynamic+flow.&currency_code=USD"
    )
    assert PAYPAL_DONATE_URL == expected_paypal, "PayPal URL mismatch!"
    assert "v2.0 by Aaron Rick Turner and Antigravity (Google DeepMind)" in APP_WINDOW_TITLE

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        db_save = tmp / "gta6_database.json"
        app = GTA6CompanionApp(
            profiles_dir=tmp / "profiles",
            db_path=Path(__file__).parent / "gta6_database.json",
            db_save_path=db_save,
        )
        app.sfx.enabled = False
        app.update()

        # Verify default startup tab is Welcome & Guide and title matches
        assert app.tabview.get() == "Welcome & Guide", f"Expected Welcome & Guide default tab, got {app.tabview.get()}"
        assert app.title() == APP_WINDOW_TITLE

        # Jump from Welcome & Guide to Free Roam Checklist
        app._jump_to_tab("Free Roam Checklist")
        assert app.tabview.get() == "Free Roam Checklist"

        # Check item & persist
        app._set_item_checked("ch1_book_1", True, source_tab="freeroam")
        assert app.profile["checked_items"].get("ch1_book_1") is True

        # Switch to Interactive Leonida Map tab & toggle Sweep Route
        app.tabview.set("Interactive Leonida Map")
        app._on_tab_changed()
        app.map_panel.show_route_var.set(True)
        app.map_panel.redraw_canvas()
        app.update()

        # Simulate moving a pin on the map
        app._on_move_map_pin("ch1_book_1", 0.48, 0.85)
        assert db_save.exists()

        # Switch Character Filter to Jason Only
        app.tabview.set("Free Roam Checklist")
        app._on_tab_changed()
        app.character_var.set("Jason Only")
        app._on_mission_or_filter_changed()
        app.update()
        assert len(app._last_freeroam_items) == 4

        # Live-switch Theme Preset to Leonida Keys Light + Large Font Scale
        app._apply_ui_settings({
            "theme_name": "Leonida Keys Light",
            "font_scale": "Large (115%)",
            "sound_enabled": False,
            "custom_map_path": "",
        })
        app.update()
        assert app.theme_name == "Leonida Keys Light"
        assert app.profile["checked_items"].get("ch1_book_1") is True

        # Switch to High-Contrast Mode
        app._apply_ui_settings({
            "theme_name": "High-Contrast Mode",
            "font_scale": "Normal (100%)",
            "sound_enabled": False,
            "custom_map_path": "",
        })
        app.update()

        app._on_close()

        # Verify UI settings + profile checkmarks persisted cleanly
        mgr = ProfileManager(tmp / "profiles")
        ui_reloaded = mgr.load_ui_settings()
        assert ui_reloaded["theme_name"] == "High-Contrast Mode"
        prof_reloaded, _ = mgr.load_or_create_initial_profile()
        assert prof_reloaded["checked_items"].get("ch1_book_1") is True
        assert prof_reloaded["character_filter"] == "Jason Only"

        print("PASS: Themes, Map, Character Filter, Pin Move & Full GUI v2.0 tests passed!")


if __name__ == "__main__":
    test_database_character_tags_and_route()
    test_database_editor_and_packs()
    test_themes_audio_and_gui_v2()
    print("\nALL v2.0 TESTS PASSED SUCCESSFULLY!")
