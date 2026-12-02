"""
Database Query Engine, Database Editor / Pack Import-Export,
Route Optimizer & Persistent Profile Manager for GTA 6 True 100% Companion (v2.0).
"""

from __future__ import annotations

import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from map_generator import assign_pin_coords


TIME_SORT_ORDER = {
    "Anytime": 0,
    "Day": 1,
    "Evening": 2,
    "Night": 3,
    "Late Night (12–3 AM)": 4,
    "Story": 5,
}

DEFAULT_UI_SETTINGS: dict[str, Any] = {
    "theme_name": "Vice Sunset Dark",
    "font_scale": "Normal (100%)",
    "sound_enabled": True,
    "custom_map_path": "",
}


def get_app_dir() -> Path:
    """Directory where the executable (or script) lives — stores portable profiles/ & custom DB."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def get_bundled_resource_path(filename: str) -> Path:
    """Locate the original bundled data file inside PyInstaller _MEIPASS or script directory."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        bundled = Path(sys._MEIPASS) / filename  # type: ignore[attr-defined]
        if bundled.exists():
            return bundled
    return Path(__file__).resolve().parent / filename


def get_resource_path(filename: str) -> Path:
    """Locate bundled data/icon files, allowing an external override beside the .exe."""
    external = get_app_dir() / filename
    if external.exists():
        return external
    return get_bundled_resource_path(filename)


def _normalize_item(it: dict[str, Any]) -> dict[str, Any]:
    """Ensure forward/backward compatibility for v1.0/v2.0 items & imported packs."""
    it.setdefault("character_tag", "")
    it.setdefault("character_note", "")
    it.setdefault("unavailable_stages", [])
    it.setdefault("is_custom", False)
    it.setdefault("progress_max", 0)
    it.setdefault("psycho_rating", 0)
    it.setdefault("pro_outcome", "")
    it.setdefault("psycho_outcome", "")
    it.setdefault("cutoff_text", "")
    it.setdefault("reward", "")
    it.setdefault("source_section", "Custom Entry")
    if it.get("map_x") is None or it.get("map_y") is None:
        mx, my = assign_pin_coords(it.get("region", "Statewide"), 0, 1)
        it["map_x"] = mx
        it["map_y"] = my
    return it


def load_database(path: Path | None = None) -> dict[str, Any]:
    db_path = path or get_resource_path("gta6_database.json")
    with db_path.open("r", encoding="utf-8") as f:
        db = json.load(f)
    db.setdefault(
        "character_options",
        [
            "All Characters",
            "Jason Only",
            "Lucia Only",
            "Jason Preferred",
            "Lucia Preferred",
            "Both Together",
            "Any Character",
        ],
    )
    for it in db.get("checklist_items", []):
        _normalize_item(it)
    for it in db.get("official_35_items", []):
        _normalize_item(it)
    return db


def save_database_override(db: dict[str, Any], target_path: Path | None = None) -> Path:
    """Persist database edits beside the .exe (or target_path) atomically."""
    out_path = target_path or (get_app_dir() / "gta6_database.json")
    db.setdefault("meta", {})
    db["meta"]["total_checklist_items"] = len(db.get("checklist_items", []))
    db["meta"]["total_official_35_items"] = len(db.get("official_35_items", []))
    db["meta"]["updated_at"] = datetime.now().isoformat(timespec="seconds")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(out_path)
    return out_path


def find_item_in_db(db: dict[str, Any], item_id: str) -> tuple[str | None, int, dict[str, Any] | None]:
    for bucket in ("checklist_items", "official_35_items"):
        for idx, it in enumerate(db.get(bucket, [])):
            if it["id"] == item_id:
                return bucket, idx, it
    return None, -1, None


def upsert_database_item(
    db: dict[str, Any],
    item_data: dict[str, Any],
    bucket: str = "checklist_items",
    db_save_path: Path | None = None,
) -> tuple[dict[str, Any], bool]:
    """Insert or update an item by ID and save the external database override. Returns (item, was_created)."""
    item_data = _normalize_item(dict(item_data))
    existing_bucket, idx, _ = find_item_in_db(db, item_data["id"])
    if existing_bucket is not None:
        db[existing_bucket][idx] = item_data
        was_created = False
    else:
        db.setdefault(bucket, []).append(item_data)
        was_created = True
    save_database_override(db, db_save_path)
    return item_data, was_created


