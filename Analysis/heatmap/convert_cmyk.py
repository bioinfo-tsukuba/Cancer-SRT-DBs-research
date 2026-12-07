
from pathlib import Path
from PIL import Image, ImageCms
from io import BytesIO

# ===== Settings =====

INPUT_FILES = [Path("Figure_2A.png"), Path("Figure_2B.png"), Path("Figure_3.png"), Path("Supplementary_Figure_1A.png"), Path("Supplementary_Figure_1B.png"), Path("Supplementary_Figure_2.png")]
OUTPUT_DIR = Path("./Figure_CMYK_600dpi")

CMYK_PROFILE = Path(
    "/System/Library/ColorSync/Profiles/"
    "Generic CMYK Profile.icc"
)

# None: preserve original DPI
# 300 or 600: explicitly set DPI metadata
OUTPUT_DPI = 600

# ====================

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

if not CMYK_PROFILE.is_file():
    raise FileNotFoundError(CMYK_PROFILE)

cmyk_profile = ImageCms.getOpenProfile(str(CMYK_PROFILE))
srgb_profile = ImageCms.createProfile("sRGB")

for src in INPUT_FILES:

    if src.suffix.lower() not in {
        ".png", ".jpg", ".jpeg", ".tif", ".tiff"
    }:
        continue

    dst = OUTPUT_DIR / f"{src.stem}.tif"

    if dst.exists():
        print(f"Skipped: {dst.name}")
        continue

    with Image.open(src) as im:

        original_size = im.size
        original_dpi = im.info.get("dpi")
        embedded_icc = im.info.get("icc_profile")

        # Preserve embedded RGB profile when available
        if embedded_icc:
            rgb_profile = ImageCms.getOpenProfile(
                BytesIO(embedded_icc)
            )
        else:
            rgb_profile = srgb_profile

        if im.mode == "CMYK":
            print(f"Skipped (already CMYK): {src.name}")
            continue

        # Flatten transparency onto a white background
        rgba = im.convert("RGBA")
        background = Image.new(
            "RGBA", rgba.size, "white"
        )
        rgb = Image.alpha_composite(
            background, rgba
        ).convert("RGB")

        # ICC-based RGB to CMYK conversion
        cmyk = ImageCms.profileToProfile(
            rgb,
            rgb_profile,
            cmyk_profile,
            renderingIntent=1,
            outputMode="CMYK"
        )

        dpi = (
            (OUTPUT_DPI, OUTPUT_DPI)
            if OUTPUT_DPI is not None
            else original_dpi
        )

        save_options = {
            "compression": "tiff_lzw",
            "icc_profile": cmyk_profile.tobytes()
        }

        if dpi is not None:
            save_options["dpi"] = dpi

        cmyk.save(dst, **save_options)

    # Verify the saved image
    with Image.open(dst) as check:

        assert check.size == original_size
        assert check.mode == "CMYK"

        print(f"Converted: {src.name}")
        print(f"  Size: {check.size}")
        print(f"  Mode: {check.mode}")
        print(f"  DPI:  {check.info.get('dpi')}")
        print(f"  Saved: {dst}")
        print()
