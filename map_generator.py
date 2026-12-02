"""
Generates the stylized State of Leonida Interactive Atlas Map (leonida_map.png)
and provides geographic region anchors + deterministic spread coordinates for all pins.
"""

from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


# Normalized (x, y, radius_x, radius_y) bounding regions on the 1600x1200 Leonida map
REGION_ANCHORS: dict[str, tuple[float, float, float, float]] = {
    "Mount Kalaga": (0.31, 0.15, 0.08, 0.045),
    "Lummox County": (0.60, 0.20, 0.08, 0.045),
    "Ambrosia": (0.60, 0.40, 0.06, 0.045),
    "Lake Leonida": (0.41, 0.41, 0.055, 0.055),
    "Kelly County": (0.24, 0.43, 0.055, 0.055),
    "Kelly / Ambrosia": (0.46, 0.34, 0.05, 0.03),
    "Starlet Motel": (0.21, 0.56, 0.03, 0.025),
    "Port Gellhorn": (0.18, 0.62, 0.05, 0.045),
    "Grassrivers / Hamlet": (0.45, 0.65, 0.075, 0.045),
    "Grassrivers": (0.42, 0.69, 0.06, 0.035),
    "Bayside Apt.": (0.68, 0.52, 0.025, 0.02),
    "Vice City": (0.72, 0.57, 0.05, 0.05),
    "Vice City / Little Cuba": (0.66, 0.61, 0.035, 0.025),
    "Vice Beach": (0.83, 0.53, 0.022, 0.04),
    "Vice Beach / Capri": (0.85, 0.46, 0.025, 0.03),
    "Ocean Beach": (0.83, 0.62, 0.022, 0.035),
    "Capri": (0.87, 0.39, 0.032, 0.03),
    "Key Lento": (0.46, 0.84, 0.055, 0.032),
    "SW Key Lento": (0.39, 0.87, 0.025, 0.02),
    "Abismo / Key Lento": (0.34, 0.85, 0.03, 0.025),
    "Surrounding Keys": (0.27, 0.87, 0.065, 0.035),
    "Shoeless / Gloriana": (0.58, 0.83, 0.035, 0.025),
    "Keys / Grassrivers": (0.47, 0.75, 0.045, 0.025),
    "Kalaga / Keys": (0.22, 0.22, 0.04, 0.03),
    "Statewide": (0.86, 0.84, 0.075, 0.055),
    # Official 35-Item special locations mapped logically
    "Vice City+": (0.74, 0.59, 0.04, 0.035),
    "Kelly & VC": (0.31, 0.49, 0.04, 0.03),
    "Major Cities": (0.70, 0.54, 0.03, 0.03),
    "Tyrone (VC)": (0.68, 0.60, 0.02, 0.02),
    "Yasmani (VC)": (0.73, 0.61, 0.02, 0.02),
    "Moses (Ch. 2+)": (0.20, 0.60, 0.02, 0.02),
    "Coastal": (0.57, 0.77, 0.035, 0.025),
    "Reefs": (0.31, 0.91, 0.04, 0.02),
    "Safehouses": (0.69, 0.50, 0.02, 0.02),
    "Overlooks": (0.33, 0.19, 0.03, 0.02),
    "VC Posters": (0.75, 0.54, 0.025, 0.02),
    "Statewide / Watches": (0.84, 0.81, 0.05, 0.03),
    "Gellhorn+": (0.16, 0.58, 0.025, 0.02),
    "Ammu-Nation": (0.49, 0.82, 0.02, 0.02),
    "Console (Safehouse)": (0.44, 0.82, 0.02, 0.02),
    "Bars": (0.51, 0.84, 0.02, 0.02),
    "Courses": (0.77, 0.50, 0.02, 0.02),
    "Parks": (0.72, 0.50, 0.025, 0.02),
    "Binoculars": (0.38, 0.66, 0.03, 0.02),
    "Story / Chapters 1–5": (0.86, 0.89, 0.03, 0.02),
    "Post-Credits Extras": (0.89, 0.89, 0.03, 0.02),
}