def delete_database_item(
    db: dict[str, Any], item_id: str, db_save_path: Path | None = None
) -> bool:
    existing_bucket, idx, _ = find_item_in_db(db, item_id)
    if existing_bucket is None:
        return False
    db[existing_bucket].pop(idx)
    save_database_override(db, db_save_path)
    return True


def update_item_coords(
    db: dict[str, Any], item_id: str, map_x: float, map_y: float, db_save_path: Path | None = None
) -> bool:
    _, _, it = find_item_in_db(db, item_id)
    if it is None:
        return False
    it["map_x"] = round(max(0.01, min(0.99, map_x)), 4)
    it["map_y"] = round(max(0.01, min(0.99, map_y)), 4)
    save_database_override(db, db_save_path)
    return True


def export_database_pack(
    db: dict[str, Any], out_path: Path, custom_only: bool = False
) -> tuple[Path, int]:
    """Export either the full database or only custom/edited items as a shareable JSON pack."""
    if custom_only:
        c_items = [it for it in db.get("checklist_items", []) if it.get("is_custom")]
        o_items = [it for it in db.get("official_35_items", []) if it.get("is_custom")]
        payload = {
            "pack_type": "gta6_100_patch_pack",
            "pack_version": "2.0",
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "checklist_items": c_items,
            "official_35_items": o_items,
        }
        count = len(c_items) + len(o_items)
    else:
        payload = {
            "pack_type": "gta6_100_full_database",
            "pack_version": "2.0",
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "checklist_items": db.get("checklist_items", []),
            "official_35_items": db.get("official_35_items", []),
        }
        count = len(payload["checklist_items"]) + len(payload["official_35_items"])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out_path, count


def import_database_pack(
    db: dict[str, Any], pack_path: Path, db_save_path: Path | None = None
) -> tuple[int, int]:
    """
    Merge a community patch pack or full DB export into `db` by item ID
    without disturbing user profile checkmarks. Returns (added_count, updated_count).
    """
    raw = json.loads(pack_path.read_text(encoding="utf-8"))
    added = 0
    updated = 0
    max_stage = max(0, len(db.get("missions", [])) - 1)

    for bucket in ("checklist_items", "official_35_items"):
        incoming_list = raw.get(bucket, [])
        if not isinstance(incoming_list, list):
            continue
        for raw_it in incoming_list:
            if not isinstance(raw_it, dict) or not raw_it.get("id") or not raw_it.get("title"):
                continue
            it = _normalize_item(dict(raw_it))
            it["start_stage"] = max(0, min(int(it.get("start_stage", 0)), max_stage))
            it["end_stage"] = max(it["start_stage"], min(int(it.get("end_stage", max_stage)), max_stage))
            existing_bucket, idx, _ = find_item_in_db(db, it["id"])
            if existing_bucket is not None:
                db[existing_bucket][idx] = it
                updated += 1
            else:
                db.setdefault(bucket, []).append(it)
                added += 1

    if added or updated:
        save_database_override(db, db_save_path)
    return added, updated


def reset_database_to_bundled(override_path: Path | None = None) -> dict[str, Any]:
    """Remove external override (if running frozen) and reload clean default guide database."""
    target = override_path or (get_app_dir() / "gta6_database.json")
    bundled = get_bundled_resource_path("gta6_database.json")
    if target.resolve() != bundled.resolve() and target.exists():
        target.unlink()
    return load_database(bundled)


def sanitize_profile_filename(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9 _\-]+", "", name).strip()
    cleaned = re.sub(r"\s+", "_", cleaned)
    return cleaned or "Default_Profile"


