"""
Generates a custom Vice Sunset Neon icon (gta6_100.ico) for GTA 6 100.exe.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def generate_icon(output_path: Path) -> None:
    size = 256
    img = Image.new("RGBA", (size, size), (14, 17, 23, 255))
    draw = ImageDraw.Draw(img)

    # Rounded dark midnight background with neon Vice sunset gradient strip
    for y in range(size):
        t = y / (size - 1)
        # Deep indigo top -> sunset magenta middle -> amber-pink bottom glow
        if t < 0.5:
            u = t * 2
            r = int(18 + (52 - 18) * u)
            g = int(14 + (16 - 14) * u)
            b = int(38 + (68 - 38) * u)
        else:
            u = (t - 0.5) * 2
            r = int(52 + (18 - 52) * u)
            g = int(16 + (22 - 16) * u)
            b = int(68 + (36 - 68) * u)
        draw.line([(0, y), (size, y)], fill=(r, g, b, 255))

    # Sunset sun circle behind text
    cx, cy, radius = 128, 122, 86
    for dy in range(-radius, radius + 1):
        y = cy + dy
        span = int((radius * radius - dy * dy) ** 0.5)
        # Slice retro synthwave stripes into lower half of sun
        if dy > 15 and ((dy // 10) % 2 == 1):
            continue
        t = (dy + radius) / (2 * radius)
        r = int(255)
        g = int(196 * (1 - t) + 46 * t)
        b = int(64 * (1 - t) + 136 * t)
        draw.line([(cx - span, y), (cx + span, y)], fill=(r, g, b, 255))

    # Outer neon teal border ring
    draw.rounded_rectangle(
        [10, 10, size - 11, size - 11],
        radius=44,
        outline=(0, 217, 192, 255),
        width=8,
    )
    draw.rounded_rectangle(
        [20, 20, size - 21, size - 21],
        radius=36,
        outline=(255, 46, 136, 220),
        width=3,
    )

    # Text "VI" and "100%"
    font_paths = [
        "C:/Windows/Fonts/impact.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]
    font_big = None
    font_small = None
    for fp in font_paths:
        if Path(fp).exists():
            font_big = ImageFont.truetype(fp, 112)
            font_small = ImageFont.truetype(fp, 44)
            break
    if font_big is None:
        font_big = ImageFont.load_default()
        font_small = ImageFont.load_default()

    # Draw VI with bold shadow
    vi_text = "VI"
    bbox = draw.textbbox((0, 0), vi_text, font=font_big)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (size - tw) // 2 - bbox[0]
    ty = 48 - bbox[1]
    draw.text((tx + 5, ty + 5), vi_text, font=font_big, fill=(10, 12, 18, 255))
    draw.text((tx, ty), vi_text, font=font_big, fill=(255, 255, 255, 255))

    # Draw 100% pill at bottom
    draw.rounded_rectangle([46, 168, 210, 222], radius=16, fill=(14, 17, 23, 235), outline=(0, 217, 192, 255), width=3)
    pct_text = "100%"
    pbbox = draw.textbbox((0, 0), pct_text, font=font_small)
    ptw, pth = pbbox[2] - pbbox[0], pbbox[3] - pbbox[1]
    ptx = (size - ptw) // 2 - pbbox[0]
    pty = 195 - pth // 2 - pbbox[1]
    draw.text((ptx, pty), pct_text, font=font_small, fill=(0, 235, 208, 255))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(
        output_path,
        format="ICO",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)],
    )
    print(f"Icon written to {output_path}")


if __name__ == "__main__":
    generate_icon(Path(__file__).parent / "gta6_100.ico")
