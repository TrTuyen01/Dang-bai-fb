"""Tách nền ảnh cá nhân một lần duy nhất.

Cách dùng (chạy trên máy bạn):
  pip install "rembg[cpu]" pillow
  1. Bỏ ảnh gốc vào thư mục  assets/me_raw/   (jpg/png)
  2. python prepare_assets.py
  3. Ảnh đã tách nền nằm ở   assets/me/        (png trong suốt)

Nên chọn ảnh thấy rõ nửa người trên, nhiều tư thế: cầm điện thoại, giơ ngón cái, khoanh tay...
"""
from pathlib import Path

from PIL import Image
from rembg import remove

ROOT = Path(__file__).parent
SRC = ROOT / "assets" / "me_raw"
DST = ROOT / "assets" / "me"
DST.mkdir(parents=True, exist_ok=True)

files = [p for p in sorted(SRC.iterdir()) if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}]
if not files:
    raise SystemExit("Chưa có ảnh trong assets/me_raw/")

for p in files:
    out = remove(Image.open(p).convert("RGB"))
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    out.save(DST / (p.stem + ".png"))
    print("OK", p.name)
