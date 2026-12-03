"""Tạo bài đăng Facebook mỗi ngày: caption hài hước (Gemini) + ảnh ghép (Pillow).

Chạy:  python generate.py
Biến môi trường (đều tuỳ chọn):
  GEMINI_API_KEY   khoá Gemini (không có thì dùng caption mẫu)
  GEMINI_MODEL     mặc định gemini-2.5-flash
  CONTACT_LINE     dòng kêu gọi ở cuối ảnh, vd: "Nhắn mình 0900 000 000 nhé!"
  FORCE_INDEX      ép chọn sản phẩm số N (để thử)
"""
import csv
import datetime as dt
import json
import os
import random
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).parent
DOCS = ROOT / "docs"
ASSETS = ROOT / "assets"
W, H = 1080, 1350
VN = dt.timezone(dt.timedelta(hours=7))

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
CONTACT = os.getenv("CONTACT_LINE", "Nhắn mình tư vấn nhé!")

THEMES = {
    "điện thoại": ((255, 94, 98), (255, 153, 102)),
    "laptop": ((0, 114, 255), (0, 198, 255)),
    "gia dụng": ((17, 153, 142), (56, 239, 125)),
    "điện máy": ((142, 45, 226), (74, 0, 224)),
}
DEFAULT_THEME = ((44, 62, 80), (76, 161, 175))

FONT_CANDIDATES = [
    os.getenv("FONT_PATH", ""),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
]


def font(size):
    cands = [str(p) for p in sorted((ROOT / "fonts").glob("*.ttf"))] + FONT_CANDIDATES
    for p in cands:
        if p and Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# ---------- chọn sản phẩm ----------
def load_products():
    with open(ROOT / "products.csv", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("name") or "").strip()]
    if not rows:
        raise SystemExit("products.csv đang trống")
    return rows


def pick_product(rows, today):
    if os.getenv("FORCE_INDEX"):
        return rows[int(os.environ["FORCE_INDEX"]) % len(rows)]
    return rows[today.toordinal() % len(rows)]


# ---------- caption ----------
def fallback_post(p):
    name = p["name"]
    options = [
        ("Xem là mê, mê là chốt!", f"Hôm nay {name} xin phép lên sóng. Đẹp, xịn, giá hợp lý. Ví bạn có thể khóc nhẹ, nhưng bạn sẽ cười to."),
        ("Nhìn lâu dễ chốt đơn!", f"Nhìn lâu dễ chốt đơn lắm. Mình nói trước rồi nhé. {p.get('highlights', '')}"),
    ]
    h, c = random.choice(options)
    return {"headline": h, "caption": c + f"\n{CONTACT}", "hashtags": "#dienmay #giatot"}