def make_custom_item_id(title: str, db: dict[str, Any]) -> str:
    base = "custom_" + re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:36]
    if not base or base == "custom_":
        base = "custom_item"
    candidate = base
    n = 2
    while find_item_in_db(db, candidate)[0] is not None:
        candidate = f"{base}_{n}"
        n += 1
    return candidate


def matches_time_filter(item_time: str, time_filter: str, include_anytime: bool) -> bool:
    if time_filter == "All Times (Full Window)":
        return True
    if time_filter == "Anytime Only":
        return item_time == "Anytime"
    if time_filter == "Story / In-Mission":
        return item_time == "Story"
    if time_filter == "Day":
        return item_time == "Day" or (include_anytime and item_time == "Anytime")
    if time_filter == "Evening (~6 PM)":
        return item_time == "Evening" or (include_anytime and item_time == "Anytime")
    if time_filter == "Night":
        return item_time in ("Night", "Late Night (12–3 AM)") or (include_anytime and item_time == "Anytime")
    if time_filter == "Late Night (12–3 AM)":
        return item_time in ("Late Night (12–3 AM)", "Night") or (include_anytime and item_time == "Anytime")
    return True


def matches_character_filter(item_char: str, char_filter: str) -> bool:
    if char_filter == "All Characters":
        return True
    if char_filter == "Any Character":
        return item_char == ""
    return item_char == char_filter


def get_mission_by_id(db: dict[str, Any], mission_id: str) -> dict[str, Any]:
    for m in db["missions"]:
        if m["id"] == mission_id:
            return m
    return db["missions"][0]


def get_mission_by_label(db: dict[str, Any], label: str) -> dict[str, Any]:
    for m in db["missions"]:
        if m["dropdown_label"] == label:
            return m
    return db["missions"][0]


def get_window_items(
    db: dict[str, Any],
    stage: int,
    time_filter: str = "All Times (Full Window)",
    include_anytime: bool = True,
    region_filter: str = "All Regions",
    chapter_scope: str = "All Open Regions",
    category_filter: str = "All Categories",
    character_filter: str = "All Characters",
    search_query: str = "",
    hide_completed: bool = False,
    checked_items: dict[str, bool] | None = None,
    include_official_35: bool = False,
    sort_mode: str = "Region → Time of Day",
) -> list[dict[str, Any]]:
    checked = checked_items or {}
    mission = db["missions"][stage]
    chapter_regions = set(mission.get("chapter_regions", []))
    chapter_num = mission["chapter_num"]
    q = search_query.strip().lower()

    pool = list(db["checklist_items"])
    if include_official_35:
        pool.extend(db["official_35_items"])

    results: list[dict[str, Any]] = []
    for it in pool:
        if not (it["start_stage"] <= stage <= it["end_stage"]):
            continue
        if stage in it.get("unavailable_stages", []):
            continue
        if not matches_time_filter(it["time_of_day"], time_filter, include_anytime):
            continue
        if not matches_character_filter(it.get("character_tag", ""), character_filter):
            continue

        is_last_chance = it["is_missable"] and (it["end_stage"] == stage)
        if chapter_scope == "Current Chapter Focus" and not is_last_chance:
            if it["chapter_num"] != chapter_num and it["region"] not in chapter_regions:
                continue

        if region_filter != "All Regions" and it["region"] != region_filter:
            continue

        if category_filter != "All Categories":
            if category_filter == "Missables Only":
                if not it["is_missable"]:
                    continue
            elif category_filter == "Last Chance Only":
                if not is_last_chance:
                    continue
            elif category_filter == "WAiNK & Social Media":
                if it["category"] not in ("WAiNK", "Social Media"):
                    continue
            elif category_filter == "Encounters (All)":
                if it["category"] not in ("Encounter", "Non-Key Encounter"):
                    continue
            elif category_filter == "Story / Finale":
                if it["category"] not in ("Story / Mission", "Finale"):
                    continue
            elif category_filter == "Custom Items":
                if not it.get("is_custom"):
                    continue
            elif it["category"] != category_filter:
                continue

        if hide_completed and checked.get(it["id"], False):
            continue

        if q:
            haystack = " ".join([
                it["title"],
                it["region"],
                it["category"],
                it.get("character_tag", ""),
                it.get("character_note", ""),
                it["description"],
                it["pro_outcome"],
                it["psycho_outcome"],
                it["reward"],
                it["cutoff_text"],
            ]).lower()
            if q not in haystack:
                continue

        results.append(it)

    def region_priority(region: str) -> tuple[int, str]:
        return (0 if region in chapter_regions else 1, region.lower())

    if sort_mode == "Urgency First (Last Chance → Missable → Open)":
        results.sort(
            key=lambda x: (
                0 if (x["is_missable"] and x["end_stage"] == stage) else (1 if x["is_missable"] else 2),
                region_priority(x["region"]),
                TIME_SORT_ORDER.get(x["time_of_day"], 99),
                x["title"].lower(),
            )
        )
    else:
        results.sort(
            key=lambda x: (
                region_priority(x["region"]),
                TIME_SORT_ORDER.get(x["time_of_day"], 99),
                0 if (x["is_missable"] and x["end_stage"] == stage) else (1 if x["is_missable"] else 2),
                x["title"].lower(),
            )
        )

    return results


