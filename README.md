# GTA 6 — True 100% Master Completion Companion (v2.0)

**By Aaron Rick Turner and Antigravity (Google DeepMind)**

A spoiler-free, dynamic desktop companion and completion database for **Grand Theft Auto VI**, designed to match the organic flow of Leonida's free roam windows, mission cutoffs, time-of-day encounters, protagonist-specific triggers, and dual-lens **Professional vs. Psycho (1/5 – 5/5)** playstyles.

[![Donate via PayPal](https://img.shields.io/badge/Donate-PayPal-0070BA?style=for-the-badge&logo=paypal&logoColor=white)](https://www.paypal.com/donate/?business=HXK9RREJFV7JQ&no_recurring=0&item_name=I+have+used+my+experience+with+AI+to+create+an+ultimate+guide+to+GTA+6+which+tries+to+match+the+games+organic+and+dynamic+flow.&currency_code=USD)

> *If this companion helps you secure a single missable trophy, unique weapon, secret encounter, or best-ending requirement in Leonida, consider supporting future PC-launch updates via the PayPal link above!*

---

## Key Features

- **Welcome & Instructional Guide Tab (Default Launch View):** Onboards new players with the 4-step free roam loop, Psycho Rating Scale (1/5–5/5) breakdown, 15-Slot Save Architecture golden rules, and quick-jump buttons.
- **Chronological Mission Cutoff Timeline (17 Milestones across Ch. 1–5 + Post-Credits):** Select your *Last Completed Mission* to see everything open between that mission and the next cutoff milestone — spoiler-free.
- **Expanded Time-of-Day Filtering (7 Modes):**
  - `All Times (Full Window)`, `Day`, `Evening (~6 PM)`, `Night`, `Late Night (12–3 AM)`, `Story / In-Mission`, and `Anytime Only`, plus an **`Include 'Anytime'`** toggle.
- **Missable & Last-Chance Highlighting + Missables Audit:** Clear **`MISSABLE`** badges, glowing **`LAST CHANCE — EXPIRES NEXT CUTOFF!`** alerts, and a dedicated Audit tab showing *Last Chance*, *Missed / Past Cutoff* (with recommended Save Slot Anchor to reload), *Active*, *Upcoming*, and *Secured* items.
- **Protagonist Character Tags & Filter:** Highlights **`JASON ONLY`**, **`LUCIA ONLY`**, **`JASON PREFERRED`**, **`LUCIA PREFERRED`**, and **`BOTH TOGETHER`** events/rewards with explanatory notes and a dedicated filter dropdown.
- **Interactive Leonida Map & Sweep Route Optimizer:** Zoomable, pannable stylized State of Leonida atlas with live color-coded pins, `[J]`/`[L]`/`[B]` character markers, nearest-neighbor **Sweep Route Optimizer**, click-to-inspect & checkoff sidebar, custom pin repositioning, and **Load Custom Map Image** support for future hi-res official maps.
- **Official 35-Item 100% Completion Master Index:** Interactive numeric progress counters (`-` / `+`) and automatic chapter availability warnings (e.g., Console Video Games unavailable during Ch. 2).
- **15-Slot Save File Architecture:** Track Slot 1 (Rolling Quick-Save), Slots 2–13 (Permanent Cutoff Anchors), Slot 14 (Psycho Sandbox Branch), and Slot 15 (Post-Credits Master) with editable slot notes.
- **Persistent Portable Profile System:** Multi-profile support (`New`, `Switch`, `Save`, `Save As`, `Load`, `Auto-Save`, and `Export .txt` report). Every checkbox persists by unique ID across regenerated checklists and reloads.
- **Built-In Database Editor & Community Patch Packs:** Add or edit items in-app (`+ Add Item` / `Edit`), import/export shareable `.json` packs without disturbing profile checkmarks, or reset to the default guide anytime.
- **Custom Themes, Accessibility Font Scaling & Audio Chimes:** 4 live-switchable themes (*Vice Sunset Dark*, *Leonida Keys Light*, *High-Contrast Mode*, *Midnight Stealth*), 90%–130% font scaling, and synthesized offline audio chimes.

---

## Running from Source

### Prerequisites
- Python **3.10+** (tested on Python 3.14 on Windows 10/11)

### Setup & Launch
```bash
pip install -r requirements.txt
python app.py
```

### Run Automated Tests
```bash
python test_app.py
```

---

## Building the Standalone Windows `.exe` (~20 MB)

Run the included build script from the repository root:

- **PowerShell:**
  ```powershell
  .\build_exe.ps1
  ```
- **Command Prompt:**
  ```bat
  build_exe.bat
  ```

This builds a self-contained, slim `dist\GTA 6 100.exe` (excluding unused heavy packages like `numpy`) that requires no Python installation on the target Windows PC.

### Portable Storage Paths
When running `GTA 6 100.exe`, all user data is saved right next to the executable:
- `profiles\*.json` — Saved user profiles & `_app_config.json` (UI theme, font scale, sound toggle, custom map path)
- `gta6_database.json` — Created automatically only when you add/edit items, move map pins, or import a community pack

---

## Project Structure

```text
GTA-6-True-100-Companion/
├── app.py                  # Main CustomTkinter GUI application (6 tabs)
├── profile_manager.py      # Query engine, route optimizer, DB editor & profile persistence
├── map_view.py             # Interactive zoom/pan Leonida Map & Pin Inspector
├── editor_dialogs.py       # In-app Item Editor & Settings (Themes/Font/Audio) modals
├── themes.py               # 4 theme palettes & accessibility font scaling
├── sound_fx.py             # Lightweight offline synthesized WAV chimes
├── build_database.py       # Generator for gta6_database.json (149 tracked items)
├── map_generator.py        # Generator for stylized leonida_map.png & region pin anchors
├── icon_gen.py             # Generator for Vice Sunset gta6_100.ico
├── gta6_database.json      # Master GTA 6 True 100% database (v2.0)
├── leonida_map.png         # Built-in stylized State of Leonida Atlas (1600x1200)
├── gta6_100.ico            # Application icon
├── test_app.py             # Automated unit & GUI smoke test suite
├── build_exe.ps1           # PowerShell script to compile slim GTA 6 100.exe
├── build_exe.bat           # Batch script to compile slim GTA 6 100.exe
├── requirements.txt        # Python dependencies
├── ROADMAP.txt             # Completed v2.0 features & PC-launch v3.0 roadmap
└── LICENSE                 # MIT License
```

---

## Roadmap

See [ROADMAP.txt](ROADMAP.txt) for planned v3.0 PC-launch features (expandable sub-checklists for multi-item trackers, live BuckMe savings & Criminal Profile simulator, Dual-Outcome Pro/Psycho completion toggles, Always-on-Top Mini HUD, in-game clock timer helper, and PC save-file backup archiver).

## License

MIT License — see [LICENSE](LICENSE).