def ask_ai(p, recent):
    prompt = f"""Bạn là nhân viên bán hàng điện máy vui tính, đang viết bài đăng Facebook cá nhân.
Sản phẩm: {p['name']}
Nhóm hàng: {p.get('category', '')}
Giá: {p.get('price', '') or 'không công bố'}
Điểm nổi bật (chỉ được dùng thông tin này, KHÔNG bịa thêm thông số, giá, khuyến mãi): {p.get('highlights', '')}

Yêu cầu:
- Giọng hài hước, duyên, ngắn gọn. Caption tối đa 4 dòng ngắn, 1-2 emoji.
- Mở bằng một câu gây cười hoặc gây tò mò, không mở bằng "Chào mọi người".
- Kết bằng lời mời nhắn tin: "{CONTACT}"
- headline: tối đa 7 từ, in lên ảnh, bắt tai, không có emoji.
- hashtags: 3-4 hashtag tiếng Việt không dấu.
- Không lặp ý với các bài gần đây: {recent}
Trả về JSON: {{"headline": "...", "caption": "...", "hashtags": "..."}}"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    r = requests.post(
        url,
        headers={"x-goog-api-key": API_KEY},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0},
        },
        timeout=60,
    )
    r.raise_for_status()
    data = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
    for k in ("headline", "caption", "hashtags"):
        if not str(data.get(k, "")).strip():
            raise ValueError(f"thiếu {k}")
    return data


# ---------- ảnh ----------
def gradient(c1, c2):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)))
    img = img.convert("RGBA")
    deco = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(deco)
    dd.ellipse((600, 250, 1250, 900), fill=(255, 255, 255, 40))
    dd.ellipse((-250, 800, 350, 1400), fill=(255, 255, 255, 28))
    return Image.alpha_composite(img, deco)


def fit(img, bw, bh):
    s = min(bw / img.width, bh / img.height)
    return img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)


def has_transparency(img):
    return img.mode == "RGBA" and img.getchannel("A").getextrema()[0] < 250


def paste_shadow(canvas, img, x, y, blur=22, offset=(0, 18), opacity=110):
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    alpha = img.getchannel("A").point(lambda a: a * opacity // 255)
    black = Image.new("RGBA", img.size, (0, 0, 0, 255))
    black.putalpha(alpha)
    shadow.paste(black, (x + offset[0], y + offset[1]), black)
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(shadow)
    canvas.alpha_composite(img, (x, y))


def product_layer(path):
    img = Image.open(path).convert("RGBA")
    img = fit(img, 520, 560)
    if has_transparency(img):
        return img
    pad = 22
    card = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle((0, 0, card.width - 1, card.height - 1), 36, fill=(255, 255, 255, 255))
    card.alpha_composite(img, (pad, pad))
    return card


def wrap(draw, text, fnt, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_headline(draw, text):
    for size in (86, 76, 66, 58):
        f = font(size)
        lines = wrap(draw, text.upper(), f, W - 120)
        if len(lines) <= 3:
            break
    y = 70
    for line in lines:
        draw.text((62, y + 4), line, font=f, fill=(0, 0, 0, 70))
        draw.text((60, y), line, font=f, fill="white")
        y += int(size * 1.15)


def pick_person(today):
    files = sorted((ASSETS / "me").glob("*.png"))
    if not files:
        return None
    return Image.open(random.Random(today.toordinal()).choice(files)).convert("RGBA")


def build_image(p, headline, today, out_path):
    theme = THEMES.get((p.get("category") or "").strip().lower(), DEFAULT_THEME)
    canvas = gradient(*theme)
    draw = ImageDraw.Draw(canvas)

    # sản phẩm (bên phải)
    img_file = ASSETS / "products" / (p.get("image") or "")
    if img_file.is_file():
        prod = product_layer(img_file)
        paste_shadow(canvas, prod, 760 - prod.width // 2, 730 - prod.height // 2)

    # ảnh cá nhân (bên trái)
    me = pick_person(today)
    if me:
        me = fit(me, 620, 900)
        paste_shadow(canvas, me, -10, 1170 - me.height, blur=18, offset=(8, 8), opacity=90)

    draw_headline(draw, headline)

    # băng tên + giá
    draw.rounded_rectangle((40, 1160, W - 40, 1290), 30, fill=(20, 20, 30, 235))
    price = (p.get("price") or "").strip()
    name_w = 600 if price else W - 120
    nf = font(40)
    lines = wrap(draw, p["name"], nf, name_w)[:2]
    ty = 1225 - len(lines) * 25
    for line in lines:
        draw.text((70, ty), line, font=nf, fill="white")
        ty += 50
    if price:
        pf = font(54)
        draw.text((W - 70, 1225), price, font=pf, fill=(255, 214, 10), anchor="rm")

    cf = font(30)
    draw.text((W // 2, 1322), CONTACT, font=cf, fill="white", anchor="mm")

    canvas.convert("RGB").save(out_path, quality=92)


# ---------- chạy ----------
def main():
    DOCS.mkdir(exist_ok=True)
    today = dt.datetime.now(VN).date()
    p = pick_product(load_products(), today)

    hist_path = DOCS / "history.json"
    try:
        history = json.loads(hist_path.read_text(encoding="utf-8"))
    except Exception:
        history = []
    recent = "; ".join(h["headline"] for h in history[-6:]) or "chưa có"

    post = None
    if API_KEY:
        try:
            post = ask_ai(p, recent)
        except Exception as e:  # noqa: BLE001
            print("Gemini lỗi, dùng caption mẫu:", e)
    post = post or fallback_post(p)

    build_image(p, post["headline"].strip(), today, DOCS / "post.png")

    tags = post["hashtags"].strip()
    text = post["caption"].strip() + ("\n\n" + tags if tags else "")
    (DOCS / "today.json").write_text(
        json.dumps(
            {"date": today.isoformat(), "product": p["name"], "headline": post["headline"], "text": text},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    history.append({"date": today.isoformat(), "headline": post["headline"]})
    hist_path.write_text(json.dumps(history[-30:], ensure_ascii=False, indent=1), encoding="utf-8")
    print("Xong:", p["name"], "|", post["headline"])


if __name__ == "__main__":
    main()