def compute_sweep_route(
    items: list[dict[str, Any]], checked_items: dict[str, bool], current_stage: int
) -> list[dict[str, Any]]:
    """
    Nearest-neighbor geographic sweep route across unchecked items (excluding Statewide inset
    if localized items exist, starting from the highest-priority Last-Chance or southernmost pin).
    """
    unchecked = [it for it in items if not checked_items.get(it["id"], False)]
    localized = [it for it in unchecked if it["region"] != "Statewide"]
    targets = localized if len(localized) >= 2 else unchecked
    if len(targets) < 2:
        return targets

    # Start from a Last-Chance missable if present, else closest to bottom-center (Keys/start)
    remaining = list(targets)
    remaining.sort(
        key=lambda x: (
            0 if (x["is_missable"] and x["end_stage"] == current_stage) else (1 if x["is_missable"] else 2),
            -float(x.get("map_y", 0.5)),
            float(x.get("map_x", 0.5)),
        )
    )
    route = [remaining.pop(0)]
    while remaining:
        cur = route[-1]
        cx, cy = float(cur.get("map_x", 0.5)), float(cur.get("map_y", 0.5))
        best_idx = min(
            range(len(remaining)),
            key=lambda i: math.hypot(
                float(remaining[i].get("map_x", 0.5)) - cx,
                float(remaining[i].get("map_y", 0.5)) - cy,
            ),
        )
        route.append(remaining.pop(best_idx))
    return route


def get_available_regions_for_stage(
    db: dict[str, Any], stage: int, include_official_35: bool = False
) -> list[str]:
    pool = list(db["checklist_items"])
    if include_official_35:
        pool.extend(db["official_35_items"])
    regions = sorted({
        it["region"]
        for it in pool
        if it["start_stage"] <= stage <= it["end_stage"]
        and stage not in it.get("unavailable_stages", [])
    })
    return ["All Regions"] + regions


def get_missables_audit(
    db: dict[str, Any], current_stage: int, checked_items: dict[str, bool]
) -> dict[str, list[dict[str, Any]]]:
    audit: dict[str, list[dict[str, Any]]] = {
        "last_chance": [],
        "active": [],
        "missed": [],
        "upcoming": [],
        "secured": [],
    }
    for it in db["checklist_items"]:
        if not it["is_missable"]:
            continue
        if checked_items.get(it["id"], False):
            audit["secured"].append(it)
        elif it["end_stage"] < current_stage:
            audit["missed"].append(it)
        elif it["start_stage"] <= current_stage == it["end_stage"]:
            audit["last_chance"].append(it)
        elif it["start_stage"] <= current_stage < it["end_stage"]:
            audit["active"].append(it)
        else:
            audit["upcoming"].append(it)
    return audit


