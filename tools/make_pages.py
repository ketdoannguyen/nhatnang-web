"""Tạo đường link riêng cho từng bài: site/bai/<id>/index.html.

Mỗi trang có tiêu đề, mô tả và ảnh xem trước riêng (og:image) nên khi dán link vào Zalo, Facebook
sẽ hiện đúng ảnh bìa và tên bài; Google cũng tìm thấy từng bài. Người mở link được chuyển ngay vào bài
trên trang chính (#sp-<id>). Kèm: ảnh xem trước 1200x630 (site/p/<id>/og.jpg), mã QR (site/bai/<id>/qr.svg),
site/sitemap.xml.
Chạy:  python tools/make_pages.py   (build_product.py tự gọi sau mỗi lần dựng bài)
"""
import html
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
BASE = "https://nhatnang.ketdoannguyen.io.vn"
MEDIA = "https://media-nhatnang.ketdoannguyen.io.vn"

PAGE = """<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} | Nhặt Nắng</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Nhặt Nắng">
<meta property="og:locale" content="vi_VN">
<meta property="og:title" content="{ogtitle}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0C1440">
<script>location.replace('/#sp-{id}')</script>
<style>body{{margin:0;font:16px/1.6 system-ui,sans-serif;background:#FFF6E3;color:#16205C;display:grid;place-items:center;min-height:100vh;text-align:center;padding:20px}}img{{max-width:min(640px,100%);border-radius:14px}}a{{color:#16205C;font-weight:700}}</style>
</head>
<body><main>
<h1>{title}</h1>
<p>{meta}</p>
<img src="{img}" alt="Ảnh bìa bài {title}" width="1200" height="630">
<p>{desc}</p>
<p><a href="/#sp-{id}">Xem thử bài này trên Nhặt Nắng</a> · Zalo 0773 314 025</p>
</main></body>
</html>
"""


def og_image(pid):
    """Ảnh 1200x630 từ ảnh bìa: đặt khung 16:9 giữa nền xanh đậm của thương hiệu."""
    src = SITE / "p" / pid / "cover.webp"
    if not src.exists():
        return False
    cov = Image.open(src).convert("RGB")
    h = 630
    w = round(h * cov.width / cov.height)
    if w > 1200:
        w, h = 1200, round(1200 * cov.height / cov.width)
    cov = cov.resize((w, h), Image.LANCZOS)
    can = Image.new("RGB", (1200, 630), (22, 32, 92))
    can.paste(cov, ((1200 - w) // 2, (630 - h) // 2))
    can.save(SITE / "p" / pid / "og.jpg", "JPEG", quality=84, optimize=True, progressive=True)
    return True


def qr_svg(url, dst):
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgPathFillImage, box_size=10, border=2)
    img.save(str(dst))


def stamp_assets():
    """Gắn mã phiên bản (?v=<băm nội dung>) vào link CSS/JS trong index.html: mỗi lần sửa giao diện,
    trình duyệt tải đúng tệp mới thay vì dùng bản cũ còn lưu trong máy (tránh trang vỡ vì HTML mới + CSS cũ)."""
    import hashlib
    import re
    idx = SITE / "index.html"
    s = idx.read_text(encoding="utf-8")
    for rel in ("assets/css/fonts.css", "assets/css/site.css", "assets/js/app.js"):
        v = hashlib.sha1((SITE / rel).read_bytes()).hexdigest()[:10]
        s = re.sub(re.escape(rel) + r'(\?v=[0-9a-f]+)?"', f'{rel}?v={v}"', s)
    idx.write_text(s, encoding="utf-8")


def main():
    stamp_assets()
    db = json.loads((SITE / "data" / "products.json").read_text(encoding="utf-8"))
    urls = [BASE + "/"]
    for p in db["products"]:
        pid = p["id"]
        og_image(pid)
        d = SITE / "bai" / pid
        d.mkdir(parents=True, exist_ok=True)
        url = f"{BASE}/bai/{pid}/"
        meta = ", ".join(x for x in [f"{p.get('subject', '')} {p.get('grade', '').lower()}".strip(), p.get("book"), p.get("lesson")] if x)
        ogtitle = p["title"] + (f" – {p['subject']} {p.get('grade', '').lower()}".rstrip() if p.get("subject") else "")
        desc = (p.get("summary") or "")[:280]
        (d / "index.html").write_text(PAGE.format(
            id=pid, url=url, title=html.escape(p["title"]), ogtitle=html.escape(ogtitle), desc=html.escape(desc),
            meta=html.escape(meta), img=f"{MEDIA}/p/{pid}/og.jpg"), encoding="utf-8")
        try:
            qr_svg(url, d / "qr.svg")
        except ImportError:
            print("  (thiếu thư viện qrcode: pip install qrcode)")
        urls.append(url)
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"  <url><loc>{u}</loc><lastmod>{db.get('updated', '')}</lastmod></url>" for u in urls]
    sm.append("</urlset>")
    (SITE / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")
    print(f"✓ {len(db['products'])} trang bài, sitemap {len(urls)} địa chỉ")


if __name__ == "__main__":
    main()