def assign_pin_coords(region: str, index_in_region: int, total_in_region: int) -> tuple[float, float]:
    """Deterministic golden-angle spiral distribution within a region so pins never overlap."""
    cx, cy, rx, ry = REGION_ANCHORS.get(region, (0.86, 0.84, 0.06, 0.05))
    if total_in_region <= 1:
        return round(cx, 4), round(cy, 4)
    # Golden-angle phyllotaxis spiral inside the region ellipse
    angle = index_in_region * 2.399963229728653  # radians (~137.5 deg)
    frac = math.sqrt((index_in_region + 0.5) / max(1, total_in_region))
    x = cx + math.cos(angle) * rx * frac
    y = cy + math.sin(angle) * ry * frac
    return round(max(0.03, min(0.97, x)), 4), round(max(0.03, min(0.97, y)), 4)


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for fp in candidates:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def generate_leonida_map(output_path: Path) -> Path:
    W, H = 1600, 1200
    img = Image.new("RGBA", (W, H), (10, 22, 36, 255))
    draw = ImageDraw.Draw(img)

    # 1. Ocean depth gradient
    for y in range(H):
        t = y / (H - 1)
        r = int(9 + 8 * t)
        g = int(20 + 22 * t)
        b = int(35 + 28 * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b, 255))

    # Subtle nautical coordinate grid
    for gx in range(80, W, 80):
        draw.line([(gx, 0), (gx, H)], fill=(26, 52, 74, 90), width=1)
    for gy in range(80, H, 80):
        draw.line([(0, gy), (W, gy)], fill=(26, 52, 74, 90), width=1)

    def pt(nx: float, ny: float) -> tuple[int, int]:
        return int(nx * W), int(ny * H)

    def poly(pts: list[tuple[float, float]], fill, outline=None, width: int = 2) -> None:
        pixel_pts = [pt(x, y) for x, y in pts]
        draw.polygon(pixel_pts, fill=fill)
        if outline:
            draw.line(pixel_pts + [pixel_pts[0]], fill=outline, width=width, joint="curve")

    # 2. Shallow coastal shelf halo under Leonida peninsula
    mainland = [
        (0.14, 0.08), (0.48, 0.07), (0.74, 0.11), (0.77, 0.24),
        (0.76, 0.38), (0.79, 0.50), (0.77, 0.66), (0.64, 0.72),
        (0.55, 0.75), (0.37, 0.75), (0.25, 0.70), (0.14, 0.66),
        (0.11, 0.55), (0.14, 0.42), (0.17, 0.28), (0.12, 0.16),
    ]
    poly(mainland, fill=(24, 42, 54, 255), outline=(0, 175, 165, 220), width=4)

    # 3. Distinct Regional Biomes
    # Mount Kalaga (North / NW National Park Highlands)
    poly(
        [(0.14, 0.09), (0.48, 0.08), (0.48, 0.26), (0.26, 0.27), (0.15, 0.21)],
        fill=(34, 54, 46, 255),
        outline=(78, 130, 96, 180),
        width=2,
    )
    # Lummox County (NE Timber / Pine Woods)
    poly(
        [(0.48, 0.09), (0.73, 0.12), (0.76, 0.28), (0.50, 0.30)],
        fill=(30, 50, 48, 255),
        outline=(70, 120, 108, 180),
        width=2,
    )
    # Kelly County (West-Central rural plains)
    poly(
        [(0.15, 0.28), (0.36, 0.29), (0.34, 0.52), (0.14, 0.51), (0.13, 0.40)],
        fill=(46, 48, 38, 255),
        outline=(118, 120, 84, 170),
        width=2,
    )
    # Ambrosia (Central-East Industrial Belt)
    poly(
        [(0.50, 0.30), (0.74, 0.30), (0.75, 0.46), (0.50, 0.49)],
        fill=(44, 42, 50, 255),
        outline=(120, 102, 138, 170),
        width=2,
    )
    # Port Gellhorn & Starlet Motel (West Coast Port Metro)
    poly(
        [(0.13, 0.51), (0.32, 0.52), (0.30, 0.69), (0.14, 0.65), (0.12, 0.57)],
        fill=(50, 44, 48, 255),
        outline=(168, 118, 132, 200),
        width=2,
    )
    # Grassrivers & Hamlet (Southern Wetlands)
    poly(
        [(0.31, 0.54), (0.59, 0.54), (0.60, 0.73), (0.36, 0.74), (0.29, 0.68)],
        fill=(24, 52, 46, 255),
        outline=(44, 148, 124, 190),
        width=2,
    )
    # Vice City Metro (SE Neon Metropolis)
    poly(
        [(0.60, 0.47), (0.78, 0.48), (0.76, 0.67), (0.60, 0.70)],
        fill=(44, 34, 62, 255),
        outline=(255, 62, 148, 220),
        width=3,
    )

    # Lake Leonida (Iconic Inland Lake!)
    lake_pts = [
        (0.35, 0.36), (0.43, 0.33), (0.49, 0.38), (0.48, 0.47),
        (0.41, 0.50), (0.34, 0.45),
    ]
    poly(lake_pts, fill=(14, 54, 78, 255), outline=(0, 196, 190, 220), width=3)

    # Vice Beach & Ocean Beach (Barrier Island Strip)
    poly(
        [(0.81, 0.46), (0.855, 0.47), (0.855, 0.68), (0.815, 0.68)],
        fill=(54, 38, 66, 255),
        outline=(0, 220, 205, 220),
        width=3,
    )
    # Capri & Hyde Island (Offshore Luxury Keys NE of Vice Beach)
    poly(
        [(0.835, 0.34), (0.91, 0.36), (0.90, 0.43), (0.84, 0.42)],
        fill=(52, 42, 62, 255),
        outline=(255, 176, 32, 210),
        width=2,
    )

    # Leonida Keys Archipelago (Key Lento, SW Key Lento, Surrounding Keys, Shoeless/Gloriana)
    keys_islands = [
        # Shoeless / Gloriana
        [(0.54, 0.80), (0.63, 0.79), (0.64, 0.85), (0.55, 0.86)],
        # Key Lento (main island)
        [(0.38, 0.81), (0.52, 0.80), (0.53, 0.88), (0.37, 0.89)],
        # Abismo / Surrounding Keys West
        [(0.19, 0.84), (0.35, 0.83), (0.34, 0.90), (0.18, 0.91)],
    ]
    for isl in keys_islands:
        poly(isl, fill=(36, 62, 60, 255), outline=(0, 217, 192, 225), width=3)

    # Major Highway & Causeway Arteries
    highways = [
        # West-to-East Cross-State Highway
        [(0.18, 0.60), (0.33, 0.52), (0.51, 0.50), (0.71, 0.54)],
        # North-South Central Highway
        [(0.32, 0.16), (0.32, 0.36), (0.33, 0.53), (0.45, 0.66), (0.46, 0.84)],
        # East Coast Vice Highway
        [(0.60, 0.20), (0.64, 0.40), (0.72, 0.56), (0.58, 0.82)],
        # Vice Beach Causeways
        [(0.77, 0.52), (0.82, 0.52)],
        [(0.76, 0.62), (0.82, 0.62)],
        # Overseas Keys Highway
        [(0.22, 0.88), (0.35, 0.86), (0.46, 0.84), (0.59, 0.82), (0.69, 0.67)],
    ]
    for road in highways:
        draw.line([pt(x, y) for x, y in road], fill=(255, 196, 86, 130), width=3)

    # 4. Statewide Floating Inset Box (Bottom Right Ocean)
    sw_box = [int(0.76 * W), int(0.75 * H), int(0.96 * W), int(0.94 * H)]
    draw.rounded_rectangle(sw_box, radius=14, fill=(18, 28, 44, 235), outline=(255, 46, 136, 210), width=2)

    # 5. Crisp Region Labels
    f_title = _load_font(28, bold=True)
    f_sub = _load_font(14, bold=False)
    f_reg = _load_font(18, bold=True)
    f_small = _load_font(13, bold=True)

    # Map Header Cartouche (Top-Left Ocean)
    draw.rounded_rectangle([24, 22, 410, 92], radius=10, fill=(13, 18, 28, 225), outline=(0, 217, 192, 210), width=2)
    draw.text((40, 30), "STATE OF LEONIDA", font=f_title, fill=(255, 46, 136, 255))
    draw.text((40, 64), "INTERACTIVE TRUE 100% ATLAS  •  LOAD CUSTOM MAP ANYTIME", font=f_sub, fill=(175, 195, 220, 255))

    labels = [
        (0.31, 0.11, "MOUNT KALAGA", f_reg, (168, 235, 190, 235)),
        (0.61, 0.15, "LUMMOX COUNTY", f_reg, (150, 220, 210, 235)),
        (0.61, 0.35, "AMBROSIA", f_reg, (215, 190, 238, 235)),
        (0.415, 0.415, "LAKE LEONIDA", f_small, (110, 238, 240, 240)),
        (0.23, 0.37, "KELLY COUNTY", f_reg, (232, 225, 175, 235)),
        (0.19, 0.57, "PORT GELLHORN", f_reg, (255, 196, 206, 240)),
        (0.20, 0.535, "STARLET MOTEL", f_small, (255, 215, 130, 230)),
        (0.45, 0.61, "GRASSRIVERS / HAMLET", f_reg, (130, 235, 205, 235)),
        (0.70, 0.56, "VICE CITY", f_reg, (255, 118, 185, 250)),
        (0.68, 0.495, "BAYSIDE APT.", f_small, (255, 210, 120, 230)),
        (0.835, 0.50, "VICE\nBEACH", f_small, (125, 245, 235, 240)),
        (0.835, 0.64, "OCEAN\nBEACH", f_small, (125, 245, 235, 240)),
        (0.875, 0.375, "CAPRI &\nHYDE ISL.", f_small, (255, 210, 115, 240)),
        (0.455, 0.845, "KEY LENTO", f_reg, (125, 248, 230, 245)),
        (0.265, 0.87, "SURROUNDING KEYS", f_small, (165, 232, 225, 235)),
        (0.585, 0.825, "SHOELESS /\nGLORIANA", f_small, (165, 232, 225, 235)),
        (0.86, 0.775, "STATEWIDE / MULTI-REGION", f_small, (255, 135, 190, 245)),
    ]

    for nx, ny, txt, fnt, col in labels:
        cx, cy = pt(nx, ny)
        bbox = draw.multiline_textbbox((0, 0), txt, font=fnt, align="center")
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx, ty = cx - tw // 2, cy - th // 2
        draw.multiline_text((tx + 2, ty + 2), txt, font=fnt, fill=(6, 10, 16, 220), align="center")
        draw.multiline_text((tx, ty), txt, font=fnt, fill=col, align="center")

    # Compass Rose (Bottom Left Ocean)
    crx, cry = 82, H - 86
    draw.ellipse([crx - 38, cry - 38, crx + 38, cry + 38], fill=(13, 20, 32, 210), outline=(0, 217, 192, 200), width=2)
    draw.polygon([(crx, cry - 30), (crx + 8, cry), (crx, cry - 6), (crx - 8, cry)], fill=(255, 46, 136, 240))
    draw.polygon([(crx, cry + 30), (crx + 8, cry), (crx, cry + 6), (crx - 8, cry)], fill=(120, 150, 180, 220))
    draw.text((crx - 5, cry - 52), "N", font=f_small, fill=(0, 217, 192, 255))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(output_path, format="PNG", optimize=True)
    return output_path


if __name__ == "__main__":
    out = generate_leonida_map(Path(__file__).parent / "leonida_map.png")
    print(f"Leonida map generated at {out}")