def compute_stats(db: dict[str, Any], checked_items: dict[str, bool], current_stage: int) -> dict[str, Any]:
    all_checklist = db["checklist_items"]
    all_official = db["official_35_items"]
    all_slots = db["save_slots"]

    total_all = len(all_checklist) + len(all_official) + len(all_slots)
    done_checklist = sum(1 for it in all_checklist if checked_items.get(it["id"], False))
    done_official = sum(1 for it in all_official if checked_items.get(it["id"], False))
    done_slots = sum(1 for s in all_slots if checked_items.get(s["id"], False))
    done_all = done_checklist + done_official + done_slots

    missables = [it for it in all_checklist if it["is_missable"]]
    done_missables = sum(1 for it in missables if checked_items.get(it["id"], False))
    audit = get_missables_audit(db, current_stage, checked_items)

    return {
        "total_all": total_all,
        "done_all": done_all,
        "pct_all": (done_all / total_all * 100.0) if total_all else 0.0,
        "total_checklist": len(all_checklist),
        "done_checklist": done_checklist,
        "total_official": len(all_official),
        "done_official": done_official,
        "total_slots": len(all_slots),
        "done_slots": done_slots,
        "total_missables": len(missables),
        "done_missables": done_missables,
        "last_chance_count": len(audit["last_chance"]),
        "missed_count": len(audit["missed"]),
    }


