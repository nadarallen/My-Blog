"""
Image compression and WebP generation utility for My-Blog static assets.
Recursively compresses PNG, JPG, JPEG files and generates WebP equivalents.
"""
import os
import sys
from PIL import Image, ImageOps

TARGET_DIRS = ["static"]
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def compress_image(filepath: str) -> dict:
    ext = os.path.splitext(filepath)[1].lower()
    orig_size = os.path.getsize(filepath)
    saved_bytes = 0
    webp_created = False

    try:
        with Image.open(filepath) as img:
            # Handle EXIF orientation
            try:
                img = ImageOps.exif_transpose(img)
            except Exception:
                pass

            # Max dimensions for general web assets
            max_w, max_h = 1920, 1080
            if img.width > max_w or img.height > max_h:
                img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

            # Generate WebP companion file
            webp_path = os.path.splitext(filepath)[0] + ".webp"
            if img.mode in ("RGBA", "LA", "P"):
                img.save(webp_path, format="WEBP", quality=82, method=6)
            else:
                img.convert("RGB").save(webp_path, format="WEBP", quality=82, method=6)
            webp_created = True

            # In-place compression of original file
            if ext == ".png":
                if img.mode == "RGB":
                    img.save(filepath, format="PNG", optimize=True)
                elif img.mode == "RGBA":
                    img.save(filepath, format="PNG", optimize=True)
                else:
                    img.save(filepath, format="PNG", optimize=True)
            elif ext in (".jpg", ".jpeg"):
                img.convert("RGB").save(filepath, format="JPEG", quality=82, optimize=True)

        new_size = os.path.getsize(filepath)
        saved_bytes = max(0, orig_size - new_size)
        webp_size = os.path.getsize(webp_path) if webp_created else 0

        return {
            "path": filepath,
            "orig_size": orig_size,
            "new_size": new_size,
            "saved_bytes": saved_bytes,
            "webp_path": webp_path,
            "webp_size": webp_size,
            "success": True,
        }
    except Exception as exc:
        return {
            "path": filepath,
            "orig_size": orig_size,
            "error": str(exc),
            "success": False,
        }


def run_compression():
    print("=== My-Blog Static Image Optimization ===")
    total_orig = 0
    total_new = 0
    results = []

    for directory in TARGET_DIRS:
        if not os.path.isdir(directory):
            continue
        for root, _, files in os.walk(directory):
            for file in files:
                ext = os.path.splitext(file)[1].lower()
                if ext in ALLOWED_EXTENSIONS:
                    full_path = os.path.join(root, file)
                    res = compress_image(full_path)
                    results.append(res)
                    if res["success"]:
                        total_orig += res["orig_size"]
                        total_new += res["new_size"]
                        print(
                            f"[OK] {file:35} {res['orig_size']/1024:6.1f}KB -> {res['new_size']/1024:6.1f}KB "
                            f"(WebP: {res['webp_size']/1024:6.1f}KB)"
                        )
                    else:
                        print(f"[FAIL] {file}: {res.get('error')}")

    total_saved = total_orig - total_new
    saved_pct = (total_saved / total_orig * 100) if total_orig > 0 else 0
    print("-" * 50)
    print(f"Total Original: {total_orig / 1024:.1f} KB")
    print(f"Total Optimized: {total_new / 1024:.1f} KB")
    print(f"Space Saved: {total_saved / 1024:.1f} KB ({saved_pct:.1f}%)")
    print("=========================================")


if __name__ == "__main__":
    run_compression()