class ProfileManager:
    """Manages persistent JSON profiles & global UI preferences inside <app_dir>/profiles/."""

    def __init__(self, profiles_dir: Path | None = None):
        self.profiles_dir = profiles_dir or (get_app_dir() / "profiles")
        self.profiles_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.profiles_dir / "_app_config.json"

    def _read_config(self) -> dict[str, Any]:
        if self.config_path.exists():
            try:
                return json.loads(self.config_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {}

    def _write_config(self, cfg: dict[str, Any]) -> None:
        try:
            self.config_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def load_ui_settings(self) -> dict[str, Any]:
        cfg = self._read_config()
        merged = dict(DEFAULT_UI_SETTINGS)
        for k in DEFAULT_UI_SETTINGS:
            if k in cfg:
                merged[k] = cfg[k]
        return merged

    def save_ui_settings(self, settings: dict[str, Any]) -> None:
        cfg = self._read_config()
        for k in DEFAULT_UI_SETTINGS:
            if k in settings:
                cfg[k] = settings[k]
        self._write_config(cfg)

    def create_default_profile(self, name: str = "Main Playthrough") -> dict[str, Any]:
        now = datetime.now().isoformat(timespec="seconds")
        return {
            "schema_version": 2,
            "profile_name": name,
            "playstyle_mode": "Dual",
            "created_at": now,
            "updated_at": now,
            "current_mission_id": "m00_gone_fishing",
            "current_time_filter": "All Times (Full Window)",
            "include_anytime": True,
            "chapter_scope": "All Open Regions",
            "category_filter": "All Categories",
            "character_filter": "All Characters",
            "sort_mode": "Region → Time of Day",
            "hide_completed": False,
            "include_official_35_in_freeroam": False,
            "auto_save": True,
            "checked_items": {},
            "item_counters": {},
            "slot_notes": {},
            "item_notes": {},
        }

    def profile_path_for_name(self, name: str) -> Path:
        return self.profiles_dir / f"{sanitize_profile_filename(name)}.json"

    def list_profiles(self) -> list[tuple[str, Path]]:
        profiles: list[tuple[str, Path]] = []
        for p in sorted(self.profiles_dir.glob("*.json")):
            if p.name.startswith("_"):
                continue
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                display = data.get("profile_name", p.stem)
                profiles.append((display, p))
            except Exception:
                continue
        return profiles

    def save_profile(self, profile: dict[str, Any], target_path: Path | None = None) -> Path:
        profile["updated_at"] = datetime.now().isoformat(timespec="seconds")
        path = target_path or self.profile_path_for_name(profile.get("profile_name", "Main Playthrough"))
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
        self._remember_last_profile(path)
        return path

    def load_profile(self, path: Path) -> dict[str, Any]:
        raw = json.loads(path.read_text(encoding="utf-8"))
        base = self.create_default_profile(raw.get("profile_name", path.stem))
        base.update(raw)
        base["checked_items"] = {k: bool(v) for k, v in dict(base.get("checked_items", {})).items() if v}
        base["item_counters"] = {k: int(v) for k, v in dict(base.get("item_counters", {})).items()}
        base["slot_notes"] = dict(base.get("slot_notes", {}))
        base["item_notes"] = dict(base.get("item_notes", {}))
        self._remember_last_profile(path)
        return base

    def load_or_create_initial_profile(self) -> tuple[dict[str, Any], Path]:
        cfg = self._read_config()
        last_str = cfg.get("last_profile_path", "")
        if last_str:
            last_path = Path(last_str)
            if last_path.exists():
                try:
                    return self.load_profile(last_path), last_path
                except Exception:
                    pass
        existing = self.list_profiles()
        if existing:
            _, first_path = existing[0]
            return self.load_profile(first_path), first_path
        profile = self.create_default_profile("Main Playthrough")
        saved_path = self.save_profile(profile)
        return profile, saved_path

    def _remember_last_profile(self, path: Path) -> None:
        cfg = self._read_config()
        cfg["last_profile_path"] = str(path.resolve())
        self._write_config(cfg)

    def export_summary_text(self, db: dict[str, Any], profile: dict[str, Any], out_path: Path) -> Path:
        mission = get_mission_by_id(db, profile.get("current_mission_id", "m00_gone_fishing"))
        checked = profile.get("checked_items", {})
        counters = profile.get("item_counters", {})
        stats = compute_stats(db, checked, mission["stage"])
        audit = get_missables_audit(db, mission["stage"], checked)

        lines = [
            "========================================================================",
            f"GTA 6 TRUE 100% MASTER COMPLETION REPORT — {profile.get('profile_name', 'Profile')}",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "========================================================================",
            f"Current Mission Stage : {mission['dropdown_label']}",
            f"Playstyle Mode        : {profile.get('playstyle_mode', 'Dual')}",
            f"Overall Progress      : {stats['done_all']} / {stats['total_all']} ({stats['pct_all']:.1f}%)",
            f"Missables Secured     : {stats['done_missables']} / {stats['total_missables']}",
            f"Official 35-Item Index: {stats['done_official']} / {stats['total_official']}",
            f"Save Slot Anchors     : {stats['done_slots']} / {stats['total_slots']}",
            "",
        ]
        if audit["last_chance"]:
            lines.append("!!! LAST CHANCE MISSABLES (EXPIRE AT NEXT CUTOFF) !!!")
            for it in audit["last_chance"]:
                ctag = f" [{it['character_tag']}]" if it.get("character_tag") else ""
                lines.append(f"  [ ] {it['title']}{ctag} ({it['region']} | {it['time_of_day']}) — {it['cutoff_text']}")
            lines.append("")
        if audit["missed"]:
            lines.append("--- WARNING: MISSED / EXPIRED BEFORE CURRENT STAGE ---")
            for it in audit["missed"]:
                lines.append(f"  [!] {it['title']} ({it['region']}) — Cutoff was: {it['cutoff_text']}")
            lines.append("")

        lines.append("=== OFFICIAL 35-ITEM 100% MASTER INDEX ===")
        for it in db["official_35_items"]:
            mark = "X" if checked.get(it["id"]) else " "
            c_txt = f" [{counters.get(it['id'], 0)}/{it['progress_max']}]" if it["progress_max"] else ""
            ctag = f" [{it['character_tag']}]" if it.get("character_tag") else ""
            lines.append(f"  [{mark}] {it['title']}{c_txt}{ctag}")

        lines.append("")
        lines.append("=== 15-SLOT SAVE FILE ARCHITECTURE ===")
        for s in db["save_slots"]:
            mark = "X" if checked.get(s["id"]) else " "
            note = profile.get("slot_notes", {}).get(s["id"], "").strip()
            note_txt = f" | Note: {note}" if note else ""
            lines.append(f"  [{mark}] {s['slot']} ({s['phase']}): {s['purpose']}{note_txt}")

        out_path.write_text("\n".join(lines), encoding="utf-8")
        return out_path
